#!/usr/bin/env python3
"""RAGAS offline por padrão; execução externa exige autorização separada."""
from __future__ import annotations

import argparse
import asyncio
import fcntl
import hashlib
import json
import math
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MODEL = "gpt-4o-mini-2024-07-18"
EMBEDDING = "text-embedding-3-small"
OUTPUT = ROOT / ".private/resultados-ragas.jsonl"
MAX_LLM_CALLS = 10
MAX_EMBEDDING_CALLS = 4
MAX_REQUEST_BYTES = 40_000
MAX_OUTPUT_TOKENS = 1_024


def load_entries(private=False):
    path = ROOT / (".private/ragas-entradas-com-contexto.json" if private else "ragas-entradas.json")
    return json.loads(path.read_text(encoding="utf-8"))


def eligible(entries):
    return [e for e in entries if e["eligible_faithfulness"] and e["eligible_answer_relevancy"]]


def validate_approval(path, max_attempts):
    if not path:
        raise ValueError("Falta --approval-file da etapa futura")
    approval = json.loads(Path(path).read_text(encoding="utf-8"))
    required = {"approved_for_external_ragas": True, "data_transfer_approved": True,
                "model": MODEL, "embedding_model": EMBEDDING}
    for key, value in required.items():
        if approval.get(key) != value:
            raise ValueError(f"Autorização inválida: {key}")
    if not approval.get("owner") or not approval.get("approved_at"):
        raise ValueError("Autorização sem proprietário/data")
    if not isinstance(approval.get("max_usd"), (int, float)) or approval["max_usd"] <= 0:
        raise ValueError("Autorização sem teto positivo")
    if max_attempts > int(approval.get("max_attempts", 0)):
        raise ValueError("Número de entradas excede a autorização")
    return approval


async def score_one(entry, faithfulness, relevancy):
    if not entry["retrieved_contexts"]:
        return {"attempt_id": entry["attempt_id"], "status": "NA_SEM_CONTEXTO_C"}
    result = {"attempt_id": entry["attempt_id"], "status": "AVALIACAO_AUTOMATICA_RAGAS"}
    try:
        f = await faithfulness.ascore(user_input=entry["user_input"], response=entry["response"],
                                     retrieved_contexts=entry["retrieved_contexts"])
        result["faithfulness"] = f.value if math.isfinite(float(f.value)) else None
        if result["faithfulness"] is None:
            result["faithfulness_status"] = "NA_SEM_ALEGACOES"
    except Exception as exc:
        result["faithfulness"] = None
        result["faithfulness_status"] = "FALHA_" + type(exc).__name__
    try:
        a = await relevancy.ascore(user_input=entry["user_input"], response=entry["response"])
        result["answer_relevancy"] = a.value if math.isfinite(float(a.value)) else None
        if result["answer_relevancy"] is None:
            result["answer_relevancy_status"] = "NA_NAN"
    except Exception as exc:
        result["answer_relevancy"] = None
        result["answer_relevancy_status"] = "FALHA_" + type(exc).__name__
    return result


def reserve_attempt(output, attempt_id):
    """Durably reserve this pilot before API calls; any prior run needs review."""
    output.parent.mkdir(exist_ok=True)
    lock_path = output.with_suffix(output.suffix + ".lock")
    lock = lock_path.open("a+", encoding="utf-8")
    os.chmod(lock_path, 0o600)
    fcntl.flock(lock, fcntl.LOCK_EX)
    if output.exists() and output.stat().st_size:
        lock.close()
        raise ValueError("Já existe execução RAGAS registrada; revisão manual impede duplicação")
    with output.open("a", encoding="utf-8") as stream:
        os.chmod(output, 0o600)
        stream.write(json.dumps({"event": "STARTED", "attempt_id": attempt_id,
                                 "at": datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat()},
                                ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return lock


class UsageTracker:
    """Observe actual HTTP calls and token usage without retaining request bodies."""

    def __init__(self, max_usd):
        self.max_usd = max_usd
        self.llm_calls = 0
        self.embedding_calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.embedding_tokens = 0
        self.responses_without_usage = 0
        self.http_errors = []

    @property
    def estimated_usd(self):
        return (self.input_tokens * 0.15 + self.output_tokens * 0.60
                + self.embedding_tokens * 0.02) / 1_000_000

    async def on_request(self, request):
        path = request.url.path
        if request.method != "POST" or not path.endswith(("/chat/completions", "/embeddings")):
            return
        body = request.content
        if len(body) > MAX_REQUEST_BYTES:
            raise RuntimeError("Corpo da chamada excede o limite local")
        if path.endswith("/chat/completions"):
            try:
                output_limit = json.loads(body).get("max_tokens")
            except (ValueError, TypeError):
                output_limit = None
            if output_limit is None or not isinstance(output_limit, int) or output_limit > MAX_OUTPUT_TOKENS:
                raise RuntimeError("Limite de saída por chamada ausente ou excessivo")
            if self.llm_calls >= MAX_LLM_CALLS:
                raise RuntimeError("Máximo local de chamadas LLM atingido")
        elif self.embedding_calls >= MAX_EMBEDDING_CALLS:
            raise RuntimeError("Máximo local de embeddings atingido")
        if self.estimated_usd >= self.max_usd:
            raise RuntimeError("Teto local de custo estimado atingido")
        if path.endswith("/chat/completions"):
            self.llm_calls += 1
        else:
            self.embedding_calls += 1

    async def on_response(self, response):
        path = response.request.url.path
        if not path.endswith(("/chat/completions", "/embeddings")):
            return
        if response.status_code >= 400:
            self.http_errors.append(response.status_code)
            return
        await response.aread()
        try:
            usage = response.json().get("usage") or {}
        except (ValueError, AttributeError):
            usage = {}
        if not usage:
            self.responses_without_usage += 1
        elif path.endswith("/chat/completions"):
            self.input_tokens += usage.get("prompt_tokens", 0) or 0
            self.output_tokens += usage.get("completion_tokens", 0) or 0
        else:
            self.embedding_tokens += usage.get("total_tokens", 0) or 0


async def run_external(entries, output, max_usd):
    import httpx
    import ragas
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.embeddings.base import embedding_factory
    from ragas.metrics.collections import Faithfulness, AnswerRelevancy

    tracker = UsageTracker(max_usd)
    prompt_dir = Path(__import__("inspect").getfile(Faithfulness)).parent
    relevancy_dir = Path(__import__("inspect").getfile(AnswerRelevancy)).parent
    prompt_config = {
        "temperature": 0, "strictness": 3, "max_tokens": MAX_OUTPUT_TOKENS,
        "max_llm_calls": MAX_LLM_CALLS, "max_embedding_calls": MAX_EMBEDDING_CALLS,
        "max_request_bytes": MAX_REQUEST_BYTES,
        "faithfulness_util_sha256": hashlib.sha256((prompt_dir / "util.py").read_bytes()).hexdigest(),
        "answer_relevancy_util_sha256": hashlib.sha256((relevancy_dir / "util.py").read_bytes()).hexdigest(),
    }
    if len(entries) != 1:
        raise ValueError("Este executor só admite o piloto de uma entrada")
    async with httpx.AsyncClient(event_hooks={"request": [tracker.on_request],
                                         "response": [tracker.on_response]}) as http_client:
        client = AsyncOpenAI(max_retries=0, timeout=60, http_client=http_client)
        llm = llm_factory(MODEL, client=client, temperature=0, max_tokens=MAX_OUTPUT_TOKENS)
        embeddings = embedding_factory("openai", model=EMBEDDING, client=client)
        faithfulness = Faithfulness(llm=llm)
        relevancy = AnswerRelevancy(llm=llm, embeddings=embeddings, strictness=3)
        entry = entries[0]
        lock = reserve_attempt(output, entry["attempt_id"])
        started = time.monotonic()
        try:
            result = await score_one(entry, faithfulness, relevancy)
            result.update({
                "event": "RESULT", "question": entry["user_input"],
                "model": MODEL, "ragas_version": ragas.__version__,
                "embedding_model": EMBEDDING, "prompt_config": prompt_config,
                "llm_calls": tracker.llm_calls, "embedding_calls": tracker.embedding_calls,
                "input_tokens": tracker.input_tokens, "output_tokens": tracker.output_tokens,
                "embedding_tokens": tracker.embedding_tokens,
                "responses_without_usage": tracker.responses_without_usage,
                "http_errors": tracker.http_errors,
                "cost_usd_estimated": tracker.estimated_usd,
                "cost_basis": "observed_usage_at_published_rates",
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "executed_at": datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(),
            })
            with output.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(result, ensure_ascii=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            lock.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Etapa futura com autorização explícita")
    parser.add_argument("--approval-file")
    parser.add_argument("--max-attempts", type=int, default=1)
    args = parser.parse_args()
    public = load_entries()
    print(json.dumps({"modo": "VALIDACAO_LOCAL" if not args.execute else "EXECUCAO_EXTERNA",
                      "entradas": len(public), "elegiveis": len(eligible(public)),
                      "sem_rag": sum(e["route"] != "RAG_COM_EVIDENCIA" for e in public),
                      "negativas": sum(e["negative_question"] for e in public)}, ensure_ascii=False))
    if not args.execute:
        return
    if args.max_attempts < 1:
        raise ValueError("--max-attempts deve ser positivo")
    approval = validate_approval(args.approval_file, args.max_attempts)
    if not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("Falta OPENAI_API_KEY")
    private = eligible(load_entries(private=True))[:args.max_attempts]
    if len(private) != args.max_attempts:
        raise ValueError("Entradas C privadas insuficientes")
    # O limite financeiro deve ser aplicado também no projeto do provedor;
    # esta biblioteca não expõe contagem confiável de tokens por chamada.
    print(json.dumps({"teto_autorizado_usd": approval["max_usd"], "entradas_a_executar": len(private)}))
    asyncio.run(run_external(private, OUTPUT, approval["max_usd"]))


if __name__ == "__main__":
    main()

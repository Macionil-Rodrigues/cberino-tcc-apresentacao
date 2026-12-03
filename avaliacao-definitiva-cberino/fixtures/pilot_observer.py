#!/usr/bin/env python3
"""Continuação independente do piloto: simulação por padrão; três POSTs só com nova autorização."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv"
SOURCE_SHA256 = "7301a3d6c0e05c8a06f37f1b0229c5677a5ff09f438ce963c04f55c1deef3018"
ORIGINAL_IDS = ("Q04", "Q16", "Q21", "Q35", "Q46", "Q60")
IDS = ("Q35", "Q46", "Q60")
PILOT_ID = "PILOTO-CONTINUACAO-2026-11-14"
RESULTS = ROOT / "resultados" / "continuacao"
WORKFLOWS = {
    "rag01OpenAIv1": "a3269b3a-ca60-4505-bfc6-e66e9cd8cb8b",
    "rag02OpenAIv1": "f6d7b13d-072e-4d9b-8611-a56ebd199ff3",
    "rag03OpenAIv1": "ab36e86a-f7bc-4eea-ac06-17950fb5878a",
}
RAG03_PARAMETERS_MD5 = "492babbd579bb5f8944f232249ad632e"
RAG03_CONNECTIONS_MD5 = "293f04605bbff314d7140fb092646500"
RAG03_SETTINGS_MD5 = "218c1ee081db753e9def94ddaf7f6a98"
EXECUTION_SNAPSHOT = {
    "nodes": "2da5077bc609fdcb0fcee2949a76a79b",
    "connections": RAG03_CONNECTIONS_MD5,
    "settings": RAG03_SETTINGS_MD5,
}
CHAT_IMAGE_ID = "sha256:3c3f49397c87cff67bdeb1e80dab3a510f41baf0920eab420ff630222edf992a"
HEALTH = "http://127.0.0.1:3002/health"
CHAT = "http://127.0.0.1:3002/api/chat"
FIELDS = ["pilot_id", "question_id", "session_id", "pergunta", "gabarito", "categoria", "status_curadoria", "inicio_utc", "fim_utc", "http_status", "resposta_chatbot", "estado_resposta", "limitacoes", "citacoes_json", "evidencias_r6_json", "evidencias_contexto_json", "n8n_execution_id", "latencia_ms", "tokens_embedding", "tokens_resposta", "custo_estimado_usd", "erro", "observacoes", "rota_executada", "classificacao_ponta_a_ponta", "recall_at_6", "precision_at_6"]


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def read_source():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise RuntimeError("Hash da curadoria mudou; revisar antes do piloto.")
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        source = {r["id"]: r for r in csv.DictReader(f)}
    with (ROOT / "03-perguntas-piloto.csv").open(encoding="utf-8", newline="") as f:
        pilot = list(csv.DictReader(f))
    if [r["question_id"] for r in pilot] != list(ORIGINAL_IDS):
        raise RuntimeError("IDs ou ordem do piloto divergentes.")
    for row in pilot:
        original = source[row["question_id"]]
        expected = (original["pergunta_final"], original["gabarito"], original["categoria"], original["status_tecnico"])
        actual = (row["pergunta"], row["gabarito"], row["categoria"], row["status_curadoria"])
        if actual != expected or row["session_id"] or any(row.get(k, "") for k in FIELDS[7:]):
            raise RuntimeError(f"Curadoria ou campo de resultado alterado: {row['question_id']}")
    selected = [dict(row, pilot_id=PILOT_ID) for row in pilot if row["question_id"] in IDS]
    if [row["question_id"] for row in selected] != list(IDS):
        raise RuntimeError("Perguntas da continuação divergentes.")
    return selected


def health():
    with urllib.request.urlopen(HEALTH, timeout=5) as response:
        body = json.load(response)
    if body.get("status") != "ok" or body.get("chatAvailable") is not True:
        raise RuntimeError("Chat indisponível no endpoint de saúde.")


def psql(container, database, sql):
    command = ["docker", "exec", "-i", container, "sh", "-c",
               'PGOPTIONS="-c default_transaction_read_only=on" psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d ' + database + ' -AtF "|"']
    result = subprocess.run(command, input=sql, text=True, capture_output=True, timeout=15, check=True)
    return result.stdout.strip()


def config():
    chat_image = subprocess.run(["docker", "inspect", "-f", "{{.Image}}", "cberino-chat-chat-cberino-1"],
                                text=True, capture_output=True, timeout=10, check=True).stdout.strip()
    if chat_image != CHAT_IMAGE_ID:
        raise RuntimeError("Imagem implantada do chat mudou.")
    sql = """SELECT w.id,w.\"activeVersionId\",md5(string_agg(coalesce((n->'parameters')::text,''),'' ORDER BY n->>'name')),
max(md5(h.connections::jsonb::text)),max(md5(w.settings::jsonb::text))
FROM workflow_entity w JOIN workflow_history h ON h.\"versionId\"=w.\"activeVersionId\"
CROSS JOIN LATERAL jsonb_array_elements(h.nodes::jsonb) n
WHERE w.id IN ('rag01OpenAIv1','rag02OpenAIv1','rag03OpenAIv1')
GROUP BY w.id,w.\"activeVersionId\" ORDER BY w.id;"""
    lines = psql("n8n-postgres-1", '"$POSTGRES_DB"', sql).splitlines()
    found = {parts[0]: parts[1:] for line in lines if (parts := line.split("|"))}
    for name, version in WORKFLOWS.items():
        if name not in found or found[name][0] != version:
            raise RuntimeError(f"Versão ativa de {name} mudou.")
    if found["rag03OpenAIv1"][1] != RAG03_PARAMETERS_MD5:
        raise RuntimeError("Parâmetros ativos do RAG 03 mudaram.")
    if found["rag03OpenAIv1"][2:] != [RAG03_CONNECTIONS_MD5, RAG03_SETTINGS_MD5]:
        raise RuntimeError("Conexões ou configurações globais do RAG 03 mudaram.")
    eligibility = """SELECT count(*) FROM rag.openai_embeddings o
JOIN rag.evidence_units e ON e.evidence_unit_id=o.evidence_unit_id
JOIN rag.ingestion_runs r ON r.ingestion_run_id=e.ingestion_run_id
JOIN rag.document_versions v ON v.document_version_id=r.resulting_document_version_id
WHERE o.embedding_config_hash='28ddc35759cef0dc471188642519db2f16c03e90620e8654783c87d11eb6a7b1'
AND o.status='READY' AND o.embedding_model='text-embedding-3-small' AND o.input_sha256=e.content_sha256
AND e.pipeline_config_hash='48cbd4fc4e7dac2bfd7c5fbe1e1d3e8901b50bcc10dc134147ace4fc4b2850a0'
AND r.run_status='COMPLETED' AND r.review_decision='APPROVED' AND v.status='CURRENT'
AND EXISTS (SELECT 1 FROM rag.pipeline_configurations cfg WHERE cfg.pipeline_config_hash=e.pipeline_config_hash AND cfg.status IN ('PILOT','ACTIVE'));"""
    if int(psql("rag-db-postgres-1", "rag_db", eligibility)) != 2927:
        raise RuntimeError("Conjunto de embeddings elegíveis mudou.")
    return found


def counters():
    sql = """SELECT (SELECT count(*) FROM rag.ai_usage_events),
(SELECT coalesce(sum(estimated_cost_usd),0) FROM rag.ai_usage_events),
(SELECT count(*) FROM rag.chat_turns);"""
    a, b, c = psql("rag-db-postgres-1", "rag_db", sql).split("|")
    return {"events": int(a), "cost_usd": float(b), "turns": int(c), "at_utc": utc()}


NODE_JS = r'''const {parse}=require("flatted");let s="";
process.stdin.on("data",x=>s+=x).on("end",()=>{
const d=parse(s.trim()),r=d.resultData?.runData||{};
const items=k=>(r[k]||[]).flatMap(x=>(x.data?.main||[]).flatMap(y=>y||[])).map(x=>x.json||{});
const v=items("Validar pergunta")[0]||{};
const ran=k=>Object.hasOwn(r,k);
const r6=Object.hasOwn(r,"Recuperar evidências elegíveis")?items("Recuperar evidências elegíveis").map((x,i)=>({rank:i+1,evidence_id:x.evidence_unit_id??"NA",similarity:x.similarity??"NA",pdf_page:x.pdf_page_start??"NA"})):null;
const ctx=items("Montar contexto com fontes")[0];
const c=ctx?(Array.isArray(ctx.evidence)?ctx.evidence.map((x,i)=>({rank:i+1,evidence_id:x.evidence_unit_id??"NA",similarity:x.similarity??"NA",pdf_page:x.pdf_page_start??"NA"})):null):null;
const val=items("Validar resposta e citações")[0];
const citations=val?.body?.data?.citations??ctx?.body?.data?.citations;
const sids=Array.isArray(citations)?citations.map((x,i)=>({rank:i+1,evidence_id:x.evidenceId??"NA",similarity:x.similarity??"NA",pdf_page:x.pdfPage??"NA"})):null;
const em=val?.embeddingUsage??ctx?.embeddingUsage??items("Validar vetor da pergunta")[0]?.embeddingUsage;
console.log(JSON.stringify({sessionId:v.sessionId??null,question:v.question??null,turnId:v.turnId??null,catalog_request:v.catalogRequest??null,exam_like:v.examLike??null,catalog_run:ran("Montar resposta do catálogo"),retrieval_run:ran("Recuperar evidências elegíveis"),context_run:ran("Montar contexto com fontes"),answer_run:ran("Validar resposta e citações"),r6,c,s:sids,embedding_tokens:em?.total_tokens??em?.prompt_tokens??null,response_tokens:val?.usage?.output_tokens??null,request_id:val?.requestId??null,no_evidence:ctx?.noEvidence??null}));
});'''


def execution_for(session_id, question, started_utc):
    # session_id is generated locally and contains only [a-z0-9_]. No search rerun.
    sql = ("SELECT d.\"executionId\",e.\"workflowVersionId\",md5((d.\"workflowData\"::jsonb->'nodes')::text),"
           "md5((d.\"workflowData\"::jsonb->'connections')::text),md5((d.\"workflowData\"::jsonb->'settings')::text) "
           "FROM execution_data d JOIN execution_entity e ON e.id=d.\"executionId\" "
           f"WHERE e.\"workflowId\"='rag03OpenAIv1' AND e.\"startedAt\">='{started_utc}' "
           f"AND d.data LIKE '%{session_id}%' ORDER BY e.\"startedAt\" DESC LIMIT 2;")
    ids = psql("n8n-postgres-1", '"$POSTGRES_DB"', sql).splitlines()
    if len(ids) != 1 or len(ids[0].split("|")) != 5:
        return None
    execution_id, workflow_version, nodes_hash, connections_hash, settings_hash = ids[0].split("|")
    if not execution_id.isdigit():
        return None
    raw = psql("n8n-postgres-1", '"$POSTGRES_DB"', f'SELECT data FROM execution_data WHERE "executionId"={execution_id};')
    parsed = subprocess.run(["node", "-e", NODE_JS], input=raw, text=True,
                            capture_output=True, timeout=10, check=True)
    data = json.loads(parsed.stdout)
    if data["sessionId"] != session_id or data["question"] != question:
        raise RuntimeError("Execução n8n não corresponde à pergunta e sessão.")
    data["execution_id"] = execution_id
    data["workflow_version"] = workflow_version
    data["snapshot_hashes"] = {"nodes": nodes_hash, "connections": connections_hash, "settings": settings_hash}
    return data


def validate_execution_snapshot(data):
    if data["snapshot_hashes"] != EXECUTION_SNAPSHOT:
        raise RuntimeError("CONFIGURACAO_EXECUTADA_DIVERGENTE")
    return data["workflow_version"] != WORKFLOWS["rag03OpenAIv1"]


def classify_route(data):
    """Classifica nós realmente executados; ausência intencional não é perda de log."""
    if data["catalog_run"] and not data["retrieval_run"] and not data["context_run"]:
        if data["catalog_request"] is not True:
            return "ROTA_NAO_OBSERVAVEL", True
        return "CATALOGO", False
    if data["retrieval_run"] and data["context_run"] and not data["catalog_run"]:
        if data["catalog_request"] is not False or data["r6"] is None:
            return "ROTA_NAO_OBSERVAVEL", True
        if data["no_evidence"] is True:
            if data["answer_run"]:
                return "ROTA_NAO_OBSERVAVEL", True
            return ("RAG_ESTUDO_GUIADO" if data["exam_like"] else "RAG_SEM_EVIDENCIA"), False
        if data["answer_run"] and data["c"] is not None and data["s"] is not None:
            return "RAG_COM_EVIDENCIA", False
    return "ROTA_NAO_OBSERVAVEL", True


def append_csv(path, fields, row):
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if f.tell() == 0:
            writer.writeheader()
        writer.writerow(row)


def authorize(path, limit):
    if path is None or not path.is_file():
        raise RuntimeError("Autorização expressa ausente; consulte 09-autorizacao-execucao.md.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (data.get("authorized") is not True or data.get("approval_phrase") != "AUTORIZO A CONTINUACAO DO PILOTO CBERINO COM Q35 Q46 Q60"
            or data.get("pilot_id") != PILOT_ID
            or data.get("approved_question_ids") != list(IDS) or data.get("curadoria_sha256") != SOURCE_SHA256
            or not data.get("owner") or not data.get("approved_at_utc") or float(data.get("max_cost_usd", -1)) != limit):
        raise RuntimeError("Autorização incompatível com o piloto ou limite solicitado.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute-continuation", action="store_true", help="Envia apenas Q35, Q46 e Q60 após nova autorização expressa")
    parser.add_argument("--authorization-file", type=Path)
    parser.add_argument("--interval-seconds", type=float, default=5)
    parser.add_argument("--max-cost-usd", type=float, default=None)
    args = parser.parse_args()
    if args.interval_seconds < 0 or (args.max_cost_usd is not None and not 0 < args.max_cost_usd <= 1):
        parser.error("Intervalo ou limite de custo inválido")
    if args.execute_continuation and args.max_cost_usd is None:
        parser.error("A continuação exige --max-cost-usd aprovado em nova autorização.")
    pilot = read_source()
    health()
    current_config = config()
    print("Preparação validada: chat disponível, curadoria íntegra e versões ativas conferidas.")
    print("Ordem:", ", ".join(IDS), "| sessões novas | uma pergunta por vez")
    print("RAG 03 ativo:", current_config["rag03OpenAIv1"][0])
    if not args.execute_continuation:
        print("SIMULAÇÃO: zero perguntas enviadas. Nova autorização para Q35, Q46 e Q60 é obrigatória.")
        return 0
    authorize(args.authorization_file, args.max_cost_usd)
    results = RESULTS
    outputs = ("baseline.json", "execucoes-piloto.csv", "evidencias-recuperadas.csv", "consumo-piloto.csv")
    if any((results / p).exists() for p in outputs) or (results / "respostas").exists():
        raise RuntimeError("Arquivos da continuação já existem; execução duplicada bloqueada.")
    (results / "respostas").mkdir(parents=True, exist_ok=False)
    baseline = counters()
    with (results / "baseline.json").open("x", encoding="utf-8") as f:
        f.write(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n")
    print("Baseline registrado. Iniciando continuação autorizada.")
    stopped = False
    for number, row in enumerate(pilot):
        if number:
            time.sleep(args.interval_seconds)
        health()
        config()
        before = counters()
        if before["cost_usd"] - baseline["cost_usd"] >= args.max_cost_usd:
            raise RuntimeError("Limite de custo observado atingido.")
        session = "pilot2_" + uuid.uuid4().hex
        record = dict(row)
        record["session_id"] = session
        record["rota_executada"] = "NA"
        record["classificacao_ponta_a_ponta"] = "PENDENTE"
        record["recall_at_6"] = "NA"
        record["precision_at_6"] = "NA"
        record["inicio_utc"] = utc()
        start = time.monotonic()
        response = None
        try:
            payload = json.dumps({"message": row["pergunta"], "sessionId": session}, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(CHAT, payload, {"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=45) as http:
                    record["http_status"] = http.status
                    response = json.load(http)
            except urllib.error.HTTPError as e:
                record["http_status"] = e.code
                response = json.loads(e.read().decode("utf-8"))
            record["resposta_chatbot"] = response.get("message") if response.get("message") is not None else "NA"
            record["estado_resposta"] = response.get("state") if response.get("state") is not None else "NA"
            record["limitacoes"] = json.dumps(response["limitations"], ensure_ascii=False) if "limitations" in response else "NA"
            record["citacoes_json"] = json.dumps(response["sources"], ensure_ascii=False) if "sources" in response else "NA"
            with (results / "respostas" / f"{row['question_id']}.json").open("x", encoding="utf-8") as f:
                f.write(json.dumps({"question_id": row["question_id"], "session_id": session, "http_status": record["http_status"], "body": response}, ensure_ascii=False, indent=2) + "\n")
            if record["http_status"] != 200 or record["estado_resposta"] != "success":
                record["erro"] = "HTTP_OU_ESTADO_INVALIDO"
                stopped = True
            if record["http_status"] in (401, 403):
                record["erro"] += ";SEGURANCA_OU_AUTENTICACAO"
                stopped = True
        except Exception as e:
            record["erro"] = "TRANSPORTE_OU_RESPOSTA_INVALIDA: " + type(e).__name__
            stopped = True
        if not record["http_status"]:
            record["http_status"] = "NA"
        for field in ("resposta_chatbot", "estado_resposta", "limitacoes", "citacoes_json"):
            if not record[field]:
                record[field] = "NA"
        record["fim_utc"] = utc()
        record["latencia_ms"] = round((time.monotonic() - start) * 1000)
        observed = None
        for _ in range(6):
            try:
                observed = execution_for(session, row["pergunta"], record["inicio_utc"])
            except Exception as e:
                record["observacoes"] = "Falha de leitura n8n: " + type(e).__name__
                break
            if observed:
                break
            time.sleep(2)
        if observed:
            record["n8n_execution_id"] = observed["execution_id"]
            try:
                identifier_diff = validate_execution_snapshot(observed)
            except RuntimeError:
                record["erro"] = (record["erro"] + ";" if record["erro"] else "") + "CONFIGURACAO_EXECUTADA_DIVERGENTE"
                stopped = True
                identifier_diff = None
            record["observacoes"] = (record["observacoes"] + "; " if record["observacoes"] else "") + f"workflowVersionId={observed['workflow_version']}; activeVersionId={WORKFLOWS['rag03OpenAIv1']}; identificador_divergente={identifier_diff}"
            route, route_failed = classify_route(observed)
            record["rota_executada"] = route
            if route_failed:
                record["erro"] = (record["erro"] + ";" if record["erro"] else "") + "RECUPERACAO_NAO_OBSERVAVEL"
                stopped = True
            if route == "CATALOGO":
                record["erro"] = (record["erro"] + ";" if record["erro"] else "") + "ROTA_CATALOGO_INDEVIDA"
                record["classificacao_ponta_a_ponta"] = "FALHA"
                record["citacoes_json"] = "NA"
                record["observacoes"] += "; links do catálogo preservados na resposta bruta, não são citações de evidências"
            record["evidencias_r6_json"] = json.dumps(observed["r6"], ensure_ascii=False) if route != "CATALOGO" and observed["r6"] is not None else "NA"
            record["evidencias_contexto_json"] = json.dumps(observed["c"], ensure_ascii=False) if route != "CATALOGO" and observed["c"] is not None else "NA"
            record["tokens_embedding"] = observed["embedding_tokens"] if route != "CATALOGO" and observed["embedding_tokens"] is not None else "NA"
            record["tokens_resposta"] = observed["response_tokens"] if route != "CATALOGO" and observed["response_tokens"] is not None else "NA"
            for stage, units in (("R6", observed["r6"]), ("C", observed["c"]), ("S", observed["s"])):
                if route == "CATALOGO":
                    continue
                for item in units or []:
                    append_csv(results / "evidencias-recuperadas.csv", ["question_id", "session_id", "n8n_execution_id", "conjunto", "rank", "evidence_id", "similarity", "pdf_page"],
                               {"question_id": row["question_id"], "session_id": session, "n8n_execution_id": observed["execution_id"], "conjunto": stage, **item})
        else:
            record["erro"] = (record["erro"] + ";" if record["erro"] else "") + "RECUPERACAO_NAO_OBSERVAVEL"
            record["n8n_execution_id"] = "NA"
            record["evidencias_r6_json"] = "NA"
            record["evidencias_contexto_json"] = "NA"
            record["tokens_embedding"] = "NA"
            record["tokens_resposta"] = "NA"
            stopped = True
        try:
            after = counters()
            delta = after["cost_usd"] - before["cost_usd"]
        except Exception as e:
            after = None
            delta = None
            record["erro"] = (record["erro"] + ";" if record["erro"] else "") + "CONSUMO_NAO_OBSERVAVEL"
            record["observacoes"] = (record["observacoes"] + "; " if record["observacoes"] else "") + "Falha de leitura de consumo: " + type(e).__name__
            stopped = True
        record["custo_estimado_usd"] = "NA"
        record["observacoes"] = (record["observacoes"] + "; " if record["observacoes"] else "") + "Custo individual não demonstrado; delta agregado registrado separadamente quando disponível."
        append_csv(results / "consumo-piloto.csv", ["question_id", "session_id", "inicio_utc", "fim_utc", "eventos_antes", "eventos_depois", "turnos_antes", "turnos_depois", "custo_antes_usd", "custo_depois_usd", "delta_custo_usd"],
                   {"question_id": row["question_id"], "session_id": session, "inicio_utc": record["inicio_utc"], "fim_utc": record["fim_utc"], "eventos_antes": before["events"], "eventos_depois": after["events"] if after else "NA", "turnos_antes": before["turns"], "turnos_depois": after["turns"] if after else "NA", "custo_antes_usd": before["cost_usd"], "custo_depois_usd": after["cost_usd"] if after else "NA", "delta_custo_usd": round(delta, 10) if delta is not None else "NA"})
        append_csv(results / "execucoes-piloto.csv", FIELDS, record)
        print(row["question_id"], "HTTP", record["http_status"] or "sem resposta", "n8n", record["n8n_execution_id"] or "não observado")
        if after and after["cost_usd"] - baseline["cost_usd"] >= args.max_cost_usd:
            stopped = True
        if stopped:
            print("Piloto interrompido; preservar tentativa e investigar antes de qualquer reenvio.", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("BLOQUEADO:", exc, file=sys.stderr)
        sys.exit(2)

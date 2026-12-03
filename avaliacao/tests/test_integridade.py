import asyncio
import csv
import importlib.util
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent


def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


spec = importlib.util.spec_from_file_location("executor_ragas", ROOT / "scripts/executor_ragas.py")
executor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(executor)


class TestIntegridade(unittest.TestCase):
    def test_180_manifestos_de_origem(self):
        manifest = rows("../avaliacao-cientifica-cberino-2026-11/tabelas/hashes-fontes-locais.csv")
        self.assertEqual(len(manifest), 180)
        self.assertEqual(len({item["arquivo_fonte"] for item in manifest}), 180)
        self.assertTrue(all(len(item["sha256"]) == 64 for item in manifest))

    def test_recuperacao_cobertura(self):
        data = rows("02-recall-precision-final.csv")
        self.assertEqual(len(data), len({r["attempt_id"] for r in data}))
        self.assertEqual(len(data), 180)
        self.assertEqual(Counter(r["situacao"] for r in data), {
            "CALCULADO_G_APROVADO_PELO_PROPRIETARIO": 131,
            "NA_SEM_GOLD_COMPLETO": 24,
            "NA_GOLD_VAZIO_ABSTENCAO": 18,
            "NA_SEM_RAG": 7,
        })
        self.assertTrue(all(r["recall_at_6"] == "NA" for r in data if r["situacao"] != "CALCULADO_G_APROVADO_PELO_PROPRIETARIO"))

    def test_propostas_automaticas_sem_nota_humana(self):
        factual = rows("04-avaliacao-factual-automatica.csv")
        self.assertEqual(len(factual), 180)
        public_responses = {item["attempt_id"]: item["response"] for item in json.loads((ROOT / "ragas-entradas.json").read_text(encoding="utf-8"))}
        with (BASE / "curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv").open(newline="", encoding="utf-8-sig") as stream:
            gold = {r["id"]: r["gabarito"] for r in csv.DictReader(stream)}
        for row in factual:
            self.assertEqual(row["resposta_original"], public_responses[row["attempt_id"]])
            self.assertEqual(row["gabarito_aprovado"], gold[row["question_id"]])
        self.assertEqual(sum(r["nota_factual_proposta_ia"] != "NA" for r in factual), 155)
        self.assertEqual(sum(r["abstencao_proposta_ia"] != "NA" for r in factual), 18)
        self.assertTrue(all(not r["nota_humana"] and not r["avaliador_humano"] for r in factual))
        citations = rows("06-avaliacao-semantica-citacoes.csv")
        self.assertEqual(len(citations), 285)
        self.assertEqual(Counter(r["nota_semantica_proposta_ia"] for r in citations), {"NA": 124, "2": 62, "0": 50, "1": 49})
        self.assertTrue(all(not r["nota_humana"] and not r["avaliador_humano"] for r in citations))

    def test_ragas_local_sem_servico(self):
        public = executor.load_entries()
        self.assertEqual(len(public), 180)
        self.assertEqual(len(executor.eligible(public)), 155)
        with self.assertRaises(ValueError): executor.validate_approval(None, 1)
        class Mock:
            async def ascore(self, **kwargs):
                return type("Result", (), {"value": 0.5})()
        row = {**executor.eligible(public)[0], "retrieved_contexts": ["texto local de teste"]}
        score = asyncio.run(executor.score_one(row, Mock(), Mock()))
        self.assertEqual(score["faithfulness"], 0.5)
        self.assertEqual(score["answer_relevancy"], 0.5)

    def test_piloto_reserva_antes_de_chamadas_e_impede_repeticao(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "resultados-ragas.jsonl"
            lock = executor.reserve_attempt(output, "tentativa-teste")
            lock.close()
            self.assertEqual(json.loads(output.read_text().splitlines()[0])["event"], "STARTED")
            with self.assertRaisesRegex(ValueError, "impede duplicação"):
                executor.reserve_attempt(output, "tentativa-teste")
            self.assertEqual(len(output.read_text().splitlines()), 1)

    def test_contagem_http_e_bloqueio_local(self):
        class Request:
            method = "POST"
            url = type("URL", (), {"path": "/v1/chat/completions"})()
            content = b'{"max_tokens": 1024}'
        class Response:
            request = Request()
            status_code = 200
            async def aread(self): return b""
            def json(self): return {"usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0}}
        tracker = executor.UsageTracker(0.10)
        asyncio.run(tracker.on_request(Request()))
        asyncio.run(tracker.on_response(Response()))
        self.assertEqual(tracker.llm_calls, 1)
        self.assertEqual(tracker.estimated_usd, 0.15)
        with self.assertRaisesRegex(RuntimeError, "Teto local"):
            asyncio.run(tracker.on_request(Request()))


if __name__ == "__main__": unittest.main()

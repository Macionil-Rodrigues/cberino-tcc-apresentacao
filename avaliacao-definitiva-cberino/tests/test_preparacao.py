import csv
import hashlib
import importlib.util
import json
import socket
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


executor = load('executor', '04-executor-experimentos.py')
metrics = load('metrics', '05-metricas-recuperacao.py')
ragas = load('ragas_prepare', '06-preparacao-ragas.py')
stats = load('stats', '11-analise-estatistica.py')


class FakePilot:
    WORKFLOWS = {'rag03OpenAIv1': 'active'}

    def health(self):
        return None

    def config(self):
        return {'rag03OpenAIv1': ['active']}

    def counters(self):
        return {'cost_usd': 0.0, 'events': 0, 'turns': 0}

    def execution_for(self, session, question, started):
        return {'execution_id': '9999', 'workflow_version': 'draft',
                'snapshot_hashes': {'nodes': 'same'}, 'r6': [{'evidence_id': 'gold', 'rank': 1}],
                'c': [{'evidence_id': 'gold', 'rank': 1}], 's': [],
                'embedding_tokens': 25, 'response_tokens': 10, 'request_id': None}

    def validate_execution_snapshot(self, data):
        return True

    def classify_route(self, data):
        return 'RAG_COM_EVIDENCIA', False


class PreparationTests(unittest.TestCase):
    def test_frozen_plan_and_distribution(self):
        plan = executor.validate_plan()
        self.assertEqual(len(plan), 180)
        self.assertEqual(len({r['attempt_id'] for r in plan}), 180)
        self.assertEqual(Counter(r['category'] for r in plan[:60]),
                         {'Factual textual': 18, 'Tabela': 12, 'Visual': 12,
                          'Associação': 12, 'Sem resposta suficiente': 6})
        self.assertEqual(set(Counter(r['book'] for r in plan[:60]).values()), {10})
        self.assertEqual([len({r['question_id'] for r in plan[i:i+60]}) for i in (0, 60, 120)], [60] * 3)

    def test_source_and_pilot_unchanged(self):
        self.assertEqual(executor.sha(executor.SOURCE), executor.SOURCE_SHA)
        self.assertEqual(executor.sha(executor.ORIGINAL), executor.SOURCE_SHA)
        pilot_file = ROOT.parent / 'avaliacao-piloto-cberino/resultados/continuacao/respostas/Q35.json'
        self.assertTrue(pilot_file.is_file())
        self.assertEqual(hashlib.sha256(pilot_file.read_bytes()).hexdigest(),
                         'a6dd2e8606d56195380b103ee8137b4c40803a95c32e0016de20fbc68f0f1af5')

    def test_authorization_guard(self):
        with self.assertRaises(RuntimeError):
            executor.authorize(None, 0.30)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'authorization.json'
            path.write_text(json.dumps({'authorized': True, 'approval_phrase': 'PILOTO',
                                        'max_cost_usd': 0.30}), encoding='utf-8')
            with self.assertRaises(RuntimeError):
                executor.authorize(path, 0.30)

    def test_catalog_observability_and_snapshot(self):
        pilot = executor.observer()
        catalog = {'catalog_run': True, 'retrieval_run': False, 'context_run': False,
                   'catalog_request': True}
        self.assertEqual(pilot.classify_route(catalog), ('CATALOGO', False))
        missing = {'catalog_run': False, 'retrieval_run': True, 'context_run': True,
                   'catalog_request': False, 'r6': None}
        self.assertEqual(pilot.classify_route(missing), ('ROTA_NAO_OBSERVAVEL', True))
        changed = {'snapshot_hashes': {'nodes': 'changed'}}
        with self.assertRaisesRegex(RuntimeError, 'CONFIGURACAO_EXECUTADA_DIVERGENTE'):
            pilot.validate_execution_snapshot(changed)

    def test_metrics(self):
        gold = metrics.gold_map()
        item = gold['Q01'][0]['evidence_unit_id']
        result = metrics.score('Q01', 'RAG_COM_EVIDENCIA', [{'evidence_id': item}], gold)
        self.assertEqual((result['recall_at_6'], result['precision_at_6'], result['retrieved_count']), (1, 1/6, 1))
        self.assertEqual(metrics.score('Q01', 'RAG_COM_EVIDENCIA', [], gold)['recall_at_6'], 0)
        self.assertEqual(metrics.score('Q06', 'RAG_COM_EVIDENCIA', [], gold)['recall_at_6'], 'NA')
        self.assertEqual(metrics.score('Q10', 'RAG_COM_EVIDENCIA', [], gold)['precision_at_6'], 'NA')
        self.assertEqual(metrics.score('Q21', 'CATALOGO', 'NA', gold)['reason'].split(';')[0], 'ROTA_CATALOGO_INDEVIDA')

    def test_mock_full_180_no_post_and_unique_sessions(self):
        plan = executor.validate_plan()
        pilot = FakePilot()
        sessions = set()
        with tempfile.TemporaryDirectory() as temporary, patch.object(executor, 'post_once', return_value=(200, {'state': 'success', 'message': 'SINTETICA'})) as post, patch.object(executor, 'linked_cost', return_value={'cost_recorded_usd': 'NA', 'usage_event_id': 'NA'}):
            out = Path(temporary)
            for attempt in plan:
                result, stop = executor.one(attempt, pilot, {'cost_usd': 0}, 0.30)
                self.assertFalse(stop)
                self.assertNotIn(result['session_id'], sessions)
                sessions.add(result['session_id'])
                with (out / (attempt['attempt_id'] + '.json')).open('x', encoding='utf-8') as f:
                    json.dump(result, f)
            self.assertEqual(post.call_count, 180)  # substituto local, nenhuma rede
            self.assertEqual(len(list(out.glob('*.json'))), 180)
            self.assertEqual(len(sessions), 180)
            self.assertEqual(stats.report([json.loads(p.read_text()) for p in out.glob('*.json')])['all_attempts']['questions'], 60)

    def test_timeout_stops_without_retry(self):
        with patch.object(executor, 'post_once', side_effect=socket.timeout('synthetic')) as post, patch.object(executor, 'linked_cost', return_value={'cost_recorded_usd': 'NA', 'usage_event_id': 'NA'}):
            result, stop = executor.one(executor.validate_plan()[0], FakePilot(), {'cost_usd': 0}, 0.30)
        self.assertTrue(stop)
        self.assertEqual(post.call_count, 1)
        self.assertIn('Timeout', result['failure'])

    def test_unobservable_embedding_cost_remains_na(self):
        pilot = FakePilot()
        original = pilot.execution_for
        def no_embedding(*args):
            data = original(*args)
            data['embedding_tokens'] = None
            return data
        pilot.execution_for = no_embedding
        with patch.object(executor, 'post_once', return_value=(200, {'state': 'success', 'message': 'SINTETICA'})), patch.object(executor, 'linked_cost', return_value={'cost_recorded_usd': '0.0005', 'usage_event_id': 'synthetic'}):
            result, stop = executor.one(executor.validate_plan()[0], pilot, {'cost_usd': 0}, 0.30)
        self.assertFalse(stop)
        self.assertEqual(result['embedding_cost_reference_usd'], 'NA')
        self.assertEqual(result['estimated_total_usd'], 'NA')

    def test_ragas_fields_and_negative(self):
        attempt = {'attempt_id': 'R1-Q01', 'route': 'RAG_COM_EVIDENCIA',
                   'category': 'Factual textual', 'question': 'Pergunta?', 'answer': 'Resposta.',
                   'c': [{'evidence_id': 'abc'}]}
        self.assertEqual(ragas.prepare(attempt, {})['status'], 'NA')
        self.assertEqual(ragas.prepare(attempt, {'abc': 'Trecho verificado'})['status'], 'PRONTO_PARA_JUIZ_AUTORIZADO')
        attempt['category'] = 'Sem resposta suficiente'
        self.assertEqual(ragas.prepare(attempt, {'abc': 'Trecho verificado'})['reason'], 'ABSTENCAO_AVALIADA_SEPARADAMENTE')


if __name__ == '__main__':
    unittest.main()

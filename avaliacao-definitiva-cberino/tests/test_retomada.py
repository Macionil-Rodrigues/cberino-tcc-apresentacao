import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('retomada', ROOT / '18-executor-retomada.py')
retomada = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retomada)
capacity_spec = importlib.util.spec_from_file_location('atestado', ROOT / '22-atestado-capacidade.py')
atestado = importlib.util.module_from_spec(capacity_spec)
capacity_spec.loader.exec_module(atestado)
sanitizer_spec = importlib.util.spec_from_file_location('sanitizador', ROOT / '26-sanitizar-retomada.py')
sanitizador = importlib.util.module_from_spec(sanitizer_spec)
sanitizer_spec.loader.exec_module(sanitizador)


class FakeObserver:
    def health(self):
        return None

    def config(self):
        return {'rag03OpenAIv1': ['versao_ativa']}

    def counters(self):
        return {'cost_usd': 0.0, 'events': 0, 'turns': 0}

    def execution_for(self, session, question, started):
        return {'execution_id': '9000', 'workflow_version': 'versao_ativa',
                'snapshot_hashes': {'nodes': 'igual'}, 'r6': [{'rank': 1, 'evidence_id': 'e1'}],
                'c': [{'rank': 1, 'evidence_id': 'e1'}], 's': [],
                'embedding_tokens': 10, 'response_tokens': 5, 'request_id': None}

    def validate_execution_snapshot(self, observation):
        return False

    def classify_route(self, observation):
        return 'RAG_COM_EVIDENCIA', False


class ResumeTests(unittest.TestCase):
    def test_publication_sanitization_preserves_records_without_internal_ids(self):
        with patch.object(sanitizador.resume, 'post_once', side_effect=AssertionError('POST proibido')) as post:
            records, recorded, _, _ = sanitizador.prepare()
        self.assertEqual(len(records), recorded - 51)
        forbidden = {'session_id', 'n8n_execution_id', 'request_id', 'usage_event_id',
                     'workflow_version_id', 'active_version_id', 'response_body', 'snapshot_hashes'}
        for record in records:
            self.assertFalse(forbidden & set(record))
            self.assertEqual(record['retrieval_metrics_applicable'], record['route'] == 'RAG_COM_EVIDENCIA')
            if record['route'] == 'CATALOGO':
                self.assertEqual(record['source_role'], 'CATALOGO_NAO_EVIDENCIA')
                self.assertEqual((record['r6'], record['c'], record['s']), ('NA', 'NA', 'NA'))
            for field, key in (('r6', 'evidence_id'), ('c', 'evidence_id'),
                               ('s', 'evidence_id'), ('sources_api', 'evidenceId')):
                if isinstance(record[field], list):
                    self.assertTrue(all(item.get(key) is None or item[key].startswith('EV')
                                        for item in record[field]))
        post.assert_not_called()

    def test_original_51_locked_and_429_preserved(self):
        plan = retomada.load_plan()
        done, manifests = retomada.scan_state(plan)
        self.assertGreaterEqual(len(done), 51)
        self.assertEqual(done[:51], [a['attempt_id'] for a in plan[:51]])
        self.assertEqual(done[50], 'R1-Q23')
        self.assertEqual(done, [a['attempt_id'] for a in plan[:len(done)]])
        self.assertEqual(sum(m['sent_count'] for m in manifests), len(done) - 51)
        if len(done) < len(plan):
            self.assertEqual(retomada.next_batch(plan, done)[0]['attempt_id'], plan[len(done)]['attempt_id'])
        self.assertNotIn('R1-Q23', [a['attempt_id'] for a in plan[51:]])

    def test_complete_simulation_never_posts_or_repeats(self):
        with patch.object(retomada, 'post_once', side_effect=AssertionError('POST proibido')) as post:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(retomada.main(['--simulate-all']), 0)
        data = json.loads(output.getvalue())
        ids = [item for batch in data['batch_attempt_ids'] for item in batch]
        done, _ = retomada.scan_state(retomada.load_plan())
        self.assertEqual(len(ids), 180 - len(done))
        self.assertEqual(data['batch_sizes'], [len(batch) for batch in data['batch_attempt_ids']])
        self.assertTrue(all(1 <= size <= 40 for size in data['batch_sizes']))
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(ids, [a['attempt_id'] for a in retomada.load_plan()[len(done):]])
        self.assertTrue(data['initial_51_excluded'])
        self.assertTrue(data['complete_partition'])
        post.assert_not_called()

    def test_tamper_or_unmatched_intent_blocks_resume(self):
        plan = retomada.load_plan()
        original = json.loads(retomada.INITIAL.read_text(encoding='utf-8'))
        original['records'][0]['sha256'] = '0' * 64
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp) / 'bad.json'
            bad.write_text(json.dumps(original), encoding='utf-8')
            with patch.object(retomada, 'INITIAL', bad):
                with self.assertRaisesRegex(RuntimeError, 'Registro original alterado'):
                    retomada.scan_state(plan)
            resume = Path(temp) / 'resume'
            (resume / 'intencoes').mkdir(parents=True)
            (resume / 'intencoes' / 'R1-Q11.json').write_text(
                json.dumps({'attempt_id': 'R1-Q11', 'session_id': 'sessao'}), encoding='utf-8')
            with patch.object(retomada, 'RESUME', resume):
                with self.assertRaisesRegex(RuntimeError, 'conciliação manual'):
                    retomada.scan_state(plan)

    def test_429_is_one_attempt_without_n8n_lookup_or_retry(self):
        attempt = retomada.load_plan()[51]
        observer = FakeObserver()
        with patch.object(retomada, 'post_once', return_value=(429, {'error': {'code': 'CHAT_RATE_LIMIT'}})) as post, \
                patch.object(observer, 'execution_for', side_effect=AssertionError('n8n não executou')) as lookup:
            result, stop = retomada.one(attempt, observer, 'sessao_nova', observer.config(), observer.counters())
        self.assertTrue(stop)
        self.assertEqual(result['http_status'], 429)
        self.assertEqual(result['r6'], 'NA')
        self.assertEqual(result['n8n_execution_id'], 'NA')
        self.assertIn('CHAT_RATE_LIMIT', result['failure'])
        post.assert_called_once()
        lookup.assert_not_called()

    def test_conservative_capacity_and_old_approval_rejected(self):
        counts = {'turns_since_attestation': 0, 'http_5xx_since_attestation': 0,
                  'n8n_since_attestation': 0,
                  'checked_utc': '2026-11-15T00:00:00Z'}
        self.assertEqual(retomada.capacity_gate({'global_recent_accepted_upper_bound': 37,
                                                 'global_utc_day_accepted_upper_bound': 477}, counts)['recent_upper_bound_before'], 39)
        with self.assertRaisesRegex(RuntimeError, 'CAPACIDADE_IP'):
            retomada.capacity_gate({'global_recent_accepted_upper_bound': 38,
                                    'global_utc_day_accepted_upper_bound': 0}, counts)
        with self.assertRaisesRegex(RuntimeError, 'CAPACIDADE_IP'):
            retomada.capacity_gate({'global_recent_accepted_upper_bound': 0,
                                    'global_utc_day_accepted_upper_bound': 0},
                                   {**counts, 'n8n_since_attestation': 38})
        with self.assertRaisesRegex(RuntimeError, 'Nova autorização'):
            retomada.authorization(None, 1, retomada.load_plan()[51:91],
                                   retomada.Decimal('0.05'), retomada.Decimal('0.15'), set())

    def test_capacity_observation_counts_turns_and_failures_without_post(self):
        as_of = retomada.datetime.now(retomada.timezone.utc) - timedelta(seconds=10)
        before = (as_of - timedelta(seconds=1)).isoformat()
        after = (as_of + timedelta(seconds=1)).isoformat()
        logs = '\n'.join(json.dumps(x) for x in (
            {'timestamp': before, 'status': 503},
            {'timestamp': after, 'status': 503},
            {'timestamp': after, 'status': 200},
        ))
        fake = SimpleNamespace(psql=lambda container, *args: '2|3|5' if container == 'rag-db-postgres-1' else '4|6|8|61')
        with patch.object(retomada.subprocess, 'run', return_value=SimpleNamespace(stdout=logs, stderr='')):
            data = retomada.observed_capacity(fake, as_of)
        self.assertEqual(data['turns_since_attestation'], 2)
        self.assertEqual(data['n8n_since_attestation'], 4)
        self.assertEqual(data['n8n_recent_at_attestation'], 6)
        self.assertEqual(data['turns_recent_at_attestation'], 3)
        self.assertEqual(data['turns_day_at_attestation'], 5)
        self.assertEqual(data['http_5xx_recent_at_attestation'], 1)
        self.assertEqual(data['http_5xx_since_attestation'], 1)

    def test_execution_without_new_authorization_never_posts(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(retomada, 'RESUME', Path(temp) / 'results'), \
                patch.object(retomada, 'post_once', side_effect=AssertionError('POST proibido')) as post:
            with self.assertRaisesRegex(RuntimeError, 'Nova autorização'):
                retomada.main(['--execute-batch', '--max-batch-cost-usd', '0.05',
                               '--max-continuation-cost-usd', '0.15'])
        post.assert_not_called()

    def test_local_attestation_uses_historical_counts_and_no_post(self):
        counts = {'n8n_recent_at_attestation': 0, 'n8n_day_at_attestation': 0,
                  'turns_recent_at_attestation': 0, 'turns_day_at_attestation': 0,
                  'http_5xx_recent_at_attestation': 0, 'http_5xx_day_at_attestation': 0,
                  'n8n_total': 61, 'n8n_since_attestation': 0,
                  'turns_since_attestation': 0, 'http_5xx_since_attestation': 0,
                  'checked_utc': '2026-11-16T10:00:00Z'}
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(atestado.resume, 'RESUME', Path(temp) / 'resume'), \
                patch.object(atestado.resume, 'observer', return_value=FakeObserver()), \
                patch.object(atestado.resume, 'deployed_limiter_ok', return_value='chat_inicio'), \
                patch.object(atestado.resume, 'n8n_retention_ok', return_value='n8n_inicio'), \
                patch.object(atestado.resume, 'observed_capacity', return_value=counts), \
                patch.object(atestado.resume, 'post_once', side_effect=AssertionError('POST proibido')) as post:
            path = Path(temp) / 'capacidade.json'
            report = atestado.generate(path)
            data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(report['attempt_count'], 40)
        self.assertEqual(data['global_recent_accepted_upper_bound'], 2)
        self.assertEqual(data['global_utc_day_accepted_upper_bound'], 2)
        self.assertEqual(data['attempt_ids'][0], 'R1-Q11')
        post.assert_not_called()

    def test_129_mocked_posts_use_new_files_and_sessions_only(self):
        plan = retomada.load_plan()
        observer = FakeObserver()
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            capacity_file = folder / 'capacity.json'
            capacity_file.write_text('{}', encoding='utf-8')
            args = SimpleNamespace(batch_size=36, max_batch_cost_usd=0.05,
                                   max_continuation_cost_usd=0.15, authorization_file=folder / 'auth.json',
                                   capacity_file=capacity_file, interval_seconds=5)
            attestation = {'as_of_utc': '2026-11-15T00:00:00Z',
                           'global_recent_accepted_upper_bound': 2,
                           'global_utc_day_accepted_upper_bound': 2}
            observed = {'turns_since_attestation': 0, 'http_5xx_since_attestation': 0,
                        'n8n_since_attestation': 0, 'n8n_recent_at_attestation': 0,
                        'n8n_day_at_attestation': 0, 'n8n_total': 61,
                        'turns_recent_at_attestation': 0, 'turns_day_at_attestation': 0,
                        'http_5xx_recent_at_attestation': 0, 'http_5xx_day_at_attestation': 0,
                        'checked_utc': '2026-11-15T00:00:00Z'}
            with patch.object(retomada, 'RESUME', folder / 'results'), \
                    patch.object(retomada, 'observer', return_value=observer), \
                    patch.object(retomada, 'authorization', return_value='hash_autorizacao'), \
                    patch.object(retomada, 'capacity_attestation', return_value=(attestation, retomada.datetime.now(retomada.timezone.utc))), \
                    patch.object(retomada, 'deployed_limiter_ok', return_value='container_inicio'), \
                    patch.object(retomada, 'n8n_retention_ok', return_value='n8n_inicio'), \
                    patch.object(retomada, 'observed_capacity', return_value=observed), \
                    patch.object(retomada, 'linked_cost', return_value={'cost_recorded_usd': 'NA', 'usage_event_id': 'NA'}), \
                    patch.object(retomada, 'post_once', return_value=(200, {'state': 'success', 'message': 'resposta simulada'})) as post, \
                    patch.object(retomada.time, 'sleep'):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    for expected_size in (36, 36, 36, 21):
                        done, manifests = retomada.scan_state(plan)
                        self.assertEqual(len(retomada.next_batch(plan, done, 36)), expected_size)
                        self.assertEqual(retomada.run_batch(args, plan, done, manifests), 0)
                done, manifests = retomada.scan_state(plan)
                self.assertEqual(len(done), 180)
                self.assertEqual([len(m['attempt_ids_executados']) for m in manifests], [36, 36, 36, 21])
                self.assertEqual([m['sent_count'] for m in manifests], [36, 36, 36, 21])
                self.assertEqual([m['http_200_count'] for m in manifests], [36, 36, 36, 21])
                self.assertEqual([m['end_to_end_observable_count'] for m in manifests], [36, 36, 36, 21])
                self.assertEqual(post.call_count, 129)
                self.assertEqual(len(list((retomada.RESUME / 'tentativas').glob('*.json'))), 129)
                self.assertEqual(len({json.loads(p.read_text())['session_id'] for p in (retomada.RESUME / 'tentativas').glob('*.json')}), 129)
                self.assertFalse((retomada.RESUME / 'tentativas' / 'R1-Q23.json').exists())


if __name__ == '__main__':
    unittest.main()

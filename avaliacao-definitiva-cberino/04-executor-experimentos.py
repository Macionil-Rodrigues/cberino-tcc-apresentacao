#!/usr/bin/env python3
"""Plano bloqueado por padrão; POST apenas com autorização nova e teto explícito."""
import argparse
import csv
import hashlib
import importlib.util
import json
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / '02-perguntas-congeladas.csv'
ORIGINAL = ROOT.parent / 'curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv'
PLAN = ROOT / '03-plano-180-execucoes.csv'
OUT = ROOT / 'resultados'
SOURCE_SHA = '7301a3d6c0e05c8a06f37f1b0229c5677a5ff09f438ce963c04f55c1deef3018'
PLAN_SHA = '90b3122f3d797fa2521cd4ba1ae19f072b595f6f9581d4bdfe54899c8942611f'
OBSERVER_SHA = '8d781b8c0cc042adf5d2c93e1325cb6ee6f96381154a28eb696424257469fc72'
APPROVAL = 'AUTORIZO OS 180 EXPERIMENTOS DEFINITIVOS DO CBERINO'
EXPERIMENT = 'CBERINO-DEFINITIVO-180-V1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def observer():
    path = ROOT / 'fixtures/pilot_observer.py'
    if sha(path) != OBSERVER_SHA:
        raise RuntimeError('Extrator histórico alterado')
    spec = importlib.util.spec_from_file_location('pilot_observer_frozen', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate_plan():
    if sha(SOURCE) != SOURCE_SHA or sha(ORIGINAL) != SOURCE_SHA:
        raise RuntimeError('Curadoria alterada')
    if sha(PLAN) != PLAN_SHA:
        raise RuntimeError('Plano de execução alterado')
    questions = rows(SOURCE)
    plan = rows(PLAN)
    if len(questions) != 60 or len(plan) != 180:
        raise RuntimeError('Quantidade de perguntas ou tentativas inválida')
    by_id = {r['id']: r for r in questions}
    if len(by_id) != 60 or {r['id'] for r in questions} != {f'Q{i:02d}' for i in range(1, 61)}:
        raise RuntimeError('IDs de perguntas inválidos')
    seen = set()
    for index, attempt in enumerate(plan):
        qid, rep = attempt['question_id'], int(attempt['round'])
        if qid not in by_id or rep not in (1, 2, 3) or (qid, rep) in seen:
            raise RuntimeError('Plano repetido ou inválido')
        seen.add((qid, rep))
        source = by_id[qid]
        expected = (source['pergunta_final'], source['gabarito'], source['livro'], source['categoria'], source['status_tecnico'])
        actual = tuple(attempt[k] for k in ('question', 'reference_answer', 'book', 'category', 'curation_status'))
        if actual != expected or attempt['attempt_id'] != f'R{rep}-{qid}' or int(attempt['position_in_round']) != index % 60 + 1 or rep != index // 60 + 1 or attempt['session_policy'] != 'NEW_UUID_AT_EXECUTION':
            raise RuntimeError('Plano diverge da curadoria ou da ordem congelada')
    if len(seen) != 180 or any(len({p['question_id'] for p in plan[i:i+60]}) != 60 for i in (0, 60, 120)):
        raise RuntimeError('Rodadas incompletas')
    return plan


def authorize(path, limit):
    if path is None or not path.is_file() or path.resolve().is_relative_to(ROOT):
        raise RuntimeError('Autorização local externa ao pacote ausente')
    data = json.loads(path.read_text(encoding='utf-8'))
    required = (data.get('authorized') is True and data.get('approval_phrase') == APPROVAL
                and data.get('experiment_id') == EXPERIMENT
                and data.get('question_ids') == [f'Q{i:02d}' for i in range(1, 61)]
                and data.get('repetitions') == 3 and data.get('source_sha256') == SOURCE_SHA
                and data.get('plan_sha256') == PLAN_SHA and data.get('owner')
                and data.get('approved_at_utc') and type(data.get('max_cost_usd')) in (int, float)
                and float(data['max_cost_usd']) == limit)
    if not required:
        raise RuntimeError('Autorização incompatível com esta avaliação ou com o limite')
    approved = datetime.fromisoformat(data['approved_at_utc'].replace('Z', '+00:00'))
    if approved.tzinfo is None or approved > datetime.now(timezone.utc):
        raise RuntimeError('Data UTC da autorização inválida')


def linked_cost(obs, pilot):
    request_id = obs.get('request_id')
    if not isinstance(request_id, str) or not re.fullmatch(r'resp_[A-Za-z0-9_]+', request_id):
        return {'cost_recorded_usd': 'NA', 'usage_event_id': 'NA', 'reason': 'request_id indisponível'}
    sql = ("SELECT usage_event_id,estimated_cost_usd,model,input_tokens,output_tokens FROM rag.ai_usage_events "
           f"WHERE request_id='{request_id}' AND operation='ANSWER' LIMIT 2;")
    lines = pilot.psql('rag-db-postgres-1', 'rag_db', sql).splitlines()
    if len(lines) != 1 or len(lines[0].split('|')) != 5:
        return {'cost_recorded_usd': 'NA', 'usage_event_id': 'NA', 'reason': 'vínculo não único ou ausente'}
    event, cost, model, input_tokens, output_tokens = lines[0].split('|')
    return {'cost_recorded_usd': cost, 'usage_event_id': event, 'answer_model': model or 'NA',
            'answer_input_tokens': input_tokens or 'NA', 'answer_output_tokens': output_tokens or 'NA',
            'reason': 'request_id'}


def classify(obs, pilot):
    pilot.validate_execution_snapshot(obs)
    route, failed = pilot.classify_route(obs)
    if failed:
        raise RuntimeError('RECUPERACAO_NAO_OBSERVAVEL')
    return route


def post_once(question, session, timeout=45):
    payload = json.dumps({'message': question, 'sessionId': session}, ensure_ascii=False).encode()
    req = urllib.request.Request('http://127.0.0.1:3002/api/chat', payload,
                                 {'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        try:
            body = json.loads(error.read().decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            body = {'error': 'Resposta HTTP não JSON'}
        return error.code, body


def one(attempt, pilot, baseline, limit):
    pilot.health()
    active = pilot.config()
    before = pilot.counters()
    if before['cost_usd'] - baseline['cost_usd'] >= limit:
        raise RuntimeError('LIMITE_FINANCEIRO_ATINGIDO')
    session = 'def180_' + uuid.uuid4().hex
    result = {**attempt, 'session_id': session, 'started_utc': utc(), 'finished_utc': 'NA',
              'http_status': 'NA', 'response_body': 'NA', 'answer': 'NA', 'state': 'NA',
              'limitations': 'NA', 'sources_api': 'NA', 'route': 'NA', 'failure': 'NA',
              'end_to_end': 'PENDENTE_HUMANO', 'n8n_execution_id': 'NA',
              'r6': 'NA', 'c': 'NA', 's': 'NA', 'embedding_tokens': 'NA', 'response_tokens': 'NA',
              'request_id': 'NA', 'cost_recorded_usd': 'NA', 'embedding_cost_reference_usd': 'NA',
              'estimated_total_usd': 'NA', 'aggregate_delta_usd': 'NA', 'usage_event_id': 'NA',
              'answer_model': 'NA', 'answer_input_tokens': 'NA', 'answer_output_tokens': 'NA',
              'active_version_id': active['rag03OpenAIv1'][0], 'workflow_version_id': 'NA',
              'snapshot_hashes': 'NA', 'identifier_diff_only': 'NA'}
    start = time.monotonic()
    stop = False
    try:
        status, body = post_once(attempt['question'], session)
        if not isinstance(body, dict):
            raise RuntimeError('RESPOSTA_INVALIDA')
        result.update(http_status=status, response_body=body, answer=body.get('message') or 'NA',
                      state=body.get('state') or 'NA', limitations=body.get('limitations', 'NA'),
                      sources_api=body.get('sources', 'NA'))
        raw_body = json.dumps(body, ensure_ascii=False)
        if re.search(r'sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----', raw_body):
            result.update(response_body='[REDACTED]', answer='[REDACTED]',
                          limitations='[REDACTED]', sources_api='[REDACTED]',
                          failure='SEGURANCA_CONTEUDO_SENSIVEL')
            stop = True
        if status != 200 or result['state'] != 'success':
            result['failure'] = 'HTTP_OU_ESTADO_INVALIDO'
            stop = True
        if status in (401, 403, 429):
            result['failure'] = 'SEGURANCA_OU_LIMITE_DE_TAXA'
            stop = True
    except Exception as error:
        result['failure'] = f'TRANSPORTE_OU_TIMEOUT:{type(error).__name__}'
        stop = True
    result['latency_ms'] = round((time.monotonic() - start) * 1000)
    result['finished_utc'] = utc()
    try:
        obs = None
        for index in range(6):
            obs = pilot.execution_for(session, attempt['question'], result['started_utc'])
            if obs:
                break
            if index < 5:
                time.sleep(2)
        if obs is None:
            raise RuntimeError('EXECUCAO_N8N_NAO_OBSERVAVEL')
        result.update(n8n_execution_id=obs['execution_id'], workflow_version_id=obs['workflow_version'],
                      snapshot_hashes=obs['snapshot_hashes'], r6=obs['r6'] if obs['r6'] is not None else 'NA',
                      c=obs['c'] if obs['c'] is not None else 'NA', s=obs['s'] if obs['s'] is not None else 'NA',
                      embedding_tokens=obs['embedding_tokens'] if obs['embedding_tokens'] is not None else 'NA',
                      response_tokens=obs['response_tokens'] if obs['response_tokens'] is not None else 'NA',
                      request_id=obs['request_id'] or 'NA')
        route = classify(obs, pilot)
        result['route'] = route
        result['identifier_diff_only'] = obs['workflow_version'] != active['rag03OpenAIv1'][0]
        if route == 'CATALOGO':
            result.update(failure='ROTA_CATALOGO_INDEVIDA', end_to_end='FALHA', s='NA')
        if route.startswith('RAG') and obs['r6'] is None:
            raise RuntimeError('R6_NAO_OBSERVAVEL')
        if route == 'RAG_COM_EVIDENCIA' and (obs['c'] is None or obs['s'] is None):
            raise RuntimeError('C_OU_S_NAO_OBSERVAVEL')
        cost = linked_cost(obs, pilot) if route != 'CATALOGO' else {'cost_recorded_usd': 'NA', 'usage_event_id': 'NA'}
        result.update(cost)
        if isinstance(obs['embedding_tokens'], int):
            result['embedding_cost_reference_usd'] = round(obs['embedding_tokens'] * 0.02 / 1_000_000, 10)
        if result['cost_recorded_usd'] != 'NA' and result['embedding_cost_reference_usd'] != 'NA':
            result['estimated_total_usd'] = round(float(result['cost_recorded_usd']) + result['embedding_cost_reference_usd'], 10)
    except Exception as error:
        result['failure'] = ('' if result['failure'] == 'NA' else result['failure'] + ';') + str(error)
        stop = True
    try:
        after = pilot.counters()
        result['aggregate_delta_usd'] = round(after['cost_usd'] - before['cost_usd'], 10)
        if after['cost_usd'] - baseline['cost_usd'] >= limit:
            result['failure'] = ('' if result['failure'] == 'NA' else result['failure'] + ';') + 'LIMITE_FINANCEIRO_ATINGIDO'
            stop = True
    except Exception as error:
        result['failure'] = ('' if result['failure'] == 'NA' else result['failure'] + ';') + 'CONSUMO_NAO_OBSERVAVEL:' + type(error).__name__
        stop = True
    return result, stop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--authorization-file', type=Path)
    parser.add_argument('--max-cost-usd', type=float)
    parser.add_argument('--interval-seconds', type=float, default=5)
    parser.add_argument('--check-live-read-only', action='store_true')
    args = parser.parse_args()
    if args.interval_seconds < 0:
        parser.error('Intervalo inválido')
    plan = validate_plan()
    pilot = observer()
    if args.check_live_read_only:
        pilot.health(); pilot.config(); pilot.counters()
        print('Serviços e configuração conferidos somente por leitura.')
    if not args.execute:
        print(f'SIMULAÇÃO: {len(plan)} tentativas, 3 rodadas, 60 perguntas; zero POST; autorização definitiva ausente.')
        return 0
    if args.max_cost_usd is None or not 0 < args.max_cost_usd <= 10:
        parser.error('Informe limite financeiro explícito válido')
    authorize(args.authorization_file, args.max_cost_usd)
    if any(path.name != 'README.md' for path in OUT.iterdir()):
        raise RuntimeError('Resultados já existem; reinício automático bloqueado')
    pilot.health(); pilot.config()
    baseline = pilot.counters()
    (OUT / 'baseline.json').write_text(json.dumps(baseline, indent=2) + '\n', encoding='utf-8')
    (OUT / 'tentativas').mkdir(exist_ok=False)
    for index, attempt in enumerate(plan):
        if index:
            time.sleep(args.interval_seconds)
        result, stop = one(attempt, pilot, baseline, args.max_cost_usd)
        path = OUT / 'tentativas' / f"{attempt['attempt_id']}.json"
        with path.open('x', encoding='utf-8') as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
        print(attempt['attempt_id'], result['route'], result['failure'])
        if stop:
            print('Interrompido. Tentativa preservada; sem retry automático.', file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('BLOQUEADO:', exc, file=sys.stderr)
        sys.exit(2)

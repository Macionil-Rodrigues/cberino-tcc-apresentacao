#!/usr/bin/env python3
"""Retomada bloqueada por padrão; uma autorização nova e um atestado de capacidade por lote."""
import argparse
import csv
import fcntl
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / '02-perguntas-congeladas.csv'
ORIGINAL = ROOT.parent / 'curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv'
PLAN = ROOT / '03-plano-180-execucoes.csv'
INITIAL = ROOT / '16-manifesto-registros-iniciais.json'
BATCH_PLAN = ROOT / '17-plano-lotes-retomada.csv'
RESULTS = ROOT / 'resultados'
RESUME = RESULTS / 'retomada'
SOURCE_SHA = '7301a3d6c0e05c8a06f37f1b0229c5677a5ff09f438ce963c04f55c1deef3018'
PLAN_SHA = '90b3122f3d797fa2521cd4ba1ae19f072b595f6f9581d4bdfe54899c8942611f'
OBSERVER_SHA = '8d781b8c0cc042adf5d2c93e1325cb6ee6f96381154a28eb696424257469fc72'
ORIGINAL_COST = Decimal('0.02552435')
MAX_BATCH_SIZE = 40
PER_IP_LIMIT = 50
PER_IP_RESERVE = 10
DAILY_LIMIT = 500
DAILY_RESERVE = 20
LIMITER_SHA = '86f1655762a69d0ea7613e45631631e02b75f12dff51970a239f01fe72c3788a'
APP_SHA = 'ec17a8fa91ad9d11c0a030cd58bed0ff5bb9cf1f0d6d28d712371284a255639b'
SERVICE_SHA = '3947df98aec8627a248ee5667d5e355001a011999df95a50736b8e3eb5c4e297'
CONTAINER = 'cberino-chat-chat-cberino-1'
N8N_CONTAINER = 'n8n-n8n-1'
N8N_IMAGE = 'sha256:166d7e3ca384afdffe75394bf00046c299d84a4bf17b19b35d6cf7773af0a147'
CHAT = 'http://127.0.0.1:3002/api/chat'
APPROVAL = 'AUTORIZO O LOTE DE RETOMADA DA AVALIACAO DEFINITIVA CBERINO'


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def load_plan():
    if sha(SOURCE) != SOURCE_SHA or sha(ORIGINAL) != SOURCE_SHA or sha(PLAN) != PLAN_SHA:
        raise RuntimeError('Curadoria ou plano congelado alterado')
    questions, plan = read_csv(SOURCE), read_csv(PLAN)
    if len(questions) != 60 or len(plan) != 180:
        raise RuntimeError('Plano ou curadoria incompletos')
    by_id = {q['id']: q for q in questions}
    if set(by_id) != {f'Q{i:02d}' for i in range(1, 61)}:
        raise RuntimeError('IDs da curadoria inválidos')
    for index, attempt in enumerate(plan):
        question = by_id[attempt['question_id']]
        rep = index // 60 + 1
        expected = (question['pergunta_final'], question['gabarito'], question['livro'],
                    question['categoria'], question['status_tecnico'])
        actual = tuple(attempt[k] for k in ('question', 'reference_answer', 'book', 'category', 'curation_status'))
        if (actual != expected or attempt['attempt_id'] != f"R{rep}-{attempt['question_id']}"
                or int(attempt['round']) != rep or int(attempt['position_in_round']) != index % 60 + 1
                or int(attempt['seed']) != 20261114 + rep
                or attempt['session_policy'] != 'NEW_UUID_AT_EXECUTION'):
            raise RuntimeError(f'Plano divergente na posição {index + 1}')
    if len({a['attempt_id'] for a in plan}) != 180:
        raise RuntimeError('Tentativas duplicadas no plano')
    expected_batches = [
        {'batch': str(index // MAX_BATCH_SIZE + 1), 'order_in_batch': str(index % MAX_BATCH_SIZE + 1),
         'global_position': str(index + 52), 'attempt_id': a['attempt_id'], 'round': a['round'],
         'position_in_round': a['position_in_round'], 'question_id': a['question_id'], 'seed': a['seed']}
        for index, a in enumerate(plan[51:])
    ]
    if read_csv(BATCH_PLAN) != expected_batches:
        raise RuntimeError('Plano público dos lotes diverge das 129 tentativas restantes')
    return plan


def observer():
    path = ROOT / 'fixtures/pilot_observer.py'
    if sha(path) != OBSERVER_SHA:
        raise RuntimeError('Extrator histórico alterado')
    spec = importlib.util.spec_from_file_location('observer_for_resume', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_record(record, planned):
    for key in ('attempt_id', 'question_id', 'question', 'reference_answer', 'book',
                'category', 'curation_status', 'seed', 'round', 'position_in_round', 'session_policy'):
        if str(record.get(key)) != str(planned[key]):
            raise RuntimeError(f"Registro divergente do plano: {planned['attempt_id']}:{key}")
    if not isinstance(record.get('session_id'), str) or not record['session_id']:
        raise RuntimeError(f"Sessão ausente: {planned['attempt_id']}")
    if record.get('http_status') == 'NA' and not str(record.get('failure', '')).startswith('TRANSPORTE_OU_TIMEOUT'):
        raise RuntimeError(f"Resultado sem HTTP nem falha de transporte: {planned['attempt_id']}")


def scan_state(plan):
    initial = json.loads(INITIAL.read_text(encoding='utf-8'))
    if initial.get('plan_sha256') != PLAN_SHA or initial.get('source_sha256') != SOURCE_SHA:
        raise RuntimeError('Manifesto inicial incompatível')
    entries = initial.get('records')
    if not isinstance(entries, list) or [x.get('attempt_id') for x in entries] != [x['attempt_id'] for x in plan[:51]]:
        raise RuntimeError('Manifesto inicial não cobre o prefixo de 51 tentativas')
    original_dir = RESULTS / 'tentativas'
    actual_files = {p.name for p in original_dir.glob('*.json')}
    if actual_files != {f"{x['attempt_id']}.json" for x in entries}:
        raise RuntimeError('Conjunto original de 51 arquivos alterado')
    sessions = set()
    for index, entry in enumerate(entries):
        path = original_dir / f"{entry['attempt_id']}.json"
        if sha(path) != entry['sha256']:
            raise RuntimeError(f"Registro original alterado: {entry['attempt_id']}")
        record = json.loads(path.read_text(encoding='utf-8'))
        check_record(record, plan[index])
        if record['session_id'] in sessions:
            raise RuntimeError('Sessão original duplicada')
        sessions.add(record['session_id'])
    q23 = json.loads((original_dir / 'R1-Q23.json').read_text(encoding='utf-8'))
    if q23['http_status'] != 429 or q23['response_body'].get('error', {}).get('code') != 'CHAT_RATE_LIMIT':
        raise RuntimeError('Falha HTTP 429 original ausente')

    attempt_dir = RESUME / 'tentativas'
    continuation = {}
    if attempt_dir.exists():
        for path in attempt_dir.iterdir():
            if not path.is_file() or path.suffix != '.json':
                raise RuntimeError('Arquivo inesperado nas tentativas da retomada')
            record = json.loads(path.read_text(encoding='utf-8'))
            if path.name != f"{record.get('attempt_id')}.json" or record['attempt_id'] in continuation:
                raise RuntimeError('Registro da retomada inconsistente ou duplicado')
            continuation[record['attempt_id']] = record
    expected_ids = [a['attempt_id'] for a in plan[51:51 + len(continuation)]]
    if list(sorted(continuation, key=lambda x: next(i for i, a in enumerate(plan) if a['attempt_id'] == x))) != expected_ids:
        raise RuntimeError('Retomada não segue prefixo exato do plano congelado')
    for index, attempt_id in enumerate(expected_ids, 51):
        record = continuation[attempt_id]
        check_record(record, plan[index])
        if record['session_id'] in sessions:
            raise RuntimeError('Sessão da retomada duplicada')
        sessions.add(record['session_id'])
    intent_dir = RESUME / 'intencoes'
    if intent_dir.exists():
        for path in intent_dir.iterdir():
            if not path.is_file() or path.suffix != '.json':
                raise RuntimeError('Intenção inesperada')
            intent = json.loads(path.read_text(encoding='utf-8'))
            if path.stem != intent.get('attempt_id') or path.stem not in continuation:
                raise RuntimeError(f'Intenção sem resultado; conciliação manual obrigatória: {path.stem}')
            if intent.get('session_id') != continuation[path.stem]['session_id']:
                raise RuntimeError('Intenção e sessão divergentes')
    manifest_dir = RESUME / 'lotes'
    manifests = []
    if manifest_dir.exists():
        for path in sorted(manifest_dir.glob('lote-*.json')):
            item = json.loads(path.read_text(encoding='utf-8'))
            if item.get('status') not in ('COMPLETO', 'INTERROMPIDO'):
                raise RuntimeError(f'Lote não encerrado: {path.name}')
            if any(x not in continuation for x in item.get('attempt_ids_executados', [])):
                raise RuntimeError(f'Manifesto sem resultado: {path.name}')
            manifests.append(item)
    return [a['attempt_id'] for a in plan[:51]] + expected_ids, manifests


def next_batch(plan, done, size=MAX_BATCH_SIZE):
    if not 1 <= size <= MAX_BATCH_SIZE:
        raise RuntimeError('Lote deve conter de 1 a 40 tentativas')
    if done != [a['attempt_id'] for a in plan[:len(done)]]:
        raise RuntimeError('Prefixo executado não corresponde ao plano')
    return plan[len(done):len(done) + size]


def parse_utc(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise RuntimeError('Horário deve indicar UTC')
    return parsed.astimezone(timezone.utc)


def authorization(path, batch_number, attempts, batch_cost, continuation_cost, previous_auth_hashes):
    if path is None or not path.is_file() or path.resolve().is_relative_to(ROOT):
        raise RuntimeError('Nova autorização externa ao pacote é obrigatória')
    data = json.loads(path.read_text(encoding='utf-8'))
    if (data.get('authorized') is not True or data.get('approval_phrase') != APPROVAL
            or data.get('experiment_id') != 'CBERINO-DEFINITIVO-180-V1-RETOMADA'
            or data.get('batch_number') != batch_number
            or data.get('attempt_ids') != [a['attempt_id'] for a in attempts]
            or data.get('source_sha256') != SOURCE_SHA or data.get('plan_sha256') != PLAN_SHA
            or data.get('initial_manifest_sha256') != sha(INITIAL)
            or Decimal(str(data.get('max_batch_cost_usd', '-1'))) != batch_cost
            or Decimal(str(data.get('max_continuation_cost_usd', '-1'))) != continuation_cost
            or not data.get('owner') or not data.get('approved_at_utc')):
        raise RuntimeError('Autorização não corresponde ao lote, plano ou teto informado')
    approved = parse_utc(data['approved_at_utc'])
    age = datetime.now(timezone.utc) - approved
    if age < timedelta(0) or age > timedelta(hours=24) or sha(path) in previous_auth_hashes:
        raise RuntimeError('Autorização futura, antiga ou reutilizada')
    return sha(path)


def capacity_attestation(path, batch_number, attempts):
    if path is None or not path.is_file() or path.resolve().is_relative_to(ROOT):
        raise RuntimeError('Atestado novo de capacidade externa é obrigatório')
    data = json.loads(path.read_text(encoding='utf-8'))
    now = datetime.now(timezone.utc)
    as_of = parse_utc(data.get('as_of_utc', '1970-01-01T00:00:00Z'))
    if (data.get('attested') is not True or data.get('batch_number') != batch_number
            or data.get('attempt_ids') != [a['attempt_id'] for a in attempts]
            or not data.get('owner') or len(str(data.get('evidence_method', ''))) < 20
            or now - as_of < timedelta(0) or now - as_of > timedelta(minutes=2)):
        raise RuntimeError('Atestado de capacidade incompatível ou vencido')
    recent = data.get('global_recent_accepted_upper_bound')
    daily = data.get('global_utc_day_accepted_upper_bound')
    if type(recent) is not int or type(daily) is not int or min(recent, daily) < 0:
        raise RuntimeError('Limites atestados inválidos')
    return data, as_of


def deployed_limiter_ok():
    paths = ['/app/server/services/previewLimiter.js', '/app/server/app.js',
             '/app/server/services/chatService.js']
    result = subprocess.run(['docker', 'exec', CONTAINER, 'sha256sum', *paths],
                            text=True, capture_output=True, timeout=10, check=True)
    found = {line.split()[1]: line.split()[0] for line in result.stdout.splitlines()}
    if [found.get(path) for path in paths] != [LIMITER_SHA, APP_SHA, SERVICE_SHA]:
        raise RuntimeError('Limitador, identificação de IP ou serviço implantado mudou')
    inspect = subprocess.run(['docker', 'inspect', CONTAINER, '--format',
                              '{{.State.Running}}|{{.State.StartedAt}}|{{json .HostConfig.LogConfig}}'],
                             text=True, capture_output=True, timeout=10, check=True).stdout.strip()
    running, started_at, log_config = inspect.split('|', 2)
    config = json.loads(log_config)
    if running != 'true' or config.get('Type') != 'json-file' or config.get('Config'):
        raise RuntimeError('Container ou retenção dos logs mudou; capacidade não verificável')
    return started_at


def n8n_retention_ok(pilot):
    raw = subprocess.run(['docker', 'inspect', N8N_CONTAINER], text=True,
                         capture_output=True, timeout=10, check=True).stdout
    container = json.loads(raw)[0]
    if container['Image'] != N8N_IMAGE or not container['State']['Running']:
        raise RuntimeError('Imagem ou disponibilidade do n8n mudou')
    env = dict(item.split('=', 1) for item in container['Config']['Env'] if '=' in item)
    if (env.get('EXECUTIONS_DATA_SAVE_ON_SUCCESS', 'all') != 'all'
            or env.get('EXECUTIONS_DATA_SAVE_ON_ERROR', 'all') != 'all'
            or int(env.get('EXECUTIONS_DATA_MAX_AGE', '336')) < 24
            or int(env.get('EXECUTIONS_DATA_PRUNE_MAX_COUNT', '10000')) < 9000):
        raise RuntimeError('Retenção das execuções do n8n não comprovada')
    settings = json.loads(pilot.psql('n8n-postgres-1', '"$POSTGRES_DB"',
                                    "SELECT settings::text FROM workflow_entity WHERE id='rag03OpenAIv1';"))
    if settings.get('saveDataSuccessExecution', 'all') != 'all' or settings.get('saveDataErrorExecution', 'all') != 'all':
        raise RuntimeError('Workflow não salva todas as execuções')
    return container['State']['StartedAt']


def observed_capacity(pilot, as_of):
    now = datetime.now(timezone.utc)
    utc_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    recent_start = as_of - timedelta(hours=1)
    cutoff = min(recent_start, utc_day)
    sql = ("SELECT count(*) FILTER (WHERE created_at > '" + as_of.isoformat() + "'), "
           "count(*) FILTER (WHERE created_at >= '" + recent_start.isoformat() + "' AND created_at <= '" + as_of.isoformat() + "'), "
           "count(*) FILTER (WHERE created_at >= '" + utc_day.isoformat() + "' AND created_at <= '" + as_of.isoformat() + "') "
           "FROM rag.chat_turns WHERE created_at >= '" + cutoff.isoformat() + "';")
    lines = pilot.psql('rag-db-postgres-1', 'rag_db', sql).strip().split('|')
    if len(lines) != 3:
        raise RuntimeError('Contagem de turnos indisponível')
    execution_sql = ("SELECT count(*) FILTER (WHERE \"workflowId\"='rag03OpenAIv1' AND \"startedAt\">'" + as_of.isoformat() + "'), "
                     "count(*) FILTER (WHERE \"workflowId\"='rag03OpenAIv1' AND \"startedAt\">='" + recent_start.isoformat() + "' AND \"startedAt\"<='" + as_of.isoformat() + "'), "
                     "count(*) FILTER (WHERE \"workflowId\"='rag03OpenAIv1' AND \"startedAt\">='" + utc_day.isoformat() + "' AND \"startedAt\"<='" + as_of.isoformat() + "'), "
                     "count(*) FROM execution_entity;")
    execution_lines = pilot.psql('n8n-postgres-1', '"$POSTGRES_DB"', execution_sql).strip().split('|')
    if len(execution_lines) != 4 or int(execution_lines[3]) >= 9000:
        raise RuntimeError('Retenção do histórico n8n não verificável')
    since = cutoff
    logs = subprocess.run(['docker', 'logs', '--since', since.isoformat(), CONTAINER],
                          text=True, capture_output=True, timeout=20, check=True)
    if logs.stderr.strip():
        raise RuntimeError('Logs do chatbot não analisáveis')
    failed_since_attestation = 0
    failed_recent_at_attestation = 0
    failed_day_at_attestation = 0
    for line in logs.stdout.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            raise RuntimeError('Linha de log não estruturada; capacidade não verificável')
        if not isinstance(item, dict) or 'status' not in item or 'timestamp' not in item:
            raise RuntimeError('Log incompleto; capacidade não verificável')
        when = parse_utc(item['timestamp'])
        if int(item['status']) >= 500:
            if when > as_of:
                failed_since_attestation += 1
            if recent_start <= when <= as_of:
                failed_recent_at_attestation += 1
            if utc_day <= when <= as_of:
                failed_day_at_attestation += 1
    return {'turns_since_attestation': int(lines[0]),
            'n8n_since_attestation': int(execution_lines[0]),
            'n8n_recent_at_attestation': int(execution_lines[1]),
            'n8n_day_at_attestation': int(execution_lines[2]),
            'n8n_total': int(execution_lines[3]),
            'http_5xx_since_attestation': failed_since_attestation,
            'turns_recent_at_attestation': int(lines[1]),
            'turns_day_at_attestation': int(lines[2]),
            'http_5xx_recent_at_attestation': failed_recent_at_attestation,
            'http_5xx_day_at_attestation': failed_day_at_attestation,
            'checked_utc': utc()}


def capacity_gate(attestation, counts):
    # Two other requests may have entered the limiter after the attestation
    # without a completed n8n execution or app error yet. Successful local
    # attempts are already counted by n8n; one() stops if that record is absent.
    recent = (attestation['global_recent_accepted_upper_bound']
              + max(counts['turns_since_attestation'], counts['n8n_since_attestation'])
              + counts['http_5xx_since_attestation']
              + 2)
    daily = (attestation['global_utc_day_accepted_upper_bound']
             + max(counts['turns_since_attestation'], counts['n8n_since_attestation'])
             + counts['http_5xx_since_attestation']
             + 2)
    if recent + 1 > PER_IP_LIMIT - PER_IP_RESERVE:
        raise RuntimeError(f'CAPACIDADE_IP_NAO_COMPROVADA: limite conservador {recent}/40')
    if daily + 1 > DAILY_LIMIT - DAILY_RESERVE:
        raise RuntimeError(f'CAPACIDADE_DIARIA_NAO_COMPROVADA: limite conservador {daily}/480')
    return {'recent_upper_bound_before': recent, 'daily_upper_bound_before': daily,
            'checked_utc': counts['checked_utc']}


def post_once(question, session, timeout=45):
    payload = json.dumps({'message': question, 'sessionId': session}, ensure_ascii=False).encode()
    req = urllib.request.Request(CHAT, payload, {'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        try:
            body = json.loads(error.read().decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            body = {'error': 'Resposta HTTP não JSON'}
        return error.code, body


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


def one(attempt, pilot, session, active, before):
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
        if re.search(r'sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----',
                     json.dumps(body, ensure_ascii=False)):
            result.update(response_body='[REDACTED]', answer='[REDACTED]', limitations='[REDACTED]',
                          sources_api='[REDACTED]', failure='SEGURANCA_CONTEUDO_SENSIVEL')
            stop = True
        if status == 429:
            code = body.get('error', {}).get('code', 'HTTP_429') if isinstance(body.get('error'), dict) else 'HTTP_429'
            result['failure'] = f'LIMITE_DE_TAXA_PRE_RAG:{code}'
            stop = True
        elif status != 200 or result['state'] != 'success':
            result['failure'] = 'HTTP_OU_ESTADO_INVALIDO'
            stop = True
    except Exception as error:
        result['failure'] = f'TRANSPORTE_OU_TIMEOUT:{type(error).__name__}'
        stop = True
    result['latency_ms'] = round((time.monotonic() - start) * 1000)
    result['finished_utc'] = utc()
    if result['http_status'] != 429:
        try:
            obs = None
            for index in range(6):
                obs = pilot.execution_for(session, attempt['question'], result['started_utc'])
                if obs:
                    break
                if index < 5:
                    time.sleep(2)
            if obs is None:
                if result['http_status'] == 200:
                    raise RuntimeError('EXECUCAO_N8N_NAO_OBSERVAVEL')
            else:
                result.update(n8n_execution_id=obs['execution_id'], workflow_version_id=obs['workflow_version'],
                              snapshot_hashes=obs['snapshot_hashes'], r6=obs['r6'] if obs['r6'] is not None else 'NA',
                              c=obs['c'] if obs['c'] is not None else 'NA', s=obs['s'] if obs['s'] is not None else 'NA',
                              embedding_tokens=obs['embedding_tokens'] if obs['embedding_tokens'] is not None else 'NA',
                              response_tokens=obs['response_tokens'] if obs['response_tokens'] is not None else 'NA',
                              request_id=obs['request_id'] or 'NA')
                pilot.validate_execution_snapshot(obs)
                route, failed = pilot.classify_route(obs)
                if failed:
                    raise RuntimeError('RECUPERACAO_NAO_OBSERVAVEL')
                result['route'] = route
                result['identifier_diff_only'] = obs['workflow_version'] != active['rag03OpenAIv1'][0]
                if route == 'CATALOGO':
                    result.update(failure='ROTA_CATALOGO_INDEVIDA', end_to_end='FALHA', s='NA')
                if route.startswith('RAG') and obs['r6'] is None:
                    raise RuntimeError('R6_NAO_OBSERVAVEL')
                if route == 'RAG_COM_EVIDENCIA' and (obs['c'] is None or obs['s'] is None):
                    raise RuntimeError('C_OU_S_NAO_OBSERVAVEL')
                result.update(linked_cost(obs, pilot) if route != 'CATALOGO'
                              else {'cost_recorded_usd': 'NA', 'usage_event_id': 'NA'})
                if isinstance(obs['embedding_tokens'], int):
                    result['embedding_cost_reference_usd'] = round(obs['embedding_tokens'] * 0.02 / 1_000_000, 10)
                if result['cost_recorded_usd'] != 'NA' and result['embedding_cost_reference_usd'] != 'NA':
                    result['estimated_total_usd'] = round(float(result['cost_recorded_usd'])
                                                        + result['embedding_cost_reference_usd'], 10)
        except Exception as error:
            result['failure'] = ('' if result['failure'] == 'NA' else result['failure'] + ';') + str(error)
            stop = True
    try:
        after = pilot.counters()
        result['aggregate_delta_usd'] = round(after['cost_usd'] - before['cost_usd'], 10)
    except Exception as error:
        result['failure'] = ('' if result['failure'] == 'NA' else result['failure'] + ';') + 'CONSUMO_NAO_OBSERVAVEL:' + type(error).__name__
        stop = True
    return result, stop


def write_json_exclusive(path, value):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
        handle.flush()
        import os
        os.fsync(handle.fileno())


def update_manifest(path, value):
    temp = path.with_suffix('.tmp')
    with temp.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
        handle.flush()
        import os
        os.fsync(handle.fileno())
    temp.replace(path)


def run_batch(args, plan, done, manifests):
    attempts = next_batch(plan, done, args.batch_size)
    if not attempts:
        print('Todas as 180 tentativas já estão registradas; nada a enviar.')
        return 0
    batch_number = len(manifests) + 1
    batch_cost = Decimal(str(args.max_batch_cost_usd))
    continuation_cost = Decimal(str(args.max_continuation_cost_usd))
    if not Decimal('0') < batch_cost <= continuation_cost <= Decimal('0.27447565'):
        raise RuntimeError('Teto financeiro incompatível com os US$ 0,30 originais')
    auth_hash = authorization(args.authorization_file, batch_number, attempts, batch_cost,
                              continuation_cost, {m.get('authorization_sha256') for m in manifests})
    attestation, as_of = capacity_attestation(args.capacity_file, batch_number, attempts)
    pilot = observer()
    container_started_at = deployed_limiter_ok()
    n8n_started_at = n8n_retention_ok(pilot)
    pilot.health(); pilot.config(); pilot.counters()
    observed = observed_capacity(pilot, as_of)
    if (max(observed['turns_recent_at_attestation'], observed['n8n_recent_at_attestation'])
            + observed['http_5xx_recent_at_attestation'] + 2
            > attestation['global_recent_accepted_upper_bound']):
        raise RuntimeError('Atestado menor que o uso observado na janela')
    if (max(observed['turns_day_at_attestation'], observed['n8n_day_at_attestation'])
            + observed['http_5xx_day_at_attestation'] + 2
            > attestation['global_utc_day_accepted_upper_bound']):
        raise RuntimeError('Atestado menor que o uso observado no dia UTC')
    capacity_gate(attestation, observed)
    RESUME.mkdir(exist_ok=True)
    (RESUME / 'tentativas').mkdir(exist_ok=True)
    (RESUME / 'intencoes').mkdir(exist_ok=True)
    (RESUME / 'lotes').mkdir(exist_ok=True)
    baseline_path = RESUME / 'baseline.json'
    if baseline_path.exists():
        baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    else:
        baseline = pilot.counters()
        write_json_exclusive(baseline_path, baseline)
    before_batch = pilot.counters()
    manifest_path = RESUME / 'lotes' / f'lote-{batch_number:02d}.json'
    manifest = {'batch_number': batch_number, 'status': 'EM_ANDAMENTO', 'started_utc': utc(),
                'finished_utc': 'NA', 'planned_attempt_ids': [a['attempt_id'] for a in attempts],
                'planned_count': len(attempts), 'attempt_ids_executados': [],
                'sent_count': 0, 'http_200_count': 0,
                'end_to_end_observable_count': 0, 'rag_evidence_observable_count': 0,
                'remaining_before': 180 - len(done),
                'remaining_after': 180 - len(done), 'authorization_sha256': auth_hash,
                'capacity_attestation_sha256': sha(args.capacity_file),
                'capacity_attested_utc': attestation['as_of_utc'],
                'container_started_at': container_started_at,
                'n8n_started_at': n8n_started_at,
                'n8n_total_at_start': observed['n8n_total'],
                'capacity_upper_bounds': {'recent': attestation['global_recent_accepted_upper_bound'],
                                          'daily': attestation['global_utc_day_accepted_upper_bound']},
                'cost_baseline_shared_usd': baseline['cost_usd'],
                'cost_before_batch_shared_usd': before_batch['cost_usd'],
                'max_batch_cost_usd': str(batch_cost),
                'max_continuation_cost_usd': str(continuation_cost),
                'original_estimated_cost_usd': str(ORIGINAL_COST),
                'stop_reason': 'NA'}
    write_json_exclusive(manifest_path, manifest)
    for index, attempt in enumerate(attempts):
        if index:
            time.sleep(args.interval_seconds)
        try:
            if deployed_limiter_ok() != container_started_at:
                raise RuntimeError('CONTAINER_REINICIADO_DURANTE_LOTE')
            if n8n_retention_ok(pilot) != n8n_started_at:
                raise RuntimeError('N8N_REINICIADO_DURANTE_LOTE')
            pilot.health()
            active = pilot.config()
            before = pilot.counters()
            spent = Decimal(str(before['cost_usd'])) - Decimal(str(baseline['cost_usd']))
            batch_spent = Decimal(str(before['cost_usd'])) - Decimal(str(before_batch['cost_usd']))
            if spent < 0 or batch_spent < 0:
                raise RuntimeError('Contador de custo regrediu')
            if spent >= continuation_cost or batch_spent >= batch_cost:
                raise RuntimeError('LIMITE_FINANCEIRO_ATINGIDO')
            counts = observed_capacity(pilot, as_of)
            if counts['n8n_total'] < manifest['n8n_total_at_start']:
                raise RuntimeError('HISTORICO_N8N_REGREDIU')
            capacity = capacity_gate(attestation, counts)
            session = 'def180_' + uuid.uuid4().hex
            intent = {'attempt_id': attempt['attempt_id'], 'session_id': session,
                      'created_utc': utc(), 'question_sha256': hashlib.sha256(attempt['question'].encode()).hexdigest(),
                      'capacity_before': capacity}
            write_json_exclusive(RESUME / 'intencoes' / f"{attempt['attempt_id']}.json", intent)
            result, stop = one(attempt, pilot, session, active, before)
            write_json_exclusive(RESUME / 'tentativas' / f"{attempt['attempt_id']}.json", result)
            manifest['attempt_ids_executados'].append(attempt['attempt_id'])
            manifest['sent_count'] += 1
            if result['http_status'] == 200:
                manifest['http_200_count'] += 1
                if result['route'] != 'NA':
                    manifest['end_to_end_observable_count'] += 1
            if result['route'].startswith('RAG') and isinstance(result['r6'], list):
                manifest['rag_evidence_observable_count'] += 1
            manifest['remaining_after'] -= 1
            manifest['last_attempt_utc'] = result['finished_utc']
            manifest['last_http_status'] = result['http_status']
            manifest['last_route'] = result['route']
            manifest['last_failure'] = result['failure']
            after = pilot.counters()
            manifest['cost_after_shared_usd'] = after['cost_usd']
            manifest['cost_delta_batch_shared_usd'] = round(after['cost_usd'] - before_batch['cost_usd'], 10)
            manifest['cost_delta_continuation_shared_usd'] = round(after['cost_usd'] - baseline['cost_usd'], 10)
            if (Decimal(str(manifest['cost_delta_batch_shared_usd'])) >= batch_cost
                    or Decimal(str(manifest['cost_delta_continuation_shared_usd'])) >= continuation_cost):
                stop = True
                manifest['stop_reason'] = 'LIMITE_FINANCEIRO_ATINGIDO'
            if stop:
                manifest['stop_reason'] = manifest['stop_reason'] if manifest['stop_reason'] != 'NA' else result['failure']
                break
            update_manifest(manifest_path, manifest)
        except Exception as error:
            manifest['stop_reason'] = f'PRE_POST_OU_REGISTRO:{type(error).__name__}:{error}'
            break
    manifest['status'] = 'COMPLETO' if len(manifest['attempt_ids_executados']) == len(attempts) and manifest['stop_reason'] == 'NA' else 'INTERROMPIDO'
    manifest['finished_utc'] = utc()
    update_manifest(manifest_path, manifest)
    print(json.dumps({'batch': batch_number, 'status': manifest['status'],
                      'attempt_ids_executados': manifest['attempt_ids_executados'],
                      'remaining': manifest['remaining_after'], 'stop_reason': manifest['stop_reason']},
                     ensure_ascii=False))
    return 0 if manifest['status'] == 'COMPLETO' else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-batch', action='store_true')
    parser.add_argument('--simulate-all', action='store_true')
    parser.add_argument('--authorization-file', type=Path)
    parser.add_argument('--capacity-file', type=Path)
    parser.add_argument('--batch-size', type=int, default=40)
    parser.add_argument('--max-batch-cost-usd', type=float)
    parser.add_argument('--max-continuation-cost-usd', type=float)
    parser.add_argument('--interval-seconds', type=float, default=5)
    args = parser.parse_args(argv)
    if not 1 <= args.batch_size <= 40 or args.interval_seconds < 5:
        parser.error('Lote deve ter 1 a 40 tentativas e intervalo mínimo de 5 segundos')
    plan = load_plan()
    done, manifests = scan_state(plan)
    pending = next_batch(plan, done, args.batch_size)
    if args.simulate_all and args.execute_batch:
        parser.error('Simulação completa e execução são mutuamente exclusivas')
    if args.simulate_all:
        remaining = plan[len(done):]
        batches = [remaining[i:i + args.batch_size] for i in range(0, len(remaining), args.batch_size)]
        all_ids = [a['attempt_id'] for group in batches for a in group]
        print(json.dumps({'mode': 'SIMULACAO_COMPLETA_SEM_POST', 'planned': 180,
                          'recorded': len(done), 'remaining': len(remaining),
                          'batch_sizes': [len(group) for group in batches],
                          'batch_attempt_ids': [[a['attempt_id'] for a in group] for group in batches],
                          'initial_51_excluded': not (set(all_ids) & set(done)),
                          'complete_partition': len(all_ids) == 180 - len(done) and len(set(all_ids)) == len(all_ids)},
                         ensure_ascii=False))
        return 0
    if not args.execute_batch:
        print(json.dumps({'mode': 'SIMULACAO_SEM_POST', 'planned': 180, 'recorded': len(done),
                          'remaining': 180 - len(done), 'recorded_original': 51,
                          'next_batch_number': len(manifests) + 1,
                          'next_attempt_ids': [a['attempt_id'] for a in pending],
                          'initial_51_excluded': all(a['attempt_id'] not in set(done) for a in pending)},
                         ensure_ascii=False))
        return 0
    if args.max_batch_cost_usd is None or args.max_continuation_cost_usd is None:
        parser.error('Execução requer ambos os tetos financeiros explícitos e autorizados')
    RESUME.mkdir(exist_ok=True)
    with (RESUME / '.execution.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        done, manifests = scan_state(plan)
        return run_batch(args, plan, done, manifests)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print('BLOQUEADO:', error, file=sys.stderr)
        sys.exit(2)

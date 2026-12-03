#!/usr/bin/env python3
"""Prepara os resultados públicos da retomada, sem consultar serviços externos."""

import argparse
import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'resultados'
OUTPUT = RESULTS / 'respostas-retomada'
spec = importlib.util.spec_from_file_location('retomada_para_publicacao', ROOT / '18-executor-retomada.py')
resume = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resume)

PUBLIC_FIELDS = (
    'attempt_id', 'round', 'position_in_round', 'question_id', 'book', 'category',
    'question', 'reference_answer', 'curation_status', 'http_status', 'answer',
    'state', 'limitations', 'route', 'failure', 'end_to_end', 'embedding_tokens',
    'response_tokens', 'cost_recorded_usd', 'embedding_cost_reference_usd',
    'estimated_total_usd', 'aggregate_delta_usd', 'latency_ms', 'r6', 'c', 's',
    'sources_api',
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def previous_public_records():
    files = sorted((RESULTS / 'respostas-parciais').glob('parte-*.jsonl'))
    if len(files) != 6:
        raise RuntimeError('Publicação parcial anterior incompleta')
    previous_manifest = (RESULTS / 'manifesto-publicacao.md').read_text(encoding='utf-8')
    for path in files:
        expected = re.search(r'\| `resultados/respostas-parciais/' + re.escape(path.name)
                             + r'` \| `([0-9a-f]{64})` \|', previous_manifest)
        if expected is None or sha(path.read_bytes()) != expected.group(1):
            raise RuntimeError(f'Arquivo público parcial alterado: {path.name}')
    return [json.loads(line) for path in files for line in path.read_text(encoding='utf-8').splitlines()]


def evidence_pairs(raw, public):
    for field, id_key in (('r6', 'evidence_id'), ('c', 'evidence_id'),
                          ('s', 'evidence_id'), ('sources_api', 'evidenceId')):
        original, sanitized = raw.get(field), public.get(field)
        if isinstance(original, list) != isinstance(sanitized, list):
            raise RuntimeError(f'Esquema de evidência anterior divergente: {raw["attempt_id"]}:{field}')
        if not isinstance(original, list):
            continue
        if len(original) != len(sanitized):
            raise RuntimeError(f'Quantidade de evidências anterior divergente: {raw["attempt_id"]}:{field}')
        for source, target in zip(original, sanitized):
            if not isinstance(source, dict) or not isinstance(target, dict):
                raise RuntimeError('Evidência anterior sem objeto')
            raw_id, public_id = source.get(id_key), target.get(id_key)
            if raw_id is not None and public_id is not None:
                yield raw_id, public_id


def existing_pseudonyms(plan):
    previous = previous_public_records()
    if len(previous) != 51:
        raise RuntimeError('Publicação parcial anterior não tem 51 registros')
    mapping, reverse = {}, {}
    for attempt, public in zip(plan[:51], previous):
        raw = json.loads((RESULTS / 'tentativas' / f'{attempt["attempt_id"]}.json').read_text(encoding='utf-8'))
        if public.get('attempt_id') != attempt['attempt_id']:
            raise RuntimeError('Ordem pública parcial diverge do plano')
        for raw_id, public_id in evidence_pairs(raw, public):
            if not re.fullmatch(r'EV\d{4,}', str(public_id)):
                raise RuntimeError('Pseudônimo anterior inválido')
            if raw_id in mapping and mapping[raw_id] != public_id:
                raise RuntimeError('Pseudônimo anterior inconsistente')
            if public_id in reverse and reverse[public_id] != raw_id:
                raise RuntimeError('Pseudônimo anterior reutilizado')
            mapping[raw_id] = public_id
            reverse[public_id] = raw_id
    next_index = max(int(value[2:]) for value in reverse) + 1
    return mapping, next_index


def pseudonymize(value, mapping, counter):
    if isinstance(value, list):
        return [pseudonymize(item, mapping, counter) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        if key in ('evidence_id', 'evidenceId') and isinstance(item, str) and item not in ('NA', ''):
            if item not in mapping:
                mapping[item] = f'EV{counter[0]:04d}'
                counter[0] += 1
            result[key] = mapping[item]
        else:
            result[key] = pseudonymize(item, mapping, counter)
    return result


def sanitize(record, mapping, counter):
    if any(field not in record for field in PUBLIC_FIELDS):
        raise RuntimeError(f'Campo público obrigatório ausente: {record.get("attempt_id")}')
    public = {field: pseudonymize(record[field], mapping, counter) for field in PUBLIC_FIELDS}
    public['source_role'] = ('CATALOGO_NAO_EVIDENCIA' if record['route'] == 'CATALOGO'
                             else 'RAG_EVIDENCIA' if record['route'] == 'RAG_COM_EVIDENCIA'
                             else 'NA')
    if record['route'] == 'CATALOGO':
        if any(record.get(field) != 'NA' for field in ('r6', 'c', 's')):
            raise RuntimeError('Rota catálogo com evidência RAG indevida')
        public['retrieval_metrics_applicable'] = False
    else:
        public['retrieval_metrics_applicable'] = record['route'] == 'RAG_COM_EVIDENCIA'
    if record['http_status'] != 200:
        error = record.get('response_body', {}).get('error', {})
        public['http_error'] = {key: error[key] for key in ('code', 'message') if key in error}
    for source in public['sources_api'] if isinstance(public['sources_api'], list) else []:
        url = source.get('pdfUrl')
        if url is not None and urlparse(url).hostname != 'doi.org':
            raise RuntimeError(f'URL pública não permitida: {record["attempt_id"]}')
    blob = json.dumps(public, ensure_ascii=False)
    if (re.search(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\bBearer\s+\S+|\bsk-[A-Za-z0-9_-]{16,}', blob)
            or re.search(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', blob, re.I)):
        raise RuntimeError(f'Conteúdo possivelmente sensível: {record["attempt_id"]}')
    return public


def prepare():
    plan = resume.load_plan()
    done, manifests = resume.scan_state(plan)
    mapping, next_index = existing_pseudonyms(plan)
    counter = [next_index]
    records = []
    for attempt in plan[51:len(done)]:
        path = RESULTS / 'retomada' / 'tentativas' / f'{attempt["attempt_id"]}.json'
        records.append(sanitize(json.loads(path.read_text(encoding='utf-8')), mapping, counter))
    if len(records) != len(done) - 51:
        raise RuntimeError('Quantidade de respostas da retomada divergente')
    return records, len(done), len(manifests), len(mapping)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Grava a publicação somente com 180 tentativas registradas')
    args = parser.parse_args()
    records, recorded, batches, evidence_count = prepare()
    if not args.write:
        print(json.dumps({'mode': 'SIMULACAO_SEM_POST', 'recorded': recorded,
                          'continuation_records': len(records), 'batches': batches,
                          'pseudonymized_evidence_ids': evidence_count}, ensure_ascii=False))
        return
    if recorded != 180:
        raise RuntimeError('Publicação individual requer 180 tentativas registradas')
    OUTPUT.mkdir(exist_ok=False)
    files = []
    for offset in range(0, len(records), 10):
        path = OUTPUT / f'parte-{offset // 10 + 1:02d}.jsonl'
        with path.open('x', encoding='utf-8') as handle:
            for record in records[offset:offset + 10]:
                handle.write(json.dumps(record, ensure_ascii=False) + '\n')
        files.append({'file': path.name, 'records': len(records[offset:offset + 10]),
                      'sha256': sha(path.read_bytes())})
    with (OUTPUT / 'manifesto-publicacao.json').open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'CBERINO-DEFINITIVO-180-V1-RETOMADA',
                   'recorded_total': recorded, 'initial_records': 51,
                   'continuation_records': len(records), 'batch_count': batches,
                   'routes': dict(Counter(record['route'] for record in records)),
                   'previous_publication_manifest_sha256': sha((RESULTS / 'manifesto-publicacao.md').read_bytes()),
                   'files': files}, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    (OUTPUT / 'README.md').write_text(
        '# Respostas individuais sanitizadas da retomada\n\n'
        'Uma linha JSON por tentativa, na ordem congelada após os 51 registros iniciais. '
        'Perguntas, gabaritos e respostas integrais foram preservados. IDs de sessão, execução n8n, '
        'requisição, consumo e versão foram omitidos; IDs de evidência receberam pseudônimos '
        'consistentes com a publicação parcial anterior. `source_role=CATALOGO_NAO_EVIDENCIA` '
        'identifica links de catálogo que não são citações de evidência. Nessas rotas, '
        '`retrieval_metrics_applicable=false` e R6, C e S são `NA`. '
        'Campos não observáveis não foram convertidos em zero. O manifesto fixa os hashes '
        'dos arquivos públicos. Os JSON brutos e as autorizações permanecem locais.\n',
        encoding='utf-8')
    print(json.dumps({'mode': 'PUBLICACAO_LOCAL_SANITIZADA', 'recorded': recorded,
                      'continuation_records': len(records), 'files': len(files),
                      'pseudonymized_evidence_ids': evidence_count}, ensure_ascii=False))


if __name__ == '__main__':
    main()

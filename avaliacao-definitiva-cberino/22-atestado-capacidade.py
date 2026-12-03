#!/usr/bin/env python3
"""Gera um atestado local de capacidade por leituras históricas, sem POST ao chat."""
import argparse
import getpass
import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('executor_retomada', ROOT / '18-executor-retomada.py')
resume = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resume)


def generate(path, batch_size=40):
    if path.resolve().is_relative_to(ROOT):
        raise RuntimeError('Atestado deve ficar fora do pacote de avaliação')
    plan = resume.load_plan()
    done, manifests = resume.scan_state(plan)
    attempts = resume.next_batch(plan, done, batch_size)
    if not attempts:
        raise RuntimeError('Não há tentativas pendentes')
    observer = resume.observer()
    observer.health()
    observer.config()
    chat_started = resume.deployed_limiter_ok()
    n8n_started = resume.n8n_retention_ok(observer)
    as_of = datetime.now(timezone.utc)
    counts = resume.observed_capacity(observer, as_of)
    # Up to two accepted requests can be in flight without a completed record.
    recent = max(counts['n8n_recent_at_attestation'], counts['turns_recent_at_attestation']) + counts['http_5xx_recent_at_attestation'] + 2
    daily = max(counts['n8n_day_at_attestation'], counts['turns_day_at_attestation']) + counts['http_5xx_day_at_attestation'] + 2
    data = {
        'attested': True,
        'batch_number': len(manifests) + 1,
        'attempt_ids': [a['attempt_id'] for a in attempts],
        'owner': getpass.getuser(),
        'as_of_utc': as_of.isoformat(),
        'global_recent_accepted_upper_bound': recent,
        'global_utc_day_accepted_upper_bound': daily,
        'evidence_method': 'RAG03 execution_entity with save all, chat HTTP 5xx logs, chat_turns cross-check, plus two in-flight; read-only',
        'n8n_total_at_attestation': counts['n8n_total'],
        'n8n_recent_at_attestation': counts['n8n_recent_at_attestation'],
        'n8n_day_at_attestation': counts['n8n_day_at_attestation'],
        'chat_5xx_recent_at_attestation': counts['http_5xx_recent_at_attestation'],
        'chat_5xx_day_at_attestation': counts['http_5xx_day_at_attestation'],
        'chat_container_started_at': chat_started,
        'n8n_container_started_at': n8n_started,
    }
    resume.capacity_gate(data, counts)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write('\n')
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return {'batch_number': data['batch_number'], 'attempt_count': len(attempts),
            'recent_upper_bound': recent, 'daily_upper_bound': daily,
            'as_of_utc': data['as_of_utc'], 'path': str(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--batch-size', type=int, default=40)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 40:
        parser.error('Lote deve ter de 1 a 40 tentativas')
    print(json.dumps(generate(args.output, args.batch_size), ensure_ascii=False))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Calcula métricas por tentativa sem imputar relevância a APOIO/PARCIAL."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOLD = ROOT.parent / 'curadoria-60-perguntas-cberino/02-evidencias-gold.csv'
GOLD_SHA = '19ba7a38fce1e054fc3a96063966a7494cd9a2548c0d9a984f69c46a06b60715'


def gold_map(path=GOLD):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != GOLD_SHA:
        raise RuntimeError('Gold alterado; métricas bloqueadas')
    by_question = defaultdict(list)
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            by_question[row['question_id']].append(row)
    return by_question


def score(question_id, route, r6, gold):
    entries = gold.get(question_id, [])
    labels = {entry['rotulo_gold'] for entry in entries}
    relevant = {entry['evidence_unit_id'] for entry in entries if entry['rotulo_gold'] == 'G' and entry['evidence_unit_id']}
    base = {'question_id': question_id, 'route': route, 'retrieved_count': 'NA',
            'gold_count': len(relevant), 'hits': 'NA', 'recall_at_6': 'NA',
            'precision_at_6': 'NA', 'hit_at_6': 'NA', 'metric_status': 'NA', 'reason': ''}
    if route == 'CATALOGO':
        base['reason'] = 'ROTA_CATALOGO_INDEVIDA; busca não executada'
        return base
    if not route.startswith('RAG') or not isinstance(r6, list):
        base['reason'] = 'R6_NAO_OBSERVAVEL_OU_ROTA_NAO_RAG'
        return base
    ids = [item.get('evidence_id') for item in r6]
    base['retrieved_count'] = len(ids)
    if len(ids) > 6 or len(ids) != len(set(ids)):
        base['reason'] = 'R6_INVALIDO'
        return base
    if not relevant:
        base['reason'] = 'GOLD_VAZIO' if labels == {''} else 'GOLD_PARCIAL_OU_PROVISORIO'
        return base
    if 'PARCIAL' in labels or 'PROVISORIO' in labels:
        base['reason'] = 'GOLD_PARCIAL_OU_PROVISORIO'
        return base
    hits = len(set(ids) & relevant)
    base.update(hits=hits, recall_at_6=hits / len(relevant),
                precision_at_6=hits / 6, hit_at_6=int(hits > 0),
                metric_status='PRELIMINAR_G_CURADORIA', reason='G_CURADORIA_SEM_DUPLA_REVISAO_DOCUMENTADA')
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    gold = gold_map()
    files = sorted(args.results_dir.glob('*.json'))
    if not files:
        raise SystemExit('Nenhuma tentativa encontrada')
    fields = list(score('Q01', 'CATALOGO', 'NA', gold).keys()) + ['attempt_id']
    with args.output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for path in files:
            attempt = json.loads(path.read_text(encoding='utf-8'))
            writer.writerow({**score(attempt['question_id'], attempt['route'], attempt['r6'], gold),
                             'attempt_id': attempt['attempt_id']})
    print(f'{len(files)} tentativas calculadas em {args.output}')


if __name__ == '__main__':
    main()

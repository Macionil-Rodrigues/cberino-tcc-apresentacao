#!/usr/bin/env python3
"""Resume tentativas por pergunta e estratos; IC agrupa repetições por pergunta."""
import argparse
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path


def numeric(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def quantile95(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1] if ordered else 'NA'


def mean(values):
    return statistics.mean(values) if values else 'NA'


def cluster_ci(attempts, field, seed=20261114, draws=2000):
    groups = defaultdict(list)
    for row in attempts:
        value = numeric(row.get(field))
        if value is not None:
            groups[row['question_id']].append(value)
    question_means = [statistics.mean(values) for values in groups.values()]
    if len(question_means) < 2:
        return ['NA', 'NA']
    rng = random.Random(seed)
    samples = sorted(statistics.mean(rng.choices(question_means, k=len(question_means))) for _ in range(draws))
    return [samples[int(0.025 * draws)], samples[int(0.975 * draws) - 1]]


def summarize(attempts):
    latencies = [x for row in attempts if (x := numeric(row.get('latency_ms'))) is not None]
    costs = [x for row in attempts if (x := numeric(row.get('estimated_total_usd'))) is not None]
    scores = [str(row.get('factual_score', 'NA')) for row in attempts]
    negatives = [row for row in attempts if row.get('category') == 'Sem resposta suficiente']
    abstentions = [row for row in negatives if row.get('adequate_abstention') in (True, False)]
    route_rows = [{**row, 'route_failure_indicator': int('ROTA_CATALOGO_INDEVIDA' in str(row.get('failure', '')))} for row in attempts]
    judged_rows = [{**row, 'factual_correct_indicator': int(str(row.get('factual_score')) == '2')}
                   for row in attempts if str(row.get('factual_score')) in ('0', '1', '2')]
    return {'attempts': len(attempts), 'questions': len({r['question_id'] for r in attempts}),
            'latency_mean_ms': mean(latencies), 'latency_median_ms': statistics.median(latencies) if latencies else 'NA',
            'latency_p95_ms': quantile95(latencies), 'latency_observed_n': len(latencies),
            'cost_mean_usd': mean(costs), 'cost_observed_n': len(costs),
            'factual_2_rate': scores.count('2') / sum(x in ('0', '1', '2') for x in scores) if any(x in ('0', '1', '2') for x in scores) else 'NA',
            'factual_1_rate': scores.count('1') / sum(x in ('0', '1', '2') for x in scores) if any(x in ('0', '1', '2') for x in scores) else 'NA',
            'factual_0_rate': scores.count('0') / sum(x in ('0', '1', '2') for x in scores) if any(x in ('0', '1', '2') for x in scores) else 'NA',
            'adequate_abstention_rate': sum(r['adequate_abstention'] is True for r in abstentions) / len(abstentions) if abstentions else 'NA',
            'routing_failure_rate': sum('ROTA_CATALOGO_INDEVIDA' in str(r.get('failure', '')) for r in attempts) / len(attempts) if attempts else 'NA',
            'error_rate': sum(str(r.get('failure', 'NA')) not in ('NA', 'ROTA_CATALOGO_INDEVIDA') for r in attempts) / len(attempts) if attempts else 'NA',
            'latency_mean_cluster_ci95': cluster_ci(attempts, 'latency_ms'),
            'cost_mean_cluster_ci95': cluster_ci(attempts, 'estimated_total_usd'),
            'routing_failure_cluster_ci95': cluster_ci(route_rows, 'route_failure_indicator'),
            'factual_2_cluster_ci95': cluster_ci(judged_rows, 'factual_correct_indicator')}


def report(attempts):
    output = {'all_attempts': summarize(attempts),
              'rag_evaluable': summarize([r for r in attempts if r.get('route') == 'RAG_COM_EVIDENCIA'])}
    dimensions = {'question': 'question_id', 'document': 'book', 'category': 'category',
                  'repetition': 'round', 'route': 'route', 'failure': 'failure'}
    for label, key in dimensions.items():
        groups = defaultdict(list)
        for row in attempts:
            groups[str(row.get(key, 'NA'))].append(row)
        output['by_' + label] = {name: summarize(values) for name, values in sorted(groups.items())}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    paths = sorted(args.attempt_dir.glob('*.json'))
    if not paths:
        raise SystemExit('Nenhuma tentativa encontrada')
    data = [json.loads(path.read_text(encoding='utf-8')) for path in paths]
    args.output.write_text(json.dumps(report(data), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(data)} tentativas agregadas')


if __name__ == '__main__':
    main()

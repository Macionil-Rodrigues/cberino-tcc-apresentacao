#!/usr/bin/env python3
"""Prepara entradas RAGAS e valida campos; jamais chama avaliador pela CLI."""
import argparse
import hashlib
import json
from pathlib import Path

RAGAS_VERSION = '0.4.4'
JUDGE_MODEL_PROPOSTO = 'gpt-4o-mini-2024-07-18'
EMBEDDING_MODEL_PROPOSTO = 'text-embedding-3-small'


def prepare(attempt, context_texts):
    if attempt.get('route') != 'RAG_COM_EVIDENCIA':
        return {'attempt_id': attempt['attempt_id'], 'status': 'NA', 'reason': 'ROTA_SEM_CONTEXTO_RAG'}
    if attempt.get('category') == 'Sem resposta suficiente':
        return {'attempt_id': attempt['attempt_id'], 'status': 'NA', 'reason': 'ABSTENCAO_AVALIADA_SEPARADAMENTE'}
    if not isinstance(attempt.get('c'), list) or not attempt.get('question') or not attempt.get('answer') or attempt['answer'] == 'NA':
        return {'attempt_id': attempt['attempt_id'], 'status': 'NA', 'reason': 'CAMPOS_OBRIGATORIOS_AUSENTES'}
    ids = [x.get('evidence_id') for x in attempt['c']]
    if not ids or any(not x or x == 'NA' for x in ids) or len(ids) != len(set(ids)):
        return {'attempt_id': attempt['attempt_id'], 'status': 'NA', 'reason': 'IDS_CONTEXTO_INVALIDOS'}
    if not isinstance(context_texts, dict) or any(not isinstance(context_texts.get(x), str) or not context_texts[x].strip() for x in ids):
        return {'attempt_id': attempt['attempt_id'], 'status': 'NA', 'reason': 'TEXTOS_CONTEXTO_NAO_VERIFICADOS'}
    texts = [context_texts[x] for x in ids]
    return {'attempt_id': attempt['attempt_id'], 'status': 'PRONTO_PARA_JUIZ_AUTORIZADO',
            'user_input': attempt['question'], 'response': attempt['answer'],
            'retrieved_contexts': texts, 'context_ids': ids,
            'context_sha256': [hashlib.sha256(x.encode()).hexdigest() for x in texts],
            'ragas_version': RAGAS_VERSION, 'judge_model_proposed': JUDGE_MODEL_PROPOSTO,
            'embedding_model_proposed': EMBEDDING_MODEL_PROPOSTO}


async def score_authorized_row(row, client):
    """Integração programada; chamar somente após autorização e controle de custo do juiz."""
    if row.get('status') != 'PRONTO_PARA_JUIZ_AUTORIZADO':
        raise ValueError('Entrada RAGAS não aprovada')
    from ragas.llms import llm_factory
    from ragas.embeddings.base import embedding_factory
    from ragas.metrics.collections import Faithfulness, AnswerRelevancy
    llm = llm_factory(JUDGE_MODEL_PROPOSTO, client=client)
    embeddings = embedding_factory('openai', model=EMBEDDING_MODEL_PROPOSTO, client=client)
    faith = await Faithfulness(llm=llm).ascore(user_input=row['user_input'],
                                               response=row['response'],
                                               retrieved_contexts=row['retrieved_contexts'])
    relevance = await AnswerRelevancy(llm=llm, embeddings=embeddings).ascore(
        user_input=row['user_input'], response=row['response'])
    return {'attempt_id': row['attempt_id'], 'faithfulness': faith.value,
            'response_relevancy': relevance.value}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt-dir', type=Path, required=True)
    parser.add_argument('--context-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    paths = sorted(args.attempt_dir.glob('*.json'))
    if not paths:
        raise SystemExit('Nenhuma tentativa experimental encontrada')
    with args.output.open('x', encoding='utf-8') as out:
        for path in paths:
            attempt = json.loads(path.read_text(encoding='utf-8'))
            context_path = args.context_dir / f"{attempt['attempt_id']}.json"
            context = json.loads(context_path.read_text(encoding='utf-8')) if context_path.exists() else {}
            row = prepare(attempt, context)
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f'{len(paths)} entradas preparadas; zero chamadas ao avaliador')


if __name__ == '__main__':
    main()

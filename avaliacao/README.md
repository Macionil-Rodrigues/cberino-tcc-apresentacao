# Consolidação final do TCC Cberino — 17/11/2026

Pasta independente com resultados de recuperação consolidados sob o gold `G` aprovado pelo proprietário, propostas de avaliação factual e de citações assistidas por IA, comparação documental e textos dos capítulos 6 e 7. A coleta original não foi refeita e o chatbot não foi modificado.

## Leitura recomendada

1. `01-decisoes-metodologicas-aprovadas.md` registra a autorização da curadoria e os denominadores.
2. `03-consolidacao-recuperacao.md`, `05-relatorio-avaliacao-factual.md` e `07-relatorio-fidelidade-citacoes.md` distinguem medições, propostas automáticas e `NA`.
3. `08-preparacao-final-ragas.md` e `09-orcamento-ragas.md` apresentam o piloto de uma entrada autorizado até US$ 0,50; nenhuma chamada paga foi feita porque não havia chave no ambiente.
4. `10-comparacao-cientifica-ferramentas.md` e `11-comparacao-custos.csv` separam estudos publicados, custos medidos e cenários.
5. `15-capitulo-6-validacao-tecnica.md` e `16-capitulo-7-resultados-discussao.md` são textos acadêmicos independentes. `17-pendencias-restantes.md` lista somente o que depende de trabalho ou autorização adicional.

## Números centrais

| Indicador | Valor | Natureza |
|---|---:|---|
| Tentativas / HTTP 200 / RAG / catálogo / HTTP 429 | 180 / 179 / 173 / 6 / 1 | MEDIDO |
| Recall@6 / Precision@6 por tentativa | 0,5992 / 0,1323 (n=131) | CALCULADO com G aprovado |
| Respostas com proposta factual 0/1/2 | 155 | AVALIAÇÃO AUTOMÁTICA ASSISTIDA, não humana |
| Citações RAG / propostas semânticas / `NA` semântico | 285 / 161 / 124 | Estrutura medida; semântica preliminar |
| Entradas elegíveis RAGAS / pontuadas | 155 / 0 | Piloto autorizado; credencial indisponível nesta sessão |

## Reproduzir sem rede

```bash
python3 scripts/consolidar_final.py
python3 scripts/avaliar_factual.py
python3 scripts/gerar_custos.py
python3 scripts/executor_ragas.py  # somente validação local
python3 -m unittest discover -s tests -v
```

`scripts/conferir_pdfs.py` e `scripts/avaliar_citacoes.py` requerem PyMuPDF no ambiente isolado e acesso somente leitura aos seis PDFs originais e aos contextos C locais. `requirements.lock` documenta esse ambiente. Os contextos C e as capturas visuais ficam em `.private/` e não entram no ZIP. O executor exige a autorização registrada em `.private/ragas-aprovacao-piloto.json` e `OPENAI_API_KEY` no ambiente para o piloto; usar `--execute` não fez parte da geração deste pacote de resultados.

As tabelas em `tabelas/` e os gráficos SVG em `figuras/` foram gerados de dados medidos. O ZIP sanitizado é produzido por `scripts/empacotar.py`, com SHA-256 externo. O proprietário autorizou a publicação dos arquivos sanitizados no repositório após revisão.

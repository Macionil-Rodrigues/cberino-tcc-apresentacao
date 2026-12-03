# Tabelas e gráficos para os capítulos 6 e 7

| Artefato | Conteúdo | Denominador | Natureza/uso sugerido |
|---|---|---:|---|
| `02-recall-precision-final.csv` | Recuperação por tentativa e motivo de `NA` | 180 linhas; 131 calculáveis | Apêndice e conferência da Tabela 6.1 |
| `tabelas/recuperacao-por-pergunta.csv` | Média antes de agregar repetições | 44 perguntas | Tabela ou apêndice estatístico |
| `tabelas/recuperacao-por-livro.csv` | Recall, Precision, Hit por livro | 131 tentativas avaliáveis | Tabela 6.2 |
| `tabelas/recuperacao-por-categoria.csv` | Indicadores por categoria | 131 tentativas avaliáveis | Discussão 7.4, com cobertura explícita |
| `tabelas/recuperacao-por-rodada.csv` | Indicadores por repetição | 43/44/44 | Consistência descritiva |
| `04-avaliacao-factual-automatica.csv` | Propostas de IA por resposta | 180 linhas; 155 notas | Apêndice; nunca rotular como humano |
| `tabelas/factual-por-pergunta.csv` | Média das propostas por pergunta | 52 perguntas positivas | Discussão preliminar |
| `06-avaliacao-semantica-citacoes.csv` | Estrutura, trecho e proposta semântica por S | 285; 161 propostas e 124 `NA` | Apêndice de rastreabilidade |
| `11-comparacao-custos.csv` | Preço observado, cenários e hipóteses | Unidade de cada linha | Tabela 7.2, sem misturar USD/BRL |
| `tabelas/estudos-comparativos.csv` | Publicações e documentação | Cada estudo | Tabela 7.3 |

As figuras `figuras/recall-por-livro.svg` e `figuras/recall-por-categoria.svg` são vetoriais, geradas de `tabelas/resumo-final.json`. Exibem apenas os casos com gold `G` calculável. Em especial, a barra da categoria Visual exclui as sete questões cuja representação no índice é insuficiente: ela não representa desempenho visual global. Na legenda do TCC, escrever: “Fonte: elaboração própria com dados da coleta definitiva do Cberino; gold G aprovado pelo proprietário; médias por tentativa condicionadas aos casos avaliáveis”.

Para propostas factuais ou de citações, qualquer gráfico deve trazer “avaliação automática assistida por IA” no título e cobertura no subtítulo. As taxas de notas propostas não são medidas humanas definitivas. Os CSVs usam UTF-8 e podem ser importados no Word, LibreOffice ou LaTeX; preservar os denominadores e a unidade de análise nas legendas.

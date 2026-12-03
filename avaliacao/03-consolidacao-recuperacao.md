# Consolidação da recuperação documental

Foram preservadas as seis evidências `R6` registradas por cada uma das 173 rotas RAG. A comparação usa igualdade exata de ID com o conjunto `G` aprovado: `Recall@6 = |R6∩G|/|G|`, `Precision@6 = |R6∩G|/6` e `Hit@6 = 1` quando há pelo menos um acerto. Todas as rotas RAG têm seis itens R6. O CSV `02-recall-precision-final.csv` contém posição dos acertos e situação de cada uma das 180 tentativas.

| Indicador | Média por tentativa, n=131 | Média das 44 perguntas | IC 95% por bootstrap de perguntas |
|---|---:|---:|---:|
| Recall@6 | 0,5992 | 0,6023 | 0,4773–0,7273 |
| Precision@6 | 0,1323 | 0,1326 | 0,1061–0,1629 |
| Hit@6 | 0,7023 | 0,7045 | 0,5682–0,8409 |

O IC usa 4.000 reamostragens de questões com reposição, semente 20261116; a média das repetições foi calculada antes de reamostrar. Ele descreve heterogeneidade do conjunto curado, sem pressupor amostra aleatória de estudantes ou documentos. A aprovação do proprietário torna o gold `G` suficiente para esta consolidação; a ausência de revisão independente permanece limitação metodológica.

| Livro | n avaliável | Recall@6 | Precision@6 | Hit@6 |
|---|---:|---:|---:|---:|
| Amazônia | 21 | 0,4286 | 0,0714 | 0,4286 |
| Caatinga | 24 | 0,5000 | 0,1042 | 0,6250 |
| Cerrado | 23 | 0,7391 | 0,1449 | 0,8696 |
| Mata Atlântica | 18 | 0,2500 | 0,0556 | 0,3333 |
| Pampa | 24 | 0,9375 | 0,2083 | 1,0000 |
| Pantanal | 21 | 0,6429 | 0,1905 | 0,8571 |

Por categoria, Recall@6 por tentativa foi 0,3750 em Associação (n=36), 0,6170 em Factual textual (n=47), 0,6364 em Tabela (n=33) e 1,0000 em Visual (n=15). O valor visual é condicionado às questões visuais que **tinham** `G`; as sete lacunas visuais ficaram `NA` e não autorizam concluir que a recuperação visual global foi perfeita. Por rodada, o Recall foi 0,5930 (n=43), 0,6023 (n=44) e 0,6023 (n=44).

Os 49 `NA` se repartem em 24 tentativas das oito questões sem gold adequado, 18 negativas e sete sem RAG. O denominador de 131 equivale a 72,78% das 180 tentativas ou 75,72% das 173 rotas RAG. Catálogo e HTTP 429 continuam contabilizados nos desfechos de operação, sem serem convertidos em zero de recuperação. Tabelas de cada pergunta, livro, categoria e rodada estão em `tabelas/`.

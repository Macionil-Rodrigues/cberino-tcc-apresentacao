# Capítulo 6 — Validação Técnica

## 6.1 Ambiente e condições experimentais

A validação utiliza a coleta definitiva do protótipo Cberino, cuja arquitetura com n8n, PostgreSQL/pgvector e API de modelo generativo foi descrita no capítulo de implementação. A análise presente examina as saídas congeladas e o corpus de seis livros sobre biomas, sem modificar o sistema nem refazer consultas. O commit de referência da coleta é `741b7de63bb18cf98a0f852576af09cdcca23d11`. A latência, a rota, o status HTTP, a resposta e os identificadores de evidência de cada execução foram lidos dos JSON originais. Os 180 arquivos possuem IDs únicos e hashes registrados na auditoria anterior; os seis PDFs originais tiveram SHA-256 conferido nesta etapa.

## 6.2 Caracterização do corpus

O corpus compreende os livros *Conhecendo o bioma Amazônia* (238 páginas PDF), *Caatinga* (213), *Cerrado* (255), *Mata Atlântica* (227), *Pampa* (315) e *Pantanal* (259). A curadoria vincula 60 perguntas a livros, categorias, páginas e gabaritos. As categorias são factual textual, tabela, visual, associação e pergunta sem resposta suficiente. As páginas correspondentes às questões positivas foram abertas nos PDFs originais, totalizando 76 aberturas de página de referência; figuras críticas foram também examinadas visualmente. O índice textual não representa integralmente sete relações de cor, posição ou detalhe fotográfico; essa limitação integra o experimento, sem correção retrospectiva.

## 6.3 Planejamento experimental

O protocolo executou três tentativas para cada uma das 60 perguntas, totalizando 180. As perguntas e gabaritos foram aprovados pelo proprietário do projeto. As 69 unidades rotuladas `G` na curadoria constituem o gold aceito; `PARCIAL`, `APOIO` e `PROVISORIO` permanecem rótulos diferentes. A dispensa de dois avaliadores independentes permite calcular as métricas condicionais, mas diminui a garantia de concordância externa da seleção gold. As seis questões negativas testam reconhecimento de ausência de uma medição de precipitação no ano 2040.

## 6.4 Métodos e métricas de avaliação

Para uma tentativa com rota RAG e conjunto gold não vazio, `R6` são os seis IDs recuperados na coleta e `G` são as evidências aprovadas. Calculou-se `Recall@6 = |R6∩G|/|G|`, `Precision@6 = |R6∩G|/6` e `Hit@6 = 1` se `R6∩G ≠ ∅`, caso contrário 0. A igualdade de ID evita converter semelhança temática em acerto. Cada linha do CSV registra acertos, posições e justificativa de `NA`. Gold vazio, insuficiente ou execução sem RAG não recebe zero imputado.

A correção factual foi examinada por leitura assistida por IA, usando gabarito e página PDF original, com propostas 0/1/2 e justificativa por resposta. Perguntas negativas usam rubrica separada de abstenção adequada. A fidelidade das citações confronta `S`, texto `C` da execução e página do PDF: ID e metadado são checagens estruturais, enquanto a sustentação de uma alegação é avaliação semântica preliminar por regra de questão e página. A ligação entre uma frase e uma fonte é inferida quando a resposta não traz marcador inline, e casos inseguros ficam `NA`. Nenhum campo humano foi preenchido. RAGAS Faithfulness e Answer Relevancy foram preparados segundo Es et al. (2024); o proprietário autorizou um piloto de uma entrada até US$ 0,50, ainda não executado por falta de chave disponível no ambiente.

## 6.5 Execução das 180 tentativas

Entre as 180 tentativas, 179 retornaram HTTP 200; 173 seguiram a rota RAG com evidência observável; seis foram indevidamente encaminhadas ao catálogo (Q21 e Q33, três vezes cada); e R1-Q23 recebeu HTTP 429, sem repetição. Portanto, HTTP 200 não equivale a resposta RAG adequada. As seis falhas de rota e a falha operacional permanecem no denominador ponta a ponta. As 173 rotas RAG apresentaram seis itens R6 por execução e 285 entradas `S` citadas.

## 6.6 Avaliação da recuperação documental

As métricas de recuperação são calculáveis em 131 tentativas de 44 perguntas. A média por tentativa foi Recall@6 = 0,5992, Precision@6 = 0,1323 e Hit@6 = 0,7023. Agregando primeiro as repetições por pergunta, obtiveram-se 0,6023, 0,1326 e 0,7045. Intervalos de confiança de 95% por bootstrap agrupado por pergunta (4.000 reamostragens, semente fixa) foram, respectivamente, 0,4773–0,7273, 0,1061–0,1629 e 0,5682–0,8409. Tabelas por pergunta, livro, categoria e rodada acompanham este capítulo.

Há 49 `NA`: 24 tentativas das oito questões sem gold completo (Q06, Q07, Q16, Q35, Q36, Q46, Q56 e Q57), 18 tentativas negativas e sete sem RAG. Na Q35, as células da Tabela 3 indicam redução de `365.205 − 340.254 = 24.951 km²`, enquanto a narrativa da página anterior informa 28.622 km². O valor tabular foi aprovado como gabarito, mas a unidade indexada mantém o rótulo `PROVISORIO`; assim, Recall/Precision continuam `NA` para essa questão. As sete lacunas visuais também permanecem `NA`, sem promoção de evidências parciais.

## 6.7 Procedimentos de avaliação factual e de citações

O instrumento factual contém 180 linhas com resposta original e campos de nota humana vazios. A triagem assistida produziu 155 propostas de nota para respostas positivas RAG, 18 decisões propostas de abstenção e sete estados de falha sem nota. Essas propostas são análises automáticas, sujeitas a revisão de detalhes adicionais e de casos ambíguos. Para as 285 citações, a checagem de ID em C e página no metadado foi completa; a análise semântica produziu notas propostas para 161 entradas e deixou 124 `NA`. Citações de outro livro foram registradas separadamente. Não se presume que uma resposta factualmente correta tenha citação correta.

## 6.8 Desempenho e custos

A latência ponta a ponta nas 180 tentativas teve média de 4,4943 s, mediana de 4,053 s, desvio padrão amostral de 2,3811 s, P90 de 7,4091 s e P95 de 8,9868 s. A taxa HTTP 200 foi 99,44% e a de rota RAG observável, 96,11% do total. O contador compartilhado registrou US$ 0,09131495 para a API na coleta. A razão US$ 0,5073 por mil tentativas é apenas extrapolação linear da mesma composição de consultas, sem VPS, indexação, manutenção ou energia.

## 6.9 Limitações metodológicas

O conjunto de 60 questões foi curado, não amostrado aleatoriamente de estudantes; os IC não garantem generalização para outro corpus. Três repetições da mesma pergunta não são independentes, razão pela qual a agregação por pergunta antecede o bootstrap. A aprovação do gold pelo proprietário substitui a exigência operacional de segunda revisão, mas não mede concordância interavaliador. Sete informações visuais não estão representadas com fidelidade no índice; Q35 contém contradição interna no livro. As notas factuais e semânticas são propostas de IA; 124 citações mantêm avaliação semântica `NA`. As 62 notas semânticas 2 também exigem revisão humana, pois o vínculo frase–citação foi inferido. O RAGAS não foi executado por ausência de chave disponível no ambiente. Nenhum indicador automático é apresentado como julgamento humano definitivo.

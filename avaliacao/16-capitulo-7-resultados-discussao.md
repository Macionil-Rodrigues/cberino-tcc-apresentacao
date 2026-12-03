# Capítulo 7 — Resultados e Discussão

## 7.1 Resultados da recuperação

O Recall@6 médio das 44 perguntas calculáveis, após agregação das repetições, foi 0,6023; a Precision@6 média foi 0,1326 e o Hit@6, 0,7045. A leitura conjunta indica que parte das evidências gold costuma aparecer entre os seis itens, enquanto a fração de itens pertencentes ao conjunto gold é menor. O denominador fixo seis e o número pequeno de unidades gold de algumas perguntas contribuem para essa diferença. Esses valores descrevem apenas os casos com gold `G` aplicável. As 49 tentativas `NA` são visíveis na auditoria e não entram no cálculo como zero.

Por tentativa avaliável, o Recall variou entre 0,2500 na Mata Atlântica (n=18) e 0,9375 no Pampa (n=24). As composições de perguntas, páginas e categorias diferem entre livros, e questões visuais sem gold ficaram excluídas; a amplitude sugere prioridades de inspeção, não efeito causal do livro. O valor 1,0000 de Recall na categoria Visual representa somente 15 tentativas com gold completo e deve ser lido junto às 21 tentativas das sete questões visuais `NA`. O intervalo de 95% do Recall médio por pergunta, 0,4773–0,7273, expressa heterogeneidade entre as 44 questões curadas, não desempenho garantido para perguntas novas.

## 7.2 Correção factual das respostas

A triagem assistida por IA apresentou, entre 155 respostas positivas RAG, **72 propostas de nota 2**, 56 de nota 1 e 27 de nota 0, equivalentes a 46,45%, 36,13% e 17,42% nesse subconjunto. A média proposta foi 1,2949 após agregação das 52 perguntas positivas. Essas pontuações **não foram atribuídas por avaliadores humanos** e não constituem taxa final de correção. São úteis para localizar erros claros: Q05 afirma 6.769 ha para agricultura na Amazônia em 2023, enquanto a Tabela 4 original registra 7.919.721 ha; Q34 e Q35 recebem conteúdo do Cerrado para perguntas da Mata Atlântica. Em respostas associativas e extensas, a conferência de todas as alegações adicionais permanece mais incerta.

Nas 18 tentativas negativas, a proposta automática julgou a abstenção adequada em 15 e inadequada nas três de Q50. As respostas de Q50 projetam uma faixa de precipitação para 2040 sem medição no livro. A taxa proposta de 83,33% tem denominador 18 e não se mistura à escala factual 0–2. Seis respostas de catálogo foram classificadas como falha de roteamento, e a tentativa HTTP 429 ficou sem nota por ausência de resposta.

## 7.3 Fidelidade das citações

Os 285 identificadores `S` estão em `C` e reproduzem as páginas informadas pela API. Essa integridade estrutural convive com **21 citações de livro diferente do esperado em 18 respostas**, ou 7,37% das entradas `S`. A avaliação semântica assistida propôs nota 2 para 62 citações, 1 para 49 e 0 para 50, deixando 124 `NA`. Entre as 161 citações com proposta, as proporções são 38,51%, 30,43% e 31,06%, respectivamente. A seleção dos casos avaliáveis depende de evidência direta ou falha evidente; portanto essas proporções **não estimam a fidelidade das 285 citações**.

A resposta de Q46 exemplifica a distinção entre acerto factual e fonte: ela identifica a Massa Polar Atlântica, mas cita uma figura do Cerrado para pergunta sobre o Pampa. Em Q05, a descrição visual indexada de uma tabela está errada frente às células do PDF original. O vínculo entre cada fonte `S` e cada frase da resposta foi inferido por ausência de marcadores inline, exigindo cautela antes de chamar uma citação de semanticamente correta. A taxa definitiva de afirmações sem suporte e de respostas corretas com fontes inadequadas não foi calculada.

## 7.4 Comportamento em perguntas visuais e tabulares

Sete questões visuais — Q06, Q07, Q16, Q36, Q46, Q56 e Q57 — dependem de cor, posição, direção, talhões ou detalhe fotográfico que as unidades visuais indexadas não preservam integralmente. O PDF original foi examinado para cada uma. Q06 obteve a localização ocidental na resposta, mas adicionou temperatura não estabelecida para aquela área; Q07 descreveu cenário de outra obra; Q16 errou a classe de meses secos; Q56 captou a redução da inundação sem situar o deslocamento ao corredor do Paraguai. Esses casos revelam que a apresentação de contexto visual parcial pode levar tanto a resposta incompleta quanto a contaminação entre biomas.

Nas tabelas, Q04/Q05/Q09 evidenciam valores ausentes ou trocados na Amazônia, e Q35 revela divergência interna da própria obra: Tabela 3 da Mata Atlântica indica queda de 24.951 km² pelas células, enquanto a narrativa diz 28.622 km². O gabarito aprovado usa a tabela; a unidade `PROVISORIO` não foi artificialmente transformada em gold de recuperação. A capacidade de ler texto da tabela e a capacidade de recuperá-la são etapas distintas.

## 7.5 Falhas de roteamento e tratamento de erros

As 179 respostas HTTP 200 incluem seis respostas de catálogo que não atendem às perguntas Q21 e Q33. Logo, a taxa de disponibilidade HTTP (99,44%) supera a taxa de rotas RAG com evidências observáveis (96,11%). R1-Q23 recebeu HTTP 429 e não foi repetida. A falha operacional compõe o resultado ponta a ponta, mas não foi convertida em erro factual ou recuperação zero. Essa separação evita confundir defeitos de roteamento e de capacidade com qualidade da resposta gerada quando o RAG foi executado.

## 7.6 Desempenho e custos

A mediana de latência foi 4,053 s e o P95, 8,9868 s nas 180 tentativas. O custo observado de API foi US$ 0,09131495; a extrapolação US$ 0,5073 por mil tentativas pressupõe o mesmo perfil de perguntas e não inclui custos fixos. O orçamento condicional do RAGAS é US$ 0,2043 para 155 entradas. O proprietário autorizou um piloto de uma entrada até US$ 0,50, ainda não executado por falta de chave disponível no ambiente. O modelo avaliador listado aparece depreciado na documentação oficial consultada em 17/11/2026 e precisa de verificação operacional.

Um servidor Dell PowerEdge R570 era anunciado no Brasil a partir de R$ 63.997,00 em 17/11/2026, preço de entrada sem GPU especificada para inferência local. A conta paramétrica de amortização e energia em `11-comparacao-custos.csv` serve para análise de sensibilidade, não como orçamento institucional. O custo real de um modelo local requer medir hardware final, potência, ocupação, throughput, equipe e indexação.

## 7.7 Comparação documental com outras ferramentas

O assistente institucional da USP estudado por Kuratomi et al. (2024) relata 866 documentos e 592 perguntas, com resultados de recuperação e resposta sob sua própria metodologia. O assistente do IFTO de Soares et al. (2025) usa RAG/n8n e informa Taxa de Acerto (TA) de 74,1% segundo a avaliação do próprio estudo, satisfação 3,87/5 e tempo médio de 3,31 s em um contexto acadêmico próprio. Nenhuma dessas métricas é a mesma nota factual ou Recall@6 do Cberino; corpus, interface, perguntas e infraestrutura diferem. A comparação evidencia escolhas de avaliação e arquitetura, sem ranking de superioridade.

LangChain, LlamaIndex e Haystack oferecem componentes para construir pipelines; n8n orquestra fluxos. Qwen3 e Lumi-4B são alternativas de geração local, cujos benchmarks publicados não testam os seis PDFs do Cberino. A comparação de custo e desempenho com esses modelos depende de uma implementação e de medição controladas que não foram realizadas. O estudo de RAGAS de Es et al. (2024) e o ARES de Saad-Falcon et al. (2024) orientam a separação entre relevância, suporte e resposta, sem fornecer notas automáticas desta coleta.

## 7.8 Discussão das limitações

O gold `G` foi aprovado pelo proprietário, sem segunda revisão independente; isso viabiliza os cálculos, mas elimina uma medida de concordância externa. As perguntas foram curadas, e as três repetições não aumentam o número de questões distintas. O índice representa mal sete informações visuais. As 155 notas factuais e 161 notas semânticas propostas são assistência por IA, não julgamento humano; outras 124 citações são inconclusivas. A regra semântica usa questão e página e não resolve o vínculo de cada frase com a fonte. O RAGAS tem autorização apenas para um piloto e depende de credencial e compatibilidade operacional do modelo. O trabalho permite apresentar resultados condicionais de recuperação e operação com rastreabilidade; para declarar taxas definitivas de correção factual e fidelidade semântica, é necessário revisar as propostas e resolver os `NA` correspondentes.

As referências completas em padrão ABNT e BibTeX estão nos arquivos `12-referencias-abnt.md` e `13-referencias.bib`.

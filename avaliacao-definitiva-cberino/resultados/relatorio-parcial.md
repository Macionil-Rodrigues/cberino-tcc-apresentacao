# Relatório parcial da avaliação definitiva do Cberino

## Estado e interrupção

Preparação publicada no commit `da036bf08b3b6f305f72962d0a20e50ab112ea9a`. Após simulação, nove testes locais, teste histórico de leitura e verificações somente leitura de saúde, versões, assinaturas e resultados vazios, iniciou-se a execução autorizada de 180 tentativas, com teto de US$ 0,30. Perguntas e gabaritos permaneceram congelados. Todas as consultas desta etapa foram sequenciais, com sessão nova e sem retry.

**51 de 180 tentativas foram enviadas; 50 tiveram HTTP 200 e uma teve HTTP 429. As 129 restantes não foram enviadas.** A execução parou na posição 51 da rodada 1, `R1-Q23`, às 22:39:15 UTC de 2026-11-14, em conformidade com a condição de parada por limite de taxa. A resposta de erro foi `CHAT_RATE_LIMIT`: “Você atingiu o limite de perguntas da prévia. Tente novamente em até uma hora.” Não houve segunda tentativa nem continuação automática. As rodadas 2 e 3 não começaram.

O registro bruto de Q23 contém `SEGURANCA_OU_LIMITE_DE_TAXA;EXECUCAO_N8N_NAO_OBSERVAVEL`, pois o coletor tentou correlacionar uma execução n8n após o HTTP 429. A interpretação pós-coleta é **limite de taxa antes do RAG; execução n8n não aplicável**. O registro bruto foi preservado; a interpretação consta em `respostas-parciais/parte-06.jsonl`. Nenhuma falha de observabilidade RAG foi constatada nessa tentativa porque o RAG não executou.

## Respostas e rotas

As respostas integrais, perguntas, gabaritos, estado HTTP e metadados publicáveis estão nos seis arquivos `respostas-parciais/parte-*.jsonl`. A ordem segue o plano real, e cada linha representa uma tentativa. O campo duplicado `response_body` foi removido; `answer`, `state`, `limitations` e `sources_api` foram preservados. IDs internos de sessão, execução n8n, requisição, consumo e versão foram omitidos do pacote público; IDs de evidência receberam pseudônimos estáveis `EV0001` etc., preservando a relação entre R6, C, S e fontes. Para Q23, a versão pública conserva o código e a mensagem do erro. Os 51 JSON originais, com todos os identificadores, permanecem locais em `resultados/tentativas/` e não entram no ZIP nem no GitHub.

| Resultado observado | Tentativas |
|---|---:|
| `RAG_COM_EVIDENCIA`, HTTP 200 | 48 |
| `CATALOGO`, HTTP 200, `ROTA_CATALOGO_INDEVIDA` | 2 (Q21, Q33) |
| HTTP 429 antes do RAG, rota `NA` | 1 (Q23) |

As duas respostas de catálogo são falhas ponta a ponta. Seus links de catálogo não contam como citações de evidência, e R6, C, S, Recall@6 e Precision@6 são `NA`. As 50 respostas HTTP 200 possuem IDs de execução n8n distintos. Q23 não possui ID n8n.

## Evidências, recuperação e citações

`evidencias-recuperadas.csv` registra, por tentativa, conjunto R6/C/S, posição, pseudônimo estável da evidência, similaridade e página. Nas 48 rotas RAG foram observados **288 elementos R6** (seis por tentativa), **279 elementos C** e **82 citações S**. Em todos os 48 casos, os IDs citados em S pertencem a C; isso confirma vínculo de metadados, não fidelidade semântica da citação. Nas três tentativas sem RAG, R6/C/S são `NA`, jamais zero por ausência de observação.

Das 51 tentativas, **37** têm Recall@6 e Precision@6 apenas preliminares com o G da curadoria, sem dupla revisão independente documentada. Nesse subconjunto, média de Recall@6 = **0.608108**, média de Precision@6 = **0.139640** e Hit@6 em **27/37**. Esses números não são resultados finais. Em **14** tentativas as métricas dependentes do gold são `NA`: sete com gold parcial/provisório, quatro com gold vazio, duas de catálogo e uma HTTP 429. Motivos individuais constam em `metricas-recuperacao.csv`. Q04 não recuperou o gold de tabela em R6 nesta rodada. Dez das 37 tentativas preliminares não tiveram hit: Q04, Q05, Q08, Q09, Q13, Q15, Q22, Q34, Q38 e Q52.

## Consumo e latência

`consumo-parcial.csv` conserva valores por tentativa. O contador anterior tinha 2.082 eventos, US$ 0,67976617 e 46 turnos; a leitura posterior à parada tinha 2.130 eventos, US$ 0,70526422 e 96 turnos. A diferença registrada é **US$ 0,02549805** e 50 turnos, compatível com as respostas HTTP 200. Nas 48 respostas RAG, observaram-se **1.315 tokens de embedding** e **11.149 tokens de resposta**. O custo de embedding de referência foi **US$ 0,00002630**; custo total estimado observado, **US$ 0,02552435**, bem abaixo do teto de US$ 0,30. Custo e tokens específicos das duas respostas de catálogo e de Q23 são `NA`; ausência de evento de custo na janela não equivale a preço unitário zero. A estimativa exclui qualquer cobrança externa não observável.

Nas 50 respostas HTTP 200, latência média **4974.72 ms**, mediana **4225 ms** e p95 empírico por posto mais próximo **10763 ms**. O HTTP 429 levou 6 ms e não foi incluído nesses indicadores de resposta. O resumo estatístico adicional em `resumo-estatistico.json` inclui todas as 51 tentativas; seus agregados de três rodadas não se aplicam a esta coleta parcial.

## Falhas, limitações e revisão humana

Q21 repetiu a rota indevida de catálogo já vista no piloto. Q33, antes apenas risco estático, confirmou a rota de catálogo nesta rodada. Q35 voltou a responder com dados do Cerrado à pergunta sobre a Tabela 3 da Mata Atlântica; o gabarito congelado continua **24.951 km²**, calculado de 365.205 para 340.254 km², com divergência entre células da tabela e texto narrativo documentada na curadoria. Q60 declarou ausência de informação sobre precipitação medida em 2040; sua adequação requer avaliação humana. Q46 ainda não foi tentada nesta etapa.

`alertas-revisao.csv` lista cinco candidatas a fonte documental de outro bioma (Q07, Q34, Q35, Q52 e Q56) por metadados das citações. A classificação final `FONTE_DOCUMENTAL_INADEQUADA`, a correção factual, a adequação de abstenção e a fidelidade das citações dependem de avaliador identificado, justificativa e data. Nenhuma nota factual de 0 a 2, nota de citação ou RAGAS foi atribuída automaticamente. A qualidade da coleta é adequada para as 50 respostas HTTP 200, mas insuficiente para a análise definitiva de 180 tentativas: todas pertencem à primeira rodada e há bloqueio por limite de taxa.

## Comparação com o piloto e próximos usos

O piloto de seis perguntas (Q04, Q16, Q21, Q35, Q46, Q60) é um conjunto independente e não foi agregado a estes denominadores. Nesta rodada, Q04, Q21, Q35 e Q60 foram observadas novamente; Q16 e Q46 ainda não. Persistiram o problema de recuperação de Q04, o roteamento de Q21 e a resposta sobre outro bioma em Q35. O comportamento de Q60 exige pontuação humana antes de qualquer conclusão sobre acerto. Q33 acrescenta uma falha de roteamento confirmada.

Para eventual RAGAS, é preciso orçamento e autorização separados, entradas de resposta/referência/contexto revisadas, exclusão ou tratamento metodológico explícito das rotas sem RAG e consciência das limitações visuais e de gold. Nenhuma chamada a juiz foi feita. Para o capítulo 6 do TCC, este pacote fornece plano, resultados individuais, rotas, R6/C/S, latências, tokens, custos e métricas preliminares; para o capítulo 7, fornece falhas observadas, limites de validade e pendências de revisão. **Não é tecnicamente adequado iniciar ou declarar concluída a análise definitiva de 180 experimentos com esta amostra interrompida.** Uma continuação exigirá decisão explícita sobre o limite de perguntas da prévia, nova checagem de ambiente e plano que evite sobrescrever tentativas; a autorização atual não foi usada para retentar Q23.

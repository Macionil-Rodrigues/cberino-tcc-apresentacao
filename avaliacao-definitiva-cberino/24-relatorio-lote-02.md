# Lote 2 da retomada: execução e auditoria

## Escopo e parada

Após o lote 1, a simulação indicou 93 tentativas ainda não enviadas. O lote 2 foi autorizado como parte da continuação de todos os lotes do plano congelado, com até 40 IDs, teto de US$ 0,05 por lote e US$ 0,15 adicionais no conjunto. A autorização local e o novo atestado de capacidade ficaram fora do GitHub. O atestado de 16/11/2026 às 22:45:06 UTC mediu limite superior de 2 admissões na janela móvel e 38 no dia UTC, incluindo reserva inicial.

O executor operou sequencialmente de **22:45:18 a 22:52:27 UTC de 16/11/2026**. Enviou e registrou os primeiros **36 dos 40 IDs do lote**, na ordem congelada. Antes do envio seguinte, parou com `CAPACIDADE_IP_NAO_COMPROVADA: limite conservador 40/40`. Não houve HTTP 429, retry ou alteração de configuração. Os quatro IDs não enviados ficaram no início da fila: `R3-Q57`, `R3-Q32`, `R3-Q41` e `R3-Q48`.

## Resultados e observabilidade

| Medida | Resultado |
|---|---:|
| Planejadas no lote | 40 |
| Enviadas e registradas | 36 |
| HTTP 200 | 36 |
| Rotas RAG com R6 observável | 34 |
| Rotas de catálogo indevidas | 2 |
| HTTP 429 ou timeout | 0 |
| Sessões distintas / execuções n8n distintas | 36 / 36 |
| Tentativas totais registradas no experimento | 123 de 180 |
| Tentativas ainda não enviadas | 57 |

`R2-Q21` e `R2-Q33` receberam HTTP 200, mas o classificador as encaminhou ao catálogo. Esses dois resultados permanecem como **`ROTA_CATALOGO_INDEVIDA`**, falha ponta a ponta. R6, C, S, tokens de embedding, tokens da resposta e custo individual não observável constam como `NA`; links do catálogo não foram contados como citações de evidência. Não há nota humana ou RAGAS atribuída.

Nas 34 rotas RAG, R6 tem seis itens em cada tentativa. C tem seis itens em 30 casos e cinco em quatro casos; S tem de um a três itens. As respostas RAG expuseram **50 entradas de fonte**. As duas respostas de catálogo trouxeram mais 12 links de catálogo, excluídos da contagem de citações de evidência. O total observado nas 34 tentativas RAG foi de 902 tokens de embedding, 90.273 tokens de entrada e 6.958 tokens de saída da resposta. Esses totais excluem os campos `NA` das duas rotas de catálogo e não implicam valor zero para elas.

## Custos, latência e integridade

O custo registrado observável somou **US$ 0,01771575**, igual à variação do contador global durante o lote. A variação acumulada desde o início da retomada é **US$ 0,03676425**; restam **US$ 0,11323575** do limite adicional aprovado, sujeitos à mesma verificação antes de cada consulta. O custo individual das duas rotas de catálogo continua `NA`. A latência por resposta variou de **0,345 a 8,685 segundos**, com mediana de **3,607 segundos**. Os intervalos mínimos de cinco segundos entre consultas não estão incluídos.

Os 51 arquivos originais e os 36 resultados do lote 1 continuaram no prefixo exato do plano. O lote 2 acrescentou 36 IDs novos, cada um com sessão e execução n8n distintas. O manifesto bruto local do lote tem SHA-256 `39237c6434e5241f29508c86a433aa6b5c7d58040191bc46a8684877bac56e02`; seu conteúdo permanece fora do GitHub.

A simulação sem POST após o lote selecionou **57 IDs pendentes**, em blocos teóricos de 40 e 17. O próximo ID é `R3-Q57`. O lote 3 requer novo atestado de capacidade e registro local próprio antes de começar. O tempo decorrido, sozinho, não libera a janela móvel.

Este relatório contém apenas resultados agregados e IDs das tentativas. As respostas integrais, perguntas, gabaritos, evidências detalhadas, sessões, IDs internos de execução, autorização e atestado permanecem locais.

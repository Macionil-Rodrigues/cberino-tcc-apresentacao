# Lote 1 da retomada: execução e auditoria

## Escopo e decisão de parada

O proprietário autorizou o lote 1 com os 40 IDs do plano congelado, teto de US$ 0,05 para o lote e US$ 0,15 adicionais para toda a retomada. A autorização e o atestado de capacidade foram guardados localmente, fora do pacote publicável. O atestado de 16/11/2026 às 21:29:53 UTC indicou limite superior de 2 admissões na janela móvel e 2 no dia UTC, já com reserva inicial. Saúde, versões, assinaturas, retenção e integridade passaram antes do primeiro envio.

O executor trabalhou sequencialmente entre **21:30:09 e 21:37:52 UTC de 16/11/2026**. Enviou os primeiros **36 dos 40 IDs autorizados**, na ordem do plano. Antes do próximo POST, parou com `CAPACIDADE_IP_NAO_COMPROVADA: limite conservador 40/40`. O limite é a projeção interna de segurança, com reservas para tráfego não observado; não houve HTTP 429 neste lote. Não foi feito retry nem consulta fora dos IDs autorizados.

Os quatro IDs do lote planejado que **não foram enviados** são, nesta ordem: `R2-Q32`, `R2-Q48`, `R2-Q59`, `R2-Q19`. Eles permanecem no início da fila. A autorização do lote 1 foi consumida e não deve ser reutilizada para enviá-los.

## Registros e qualidade da coleta

| Medida | Resultado |
|---|---:|
| Tentativas planejadas no lote | 40 |
| Tentativas enviadas e registradas | 36 |
| HTTP 200 | 36 |
| Execuções observáveis ponta a ponta | 36 |
| Execuções RAG com R6 observável | 36 |
| HTTP 429, timeout ou falha registrada | 0 |
| Sessões distintas / IDs n8n distintos | 36 / 36 |
| Tentativas totais registradas no experimento | 87 de 180 |
| Tentativas ainda não enviadas | 93 |

As 36 rotas observadas foram `RAG_COM_EVIDENCIA`. Cada registro tem R6 com seis itens. C tem seis itens em 34 casos, quatro em `R2-Q07` e três em `R2-Q36`; S tem de um a cinco itens. As respostas expuseram 63 entradas de fonte ao todo. Esses tamanhos descrevem a coleta e **não** atribuem correção, Recall@6, Precision@6, nota humana ou RAGAS. As respostas integrais, perguntas, gabaritos, R6, C, S, páginas e erros estão preservados nos JSON locais, fora do GitHub.

O modelo registrado foi `gpt-4o-mini-2024-07-18`, com 969 tokens de embedding, 93.570 tokens de entrada da resposta e 8.355 tokens de saída. A versão ativa RAG 03 foi consistente em todas as execuções; a diferença entre identificadores de versão foi classificada como apenas nominal após conferir as assinaturas da configuração. As 36 execuções n8n são distintas. Não houve indicação de mudança efetiva de parâmetros durante o lote.

## Custo, tempo e integridade

O custo registrado das 36 respostas somou **US$ 0,01904850**. A variação do contador global desde a linha de base foi também US$ 0,01904850 e é usada como limite conservador de consumo da continuação. O custo estimado incluindo a referência de embedding foi US$ 0,01906788. A coleta parcial anterior tinha custo estimado de US$ 0,02552435; a soma com o custo registrado deste lote é US$ 0,04457285. Restam **US$ 0,13095150** do limite adicional aprovado, sujeitos a nova autorização específica para cada lote. Os valores são estimativas observadas, não uma fatura.

A latência por resposta variou de **2,330 a 12,576 segundos**; mediana **4,218 segundos** e média **4,699 segundos**. Esses valores não incluem o intervalo mínimo de cinco segundos entre consultas.

Os hashes SHA-256 dos 51 registros originais coincidem com `16-manifesto-registros-iniciais.json`, sem arquivo ausente ou extra. `R1-Q23` continua com HTTP 429 e não foi repetida. Os 36 novos IDs formam exatamente o prefixo seguinte do plano, sem sobreposição com os 51 anteriores, e têm sessão e execução n8n únicas. O manifesto bruto local do lote tem SHA-256 `98fc2da49a111e43614d8782671ad62ff8554305d6679b9008593163d47cc30e`; o hash serve para futura conferência, sem publicar o conteúdo bruto.

Após o lote, a simulação sem POST selecionou **93 IDs restantes**, em blocos teóricos de 40, 40 e 13. O próximo ID é `R2-Q32`. Os 18 testes locais passaram depois de tornar as verificações do estado atual independentes da suposição de que nenhum lote havia sido executado.

## Continuidade

O lote 1 está encerrado por limite de capacidade conservador. Para um novo lote, é necessária **nova autorização explícita** com a lista exata de até 40 IDs e os tetos financeiros, além de atestado recente de capacidade e de todas as verificações de integridade, saúde, versões, observabilidade e custo descritas em `19-procedimento-retomada.md`. O intervalo de tempo, isoladamente, não substitui a medição da janela móvel e do limite diário compartilhado. Nenhum lote seguinte nem RAGAS foi iniciado aqui.

Este relatório é sanitizado. A autorização, o atestado e os resultados individuais brutos permanecem exclusivamente no ambiente local.

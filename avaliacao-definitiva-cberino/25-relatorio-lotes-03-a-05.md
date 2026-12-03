# Lotes 3 a 5 da retomada: execução e auditoria

Após os 123 registros das etapas anteriores, a janela móvel liberou capacidade parcial. Cada lote abaixo teve autorização local própria para os próximos IDs do plano, teto de US$ 0,05 e teto adicional acumulado de US$ 0,15. Cada envio foi precedido por nova medição dos limites compartilhados. Nenhuma tentativa foi repetida.

| Lote | Período UTC em 16/11/2026 | Enviadas / HTTP 200 | RAG observável | Catálogo indevido | Custo observado USD | Restantes |
|---|---|---:|---:|---:|---:|---:|
| 3 | 23:47:40–23:49:48 | 10 / 10 | 10 | 0 | 0,00539490 | 47 |
| 4 | 23:50:42–23:53:56 | 16 / 16 | 15 | 1 | 0,00793305 | 31 |
| 5 | 23:54:58–23:57:04 | 10 / 10 | 10 | 0 | 0,00514020 | 21 |

Os três lotes pararam **antes** do próximo POST com `CAPACIDADE_IP_NAO_COMPROVADA: limite conservador 40/40`. A trava usa o atestado de início do lote como limite superior e soma as novas admissões observadas; um atestado posterior pode refletir consultas antigas que saíram da janela móvel. Não houve HTTP 429, timeout ou retry nesses lotes.

`R3-Q21`, no lote 4, foi encaminhada indevidamente ao catálogo. O resultado foi preservado como `ROTA_CATALOGO_INDEVIDA` e falha ponta a ponta. R6, C, S, tokens e custo individual não observáveis constam como `NA`; links do catálogo não contam como citações de evidência. As outras 35 tentativas tiveram rota RAG e R6 com seis itens. Todas as 36 tentativas têm sessão e execução n8n distintas.

O custo observado adicional acumulado desde o início da retomada chegou a **US$ 0,05523240**, restando **US$ 0,09476760** do teto aprovado. Os custos individuais observáveis dos três lotes somam o mesmo que suas variações nos contadores globais; a parcela não observável da rota de catálogo não foi convertida em zero. Nenhuma nota humana ou RAGAS foi atribuída.

Os manifestos brutos locais têm os seguintes hashes SHA-256, publicados somente para futura conferência de integridade:

| Lote | SHA-256 do manifesto bruto local |
|---|---|
| 3 | `ec6eaeb297a60a5c62b3766bcb0cfa726cd7e13f22546cfa77b05c64beba694e` |
| 4 | `6651aa6291bba207365f350aec64a7246510c5c5560a3513ba37f07b278982a1` |
| 5 | `e658d3329de5b47a8d3c5a2956212b1c5a5345f15c56b241287f85ad40c0de4f` |

A simulação local sem POST confirmou **159 de 180 tentativas registradas**, prefixo exato do plano e **21 ainda não enviadas**, começando por `R3-Q44`. O próximo lote requer atestado novo que comprove espaço suficiente na janela móvel e no dia UTC. Autorizações, atestados e respostas brutas permanecem locais.

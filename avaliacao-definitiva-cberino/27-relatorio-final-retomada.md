# Fechamento da retomada dos 180 experimentos

## Integridade e execução

O plano congelado de 60 perguntas em três rodadas contém **180 tentativas**. Os 51 registros iniciais foram preservados byte a byte, inclusive `R1-Q23` com HTTP 429. A retomada acrescentou somente os **129 IDs ainda não enviados**, na ordem original, em seis lotes. Cada tentativa teve sessão própria; não houve retry automático nem repetição de ID. A simulação final sem POST confirmou `planned=180`, `recorded=180`, `remaining=0`, `initial_51_excluded=true` e `complete_partition=true`. Os 19 testes locais passaram. Workflows, banco, containers, modelos, parâmetros e limites do chatbot permaneceram inalterados.

O lote 6 começou em **17/11/2026 às 00:55:40 UTC** e terminou às **00:59:45 UTC**. Seu atestado anterior ao envio marcou limite superior de 10 admissões na janela móvel por IP e 2 no dia UTC; a política conservadora liberou os 21 IDs finais. Todos receberam HTTP 200. Vinte seguiram RAG com evidências observáveis; `R3-Q33` foi indevidamente encaminhada ao catálogo e foi mantida como falha ponta a ponta. O lote encerrou com `remaining_after=0` e `stop_reason=NA`. O manifesto bruto local do lote 6 tem SHA-256 `d2feaa9b2244b27fe92f483acc560875e300a2758bcdb23099cc366d4fd57d0c`; seu conteúdo e o atestado permanecem fora do GitHub.

| Lote | Enviadas | HTTP 200 | RAG com R6 | Catálogo indevido | Variação do custo compartilhado, US$ | Restantes ao final |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 36 | 36 | 36 | 0 | 0,01904850 | 93 |
| 2 | 36 | 36 | 34 | 2 | 0,01771575 | 57 |
| 3 | 10 | 10 | 10 | 0 | 0,00539490 | 47 |
| 4 | 16 | 16 | 15 | 1 | 0,00793305 | 31 |
| 5 | 10 | 10 | 10 | 0 | 0,00514020 | 21 |
| 6 | 21 | 21 | 20 | 1 | 0,01055820 | 0 |
| **Retomada** | **129** | **129** | **125** | **4** | **0,06579060** | **0** |

Os lotes 1 a 5 pararam antes do próximo envio quando a capacidade conservadora da janela móvel deixou de estar comprovada. Cada lote seguinte usou novo atestado e autorização local. Não houve HTTP 429 nem timeout na retomada.

## Denominadores e falhas

| Medida no experimento completo | Quantidade |
|---|---:|
| Tentativas planejadas, enviadas e registradas | 180 |
| Respostas HTTP 200 | 179 |
| HTTP 429 operacional preservado | 1 (`R1-Q23`) |
| Rota RAG com R6 observável, aplicável à análise de recuperação | 173 |
| Rota de catálogo indevida, avaliável como falha ponta a ponta | 6 |
| Pontuações humanas ou resultados RAGAS produzidos | 0 |

As seis falhas de rota são `R1-Q21`, `R1-Q33`, `R2-Q21`, `R2-Q33`, `R3-Q21` e `R3-Q33`: Q21 e Q33 foram para o catálogo nas três rodadas. Todas receberam HTTP 200, mas foram classificadas como `ROTA_CATALOGO_INDEVIDA` e `FALHA` ponta a ponta. Seus R6, C, S, tokens e custo individual não observáveis permanecem `NA`; os seis links de catálogo em cada resposta não são citações de evidência. O HTTP 429 original não foi convertido em resposta avaliável nem refeito. A avaliação humana das demais respostas ainda não ocorreu.

Nas 173 rotas RAG, cada R6 contém seis registros; C contém de três a seis registros e S contém de um a cinco. Há **285 entradas de fonte RAG citada** no total, separadas dos 36 links de catálogo. Os campos observáveis das rotas RAG somam 4.684 tokens de embedding e 38.734 tokens de resposta. A latência das 180 tentativas registradas teve mediana de **4,053 s** e faixa de **0,006 a 14,708 s**; a mediana das 129 tentativas da retomada foi **4,051 s**. Esses números não incluem os intervalos entre consultas.

## Custos e limites da coleta

A variação observada do contador compartilhado nos seis lotes foi **US$ 0,06579060**, inferior ao teto adicional autorizado de **US$ 0,15**; restaram **US$ 0,08420940** desse teto. Somada ao custo observado inicial de **US$ 0,02552435**, a coleta chegou a aproximadamente **US$ 0,09131495**. A soma das estimativas individuais observáveis da retomada é US$ 0,06585798, uma diferença de US$ 0,00006738 em relação à variação do contador compartilhado. Para controle financeiro, prevaleceu o contador compartilhado; a diferença não foi distribuída artificialmente entre tentativas. Custos individuais não observáveis das rotas de catálogo permanecem `NA`, sem atribuição de zero.

A coleta preserva perguntas, gabaritos, respostas integrais, rota, HTTP, latência, custos observáveis, R6, C, S e erros. Na publicação, IDs internos de sessão, requisição, consumo, execução e versão são omitidos; IDs de evidência recebem pseudônimos consistentes com a publicação parcial. Os 129 registros da retomada estão em [`resultados/respostas-retomada/`](resultados/respostas-retomada/README.md), com hashes em [`manifesto-publicacao.json`](resultados/respostas-retomada/manifesto-publicacao.json). Os 51 iniciais continuam em [`resultados/respostas-parciais/`](resultados/respostas-parciais/). Uma validação local conferiu 129 IDs públicos distintos, 13 arquivos, todos os hashes do manifesto e ausência dos campos internos e padrões sensíveis examinados. Respostas brutas, autorizações, atestados e manifestos brutos permanecem locais.

## Encaminhamento técnico

A **coleta das 180 tentativas está concluída**. Os próximos passos são avaliação humana das respostas com os denominadores acima e análise específica das falhas recorrentes de Q21 e Q33. Qualquer cálculo de Recall@6 ou Precision@6 deve usar somente as 173 tentativas com rota RAG e evidências observáveis; as seis rotas de catálogo são falhas ponta a ponta com métricas de recuperação não aplicáveis. O 429 deve permanecer falha operacional da coleta. Não há justificativa para reiniciar automaticamente o experimento ou repetir Q23. Nenhuma pontuação humana ou RAGAS foi inferida ou executada nesta etapa.

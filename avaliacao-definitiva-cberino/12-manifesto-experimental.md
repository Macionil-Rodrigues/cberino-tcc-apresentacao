# Manifesto experimental congelado

**Data da preparação:** 14/11/2026 UTC. **Referência pública do piloto informada pelo proprietário:** commit `a40640c8796c9c21ae01207af236f0c4811919c1` em `Macionil-Rodrigues/cberino-rag-openai`. O checkout operacional local estava em `48968df32aff5855c8c9449a5d02af50e46eb152` e não foi alterado; são referências distintas. Nenhum commit deste pacote foi criado.

| Artefato de entrada | SHA-256 |
|---|---|
| Curadoria `01-perguntas-gabaritos-validados.csv` e cópia `02-perguntas-congeladas.csv` | `7301a3d6c0e05c8a06f37f1b0229c5677a5ff09f438ce963c04f55c1deef3018` |
| Gold `02-evidencias-gold.csv` | `19ba7a38fce1e054fc3a96063966a7494cd9a2548c0d9a984f69c46a06b60715` |
| Plano `03-plano-180-execucoes.csv` | `90b3122f3d797fa2521cd4ba1ae19f072b595f6f9581d4bdfe54899c8942611f` |
| Extrator congelado `fixtures/pilot_observer.py` | `8d781b8c0cc042adf5d2c93e1325cb6ee6f96381154a28eb696424257469fc72` |

Versões ativas fixadas pelo piloto: RAG 01 `a3269b3a-ca60-4505-bfc6-e66e9cd8cb8b`; RAG 02 `f6d7b13d-072e-4d9b-8611-a56ebd199ff3`; RAG 03 `ab36e86a-f7bc-4eea-ac06-17950fb5878a`. RAG 03: parâmetros MD5 `492babbd579bb5f8944f232249ad632e`; conexões `293f04605bbff314d7140fb092646500`; settings `218c1ee081db753e9def94ddaf7f6a98`. Snapshot executado esperado: nós `2da5077bc609fdcb0fcee2949a76a79b`, conexões/settings iguais. O `workflowVersionId` observado no piloto foi `32217b82-ffff-435f-b637-fdaf45c1ca6a`; diferença de identificador é registrada, mas as assinaturas executadas devem coincidir. Imagem chat `sha256:3c3f49397c87cff67bdeb1e80dab3a510f41baf0920eab420ff630222edf992a`. Embeddings elegíveis esperados: 2.927. Tudo deve ser revalidado imediatamente antes e durante a execução.

RAGAS proposto: versão `0.4.4` conforme [PyPI](https://pypi.org/project/ragas/), consultado em 14/11/2026. API de coleções documentada em [Faithfulness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/) e [Answer Relevancy](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/answer_relevance/). Modelo proposto do juiz `gpt-4o-mini-2024-07-18`, temperatura pretendida 0, `strictness` padrão 3; **não estão congelados nem instalados para execução**, pois modelo/prompts/limite do juiz ainda exigem decisão e teste em ambiente separado. Não houve chamadas externas nesta preparação.

Há 69 linhas `G`, 12 `APOIO`, 8 `PARCIAL`, 1 `PROVISORIO` e 6 linhas vazias na planilha gold. Para Q06, Q07, Q16, Q35, Q36, Q46, Q56 e Q57, métricas dependentes do gold ficam `NA` até arbitragem. As seis negativas têm gold positivo vazio. As questões com `G` mais `APOIO` usam só `G` na fórmula. O plano preserva todos os casos.

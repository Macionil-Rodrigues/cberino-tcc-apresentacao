# Comparação científica documental

A comparação usa publicações primárias e documentação oficial; nenhuma ferramenta externa foi executada com os seis livros ou as 60 perguntas do Cberino. `tabelas/estudos-comparativos.csv` registra autores, ano, título, corpus, número de testes, métrica, resultado, custo, hardware, localização do achado e comparabilidade. Resultado publicado por terceiro não é medição própria.

## Estudos de assistentes educacionais

| Estudo | Objetivo, arquitetura e modelo | Corpus e avaliação | Resultado publicado | Custo e hardware | Relação com Cberino |
|---|---|---|---|---|---|
| Kuratomi et al. (2024), USP, ENIAC | Assistente para normas institucionais; LangChain, FAISS, BM25/embeddings e geradores comparados | 866 documentos; 592 perguntas geradas e revisadas; recuperação top-5 e resposta | 30% no indicador top-5 destacado; 22,04% na avaliação de resposta; 54,02% com fragmento correto fornecido; 13,68% sem contexto | Custo por consulta e hardware equivalentes não informados na seção consultada | Parcial: corpus, perguntas, denominadores e rubricas distintos |
| Soares et al. (2025), IFTO, *Revista Sítio Novo* | Assistente acadêmico no WhatsApp com n8n e RAG para FAQ e documentos do curso | Cerca de 36 documentos; 279 pares de avaliação; 143 feedbacks de nove usuários | TA 74,1%; ISU 3,87/5; tempo médio 3,31 s | Custo por consulta e hardware comparáveis não apresentados | Parcial: feedback e satisfação não equivalem à correção factual 0–2 |
| Cberino (esta avaliação) | Fluxo n8n com PostgreSQL/pgvector e API; seis livros de biomas | 60 perguntas × 3; 131 tentativas com G para recuperação, 180 ponta a ponta | Recall@6 0,5992 por tentativa; latência mediana 4,053 s | US$ 0,09131495 API observada nas 180 tentativas; VPS não mensurada | Referência interna |

Os detalhes de USP estão no [PDF primário da SBC, resumo, seções 3–5 e Tabelas 2–3](https://sol.sbc.org.br/index.php/eniac/article/download/33841/33632/); os do IFTO no [artigo primário, método e resultados](https://sitionovo.ifto.edu.br/index.php/sitionovo/pt_BR/article/download/1757/947/8106). Nenhum percentual desses estudos pode ser subtraído diretamente de Recall@6 ou das propostas factuais do Cberino: suas perguntas, corpus e critérios diferem. O artigo de [Lewis et al. (2020)](https://arxiv.org/abs/2005.11401) fundamenta a arquitetura RAG, enquanto [Es et al. (2024)](https://aclanthology.org/2024.eacl-demo.16/) e [Saad-Falcon et al. (2024)](https://aclanthology.org/2024.naacl-long.20/) fundamentam avaliação automática; são comparações metodológicas, sem teste cruzado.

## Frameworks, orquestração e roteamento

| Alternativa | Capacidade documentada | Infraestrutura e limite da comparação |
|---|---|---|
| [LangChain](https://docs.langchain.com/oss/python/learn) | Componentes de cadeias, busca e integração com modelos | Exige implementação, armazenamento e provedor de inferência; sem resultado nas 60 perguntas |
| [LlamaIndex](https://developers.llamaindex.ai/python/framework/understanding/rag/) | Ingestão, índices e mecanismos de consulta para RAG | Qualidade depende de segmentação, busca, prompt e modelo escolhidos |
| [Haystack](https://docs.haystack.deepset.ai/docs/creating-pipelines) | Pipelines explícitos com retriever, document store e gerador | Custos de banco, inferência e manutenção dependem da implantação |
| [n8n](https://docs.n8n.io/build/integrate-ai/understand-ai-components/retrieve-relevant-context.md) | Orquestração de workflows e componentes de recuperação | É o orquestrador usado pelo Cberino; não determina sozinho a qualidade factual |
| [9Router](https://github.com/decolua/9router) | Gateway de acesso/seleção de provedores | Não é modelo nem pipeline RAG completo; rota escolhida afeta custo e dados |

Uma comparação experimental futura teria de fixar o mesmo corpus, segmentação, embeddings, reranking, gerador, prompt, orçamento e carga, medindo recuperação, resposta, latência e custo. Documentação funcional, por si, só permite comparação **descritiva**.

## Modelos locais e custos

O [relatório Qwen3](https://arxiv.org/abs/2505.09388) descreve modelos de tamanhos diferentes e desempenho multilíngue; o [benchmark oficial de velocidade](https://github.com/QwenLM/Qwen3/blob/main/docs/source/getting_started/speed_benchmark.md) depende de GPU, quantização e comprimento de contexto. A [ficha oficial Lumi-4B da CEIA/UFG](https://huggingface.co/ceia-research/lumi-4b) documenta um modelo de 4 bilhões de parâmetros orientado ao português. Benchmarks de geração desses modelos não medem a recuperação dos seis PDFs ou a fidelidade das citações do Cberino. Faltam ensaio controlado, especificação de GPU/VRAM, consumo, throughput e custo de operação para estabelecer uma comparação de qualidade ou de custo por consulta.

A API do Cberino custou US$ 0,09131495 na coleta, equivalendo a US$ 0,5073 por mil consultas **se a carga se repetir**. O preço comercial do Dell PowerEdge R570 no Brasil era **a partir de R$ 63.997,00 em 17/11/2026**, na [página oficial](https://www.dell.com/pt-br/shop/cty/pdp/spd/poweredge-r570/pe_r570_18739). A configuração anunciada não constitui orçamento de servidor com GPU. `11-comparacao-custos.csv` calcula cenários paramétricos em BRL sem conversão para USD e sem atribuir custo zero à inferência local. Indexação inicial, VPS, equipe, manutenção e GPU não foram medidos nesta coleta. Nenhuma opção demonstrou superioridade econômica sob condições comparáveis.

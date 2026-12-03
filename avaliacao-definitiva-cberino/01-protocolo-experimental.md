# Protocolo experimental

## Unidade e ordem

As 60 perguntas aprovadas foram copiadas byte a byte da curadoria. Há 18 factuais textuais, 12 de tabela, 12 visuais, 12 de associação e 6 sem resposta suficiente; dez por livro. Três repetições independentes formam 180 tentativas. O plano usa semente `20261114`, com semente efetiva `20261115`, `20261116`, `20261117` por rodada. Cada rodada visita cada pergunta uma vez. Sessão nova por tentativa, sem histórico, requisição sequencial, intervalo padrão de 5 s e zero retries automáticos.

Antes de qualquer envio, conferir hashes, autorização específica, limite, disponibilidade e versões. Durante a coleta, repetir o preflight antes de cada tentativa. O tempo é medido por relógio monotônico; horários são UTC. A resposta bruta, HTTP, rota, R6, C, S, tokens, custo atribuível e falhas são preservados por tentativa em arquivo exclusivo. Uma tentativa falha continua no denominador de 180 planejadas; relatórios devem distinguir planejadas, executadas e avaliáveis.

O tratamento de Q21/Q33 é pré-especificado: catálogo indevido é falha ponta a ponta, não falta de log RAG. Q35 usa 365.205 − 340.254 = 24.951 km² pelas células, mas a divergência narrativa exige arbitragem. Q06, Q07, Q16, Q36, Q46, Q56 e Q57 têm lacuna visual indexada; PDF, índice, R6, resposta e citação são dimensões separadas. As seis perguntas negativas não possuem gold positivo e devem ser avaliadas pela abstenção adequada. Nenhuma redação ou referência muda durante o experimento.

A curadoria foi revisada pelo proprietário do projeto, conforme a documentação local. Não há documentação que comprove dois avaliadores independentes. O julgamento humano posterior terá identificação, data, justificativa e arbitragem; nenhum script atribui notas humanas.

## Métricas e análise

Recall@6 = acertos gold em R6 / quantidade gold G; Precision@6 = acertos / 6 mesmo quando menos de seis resultados retornarem; Hit@6 = 1 quando há ao menos um acerto. Gold `PARCIAL`, `APOIO` e `PROVISORIO` não recebe crédito G automático. Quando não há gold plenamente definido, usar `NA` com motivo. Os valores baseados em `G` têm status `PRELIMINAR_G_CURADORIA` enquanto a revisão independente/adjudicação não estiver documentada; não publicá-los como definitivos. Relatar quantidade recuperada e universo gold. RAGAS Faithfulness usa a resposta e os textos do contexto C efetivo, não uma nova busca. Response Relevancy usa pergunta e resposta. Correção factual 0–2 e sustentação das citações são revisões humanas separadas.

Agregações por pergunta, documento, categoria, repetição, rota e falha; médias por pergunta antes de interpretações por conjunto. Reportar todos os casos e subconjunto RAG avaliável. IC bootstrap reamostra perguntas inteiras, preservando as três repetições como cluster. Valores `NA` não viram zero. Custo registrado, embedding estimado, juiz, infraestrutura e fatura são categorias separadas.

## Parada

Interromper ante timeout, indisponibilidade, HTTP/estado inválido, 401/403/429, risco de segurança, mudança da configuração ativa ou do snapshot executado, RAG sem R6/C/S obrigatório, execução n8n não correlacionável, falha de leitura de custos ou teto observado. Divergência isolada entre `workflowVersionId` e `activeVersionId` é registrada e só aceita com assinaturas do snapshot idênticas. A parada conserva o arquivo da tentativa e bloqueia recomeço automático; retomada exige decisão documentada e nova autorização específica.

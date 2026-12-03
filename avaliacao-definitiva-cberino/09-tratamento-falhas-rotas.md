# Classificação de rotas e falhas

| Rota/nó observado | Classificação | Recuperação | Conduta |
|---|---|---|---|
| Catálogo executado, busca não executada | `ROTA_CATALOGO_INDEVIDA` para pergunta acadêmica | R6/C/S e Recall/Precision `NA` | Preservar resposta e contar falha ponta a ponta. Links não são evidências. |
| Busca e contexto RAG, resposta com evidências | `RAG_COM_EVIDENCIA` | R6/C/S observados | Calcular métricas quando gold for aprovado. |
| Busca e contexto RAG, `noEvidence=true` | `RAG_SEM_EVIDENCIA` ou `RAG_ESTUDO_GUIADO` | R6 observado; C/S conforme nós | Avaliar abstenção; não imputar C/S zero. |
| Rota ambígua ou RAG sem R6 obrigatório | `RECUPERACAO_NAO_OBSERVAVEL` | `NA` | Parar. |
| Resposta sobre livro diferente | `FONTE_DOCUMENTAL_INADEQUADA` | Métricas R6 independentes | Revisão humana factual e citações separadas. |

Q21 foi catálogo indevido no piloto. Q33 é risco estático, ainda não resultado experimental. Q04 teve perda do gold da tabela; Q16 teve lacuna visual; Q35 respondeu com Cerrado quando a referência era Mata Atlântica; Q46 citou mapa do Cerrado embora a pergunta fosse sobre Pampa; Q60 reconheceu ausência de medição em 2040. Esses seis casos não estimam taxas populacionais. A falha de livro errado precisa de revisão humana; o executor preserva os dados sem atribuí-la automaticamente.

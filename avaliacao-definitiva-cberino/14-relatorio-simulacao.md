# Relatório de simulação e prontidão — 14/11/2026

**Estado:** preparação concluída sem executar as 180 perguntas. Não houve POST `/api/chat`, chamada à OpenAI, RAGAS ou alteração do Cberino. Checagens operacionais foram somente leitura.

## Verificações concluídas

| Verificação | Resultado |
|---|---|
| Curadoria | SHA `7301a3d6…ef3018` intacto; 60 IDs únicos; 10 perguntas por livro. |
| Categorias | 18 factuais, 12 tabelas, 12 visuais, 12 associações, 6 negativas. |
| Plano | 180 linhas, 3 rodadas de 60 IDs únicos; seed registrada; textos/gabaritos idênticos à curadoria. |
| Simulação | `python3 04-executor-experimentos.py` e `--check-live-read-only`: ambos passaram; zero POST. |
| Serviços e configuração | Saúde, versões ativas, MD5 do RAG 03, imagem do chat, 2.927 embeddings elegíveis e contadores conferidos por leitura. |
| Histórico n8n | `10-teste-historico.py` passou: execução 4166 extrai R6/C/S, tokens e ID; 4167 aceita só diferença de ID com assinaturas iguais; catálogo não é perda de log. |
| Testes locais | 9 testes `unittest` passaram: guarda de autorização, hashes, distribuição, catálogo, observabilidade, timeout, gravação simulada de 180 JSONs, sessões únicas, custo `NA`, métricas sintéticas e preparação RAGAS. |
| Piloto anterior | Arquivo Q35 da continuação permaneceu com SHA `a6dd2e8606d56195380b103ee8137b4c40803a95c32e0016de20fbc68f0f1af5`; nenhuma saída do piloto foi sobrescrita. |
| Vínculo histórico de consumo | `request_id` de Q35 vinculou um único evento `ANSWER`: custo registrado US$ 0,00048195; 2.593 tokens de entrada e 155 de saída. |

## Aptidão e pendências

O executor tem coleta R6/C/S baseada nos nós e demonstrada nas execuções históricas; cada tentativa RAG sem R6 obrigatório interrompe. Rota de catálogo preserva a resposta e conta como falha ponta a ponta sem fabricar evidências. A simulação de 180 tentativas com mocks passou. O limite financeiro proposto de **US$ 0,30** para o chatbot é uma proposta; a projeção central com cinco chamadas RAG do piloto é **US$ 0,08431** e a média de todas as seis tentativas projeta **US$ 0,07026**. Custos de RAGAS, infraestrutura e fatura estão `NA`.

As fórmulas de Recall@6, Precision@6 e Hit@6 foram validadas com dados sintéticos, inclusive menos de seis recuperadas, catálogo, gold vazio e gold parcial. Q06, Q07, Q16, Q35, Q36, Q46, Q56 e Q57 requerem arbitragem ou métricas `NA`. Os seis casos negativos não têm gold positivo. Correção factual, fidelidade das citações e abstenção adequada ainda exigem julgamento humano; nenhum escore foi imputado.

RAGAS `0.4.4` foi verificado na documentação e preparado como integração separada; **não está instalado neste ambiente**, nem foram congelados prompts efetivos ou testado o juiz. A CLI apenas prepara e valida entradas. Antes de rodar o juiz, fixar versão instalada, prompts, modelo/temperatura aplicável, estimar orçamento próprio, conferir textos C e obter autorização específica. O modelo `gpt-4o-mini-2024-07-18` consta como deprecated na documentação oficial; eventual indisponibilidade bloqueará a avaliação congelada, sem troca silenciosa.

**Recomendação:** não autorizar ainda os 180 envios até registrar a decisão sobre gold/adjudicação, rubrica/revisores, conferir novamente as versões e aprovar teto próprio. A infraestrutura e o executor estão preparados; a validade metodológica e a autorização seguem pendentes. O ZIP deste pacote exclui resultados, autorizações e dados sensíveis.

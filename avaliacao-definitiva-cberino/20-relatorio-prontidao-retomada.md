# Relatório de prontidão da retomada

## Diagnóstico confirmado

O commit de referência é `59b9675e6a1a09f7ee8fca290eaabafe017244d0`. Os 51 JSON originais estão íntegros e constituem exatamente as posições 1 a 51 do plano congelado. `R1-Q23` permanece com HTTP 429 e `CHAT_RATE_LIMIT`; essa tentativa não será reenviada. Há **129 posições ainda não enviadas**, distribuídas em quatro lotes-base de **40, 40, 40 e 9**.

O arquivo `previewLimiter.js` foi lido no container `cberino-chat-chat-cberino-1`, em execução. Seus hashes implantados são: limitador `86f1655762a69d0ea7613e45631631e02b75f12dff51970a239f01fe72c3788a`, `app.js` `ec17a8fa91ad9d11c0a030cd58bed0ff5bb9cf1f0d6d28d712371284a255639b` e `chatService.js` `3947df98aec8627a248ee5667d5e355001a011999df95a50736b8e3eb5c4e297`. `app.js` instancia o limitador com padrões de **50 por IP em 60 minutos móveis, 500 por dia UTC e 2 simultâneas**. O HTTP 429 da Q23 é consistente com o limite por IP após 50 respostas HTTP 200; isso não prova que não houve tráfego de outros usuários.

## Artefatos e garantias

- `16-manifesto-registros-iniciais.json`: hashes SHA-256 dos 51 registros brutos, sem seus conteúdos.
- `17-plano-lotes-retomada.csv`: ordem congelada dos 129 IDs restantes, com rodada, posição e semente.
- `18-executor-retomada.py`: executor independente, simulação padrão, seleção por prefixo registrado, resultados exclusivos e manifesto por lote. Preserva R6, C, S, resposta, HTTP, custo, tokens, latência, versão e erros no esquema do protocolo original. Para HTTP 429, R6/C/S e n8n são `NA`, e a falha operacional é registrada sem retry.
- `19-procedimento-retomada.md`: política dinâmica de capacidade, autorizações por lote, orçamento e operação.
- `tests/test_retomada.py`: integridade dos 51, exclusão de Q23, 129 envios simulados com POST substituído, sessões novas, parada por 429 e bloqueio de intenção sem resultado.

A simulação completa selecionou 129 IDs únicos, sem nenhum dos 51 anteriores. Os 17 testes locais passaram; o teste dos 129 envios usa apenas uma função POST simulada e arquivos temporários. **Nenhuma consulta de negócio nem chamada RAGAS foi feita nesta revisão.** Perguntas, gabaritos, sementes, plano original e código operacional ficaram intactos.

## Limitação de capacidade e decisão

O limitador mantém seus contadores em memória e não oferece leitura. Os logs do aplicativo não registram IP nem rota; os logs de acesso do Nginx não são legíveis pelo usuário operacional atual. A rota de catálogo também passa pelo RAG 03 e aparece nas execuções históricas. O n8n implantado salva execuções de sucesso e erro; o volume atual está abaixo do limite de poda e o workflow não desativa essa retenção. Assim, `22-atestado-capacidade.py` pode produzir uma prova local a partir das execuções RAG 03, dos erros HTTP 5xx do chat, de uma conferência com `chat_turns` e de duas vagas para requisições em andamento. No exame somente leitura feito em 16/11/2026, havia zero execuções RAG 03 e zero erros 5xx do chat na última hora e no dia UTC; esses números expiram e devem ser medidos novamente antes do lote. O executor reconta as fontes antes de cada tentativa, reserva outras duas vagas para consultas ainda em andamento após o atestado e para se o histórico n8n regredir ou sua configuração mudar. Isso pode encerrar um lote antes de 40. Sem atestado recente e íntegro, bloqueia antes de qualquer POST. Concorrência posterior ainda pode produzir 429; nesse caso salva a falha e encerra o lote.

O proprietário autorizou **US$ 0,15 adicionais no conjunto da retomada**. O teto de **US$ 0,05 para o primeiro lote** e os 40 IDs exatos ainda dependem de autorização específica por lote, conforme o procedimento. A coleta parcial consumiu US$ 0,02552435 estimados. A retomada está **preparada para autorização do primeiro lote**, condicionada a um atestado de capacidade novo imediatamente antes da execução. A autorização financeira geral não inicia automaticamente um lote nem a avaliação RAGAS.

# Procedimento de retomada das 129 tentativas

## Estado congelado

O plano original tem 180 `attempt_id`. Os 51 JSON de `resultados/tentativas/` constituem o prefixo efetivamente enviado, inclusive `R1-Q23` (HTTP 429). `16-manifesto-registros-iniciais.json` fixa o SHA-256 de cada arquivo; o novo executor recusa qualquer alteração, ausência ou acréscimo nesse conjunto. A falha de Q23 permanece como resultado operacional e não será repetida. O executor antigo continua intacto e não deve ser usado para retomar, pois ele exige resultados vazios.

`17-plano-lotes-retomada.csv` enumera os 129 IDs restantes na ordem congelada. Se todos os lotes completarem, os tamanhos serão **40, 40, 40 e 9**. Cada execução do novo `18-executor-retomada.py` toma os próximos até 40 IDs ainda sem registro; se um lote parar antes, um novo lote começa pelo próximo ID não enviado. Lotes interrompidos podem aumentar o número final de lotes. Não há retomada automática nem repetição de tentativa com HTTP 429, timeout ou outro erro registrado.

## Limites implantados e verificação de capacidade

O `previewLimiter.js` lido dentro do container em execução usa os padrões `perIpLimit=50`, `perIpWindowMs=60*60*1000`, `dailyLimit=500` e `concurrentLimit=2`. O dia é calculado por epoch UTC (`Math.floor(now/(24*60*60*1000))`). As tentativas aceitas são somadas antes da operação, inclusive se ela falhar. `CHAT_RATE_LIMIT`, `CHAT_DAILY_LIMIT` e `CHAT_BUSY` retornam HTTP 429 antes da operação. `app.js` instancia o limitador sem opções adicionais. Para IP, usa `x-real-ip` válido ou o endereço da conexão. O novo executor usa apenas o endpoint local normal `/api/chat`, sem cabeçalho de IP, mudança de IP ou acesso direto ao webhook RAG 03.

Os contadores reais do limitador ficam na memória do processo e não têm endpoint de leitura. Os logs do aplicativo não trazem IP nem rota; os logs de acesso do Nginx exigem privilégio que o usuário operacional atual não possui. Por isso, **não basta esperar uma hora nem usar apenas os 51 registros próprios**. O gerador `22-atestado-capacidade.py` usa todas as execuções históricas do RAG 03 no n8n, erros HTTP 5xx do aplicativo e turnos do chat como conferência. Essa fonte cobre também catálogo e acessos locais ao endpoint normal: toda resposta HTTP 200 do chat em modo RAG vem do RAG 03, e falhas após admissão retornam HTTP 5xx. A configuração implantada salva execuções de sucesso e erro; o executor confere sua imagem, retenção, volume e continuidade. O atestado acrescenta duas vagas para requisições ainda em andamento. Sem atestado recente, o executor bloqueia. Depois do atestado, ele reconta execuções n8n, turnos e erros 5xx antes de cada envio e reserva mais duas vagas para consultas admitidas depois do atestado que ainda não tenham registro. Tentativas locais anteriores só permitem prosseguir se a execução n8n correspondente já estiver observável. As reservas são de 10 vagas por IP e 20 por dia: só envia se o limite superior projetado, incluindo a próxima tentativa, não exceder 40 na janela e 480 no dia. Um lote autorizado para até 40 IDs pode terminar antes por essas reservas. Concorrência de outros usuários ainda pode gerar 429; nesse caso a falha é salva e o lote para.

O atestado de capacidade deve ficar **fora da pasta versionada** e conter:

```json
{
  "attested": true,
  "batch_number": 1,
  "attempt_ids": ["IDs exatos exibidos pela simulação do lote"],
  "owner": "identificação real do responsável",
  "as_of_utc": "horário UTC real, no máximo 2 minutos antes da execução",
  "global_recent_accepted_upper_bound": "PREENCHER_COM_INTEIRO_MEDIDO",
  "global_utc_day_accepted_upper_bound": "PREENCHER_COM_INTEIRO_MEDIDO",
  "evidence_method": "método e fontes somente leitura que comprovam os limites superiores"
}
```

Os marcadores acima **não são valores medidos**. Para gerar o arquivo local a partir dos registros históricos implantados, imediatamente antes de um lote autorizado, executar:

```bash
python3 22-atestado-capacidade.py --output /home/portal/capacidade-lote-N.json --batch-size 40
```

O gerador recusa sobrescrever arquivos e não faz POST ao chatbot. O arquivo deve ficar fora do GitHub e ter até dois minutos quando o executor iniciar. Não executar se os logs estiverem incompletos, a retenção n8n tiver mudado ou as fontes divergirem. O arquivo de capacidade não é autorização de consultas.

## Nova autorização específica por lote

A autorização dos 180 experimentos e o teto original não autorizam automaticamente a retomada. Antes de cada lote, obter aprovação explícita do proprietário para a lista exata de IDs da simulação e para os dois tetos. O arquivo local de autorização deve ficar fora do pacote e do ZIP, ser novo para cada lote e conter:

```json
{
  "authorized": true,
  "approval_phrase": "AUTORIZO O LOTE DE RETOMADA DA AVALIACAO DEFINITIVA CBERINO",
  "experiment_id": "CBERINO-DEFINITIVO-180-V1-RETOMADA",
  "batch_number": 1,
  "attempt_ids": ["IDs exatos exibidos pela simulação do lote"],
  "source_sha256": "7301a3d6c0e05c8a06f37f1b0229c5677a5ff09f438ce963c04f55c1deef3018",
  "plan_sha256": "90b3122f3d797fa2521cd4ba1ae19f072b595f6f9581d4bdfe54899c8942611f",
  "initial_manifest_sha256": "e2e0fe8f5ebed58d77136a0fcd7b23eca2e9d1be1afe59c0c5511f3668b18e87",
  "owner": "identificação real do proprietário",
  "approved_at_utc": "horário UTC real do aceite",
  "max_batch_cost_usd": 0.05,
  "max_continuation_cost_usd": 0.15
}
```

Não preencher os campos de proprietário, horário ou capacidade por suposição. A autorização deve ter no máximo 24 horas e não pode ser reutilizada. Os valores financeiros ilustram a **proposta**, não uma aprovação já concedida. A coleta parcial consumiu US$ 0,02552435 estimados; propor US$ 0,15 adicionais limita o acumulado estimado a US$ 0,17552435, com folga de US$ 0,12447565 sob o teto anterior de US$ 0,30. O executor também usa diferenças dos contadores globais como limite conservador por lote e desde o primeiro lote; gastos de outros usuários podem interromper antes. O teto é verificado entre chamadas e não limita uma cobrança já iniciada.

## Comandos e verificações

Preparação sem consultas:

```bash
cd /home/portal/avaliacao-definitiva-cberino
python3 18-executor-retomada.py --simulate-all
python3 -m unittest discover -s tests -v
```

Antes **de cada** lote, conferir: hashes dos 51 originais e do plano; ausência de intenção sem resultado; IDs seguintes e tamanho do lote; saúde do chat; imagem e código implantado do limitador, `app.js` e `chatService.js`; versões e assinaturas dos workflows, parâmetros e embeddings elegíveis; contadores de custo; atestado novo da capacidade de todos os usuários para janela e dia UTC; autorização nova para os mesmos IDs e tetos. O script refaz essas verificações antes de cada envio. Um atraso mínimo de 5 segundos separa tentativas, mas não substitui a verificação dinâmica do limite.

Somente **após** as duas autorizações externas reais e verificações aprovadas, o comando para um lote é:

```bash
python3 18-executor-retomada.py \
  --execute-batch \
  --authorization-file /CAMINHO_LOCAL_EXTERNO/autorizacao-lote-N.json \
  --capacity-file /CAMINHO_LOCAL_EXTERNO/capacidade-lote-N.json \
  --batch-size 40 \
  --max-batch-cost-usd 0.05 \
  --max-continuation-cost-usd 0.15 \
  --interval-seconds 5
```

O script registra um arquivo de intenção **antes** de cada POST, um JSON de resultado exclusivo após o POST e um manifesto em `resultados/retomada/lotes/` com horários, IDs enviados, restantes, custo observado e motivo de parada. O manifesto separa `planned_count`, `sent_count`, `http_200_count`, `end_to_end_observable_count` (HTTP 200 com rota observada) e `rag_evidence_observable_count` (rota RAG com R6 observado). Essas contagens não representam notas humanas nem métricas de gold aprovadas. Não sobrescreve resultados. Se uma queda ocorrer entre intenção e resultado, a próxima execução bloqueia e exige conciliação manual; não se deve repetir o ID por suposição. Depois de cada lote, revisar o manifesto e simular novamente; obter novo atestado e nova autorização para os IDs seguintes. Nunca usar uma agenda fixa para dispensar a checagem de capacidade.

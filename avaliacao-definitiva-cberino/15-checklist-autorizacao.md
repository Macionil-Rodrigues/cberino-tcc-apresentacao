# Portas para autorização definitiva

- [x] Curadoria copiada sem alterar texto ou gabarito; SHA verificado.
- [x] Plano determinístico de 180 linhas, três rodadas e 60 perguntas por rodada.
- [x] Executor bloqueado por padrão, sem POST na simulação.
- [x] Testes locais de autorização, sessões únicas, catálogo, observabilidade, timeout, gravação, métricas e estatística.
- [ ] Arbitragem documentada do gold parcial/provisório, sobretudo Q35 e questões visuais, ou decisão explícita de manter métricas como `NA`.
- [ ] Aprovar rubrica, pessoa avaliadora, eventual segundo revisor e método de desempate; não alegar revisão dupla inexistente.
- [ ] Conferir serviços, versões ativas, assinaturas executadas, imagem e conjunto elegível imediatamente antes de executar.
- [ ] Aprovar formalmente apenas os 180 envios e um teto financeiro próprio. Proposta atual US$ 0,30, ainda não autorizada.
- [ ] Registrar autorização local fora deste pacote com `authorized=true`, frase exata `AUTORIZO OS 180 EXPERIMENTOS DEFINITIVOS DO CBERINO`, `experiment_id=CBERINO-DEFINITIVO-180-V1`, `question_ids` Q01…Q60, `repetitions=3`, hashes da curadoria e do plano, `owner`, `approved_at_utc` e `max_cost_usd` igual ao argumento. Identidade e horário devem ser reais.
- [ ] Revisar tratamento de segurança e garantir pasta `resultados/` vazia antes da primeira tentativa.
- [ ] RAGAS: fixar versão instalada, juiz, temperatura, prompts, orçamento e autorização separados; executar somente depois dos 180 resultados e da verificação dos contextos.

Com autorização posterior, o comando seria `python3 04-executor-experimentos.py --execute --authorization-file /caminho/fora/do/pacote/autorizacao.json --max-cost-usd 0.30 --interval-seconds 5`. Esta página não autoriza seu uso. Não reutilizar as autorizações do piloto.

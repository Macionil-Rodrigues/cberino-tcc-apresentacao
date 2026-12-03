# Pendências restantes e condição de encerramento

**Não há pendência de aprovação da curadoria nem exigência de segundo avaliador.** O proprietário aprovou gabaritos e rótulos `G` existentes; Recall@6, Precision@6 e Hit@6 estão consolidados para os 131 casos aplicáveis. As oito questões sem gold completo permanecem `NA` por condição da evidência, não por espera de uma autorização genérica.

| Objetivo de publicação | Trabalho ainda necessário | É requisito para apresentar recuperação? |
|---|---|---|
| Declarar porcentagem factual **humana definitiva** | Revisar as 155 propostas, 18 abstenções e sete falhas no instrumento; registrar avaliador/data e divergências | Não |
| Declarar fidelidade semântica **definitiva** das 285 citações | Resolver 124 `NA` e conferir as 161 propostas contra alegações e PDFs, especialmente 21 fontes de outro livro | Não |
| Publicar pontuações RAGAS | A autorização de um piloto até US$ 0,50 já foi concedida; falta disponibilizar `OPENAI_API_KEY` no ambiente e aplicar o teto no projeto do provedor. Depois, validar o modelo e as saídas de uma entrada | Não; etapa opcional e separada |
| Comparar experimentalmente Qwen3/Lumi-4B ou outro framework | Implementar condição controlada no mesmo corpus, medir GPU, latência, qualidade e custo | Não; a comparação atual é documental |
| Estimar custo total de propriedade | Levantar preço da VPS, indexação, suporte, GPU e energia real | Não para relatar custo API medido; sim para conclusão econômica total |

Para entrega do TCC com os dados atuais, rotular explicitamente as notas factuais/citações como **propostas automáticas assistidas por IA** e seus percentuais como condicionais ao subconjunto avaliado. Não descrever `NA` como zero nem alegar acordo interavaliador. Q35 usa 24.951 km² como gabarito aprovado, com divergência narrativa registrada; não é preciso aguardar nova confirmação para os cálculos válidos das demais questões.

O ZIP desta etapa é um artefato local sanitizado. O proprietário autorizou a publicação no GitHub após revisão; os 40 arquivos da lista positiva serão publicados em `docs/consolidacao-final-tcc-cberino-2026-11/`. A autorização do piloto RAGAS é específica para uma entrada e US$ 0,50; não cobre o lote completo.

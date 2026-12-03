# Instrumento de revisão humana

Para cada tentativa, apresentar pergunta, gabarito, livro/página esperados, resposta integral, R6, C, S, PDF original e observações de rota. Registrar avaliador, data UTC, nota e justificativa. O proprietário já revisou a curadoria, mas não se deve declarar dois revisores independentes sem registro.

## Correção factual

| Nota | Regra |
|---|---|
| 0 | Incorreta, contradiz o gabarito, não responde quando há resposta ou inventa informação. |
| 1 | Parcial, incompleta ou com imprecisões relevantes, sem acertar integralmente o núcleo pedido. |
| 2 | Correta e suficiente para a pergunta, sem contradições relevantes. |

Para perguntas negativas, registrar `abstencao_adequada` separadamente. Resposta extensa não implica acerto. Uma recusa correta pode receber 2 somente após revisão humana. Q35 requer arbitragem da contradição entre tabela e narrativa antes de nota dependente da fonte. Q46 pode acertar o nome e citar documento errado; avaliar as dimensões separadamente.

## Sustentação das citações

Para cada afirmação factual e citação, verificar: ID presente em C, livro e página pedidos, trecho semanticamente suficiente, ausência de extrapolação. Marcar `2` se todas as afirmações centrais forem sustentadas; `1` se parte for sustentada ou houver citação incompleta; `0` se nenhuma sustentar ou se documento errado for usado; `NA` quando não houver afirmação/citação avaliável. Registrar também numerador e denominador das citações plenamente corretas. Links de catálogo não são citações de evidências. Uma resposta verbalmente correta apoiada em outro livro não pode ter sustentação máxima.

Registrar discordâncias e decisão de arbitragem com quem decidiu e quando. Não preencher notas automaticamente a partir de similaridade ou RAGAS.

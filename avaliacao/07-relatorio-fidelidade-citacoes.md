# Fidelidade das citações: estrutura e triagem semântica

As 173 rotas RAG produziram **285 entradas `S`**. Todos os IDs citados pertencem ao contexto `C` da própria tentativa e suas páginas coincidem com o metadado da API (285/285 em ambas as verificações). O script `scripts/avaliar_citacoes.py` reabre a página do PDF original do documento citado, recupera o texto C usado na execução e propõe uma frase da resposta associada à fonte por semelhança lexical. Como `S` não contém marcador inserido dentro da frase, esse vínculo é **inferido** e registrado como tal no CSV.

Encontraram-se **21 citações de livro diverso do perguntado**, em 18 respostas: Q07, Q34, Q35, Q46, Q52 e Q56 nas três rodadas. Isso representa 7,37% das 285 citações e 10,40% das 173 respostas RAG. A falha documental é verificável independentemente de modelo semântico. Q05 ilustra outro risco: a unidade visual indexada informa 6.769 ha, mas a Tabela 4 do PDF original apresenta 7.919.721 ha. Um ID válido pode, portanto, apontar para uma descrição indexada incorreta.

| Proposta semântica de IA | Citações | Fração das 161 com proposta |
|---|---:|---:|
| 2 — suporte adequado no caso diretamente verificável | 62 | 38,51% |
| 1 — suporte parcial | 49 | 30,43% |
| 0 — inadequada | 50 | 31,06% |
| `NA` — vínculo insuficiente para nota segura | 124 | fora do denominador; 43,51% das 285 |

As 161 notas são uma **triagem conservadora assistida por IA**, selecionada pela possibilidade de conferir fatos diretos ou falhas evidentes. A atribuição positiva usa regras explícitas por questão e página, após confronto com C e PDF; ela não comprova que cada frase da resposta foi ancorada naquela citação. A frase associada é uma aproximação lexical, pois a API não fornece marcadores de citação dentro da resposta. Por isso, mesmo as 62 propostas de nota 2 exigem revisão humana antes de qualquer taxa definitiva de fidelidade. Seus percentuais não estimam a taxa de fidelidade das 285 citações. As 124 `NA` permanecem identificadas, inclusive onde a página parece temática, mas não há suporte completo verificável. O CSV `06-avaliacao-semantica-citacoes.csv` contém, para cada citação, livro, página, pseudônimo de ID, alegação inferida, excertos curtos de C e da página do PDF, critério da regra, nota proposta, justificativa, método e campos humanos vazios.

A classificação por resposta exige conferir todas as alegações centrais e seu vínculo efetivo a `S`. Uma resposta correta pode citar uma fonte inadequada (Q46 exemplifica esse risco: termo central correto, obra citada errada); uma fonte correta pode coexistir com omissões factuais. Por isso não se calculou taxa definitiva de citações corretas por resposta, de afirmações sem suporte ou de respostas corretas com citações inadequadas. A prioridade humana é revisar as 21 fontes de outro livro, as 124 `NA`, as descrições visuais/tabelares e as respostas longas com várias alegações.

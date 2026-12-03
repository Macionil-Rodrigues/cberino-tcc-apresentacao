# Relatório da curadoria das 60 questões do Cberino

**Data:** 14/11/2026. **Escopo:** seis livros da coleção, 60 perguntas, sem executar o chatbot.

## Resultado técnico

| Estado | Questões |
|---|---:|
| Fonte e índice conferidos (`VALIDADA`) | 52 |
| PDF conferido, detalhe visual ausente/errado no índice (`LACUNA_INDICE`) | 7 |
| Divergência entre narrativa e tabela (`DIVERGENCIA_FONTE`) | 1 |
| Total | 60 |

**Pendente de avaliação humana:** 60 de 60 questões. Nenhuma tem dois pareceres independentes registrados.

Distribuição mantida: 18 factuais, 12 de tabela, 12 visuais, 12 de associação e 6 sem resposta suficiente; 10 por livro. 41 redações foram ajustadas ou substituídas e constam em `04-alteracoes-perguntas.md`.

**Prontidão para execução:** ainda não. Faltam duas revisões humanas independentes dos 60 itens, decisão sobre Q35 e ajuste/aceite consciente de Q06, Q07, Q16, Q36, Q46, Q56 e Q57, cujos detalhes não são recuperados fielmente no índice visual atual. O arquivo de 180 execuções é apenas um modelo vazio.

O CSV de evidências usa `G` somente para suporte efetivo. Os sete itens com lacuna visual têm unidades `PARCIAL`/`APOIO`; Q35 tem `PROVISORIO`. Seus conjuntos gold definitivos ficam pendentes de correção ou adjudicação.

## Constatações

- Os seis PDFs locais tiveram hash e contagem de páginas confirmados; as seis ingestões estão completas e aprovadas no banco.
- As 12 perguntas de tabela foram ancoradas em tabelas/quadros efetivos. Tabelas inexistentes do rascunho foram substituídas.
- As 12 perguntas visuais foram examinadas nas imagens originais. Em sete delas, o PDF contém detalhe que o texto visual indexado não preserva ou codifica incorretamente.
- As 12 associações apontam a duas ou mais passagens/páginas distintas. As seis perguntas negativas foram verificadas nos seis PDFs e nas 2.927 unidades indexadas; as ocorrências de 2040 no Pampa não tratam de precipitação medida.
- O texto narrativo da Mata Atlântica diverge de sua Tabela 3 no cálculo da perda de vegetação. O texto narrativo do Pantanal diverge da Tabela 2 no percentual de crescimento agrícola. Essas discrepâncias não foram ocultadas.

## O que permanece vazio

Não houve chamadas ao chatbot, API ou webhooks; nenhuma latência, custo, avaliação de resposta ou métrica de recuperação foi medida. Não foram feitas mudanças em produção, no repositório Git ou no banco de dados. Não há aprovação humana registrada.

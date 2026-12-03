# Fontes e localização das evidências

## Corpus verificado

Os seis PDFs originais estão no arquivo local do processador RAG, sob `/opt/n8n/local-files/archive/<sha256>.pdf` no host (montado como `/files/archive/<sha256>.pdf` no contêiner). O SHA-256 foi conferido com `sha256sum`; as páginas foram conferidas com PyMuPDF. Metadados do banco consultados em 14/11/2026, 17:19 UTC, por `SELECT` em transação somente leitura. Todos os seis registros estavam `COMPLETED` e `APPROVED`, edição 1.

| Livro | SHA-256 | Páginas PDF | ingestion_run_id |
|---|---|---:|---|
| Amazônia | `e508be75830597a882d79fee81e1d0524c231f9ab68f9915349bb36c2201ed82` | 238 | `01a1377a-8026-741f-af63-f34fff2bba74` |
| Caatinga | `ad635a55220d924959fe4597fa71e2629e84e2cea2e6d48dcd6ca6227a0186e6` | 213 | `01a13799-dd04-771e-b7eb-fa28feed8f9c` |
| Cerrado | `29033ff0e1e0c3f846b438228ae7c2e61b94100963b8aeaeccd0923cec926511` | 255 | `01a13785-05b0-70a1-a9e6-b8edbf1f0268` |
| Mata Atlântica | `a0ec795dc6e2888177009e6eee069ee914871c063aa52ff1d18e54de38371d6c` | 227 | `01a13795-6e73-7561-a770-d03c92448376` |
| Pampa | `4b675729869275ef69fd3816fafd327e72305569279f254b6a0117a62f83d690` | 315 | `01a1378b-df42-701f-8478-a54dc511418f` |
| Pantanal | `0661b1b8efb93d169c499d240a6f4e55e72207be0154542cf01d252819e037f3` | 259 | `01a13790-2203-762f-85c8-2144d3ca5100` |

## Procedimento

1. Extrair texto por página dos PDFs em modo de leitura; abrir as páginas originais para verificar mapas, fotos e células de tabelas.
2. Associar cada página às unidades de `rag.evidence_units` do respectivo `ingestion_run_id` e conferir `rag.openai_embeddings.status = READY`.
3. Para tabelas, priorizar unidades `MIXED` de extração estrutural; para imagens, ler a imagem original e confrontar com a descrição visual indexada, que pode omitir ou errar detalhes.
4. Para associações, conferir páginas ou passagens distintas; para perguntas sem resposta, procurar 2040 nos seis PDFs e nas 2.927 unidades indexadas. No texto dos PDFs, 2040 aparece apenas no nome de arquivo de uma referência bibliográfica do Pampa, p. 312. O índice visual do Pampa, p. 169, também contém 2040 em uma figura de projeção de pegada ecológica. Nenhum dos casos informa precipitação medida.

Não foram copiados PDFs nem trechos longos. A tabela de correspondência completa entre perguntas, páginas e IDs está em `02-evidencias-gold.csv`.

No CSV de evidências, `G` identifica unidade lida que sustenta o gabarito; `APOIO` identifica legenda ou contexto insuficiente por si só; `PARCIAL` identifica descrição visual incompleta ou incorreta; `PROVISORIO` identifica a tabela de Q35 até a adjudicação da divergência interna. Assim, os itens com lacuna não foram apresentados como gold completo.

## Limitações localizadas

- Figuras com informação espacial ou cor ausente/errada no texto visual indexado: Q06, Q07, Q16, Q36, Q46, Q56 e Q57. Essas respostas estão no PDF, porém não são `gold` recuperável com fidelidade pelo índice atual.
- Mata Atlântica, p. 214–215: narrativa diz redução de 28.622 km²; células de 1985 e 2023 da Tabela 3 implicam 24.951 km². Q35 usa as células e precisa de decisão humana.
- Pantanal, p. 211: narrativa diz aumento superior a 410% na agricultura, enquanto 2.234 e 9.618 ha da Tabela 2 implicam aumento aproximado de 330,5%. Nenhuma questão usa essa porcentagem.
- Algumas unidades visuais automáticas de tabelas da Amazônia discordam das células estruturais. Q04, Q05 e Q09 usam apenas as tabelas estruturais verificadas no PDF.

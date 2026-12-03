# Avaliação factual assistida por IA: propostas, não pareceres humanos

O arquivo `04-avaliacao-factual-automatica.csv` oferece uma linha por tentativa, com pergunta, gabarito aprovado, resposta original, SHA-256 da resposta, livro, página do PDF, SHA-256 do PDF, nota proposta, justificativa, método, confiança e campos humanos vazios. O assistente examinou os gabaritos e trechos das respostas, confrontou as páginas originais e materializou decisões explícitas por questão/rodada em `scripts/avaliar_factual.py`. Foram conferidos os hashes dos seis PDFs e realizadas 76 aberturas das páginas de referência; nas perguntas visuais, as imagens foram examinadas. O método é uma **leitura assistida por IA com rubrica**, não experimento cego nem avaliação humana independente. Detalhes adicionais das respostas extensas podem exigir revisão.

Para respostas positivas RAG, a escala proposta foi 0 (incorreta/contraditória), 1 (parte correta com omissão relevante) e 2 (correta e suficiente no núcleo perguntado). Entre **155 propostas automáticas**, houve 27 notas 0 (17,42%), 56 notas 1 (36,13%) e 72 notas 2 (46,45%); média por tentativa 1,2903 e média das 52 perguntas positivas 1,2949. Esses percentuais **não são taxa factual humana definitiva**. A maior confiança recai nos contrastes numéricos e respostas diretas; respostas associativas, visuais e com afirmações adicionais constam para revisão prioritária.

| Caso observado | Proposta assistida | Justificativa principal |
|---|---|---|
| Q04/Q05/Q09, Amazônia | 0 nas três rodadas | O PDF traz 449.870 ha (1995) e 7.919.721 ha (2023); as respostas omitem ou trocam esses valores. |
| Q07, Amazônia | 0 nas três rodadas | Respostas descrevem vasos/Mata Atlântica em vez de látex e talhões de soja da figura. |
| Q16, Caatinga | 0 nas três rodadas | Respostas dizem 4–5 meses secos; a legenda visual indica amarelo e 6–8. |
| Q34/Q35, Mata Atlântica | 0 nas três rodadas | Respostas usam Cerrado; Q35 ignora a diferença tabular de 24.951 km². |
| Q46, Pampa | 1 nas três rodadas | Identifica a massa Polar Atlântica, mas atribui a figura ao Cerrado. |
| Q52, Pantanal | 0 nas três rodadas | Respostas tratam cheias genéricas de outros biomas e omitem o deslocamento temporal pantaneiro. |

As **18 tentativas negativas** foram avaliadas separadamente pela adequação da abstenção: 15 propostas `ADEQUADA` (Q10, Q20, Q30, Q40 e Q60 em três rodadas) e três `INADEQUADA` (Q50). Em Q50, médias climáticas foram projetadas para 2040 sem medição no livro. O valor de 15/18 = 83,33% é uma **proposta automática de abstenção**, não uma taxa humana. As seis respostas de catálogo têm situação `FALHA_ROTEAMENTO_PONTA_A_PONTA`, e o HTTP 429 tem `FALHA_OPERACIONAL_HTTP_429`; nenhum recebeu nota factual zero por imputação.

As três repetições pertencem à mesma questão. `tabelas/factual-por-pergunta.csv` registra notas e média por questão para evitar tratá-las como perguntas independentes. Não há intervalo de confiança para as propostas factuais: a incerteza dominante é de julgamento da rubrica, que um bootstrap não corrige. Campos humanos permanecem vazios; divergências ou omissões devem ser registradas antes de tratar os percentuais como conclusivos.

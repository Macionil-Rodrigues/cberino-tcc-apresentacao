# Manifesto da publicação da preparação de retomada

Base: commit `59b9675e6a1a09f7ee8fca290eaabafe017244d0`. Esta publicação prepara 129 tentativas; nenhuma consulta foi enviada nesta etapa.

Os 51 JSON originais, `resultados/baseline.json`, futuros resultados brutos da retomada, arquivos de autorização e atestado de capacidade ficam fora do GitHub e do ZIP. `resultados/manifesto-publicacao.md` pertence à publicação parcial anterior e seus hashes representam aquele commit.

Arquivos novos ou alterados nesta preparação (SHA-256):

| Arquivo | SHA-256 |
|---|---|
| `README.md` | `7c7ad87c81a06cde5241c8f7abf0663b127b9b03515b57e2338f925037a3a0e5` |
| `resultados/README.md` | `4829fe00c615aa5ab37a30125bba51d1e960f740b3838f8b26c4c481f9d8a901` |
| `16-manifesto-registros-iniciais.json` | `e2e0fe8f5ebed58d77136a0fcd7b23eca2e9d1be1afe59c0c5511f3668b18e87` |
| `17-plano-lotes-retomada.csv` | `95b3aa3b362b8bcb48a4af8366c059fd881912f28dd04a6fb5ff73d6333d2da7` |
| `18-executor-retomada.py` | `07be5a9c85f9a43e0a11faff435938e50ce56acbf1333e476d1ddff5691cba1d` |
| `19-procedimento-retomada.md` | `818852ed90071cd6f99beb033d1f451c0de7f315b2c4e4699c87a6f53f51500b` |
| `20-relatorio-prontidao-retomada.md` | `767d214c81620fa96c94d5ee5541e08ba34d5bc22c3bc11eb514b69b118ea2ab` |
| `resultados/retomada/README.md` | `927e88d898498daf358d065785de40035e21d16e52323ca88781be97c36e6a61` |
| `tests/test_retomada.py` | `ab18f4254933a4432e87b4b36f4c9fc7af8cd8d8e6742c2a0ee81fbc88e9fb04` |

## Correção posterior à preparação

O quadro acima fixa os arquivos da preparação publicada no commit `4d9325935cf28ef3c149a5e7b61468fe8b4612ca`. Esta correção conta também as tentativas enviadas pelo lote na projeção conservadora de capacidade, mesmo quando a rota não produz um turno no banco. Nenhuma consulta foi enviada nesta correção. Arquivos alterados e novos SHA-256:

| Arquivo | SHA-256 |
|---|---|
| `18-executor-retomada.py` | `6d6617265460cacc82955ee410085b6ecbf33092d12b30cf87f5a59251f915ad` |
| `19-procedimento-retomada.md` | `8bbbf48b14761ca2cfbe1a4f9fc02457af5d85659c709592d2d898bb4582ea65` |
| `20-relatorio-prontidao-retomada.md` | `5c1e301b19a8119e1cca564d63b7e81c32bedba3f2cf8efa0f6bac05f963090d` |
| `tests/test_retomada.py` | `daf9f179762421fe280d4ec94ab9c1345010d08dd1ef3e406f10d373d35130e1` |

## Atestado histórico de capacidade

Após o commit `204c05825bec50c2b6e7e2fa15544537fd91f938`, o executor passou a confrontar também as execuções salvas do RAG 03 no n8n. O gerador cria o atestado local fora do pacote. O atestado de teste e qualquer autorização ficam fora da publicação. Nenhuma pergunta foi enviada nesta alteração.

| Arquivo | SHA-256 |
|---|---|
| `README.md` | `a642a7b21ee23db9bcbe767e540f3af94a2e1f14c3888e139cd336a2e56e4d5b` |
| `18-executor-retomada.py` | `3507dd1e583b066ba2649119d661d8f17fb68ed3ecfb451ba17dc62db9ff4bdc` |
| `19-procedimento-retomada.md` | `92dca72c171e6b555e1276e5cba810322680cbf9e4dd015019e6ec8ee20c44f3` |
| `20-relatorio-prontidao-retomada.md` | `4a322bc2c4d943a49e418190d8f3e1007d1e81b63cc2057641814cd4383ed274` |
| `22-atestado-capacidade.py` | `5d8d916484c1b1c88f3f7681be6abdcb4aaa76bee30caaf528da1932c0e73a50` |
| `tests/test_retomada.py` | `916acf861470a0c1f2be02e614a9c3f7369870161548749d5680a81ec3f3bc3e` |

## Reserva para requisições em andamento

Antes do lote 1, o cálculo passou a reservar duas vagas também depois do atestado, para requisições de outros usuários ainda sem registro. Tentativas anteriores do próprio lote já constam nas execuções n8n exigidas pelo observador. A simulação e os testes locais foram repetidos sem consultas.

| Arquivo | SHA-256 |
|---|---|
| `18-executor-retomada.py` | `58846991f10bf223b19f6f265a07ef170ee344b4aaff7fee449626a5b3fdeceb` |
| `19-procedimento-retomada.md` | `c7ee9ae9600ac26b797f6dc4464303120847c01e72b24334b1a7bef844631435` |
| `20-relatorio-prontidao-retomada.md` | `fc3020b8da346072774dfc4fc89eed9e55e5fcb26d0e1a1e52c057162bab6b0a` |
| `tests/test_retomada.py` | `f7fd03129414ff142c80a3a95be774b6e0d6a4f9825de229f53c436e98415751` |

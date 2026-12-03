# Avaliação definitiva do Cberino

Pacote independente para 60 perguntas × 3 repetições. A preparação foi publicada no commit `da036bf08b3b6f305f72962d0a20e50ab112ea9a`. A execução inicial foi interrompida após 51 tentativas por HTTP 429 em Q23; consulte [o relatório parcial](resultados/relatorio-parcial.md). A retomada registrou os 129 IDs restantes em seis lotes. As 180 tentativas planejadas estão registradas, sem repetição. Consulte os relatórios dos [lotes 1](23-relatorio-lote-01.md), [2](24-relatorio-lote-02.md), [3 a 5](25-relatorio-lotes-03-a-05.md) e o [fechamento](27-relatorio-final-retomada.md).

O executor original `04-executor-experimentos.py` sem `--execute` apenas simula e não deve ser retomado sobre resultados existentes. O executor separado [18-executor-retomada.py](18-executor-retomada.py) seleciona exclusivamente os IDs ainda não enviados e também apenas simula por padrão. O [gerador de atestado](22-atestado-capacidade.py) mediu a capacidade compartilhada por registros históricos, sem enviar perguntas. Veja o [plano e procedimento](19-procedimento-retomada.md) e o [relatório de prontidão anterior aos lotes](20-relatorio-prontidao-retomada.md). Nenhuma consulta adicional está pendente no plano congelado.

Os JSON brutos das 51 tentativas iniciais permanecem locais em `resultados/tentativas/`, protegidos pelo [manifesto de hashes](16-manifesto-registros-iniciais.json). Os 129 JSON brutos novos permanecem locais em `resultados/retomada/tentativas/`. O pacote público contém os 51 registros individuais sanitizados iniciais em `resultados/respostas-parciais/` e os 129 da retomada em [resultados/respostas-retomada/](resultados/respostas-retomada/README.md), com perguntas, gabaritos e respostas integrais. IDs internos foram omitidos e os de evidência pseudonimizados. Nenhuma chamada ao juiz RAGAS foi feita.

```bash
python3 04-executor-experimentos.py
python3 18-executor-retomada.py --simulate-all
python3 -m unittest discover -s tests -v
```

`fixtures/pilot_observer.py` é uma cópia congelada do extrator histórico; seu hash é verificado pelo executor. A curadoria original e os registros do piloto não foram modificados.

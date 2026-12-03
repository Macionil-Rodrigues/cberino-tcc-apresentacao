#!/usr/bin/env python3
"""Tabela de custos com moedas e naturezas separadas; preços em 17/11/2026."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
observado_usd = 0.09131495
n = 180
dell_base_brl = 63997.00
energia_anual_brl = 0.30 * 24 * 365 * 0.90
rows = [
    ["Cberino API coleta", "MEDIDO", "USD", observado_usd, n, observado_usd/n*1000,
     "Contador compartilhado das 180 tentativas; por 1000 é extrapolação linear da parcela API", "2026-11-14/15", "avaliacao-definitiva-cberino/27-relatorio-final-retomada.md"],
    ["RAGAS gpt-4o-mini lote", "ESTIMADO", "USD", 0.2043, 155, 0.2043/155*1000,
     "0,74M entrada; 0,155M saída; 0,015M embeddings; modelo listado como depreciado em 17/11/2026", "2026-11-17", "https://developers.openai.com/api/docs/models/gpt-4o-mini"],
]
for volume in (100000, 1000000):
    rows.append([f"R570 piso de aquisição amortizado; {volume} consultas/ano", "ESTIMADO", "BRL", dell_base_brl,
                 volume, dell_base_brl/5/volume*1000, "Preço inicial anunciado, amortização 5 anos; sem GPU, equipe, manutenção e instalação", "2026-11-17",
                 "https://www.dell.com/pt-br/shop/cty/pdp/spd/poweredge-r570/pe_r570_18739"])
    rows.append([f"Energia hipotética; {volume} consultas/ano", "ESTIMADO", "BRL", energia_anual_brl,
                 volume, energia_anual_brl/volume*1000, "0,30 kW médios × 24 h × 365 dias × R$0,90/kWh; sem medição real", "2026-11-17", "HIPOTESE_PARAMETRICA"])
with (ROOT / "11-comparacao-custos.csv").open("w", newline="", encoding="utf-8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["cenario", "natureza", "moeda", "valor_base", "n_consultas_referencia", "valor_por_1000_na_mesma_moeda", "escopo_hipoteses", "data_referencia", "fonte"])
    writer.writerows(rows)
print(f"api_1000_usd={observado_usd/n*1000:.7f}; energia_anual_brl={energia_anual_brl:.2f}")

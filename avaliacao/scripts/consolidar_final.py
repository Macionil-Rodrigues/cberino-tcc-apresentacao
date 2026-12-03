#!/usr/bin/env python3
"""Consolida métricas existentes sob a decisão explícita de aceitar o gold G."""
from __future__ import annotations

import csv
import json
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "avaliacao-cientifica-cberino-2026-11"


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def figure(group, title, outfile):
    width, left, top, plot_width, row_height = 920, 205, 74, 580, 49
    height = top + row_height * len(group) + 52
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="20" y="29" font-family="Arial,sans-serif" font-size="19" font-weight="bold">{escape(title)}</text>',
             '<text x="20" y="49" font-family="Arial,sans-serif" font-size="12" fill="#555">Somente tentativas RAG com gold G aprovado e calculável</text>']
    for tick in range(0, 101, 20):
        x = left + plot_width * tick / 100
        parts.append(f'<line x1="{x}" y1="{top-10}" x2="{x}" y2="{top+row_height*len(group)}" stroke="#ddd"/>')
        parts.append(f'<text x="{x}" y="{top+row_height*len(group)+18}" text-anchor="middle" font-family="Arial,sans-serif" font-size="11">{tick}%</text>')
    for i, (label, values) in enumerate(group.items()):
        y = top + i * row_height
        recall = values["recall"]
        parts.append(f'<text x="{left-12}" y="{y+22}" text-anchor="end" font-family="Arial,sans-serif" font-size="13">{escape(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y+5}" width="{plot_width*recall:.1f}" height="24" fill="#205f99"/>')
        parts.append(f'<text x="{left+plot_width*recall+8:.1f}" y="{y+22}" font-family="Arial,sans-serif" font-size="12">{recall*100:.1f}% (n={values["n"]})</text>')
    parts.append(f'<text x="20" y="{height-12}" font-family="Arial,sans-serif" font-size="11" fill="#555">Fonte: coleta definitiva do Cberino; médias descritivas por tentativa.</text>')
    parts.append('</svg>')
    outfile.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    with (SOURCE / "03-recall-precision-hit-at6.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["attempt_id"] for r in rows}) == 180
    for row in rows:
        if row["situacao"].startswith("CALCULADO_G_CURADORIA"):
            row["situacao"] = "CALCULADO_G_APROVADO_PELO_PROPRIETARIO"
        elif row["situacao"] == "NA_ADJUDICACAO_GOLD":
            row["situacao"] = "NA_SEM_GOLD_COMPLETO"
    counts = Counter(r["situacao"] for r in rows)
    assert counts == {"CALCULADO_G_APROVADO_PELO_PROPRIETARIO": 131, "NA_SEM_GOLD_COMPLETO": 24,
                      "NA_GOLD_VAZIO_ABSTENCAO": 18, "NA_SEM_RAG": 7}
    write_rows(ROOT / "02-recall-precision-final.csv", rows)
    summary = json.loads((SOURCE / "tabelas/resumo-calculado.json").read_text(encoding="utf-8"))
    summary["gold_status"] = "G_APROVADO_PELO_PROPRIETARIO_PARCIAL_APOIO_PROVISORIO_NAO_PROMOVIDOS"
    summary["counts_status"] = dict(counts)
    (ROOT / "tabelas/resumo-final.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "tabelas/recuperacao-por-pergunta.csv").write_bytes((SOURCE / "tabelas/recuperacao-por-pergunta.csv").read_bytes())
    for field, target in (("retrieval_by_book", "recuperacao-por-livro.csv"),
                          ("retrieval_by_category", "recuperacao-por-categoria.csv"),
                          ("retrieval_by_round", "recuperacao-por-rodada.csv")):
        records = [{"grupo": name, "n_tentativas": v["n"], "recall_at_6": v["recall"],
                    "precision_at_6": v["precision"], "hit_at_6": v["hit"]} for name, v in summary[field].items()]
        write_rows(ROOT / "tabelas" / target, records)
    figure(summary["retrieval_by_book"], "Recall@6 por livro", ROOT / "figuras/recall-por-livro.svg")
    figure(summary["retrieval_by_category"], "Recall@6 por categoria", ROOT / "figuras/recall-por-categoria.svg")
    print(json.dumps({"tentativas": len(rows), "status": dict(counts)}, ensure_ascii=False))


if __name__ == "__main__": main()

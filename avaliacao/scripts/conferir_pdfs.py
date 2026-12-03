#!/usr/bin/env python3
"""Confere hashes e páginas dos seis PDFs originais, em modo somente leitura."""
from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent
CUR = BASE / "curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv"
PDFS = {
    "Amazônia": "e508be75830597a882d79fee81e1d0524c231f9ab68f9915349bb36c2201ed82",
    "Caatinga": "ad635a55220d924959fe4597fa71e2629e84e2cea2e6d48dcd6ca6227a0186e6",
    "Cerrado": "29033ff0e1e0c3f846b438228ae7c2e61b94100963b8aeaeccd0923cec926511",
    "Mata Atlântica": "a0ec795dc6e2888177009e6eee069ee914871c063aa52ff1d18e54de38371d6c",
    "Pampa": "4b675729869275ef69fd3816fafd327e72305569279f254b6a0117a62f83d690",
    "Pantanal": "0661b1b8efb93d169c499d240a6f4e55e72207be0154542cf01d252819e037f3",
}


def main() -> None:
    with CUR.open(newline="", encoding="utf-8-sig") as stream:
        questions = list(csv.DictReader(stream))
    assert len(questions) == 60
    docs = {}
    for book, expected in PDFS.items():
        path = Path("/opt/n8n/local-files/archive") / f"{expected}.pdf"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, book
        docs[book] = fitz.open(path)
    records = []
    for q in questions:
        pages = [int(x) for x in re.findall(r"\d+", q["pagina_pdf"])]
        doc = docs[q["livro"]]
        assert all(1 <= p <= len(doc) for p in pages), q["id"]
        text = "\n".join(doc[p - 1].get_text() for p in pages)
        records.append({
            "question_id": q["id"], "livro": q["livro"], "categoria": q["categoria"],
            "paginas_pdf": q["pagina_pdf"], "pdf_sha256": PDFS[q["livro"]],
            "paginas_abertas": len(pages), "texto_extraido_caracteres": len(text),
            "texto_paginas_sha256": hashlib.sha256(text.encode()).hexdigest() if pages else "NA",
            "situacao": "PAGINAS_ORIGINAIS_CONFERIDAS" if pages else "NEGATIVA_SEM_PAGINA_UNICA",
        })
    out = ROOT / "tabelas/conferencia-paginas-pdf.csv"
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader(); writer.writerows(records)
    for doc in docs.values(): doc.close()
    print(f"{len(records)} questões; {sum(r['paginas_abertas'] for r in records)} páginas de referência abertas; seis hashes conferidos")


if __name__ == "__main__": main()

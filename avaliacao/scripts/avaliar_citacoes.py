#!/usr/bin/env python3
"""Triagem semântica conservadora de S contra C e PDF; resultados são propostas de IA."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import fitz
from conferir_pdfs import PDFS

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent
RAW = BASE / "avaliacao-definitiva-cberino/resultados"
CONTEXTS = BASE / "avaliacao-cientifica-cberino-2026-11/.private/contextos-c.json"
CUR = BASE / "curadoria-60-perguntas-cberino/01-perguntas-gabaritos-validados.csv"

# Uma nota só é proposta quando a relação central é verificável por leitura do
# trecho C e da página do PDF. Casos restantes ficam NA, mesmo com IDs válidos.
ZERO_QUESTIONS = {4, 5, 8, 9, 16, 50}
DIRECT = {
    1: {23}, 2: {70}, 3: {91}, 14: {119}, 15: {131}, 19: {156},
    23: {101}, 24: {82}, 25: {152}, 26: {170}, 27: {35}, 37: {60},
    41: {24}, 42: {92}, 43: {121}, 44: {214}, 45: {291}, 49: {94},
    53: {26}, 54: {162}, 55: {208},
}
PARTIAL = {
    3: {94}, 6: {72}, 17: {24}, 19: {166}, 23: {30}, 25: {161},
    36: {203}, 41: {23}, 42: {104}, 47: {65}, 49: {97, 100},
    57: {164}, 58: {29, 47, 153},
    59: {121, 205, 211},
}
VISUAL_VERIFIED = {6, 7, 16, 17, 26, 27, 35, 36, 37, 46, 47, 56, 57}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", re.sub(r"(?<=\w)-\s+(?=\w)", "", text)).strip()


def tokens(text):
    return {x for x in re.findall(r"[a-z0-9]+", normalize(text)) if len(x) >= 4}


def select_claim(answer, context):
    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", answer) if x.strip()]
    if not sentences: return ""
    ctx = tokens(context)
    return max(sentences, key=lambda x: (len(tokens(x) & ctx) / max(1, len(tokens(x))), len(tokens(x) & ctx)))


def excerpt(text, query, limit=155):
    clean = re.sub(r"\s+", " ", re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)).strip()
    if len(clean) <= limit: return clean
    keys = sorted(tokens(query), key=len, reverse=True)
    positions = [m.start() for key in keys[:8] if (m := re.search(re.escape(key), normalize(clean)))]
    start = max(0, min(positions) - 25) if positions else 0
    return clean[start:start + limit]


def public_id(value): return "EVH" + hashlib.sha256(value.encode()).hexdigest()[:12].upper()


def main():
    contexts = json.loads(CONTEXTS.read_text(encoding="utf-8"))
    with CUR.open(newline="", encoding="utf-8-sig") as stream:
        questions = {r["id"]: r for r in csv.DictReader(stream)}
    docs = {name: fitz.open(Path("/opt/n8n/local-files/archive") / f"{sha}.pdf") for name, sha in PDFS.items()}
    paths = sorted((RAW / "tentativas").glob("*.json")) + sorted((RAW / "retomada/tentativas").glob("*.json"))
    out = []
    for path in paths:
        d = json.loads(path.read_text(encoding="utf-8"))
        if d["route"] != "RAG_COM_EVIDENCIA": continue
        qid = d["question_id"]; q = int(qid[1:]); expected = questions[qid]["livro"]
        c_ids = {x["evidence_id"] for x in d["c"]}
        api = {x["evidenceId"]: x for x in d["sources_api"]}
        for s in d["s"]:
            sid = s["evidence_id"]; meta = api[sid]; title = meta["title"]
            book = next((name for name in PDFS if name.casefold() in title.casefold()), "NA")
            page = s["pdf_page"]
            assert sid in c_ids and sid in contexts and book in docs
            assert page == meta["pdfPage"] and 1 <= page <= len(docs[book])
            context = contexts[sid]
            pdf_text = docs[book][page - 1].get_text()
            claim = select_claim(d["answer"], context)
            if book != expected:
                score, criterion, reason = "0", "LIVRO_DIVERGENTE", "Documento de outro bioma; a página não fundamenta a resposta específica à obra perguntada."
            elif q in ZERO_QUESTIONS:
                score, criterion, reason = "0", "DIVERGENCIA_CENTRAL_DA_QUESTAO", "A passagem não fundamenta a afirmação central exigida; há dado, mecanismo ou período divergente do PDF/gabarito."
            elif page in DIRECT.get(q, set()):
                score, criterion, reason = "2", "PAGINA_FATO_CENTRAL_DIRETO", "Passagem C e página original conferidas para o fato central diretamente relacionado à pergunta."
            elif page in PARTIAL.get(q, set()):
                score, criterion, reason = "1", "PAGINA_SUPORTE_PARCIAL", "A passagem sustenta parte da resposta; não basta para todos os detalhes centrais do gabarito."
            else:
                score, criterion, reason = "NA", "VINCULO_NAO_RESOLVIDO", "Vínculo entre esta passagem e uma afirmação central não resolvido com segurança nesta triagem local."
            out.append({
                "attempt_id": d["attempt_id"], "question_id": qid, "livro_esperado": expected,
                "citacao_id": public_id(sid), "documento_citado": title, "pagina_citada": page,
                "id_em_contexto_c": "SIM", "pagina_igual_metadado_api": "SIM",
                "pdf_original_sha256": PDFS[book], "pdf_pagina_texto_sha256": hashlib.sha256(pdf_text.encode()).hexdigest(),
                "alegacao_associada_inferida": claim, "vinculo_alegacao_citacao": "INFERIDO_SEM_MARCADOR_INLINE",
                "trecho_contexto_c": excerpt(context, claim), "trecho_pdf_pagina": excerpt(pdf_text, claim, 120),
                "nota_semantica_proposta_ia": score, "criterio_triagem": criterion, "justificativa_ia": reason,
                "metodo": "TRIAGEM_IA_POR_QUESTAO_PAGINA_COM_C_E_PDF_SEM_ALINHAMENTO_INLINE",
                "confianca": "ALTA" if criterion == "LIVRO_DIVERGENTE" else "MEDIA" if score != "NA" else "NA",
                "pagina_referencia_visual_inspecionada": "SIM" if q in VISUAL_VERIFIED else "NAO_APLICAVEL",
                "revisao_humana_recomendada": "SIM",
                "nota_humana": "", "avaliador_humano": "", "data_avaliacao_humana": "",
            })
    for doc in docs.values(): doc.close()
    assert len(out) == 285
    with (ROOT / "06-avaliacao-semantica-citacoes.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0])); writer.writeheader(); writer.writerows(sorted(out, key=lambda r: (r["question_id"], r["attempt_id"], r["citacao_id"])))
    scores = Counter(r["nota_semantica_proposta_ia"] for r in out)
    summary = {"n_citacoes": len(out), "n_documento_outro_bioma": sum(r["documento_citado"].casefold().find(r["livro_esperado"].casefold()) < 0 for r in out),
               "notas_propostas_ia": dict(scores), "n_avaliaveis_propostos": len(out) - scores["NA"],
               "natureza": "TRIAGEM_SEMANTICA_AUTOMATICA_ASSISTIDA_NAO_HUMANA"}
    (ROOT / "tabelas/resumo-citacoes-propostas.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__": main()

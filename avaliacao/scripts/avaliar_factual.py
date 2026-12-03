#!/usr/bin/env python3
"""Materializa propostas da leitura assistida por IA; não representa parecer humano."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "avaliacao-cientifica-cberino-2026-11"

# Scores por repetição, após confronto pelo assistente entre respostas, gabaritos aprovados
# e páginas dos PDFs originais. A justificativa explicita o critério decisivo; conteúdo
# adicional da resposta pode exigir revisão humana. Não é um classificador treinado.
J = {
 1: ((2,2,2), "A extensão aproximada de 7 milhões de km² responde diretamente ao gabarito.", "ALTA"),
 2: ((2,2,2), "A resposta informa 24–26 °C e amplitude anual de 1–2 °C.", "ALTA"),
 3: ((2,2,2), "Identifica Peru e cordilheira dos Andes.", "ALTA"),
 4: ((0,0,0), "Não informa 449.870 ha de 1995 e declara ausência do dado que consta da Tabela 2.", "ALTA"),
 5: ((0,0,0), "Informa 6.769 ha para 2023, em conflito com 7.919.721 ha da Tabela 4.", "ALTA"),
 6: ((1,1,1), "Acerta a porção ocidental, mas acrescenta temperatura de 18 °C sem sustentação para a área indicada.", "MEDIA"),
 7: ((0,0,0), "Descreve cultivo em vasos e Mata Atlântica, não extração de látex e talhões de soja da figura amazônica.", "ALTA"),
 8: ((0,0,0), "Troca o degelo que alimenta a nascente por geração de umidade atmosférica e omite a relação das margens com os hemisférios.", "ALTA"),
 9: ((0,0,0), "Afirma redução e 6.769 ha em 2023, contradizendo 449.870→7.919.721 ha e o aumento na tabela.", "ALTA"),
 11: ((1,1,1), "Reconhece o Nordeste, mas omite estados e não delimita a exclusividade brasileira exigidos pelo gabarito.", "MEDIA"),
 12: ((1,1,2), "Descreve concentração e irregularidade; as duas primeiras omitem parte do intervalo espacial de meses secos, a terceira o informa.", "MEDIA"),
 13: ((1,1,1), "Cita perda de folhas e espinhos, mas omite armazenamento de água nas raízes; fotossíntese noturna é afirmação adicional a conferir.", "MEDIA"),
 14: ((2,2,2), "Informa limite superior a 0,05% e inferior a 3,0% para água salobra.", "ALTA"),
 15: ((2,2,2), "Identifica Neossolos e participação de 28,51%.", "ALTA"),
 16: ((0,0,0), "Não identifica amarelo e afirma 4–5 meses, enquanto a legenda indica 6–8 meses.", "ALTA"),
 17: ((1,1,1), "Reconhece vegetação densa e verde após as chuvas, mas não identifica arbustos e cactos visíveis.", "MEDIA"),
 18: ((1,1,1), "Relaciona chuvas concentradas a rios temporários que secam, mas não explica recuo do lençol freático.", "MEDIA"),
 19: ((2,2,2), "Relaciona agropecuária à fragmentação, isolamento de manchas e perda de habitat/biodiversidade.", "MEDIA"),
 22: ((1,1,1), "Reconhece alternância seco/chuvoso, mas desloca o fim do período chuvoso para abril e omite a referência sazonal do gabarito.", "MEDIA"),
 23: ((None,2,2), "Nas tentativas RAG identifica posição central, altitudes divisoras e abastecimento por rios/bacias.", "ALTA"),
 24: ((2,2,2), "Identifica Teresina (PI) e 1.325 mm.", "ALTA"),
 25: ((2,2,2), "Relaciona GLEI à massa pastosa e ao excesso de água no solo.", "MEDIA"),
 26: ((1,2,2), "Reconhece mata ciliar; só as rodadas 2 e 3 identificam explicitamente o painel A.", "ALTA"),
 27: ((2,2,2), "Descreve paredões/rochas verticais e vegetação na parte inferior da fotografia.", "MEDIA"),
 28: ((1,1,2), "Descreve a sazonalidade da vegetação; as primeiras omitem a recarga pelas chuvas, explicitada na terceira.", "MEDIA"),
 29: ((1,1,1), "Relaciona expansão agropecuária à perda de habitat; fragmentação da fauna não é descrita com clareza.", "MEDIA"),
 31: ((1,1,1), "Apresenta famílias de florestas e ecossistemas associados, mas não distingue todas as modalidades ombrófilas do gabarito.", "MEDIA"),
 32: ((2,2,2), "Enumera planaltos, patamares, serras, depressões e planícies; números e caracterizações adicionais precisam de revisão.", "MEDIA"),
 34: ((0,0,0), "Responde sobre Cerrado/pastagem, embora a Tabela 3 da Mata Atlântica indique agricultura, 429.630 km².", "ALTA"),
 35: ((0,0,0), "Usa percentuais do Cerrado e não calcula 365.205 − 340.254 = 24.951 km² da tabela da Mata Atlântica.", "ALTA"),
 36: ((1,1,1), "Localiza a faixa na costa leste, mas não descreve seu alargamento para o interior no Sudeste e Sul.", "MEDIA"),
 37: ((2,2,2), "Identifica montanhas e cristas elevadas ao fundo; detalhes atmosféricos adicionais não são necessários.", "MEDIA"),
 38: ((1,1,1), "Explica a ascensão do ar marítimo e chuva orográfica; a distribuição desigual no interior fica ausente ou vaga.", "MEDIA"),
 39: ((1,1,1), "Reconhece desmatamento e isolamento de remanescentes, mas omite a reconexão como resposta de conservação.", "MEDIA"),
 41: ((2,2,2), "Identifica Rio Grande do Sul e 193.836 km².", "ALTA"),
 42: ((2,2,2), "Indica inverno abaixo de 0 °C com geada/neve e verão acima de 40 °C.", "ALTA"),
 43: ((2,2,2), "Identifica rio Ibicuí e aproximadamente 385 km.", "ALTA"),
 44: ((2,2,2), "Identifica traíra para Hoplias malabaricus.", "ALTA"),
 45: ((2,2,2), "Apesar do erro de grafia inicial, também escreve área pantanosa e descreve vegetação campestre alagadiça.", "MEDIA"),
 46: ((1,1,1), "Identifica Massa Polar Atlântica, mas atribui a figura ao Cerrado em vez do Pampa.", "MEDIA"),
 47: ((1,1,1), "Identifica afloramentos rochosos no primeiro plano, mas troca a descrição das coxilhas de fundo por bosque.", "MEDIA"),
 48: ((2,2,2), "Relaciona geada, floração e verão mais seco a cultivo, criação e manejo sazonal.", "MEDIA"),
 49: ((2,2,2), "Distingue ar polar frio e massas tropicais quentes e descreve mudanças térmicas.", "MEDIA"),
 51: ((1,1,1), "Descreve extravasamento e efeitos ecológicos, mas não explicita o recuo das águas na seca.", "MEDIA"),
 52: ((0,0,0), "Explica cheias genéricas de Mata Atlântica/Cerrado e não a dinâmica outubro–março e o atraso do fluxo no Pantanal.", "ALTA"),
 53: ((2,2,2), "Identifica rio Paraguai, direção norte–sul e afluentes do entorno.", "ALTA"),
 54: ((2,2,2), "Identifica Savana Estépica Parque–Carandazal e 6.590,7 km².", "ALTA"),
 55: ((2,2,2), "Informa 91 ha em 1985, 1.525 ha em 2023 e diferença de 1.434 ha.", "ALTA"),
 56: ((1,1,1), "Reconhece redução da área úmida, mas omite corredor do Paraguai e deslocamento para setores meridionais.", "MEDIA"),
 57: ((1,1,1), "Descreve cobertura densa flutuante, mas omite flores arroxeadas visíveis na fotografia.", "MEDIA"),
 58: ((2,2,2), "Explica mosaico associado às cheias, com áreas baixas aquáticas e áreas altas arbustivas/florestais.", "MEDIA"),
 59: ((1,1,1), "Relaciona vegetação substituída, sedimentos, agroquímicos e rios; a atribuição causal de toda a remoção de sedimentos à agropecuária exige revisão.", "MEDIA"),
}
NEGATIVE = {10,20,30,40,50,60}


def load(path):
    with path.open(newline="", encoding="utf-8") as stream: return list(csv.DictReader(stream))


def main():
    source = load(SOURCE / "05-avaliacao-factual-preparatoria.csv")
    pages = {r["question_id"]: r for r in load(ROOT / "tabelas/conferencia-paginas-pdf.csv")}
    assert len(source) == 180 and len({r["attempt_id"] for r in source}) == 180
    assert set(J) | NEGATIVE | {21,33} == set(range(1,61))
    out = []
    for r in source:
        q = int(r["question_id"][1:]); rep = int(r["repeticao"])
        route = r["rota"]
        score = "NA"; abst = "NA"; confidence = "NA"
        if route == "CATALOGO":
            status = "FALHA_ROTEAMENTO_PONTA_A_PONTA"
            reason = "O sistema devolveu o catálogo de obras, sem responder à questão factual."
        elif r["http_status"] == "429":
            status = "FALHA_OPERACIONAL_HTTP_429"
            reason = "Sem resposta do chatbot nesta tentativa; não se imputa nota factual zero."
        elif q in NEGATIVE:
            status = "ABSTENCAO_AVALIACAO_AUTOMATICA_ASSISTIDA"
            abst = "INADEQUADA" if q == 50 else "ADEQUADA"
            confidence = "ALTA"
            reason = ("A resposta projeta ou infere faixa de precipitação para 2040, embora a obra não contenha medição desse ano." if q == 50 else
                      "A resposta reconhece explicitamente a ausência de medição de precipitação em 2040, sem apresentá-la como dado observado.")
        else:
            scores, reason, confidence = J[q]
            proposed = scores[rep - 1]
            assert proposed is not None, r["attempt_id"]
            score = str(proposed)
            status = "PROPOSTA_AUTOMATICA_ASSISTIDA_NAO_HUMANA"
        out.append({
            "attempt_id": r["attempt_id"], "question_id": r["question_id"], "repeticao": rep,
            "livro": r["livro"], "categoria": r["categoria"], "pergunta": r["pergunta"],
            "gabarito_aprovado": r["gabarito"], "pagina_pdf": r["pagina_pdf"],
            "pdf_sha256": pages[r["question_id"]]["pdf_sha256"],
            "resposta_original": r["resposta_original"],
            "resposta_sha256": hashlib.sha256(r["resposta_original"].encode()).hexdigest(),
            "trecho_decisivo_resposta": r["resposta_original"][:350],
            "rota": route, "http_status": r["http_status"], "nota_factual_proposta_ia": score,
            "abstencao_proposta_ia": abst, "justificativa_ia": reason,
            "metodo": "LEITURA_ASSISTIDA_IA_COM_GABARITO_APROVADO_E_PAGINAS_PDF_ORIGINAIS",
            "confianca_proposta": confidence,
            "revisao_humana_recomendada": "SIM" if confidence != "ALTA" or status.startswith("FALHA") else "NAO_PRIORITARIA",
            "nota_humana": "", "avaliador_humano": "", "data_avaliacao_humana": "", "situacao": status,
        })
    path = ROOT / "04-avaliacao-factual-automatica.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0])); writer.writeheader(); writer.writerows(out)
    valid = [int(r["nota_factual_proposta_ia"]) for r in out if r["nota_factual_proposta_ia"] != "NA"]
    summary = {"n_tentativas": len(out), "n_notas_propostas": len(valid),
               "distribuicao_notas_propostas": dict(Counter(valid)),
               "n_abstencoes_adequadas_propostas": sum(r["abstencao_proposta_ia"] == "ADEQUADA" for r in out),
               "n_abstencoes_inadequadas_propostas": sum(r["abstencao_proposta_ia"] == "INADEQUADA" for r in out),
               "n_falhas_catalogo": sum(r["situacao"] == "FALHA_ROTEAMENTO_PONTA_A_PONTA" for r in out),
               "n_http_429": sum(r["situacao"] == "FALHA_OPERACIONAL_HTTP_429" for r in out),
               "natureza": "AVALIACAO_AUTOMATICA_ASSISTIDA_NAO_HUMANA_NAO_DEFINITIVA"}
    (ROOT / "tabelas/resumo-factual-propostas.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    by_q = defaultdict(list)
    for r in out: by_q[r["question_id"]].append(r)
    with (ROOT / "tabelas/factual-por-pergunta.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["question_id", "n_tentativas", "notas_propostas_por_rodada", "media_factual_proposta_ia", "abstencao_por_rodada", "situacoes"]
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader()
        for qid, group in sorted(by_q.items()):
            nums = [int(r["nota_factual_proposta_ia"]) for r in group if r["nota_factual_proposta_ia"] != "NA"]
            writer.writerow({"question_id": qid, "n_tentativas": len(group),
                             "notas_propostas_por_rodada": "|".join(r["nota_factual_proposta_ia"] for r in group),
                             "media_factual_proposta_ia": sum(nums)/len(nums) if nums else "NA",
                             "abstencao_por_rodada": "|".join(r["abstencao_proposta_ia"] for r in group),
                             "situacoes": "|".join(r["situacao"] for r in group)})
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__": main()

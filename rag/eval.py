"""Évaluation du RAG sur data/eval/questions.jsonl.

    python -m rag.eval                 pipeline complet (appelle le modèle de langage)
    python -m rag.eval --recherche     recherche seule, sans modèle de langage (rapide)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def charger(chemin: Path = Path("data/eval/questions.jsonl")) -> list[dict]:
    return [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines() if ligne.strip()]


def bon_passage(q: dict, hits: list[dict]) -> bool:
    """Un passage retrouvé vient-il d'une source attendue et, si précisé, d'une section attendue ?"""
    for h in hits:
        if h["source"] in q["sources"] and (
            not q.get("sections") or any(h["section"].startswith(p) for p in q["sections"])
        ):
            return True
    return False


def evaluer_recherche(retriever, questions: list[dict], k: int = 4) -> dict:
    n_in = rappel = 0
    tops_in, tops_out, detail = [], [], []
    for q in questions:
        hits = [h.__dict__ for h in retriever.search(q["question"], k=k)]
        top = hits[0]["score"] if hits else 0.0
        if q["hors_corpus"]:
            tops_out.append(top)
            ok = None
        else:
            n_in += 1
            tops_in.append(top)
            ok = bon_passage(q, hits)
            rappel += ok
        detail.append({"q": q["question"][:58], "top": round(top, 2), "retrouve": ok,
                       "premier": hits[0]["section"][:34] if hits else ""})
    return {"rappel@k": round(rappel / max(n_in, 1), 2),
            "score_top_min_in": round(min(tops_in), 2), "score_top_max_out": round(max(tops_out), 2),
            "detail": detail}


def evaluer(rag, questions: list[dict], k: int = 4) -> dict:
    n_in = n_out = rappel = cit_ok = fid_ok = abst_ok = appels = rejetees = 0
    detail = []
    for q in questions:
        r = rag.ask(q["question"], k=k)
        a, hits = r["answer"], r["hits"]
        appels += r["llm_appele"]
        rejetees += r["citations_rejetees"]
        if q["hors_corpus"]:
            n_out += 1
            abst_ok += a["hors_corpus"]
        else:
            n_in += 1
            rappel += bon_passage(q, hits)
            cit_ok += any(c["source"] in q["sources"] for c in a["citations"])
            fid_ok += all(m.lower() in a["reponse"].lower() for m in q["mots_cles"])
        detail.append({"q": q["question"][:58], "attendu_hors": q["hors_corpus"], "obtenu_hors": a["hors_corpus"],
                       "citations": len(a["citations"]), "rejetees": r["citations_rejetees"],
                       "llm": r["llm_appele"]})
    return {"rappel@k": round(rappel / max(n_in, 1), 2),
            "exactitude_citations": round(cit_ok / max(n_in, 1), 2),
            "fidelite_mots_cles": round(fid_ok / max(n_in, 1), 2),
            "abstention_hors_corpus": round(abst_ok / max(n_out, 1), 2),
            "appels_llm": appels, "citations_rejetees": rejetees, "detail": detail}


def afficher(res: dict) -> None:
    for cle, val in res.items():
        if cle != "detail":
            print(f"{cle:26s} {val}")
    print()
    for ligne in res["detail"]:
        print("  ", ligne)


if __name__ == "__main__":
    qs = charger()
    if "--recherche" in sys.argv:
        from rag.retrieve import Retriever
        afficher(evaluer_recherche(Retriever(), qs))
    else:
        from rag.generate import RagPipeline
        afficher(evaluer(RagPipeline(), qs))

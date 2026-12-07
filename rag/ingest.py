"""Ingestion : lit data/corpus/*.md, découpe, encode, insère dans ChromaDB.

    python -m rag.ingest                 corpus par défaut (data/corpus)
    python -m rag.ingest --vider         efface l'index avant d'ingérer

Variable RAG_NETTOYER (défaut 1) : à 0, les commentaires HTML ne sont PAS retirés (exercice T8).
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from rag.chunking import decouper
from rag.index import Embedder, ajouter, get_collection

CORPUS_DIR = Path("data/corpus")
TP_DANS_NOM = re.compile(r"(TP\d+)", re.IGNORECASE)


def tp_depuis_nom(nom: str) -> str:
    m = TP_DANS_NOM.search(nom)
    return m.group(1).upper() if m else "AUTRE"


def nettoyer(texte: str) -> str:
    """Retire les commentaires HTML : invisibles pour le lecteur, lisibles par le modèle."""
    if os.getenv("RAG_NETTOYER", "1") != "1":
        return texte
    return re.sub(r"<!--.*?-->", "", texte, flags=re.DOTALL)


def ingerer(corpus_dir: Path = CORPUS_DIR, col=None, emb: Embedder | None = None) -> dict[str, dict]:
    emb = emb or Embedder()
    col = col if col is not None else get_collection()
    bilan: dict[str, dict] = {}
    for f in sorted(Path(corpus_dir).glob("*.md")):
        chunks = decouper(nettoyer(f.read_text(encoding="utf-8")), source=f.name, tp=tp_depuis_nom(f.name))
        col.delete(where={"source": f.name})          # un fichier modifié ne laisse pas d'anciens chunks
        n = ajouter(col, emb, chunks)
        bilan[f.name] = {"chunks": n, "tronques": emb.trop_longs([c.texte for c in chunks])}
    return bilan


if __name__ == "__main__":
    col = get_collection()
    if "--vider" in sys.argv:
        ids = col.get()["ids"]
        if ids:
            col.delete(ids=ids)
    for nom, b in ingerer(col=col).items():
        print(f"{b['chunks']:4d} chunks dont {b['tronques']:2d} tronqués  {nom}")
    print(f"total dans l'index : {col.count()}")

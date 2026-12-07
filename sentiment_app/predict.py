#!/usr/bin/env python
"""Prédiction unitaire : le cœur du paquet sentiment_app (TP2, typé au TP4, empaqueté au TP6).

Usage :
  python src/predict.py "Livraison rapide, très satisfait"
  >>> from predict import predict ; predict("texte")
"""
import logging
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, TypedDict

import joblib

RACINE = Path(__file__).resolve().parents[1]
logger = logging.getLogger("uvicorn.error")


def chemin_modele() -> Path:
    """MODEL_PATH (conteneur, TP6 Docker), sinon SENTIMENT_MODELE (roue, TP6 paquet) ;
    sinon le modèle du dépôt ; sinon celui embarqué dans la roue (TP 4)."""
    for variable in ("MODEL_PATH", "SENTIMENT_MODELE"):
        if os.environ.get(variable):
            return Path(os.environ[variable])
    depot = RACINE / "models" / "sentiment.joblib"
    embarque = Path(__file__).resolve().parent / "modele" / "sentiment.joblib"
    return depot if depot.exists() or not embarque.exists() else embarque


MODELE = chemin_modele()


class Resultat(TypedDict):
    """Ce que renvoie predict() : l'étiquette du modèle et sa confiance (typé au TP4)."""

    label: str
    score: float


@lru_cache(maxsize=1)
def charger_modele() -> Any:
    """Chargé une seule fois par processus, pas à chaque appel."""
    if not MODELE.exists():
        raise FileNotFoundError(
            f"modèle introuvable : {MODELE}. Lancez python src/train.py, "
            "ou indiquez son chemin dans la variable MODEL_PATH (ou SENTIMENT_MODELE)"
        )
    modele = joblib.load(MODELE)
    logger.info("Modèle chargé depuis %s", MODELE)
    return modele


def predict(texte: str) -> Resultat:
    """Renvoie {'label': 'positive'|'negative', 'score': float}."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele()
    etiquette = str(pipeline.predict([texte])[0])
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    resultat = predict(" ".join(sys.argv[1:]))
    print(f"{resultat['label']} (confiance {resultat['score']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

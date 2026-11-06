"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de src/predict.py, qui charge models/sentiment.joblib une seule fois.

TP4 : sous SEUIL_ABSTENTION, l'API s'abstient (INDETERMINE) au lieu de deviner ;
les étiquettes du modèle passent par une correspondance explicite, vérifiée au démarrage.
"""
import sys
from pathlib import Path
from typing import TypedDict

from api.schemas import Label

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from predict import charger_modele  # noqa: E402  (fonctions du TP2)
from predict import predict as _predict  # noqa: E402

# Seuil choisi avec python src/courbe_seuil.py (voir docs/semaine4.md).
SEUIL_ABSTENTION = 0.60

# Étiquettes du modèle -> étiquettes du contrat. Toute autre étiquette est refusée au démarrage.
CORRESPONDANCE: dict[str, Label] = {"positive": "POSITIVE", "negative": "NEGATIVE"}


class Prediction(TypedDict):
    """Ce que l'API renvoie pour un texte : le contrat de PredictResponse, vu par mypy."""

    label: Label
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""

    model_name: str = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        # Échoue immédiatement si le joblib manque : on ne démarre pas sans modèle.
        pipeline = charger_modele()
        # Échoue aussi si le modèle connaît des étiquettes que le contrat ignore.
        inconnues = {str(c) for c in pipeline.classes_} - CORRESPONDANCE.keys()
        if inconnues:
            raise ValueError(f"étiquettes inconnues du modèle : {sorted(inconnues)}")

    def predict(self, text: str) -> Prediction:
        """Renvoie l'étiquette du contrat, la confiance et un aperçu du texte."""
        r = _predict(text)
        score = float(r["score"])
        label: Label = CORRESPONDANCE[str(r["label"])] if score >= SEUIL_ABSTENTION else "INDETERMINE"
        return {"label": label, "score": score, "text": text[:100]}


def load_model() -> SentimentClassifier:
    """Construit le classifier (le cache de chargement est dans src/predict.py)."""
    return SentimentClassifier()

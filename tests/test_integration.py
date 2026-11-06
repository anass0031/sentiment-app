"""Tests d'intégration : l'API telle qu'elle tourne vraiment (TP4, étape D).

Les tests du TP3 vérifient des réponses ; ceux-ci vérifient le démarrage de l'API
et son comportement quand le modèle manque ou tombe en panne.
"""
import sys
from pathlib import Path

import pytest

MODELE = Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib"
pytestmark = pytest.mark.skipif(not MODELE.exists(), reason="modèle non produit : python src/train.py")


@pytest.fixture
def client():
    """Une API démarrée pour de bon, le temps d'un test."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as c:
        yield c


def test_demarrage_reel_charge_le_modele():
    """D.1 (donné en exemple) : un client ouvert par « with » exécute le lifespan."""
    from fastapi.testclient import TestClient

    from api.main import app

    with TestClient(app) as client:
        reponse = client.get("/health")
    assert reponse.status_code == 200
    assert "TP2" in reponse.json()["model"]


def test_refus_de_demarrer_sans_modele(monkeypatch, tmp_path):
    """D.2 : modèle introuvable, l'API refuse de démarrer plutôt que de répondre faux."""
    from fastapi.testclient import TestClient

    from api.main import app

    predict = sys.modules["predict"]  # le module du TP2, importé par api.model
    monkeypatch.setattr(predict, "MODELE", tmp_path / "absent.joblib")
    predict.charger_modele.cache_clear()  # sinon le modèle déjà chargé resterait en mémoire
    try:
        with pytest.raises(FileNotFoundError), TestClient(app):
            pass
    finally:
        predict.charger_modele.cache_clear()  # le prochain test recharge le vrai modèle


def test_modele_retire_repond_503(client, monkeypatch):
    """D.3 : l'API tourne mais n'a plus de modèle : 503 sur /health et sur /predict."""
    from api.main import app

    monkeypatch.setattr(app.state, "classifier", None)
    assert client.get("/health").status_code == 503
    reponse = client.post("/predict", json={"text": "Livraison rapide"})
    assert reponse.status_code == 503
    assert reponse.json() == {"detail": "Modèle non chargé"}


@pytest.mark.parametrize(
    "panne",
    [RuntimeError("panne du modèle"), ValueError("bug interne")],
    ids=["RuntimeError", "ValueError"],
)
def test_panne_du_modele_repond_500(client, monkeypatch, panne):
    """D.4 : toute panne du modèle donne 500, sans jamais montrer le message interne."""
    from api.model import SentimentClassifier

    def predict_en_panne(self, text):
        raise panne

    monkeypatch.setattr(SentimentClassifier, "predict", predict_en_panne)
    reponse = client.post("/predict", json={"text": "Livraison rapide"})
    assert reponse.status_code == 500
    assert reponse.json() == {"detail": "Erreur interne du serveur"}
    assert str(panne) not in reponse.text


def test_refus_des_etiquettes_inconnues(monkeypatch):
    """Un modèle aux étiquettes que le contrat ignore est refusé dès le démarrage."""
    import api.model

    class ModeleEtranger:
        classes_ = ("pos", "neg")

    monkeypatch.setattr(api.model, "charger_modele", lambda: ModeleEtranger())
    with pytest.raises(ValueError, match="étiquettes inconnues"):
        api.model.load_model()

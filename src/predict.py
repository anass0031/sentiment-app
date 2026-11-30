"""Compatibilité (TP6) : le code de prédiction vit désormais dans sentiment_app/predict.py.

Ce fichier garde valides « python src/predict.py "texte" » et « import predict » (tests, scripts).
À l'import, il se remplace par le vrai module : les deux noms désignent alors le même objet,
si bien qu'un test qui modifie predict.MODELE modifie bien celui que l'API utilise.

TP5 : « python src/predict.py --registre "avis" ["avis" ...] » charge le modèle désigné par
l'alias champion du registre MLflow (models:/sentiment@champion) au lieu de models/sentiment.joblib.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # la racine : sentiment_app, même sans installation
_module = importlib.import_module("sentiment_app.predict")  # noqa: E402

URI_REGISTRE = "models:/sentiment@champion"


def predire_registre(textes: list[str], uri: str = URI_REGISTRE) -> list[str]:
    """Une étiquette par texte, avec le modèle servi par le registre (MLflow importé ici seulement)."""
    import mlflow.pyfunc

    modele = mlflow.pyfunc.load_model(uri)
    return [str(etiquette) for etiquette in modele.predict(textes)]


if __name__ == "__main__" and "--registre" in sys.argv[1:]:
    textes = [a for a in sys.argv[1:] if a != "--registre"]
    if not textes:
        raise SystemExit('usage : python src/predict.py --registre "avis" ["avis" ...]')
    for texte, etiquette in zip(textes, predire_registre(textes), strict=True):
        print(f"{etiquette}\t{texte}")
    raise SystemExit(0)
if __name__ == "__main__":
    raise SystemExit(_module.main())
sys.modules[__name__] = _module

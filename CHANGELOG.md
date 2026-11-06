# Journal des versions

Le numéro de version suit les TP : 0.N.0 à la fin du TP N. Chaque version publiée porte une étiquette Git `v0.N.0`.

## 0.6.0 (TP6) : le paquet

- Pour celui qui installe : une roue `sentiment_app-0.6.0-py3-none-any.whl`, installable avec `pip install`, qui fournit la commande `sentiment` (`--version`, `predict`, `serve`, `ui`). Le modèle n'est pas dans la roue : la variable `SENTIMENT_MODELE` indique où il se trouve ; sans elle, un message clair et le code de sortie 1.
- Pour celui qui développe : `predict.py` déplacé dans le paquet `sentiment_app` (par `git mv`, historique conservé) ; l'API importe `sentiment_app.predict` et ne modifie plus `sys.path` ; `src/predict.py` reste comme fichier de compatibilité ; une seule source pour la version, `sentiment_app.__version__` ; installation en développement avec `pip install -e .`.
- Pour la CI : scikit-learn épinglé en 1.5, comme dans le paquet, pour entraîner et relire le modèle avec la même version ; une étape construit la roue, l'installe hors du dépôt et lance une prédiction.

## 0.5.0 (TP5) : l'interface

- Page Streamlit : un avis, ou un fichier d'avis ; le client HTTP traduit chaque réponse de l'API.

## 0.4.0 (TP4) : tests et qualité

- Contrat d'entrée testé, abstention `INDETERMINE`, jeu d'or, tests d'intégration, contrat typé, ruff, mypy, pre-commit.

## 0.3.0 (TP3) : l'API

- FastAPI : `/health`, `/predict`, contrat Pydantic ; la CI entraîne le modèle avant les tests.

## 0.2.0 (TP2) : le modèle

- TF-IDF et régression logistique ; les métriques sont versionnées, le modèle ne l'est pas.

## 0.1.0 (TP1) : le cadrage

- Environnement Python 3.11, structure du dépôt, trois fiches de cadrage, dépôt GitHub à deux auteurs.

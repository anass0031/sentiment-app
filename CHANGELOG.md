# Journal des versions

Le numéro de version suit les TP : 0.N.0 à la fin du TP N. Chaque version publiée porte une étiquette Git `v0.N.0`.

## [1.2.0] - 2026-12-21

### Ajouté
- Interface, onglet « Assistant du cours » : une question, la réponse du RAG, ses citations et les passages retrouvés. Sans RAG (image Docker), l'onglet l'indique.
- Interface, onglet « Tableau de bord » : avis de la session, mesures du modèle, essais MLflow, évaluation du RAG. Données exportées par `scripts/exporter_tableau_de_bord.py`.

### Modifié
- Interface : un fichier d'avis déjà analysé n'est plus renvoyé à l'API à chaque action sur la page.

## [1.1.0] - 2026-12-21

### Ajouté
- Modèle : réentraîné par le pipeline DVC avec des n-grammes de 1 à 3 (F1 macro 0,8718 sur le jeu de démonstration) ; c'est la version `champion` du registre MLflow (TP5).
- Emplacement du modèle réglable par `MODEL_PATH`, prioritaire sur `SENTIMENT_MODELE` ; son chemin est écrit dans le journal au chargement (TP6 Docker).
- Images Docker de l'API et de l'interface, `docker-compose.yml` (dépôt seulement, TP6 Docker).
- Routes `/v1/rag`, facultatives : exposées seulement si le RAG du dépôt est installé et si `RAG_ACTIVE` ne vaut pas 0 (TP7). Le RAG n'est pas livré dans la roue ni dans l'installateur.

### Corrigé
- `python-dotenv` manquait dans les dépendances du paquet : `sentiment serve` échouait après un `pip install` dans un environnement neuf.

## [1.0.0] 

### Ajouté
- API : version `/v1` (`/v1/health`, `/v1/predict`, `/v1/modele`), protégée par clé d'API (en-tête `X-API-Key`) avec les rôles `client` et `admin` ; format d'erreur unique avec des codes stables (`NON_AUTHENTIFIE`, `ACCES_REFUSE`, `ENTREE_INVALIDE`...) ; CORS configurable par `CORS_ORIGINS` ; `/predict` conservée mais dépréciée (en-têtes `Deprecation` et `Link`).
- Client web (`web/`) et ses 12 tests Node ; service Spring Boot de démonstration (`java/avis-service`).
- Interface Streamlit : appelle `/v1` avec la clé `API_KEY` ; répartition des verdicts et distribution de la confiance pour un fichier d'avis.
- Paquet : le modèle est embarqué dans la roue ; commande `sentiment "texte" [--json]` ; `from sentiment_app import predict` ; vérification du livrable par `scripts/verifier_livrable.py`.

### Limites connues
- Négation et ironie mal comprises (modèle sac de mots) : 3 avis du jeu d'or restent mal classés (xfail).
- Le modèle ne se relit qu'avec scikit-learn 1.5.
- `predict()` du paquet ne s'abstient pas : le seuil d'abstention de 0,60 n'existe que dans l'API.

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

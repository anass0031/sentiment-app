# TP6 : conteneuriser l'API et la déployer avec Docker Compose — rapport

**Étudiant :** AADOUD Anass (G32) · **Date :** 07/12/2026
**Poste :** Windows 11, PowerShell 5.1, WSL 2 (Ubuntu), Docker 29.4.1, Docker Compose v5.1.3

## 0. Point de départ et adaptations

Le TP a été fait sur mon dépôt `sentiment-app` tel qu'il était à la fin du TP5. Ce dépôt contient déjà
l'API v1 protégée par clé, l'interface Streamlit, le paquet `sentiment_app` et le pipeline DVC/MLflow.
Le kit `appliquer_tp6.py` n'a pas été distribué. J'ai donc écrit moi-même ce qu'il devait apporter :
`ui/Dockerfile`, `scripts/smoke_test.py`, `tests/test_tp6_conformite.py` et ce rapport.

| Point de l'énoncé | Dans mon dépôt | Ce que j'ai fait |
|---|---|---|
| `models/model.joblib` | le pipeline DVC produit `models/sentiment.joblib` | `MODEL_PATH=/models/sentiment.joblib` dans le Dockerfile et Compose |
| T2 : `MODEL_PATH` dans `api/model.py` | l'API charge le modèle par `sentiment_app/predict.py` | `chemin_modele()` lit `MODEL_PATH`, puis `SENTIMENT_MODELE` ; log `Modèle chargé depuis ...` ; `api/model.py` inchangé (seuil d'abstention du TP4 conservé) |
| `COPY api ./api` | `api/model.py` importe `sentiment_app` | ajout de `COPY sentiment_app ./sentiment_app` |
| `pip install -r requirements.txt` | `requirements.txt` contient tout l'environnement de dev (sentence-transformers donc torch, shap, streamlit, mlflow, dvc, pytest) | `requirements-api.txt` (fastapi, uvicorn, pydantic, scikit-learn 1.5, joblib, python-dotenv) |
| version de scikit-learn | le modèle a été entraîné avec scikit-learn 1.5.2 | `scikit-learn==1.5.*` dans l'image |
| `Copy-Item .env.example .env` | mon `.env` contient déjà mes clés d'API | pas de copie ; ajout de `API_PORT`, `UI_PORT`, `MLFLOW_PORT`, `UVICORN_LOG_LEVEL` à `.env` et `.env.example` |
| service `ui` | l'interface appelle `/v1/...` avec l'en-tête `X-API-Key` | `env_file: .env` pour `ui` aussi, et `API_URL: http://api:8000` prioritaire |
| `.dockerignore` | le dépôt contient aussi `mlflow.db`, `mlruns/`, `dist/`, `installateur/`, `java/`, `web/`, une copie du modèle dans `sentiment_app/modele/` | lignes ajoutées à la liste de l'énoncé |
| réponse de l'API | contrat du TP2/TP4 : `{"label":"POSITIVE","score":...}` | valeurs différentes de l'énoncé (`positif`, `confidence`) : normal |

## 1. Mesures

| Mesure | Ma valeur | Ordre de grandeur de l'énoncé |
|---|---|---|
| Contexte de build **sans** `.dockerignore` (T3) | **2.25 GB** (247 s de transfert) | 557 MB |
| Image v1 sans `.dockerignore` | 3.92 GB, `/app` contient `.env`, `.venv`, `.git`, `mlflow.db`, `mlruns` | |
| Contexte **avec** `.dockerignore` (T3) | **159.66 kB** | 1.35 kB |
| Taille v1 (T4) | **760 MB** (couche `RUN pip install` : 407 MB) | ~700 MB |
| v1 : rebuild sans changement | 1.6 s (tout `CACHED`) | < 1 s |
| v1 : rebuild après un commentaire dans `api/main.py` | **154.8 s** (`pip install` refait) | ~30 s |
| v2 : build à froid | 152.5 s | 20 à 30 s |
| v2 : rebuild après un commentaire dans `api/main.py` | **3.1 s** | < 2 s |
| v2 : rebuild après modification de `requirements-api.txt` | 97.8 s | ~20 s |
| Taille v2 (T5) | **590 MB** | 557 MB |
| Taille v3 (T7) | **607 MB** | 574 MB |
| MLflow joignable après `--profile tracking up` (T11) | 14 s | ~8 s |

Mes temps sont plus longs que ceux de l'énoncé : pip télécharge à environ 1 MB/s sur ma connexion
(scipy 35 MB, numpy 16 MB, scikit-learn 13 MB). Mon contexte sans `.dockerignore` est plus gros parce que
mon `.venv` contient torch (sentence-transformers du TP de découverte).

## 2. Ce que j'ai observé

**T3.** Sans `.dockerignore`, `ls -a /app` montre `.env` (mes clés d'API), `.venv`, `.git` et `mlflow.db` dans l'image.

**T6.** `docker run -d --name api-tp6 -p 8000:8000 -v "${PWD}/models:/models:ro" sentiment-api:v2` :

```
{"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}
{"label":"POSITIVE","score":0.6786,"text":"Excellent produit je recommande vivement"}
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
healthy
```

Logs : `Modèle chargé depuis /models/sentiment.joblib` puis `Application startup complete`, et
`WARNING Aucune clé dans API_KEYS` (pas de `.env` au T6 : les routes `/v1` répondraient 401).

- **Panne 1** (sans volume) : `FileNotFoundError: modèle introuvable : /models/sentiment.joblib ...` puis `Application startup failed. Exiting.`
- **Panne 2** (`--host 127.0.0.1`, port 8001) : `curl.exe` sort avec le code 52 (réponse vide). Le conteneur est pourtant marqué `healthy` : la sonde HEALTHCHECK s'exécute **dans** le conteneur, où `127.0.0.1` répond. Un `healthy` ne prouve donc pas que le service est joignable de l'extérieur.

**T9.** Ma prédiction : `ui` ne démarrera pas. Avec `MODEL_PATH: /models/absent.joblib` :

```
dependency failed to start: container sentiment-app-api-1 is unhealthy
SERVICE   STATUS
api       Restarting (3) Less than a second ago
ui        Created
```

**T10.** Avec `UVICORN_LOG_LEVEL=warning`, `api` **et** `ui` sont recréés (les deux lisent `.env`). Les lignes
`GET /health ... 200 OK` et `Modèle chargé depuis` disparaissent ; les logs de l'application
(`INFO Démarrage de l'API...`) restent, car ils passent par le logger de l'API et non par celui d'uvicorn.
`env` dans le conteneur : `MODEL_PATH=/models/sentiment.joblib` et `UVICORN_LOG_LEVEL=warning`.

**T11.** Sans profil, `docker compose ps` ne montre que `api` et `ui`. Avec `--profile tracking`, MLflow répond
`200` après 14 s. Après `down`, le volume `sentiment-app_mlflow-data` existe toujours.

## 3. Test de réception et tests de conformité (T12)

```
PS C:\IA-DEV\sentiment-app> python scripts\smoke_test.py
docker compose up -d --wait --wait-timeout 120 --build ...
[OK] 1. démarrage (api et ui healthy)
[OK] 2. GET /health : HTTP 200 {"status":"OK","model":"tfidf-logreg (TP2, models/sentiment.joblib)"}
[OK] 3. modèle chargé depuis /models
[OK] 4. /predict avis positif : POSITIVE
[OK] 5. /predict avis négatif : NEGATIVE
[OK] 6. texte vide refusé : HTTP 422
[OK] 7. interface Streamlit : HTTP 200 ok
[OK] 8. utilisateur non root : uid 10001
[OK] 9. aucun .env dans l'image : aucun
docker compose down : pile arrêtée.
Résultat : 9/9 vérifications réussies
```

`pytest -q` : **165 passed, 1 skipped, 1 xfailed**. Ce sont tous les tests du dépôt (TP1 à TP6),
dont les 21 tests de `tests/test_tp6_conformite.py` et le test `MODEL_PATH` ajouté dans
`tests/test_packaging.py`. Le `skipped` demande la roue installée, le `xfail` est une limite connue
du sac de mots (TP4).

## 4. Réponses aux questions

**Q1. Cache.** Docker garde une couche par instruction et la réutilise tant que l'instruction et ses
fichiers d'entrée n'ont pas changé. Dès qu'une couche change, toutes les suivantes sont reconstruites.
En v1, `COPY . .` vient avant `pip install` : un commentaire dans `api/main.py` change l'empreinte de
`COPY . .`, donc `pip install` est refait (154.8 s). En v2, on copie d'abord `requirements-api.txt`, on
installe, et on copie le code après : modifier `api/main.py` ne touche que les dernières couches et
`pip install` reste `CACHED` (3.1 s). Si on modifie `requirements-api.txt`, la couche
`COPY requirements-api.txt` change, et l'installation est refaite entièrement (97.8 s).

**Q2. Réseau.** (a) Dans un conteneur, `127.0.0.1` est l'interface du conteneur lui-même. Les requêtes
publiées par `-p 8000:8000` arrivent sur l'interface réseau du conteneur, pas sur sa boucle locale.
Avec `--host 127.0.0.1`, le serveur ne les reçoit pas (`curl` code 52 au T6). `0.0.0.0` écoute sur toutes
les interfaces. Sur mon poste, `127.0.0.1` suffit car le client et le serveur sont sur la même machine.
(b) Dans le conteneur `ui`, `localhost` désigne le conteneur `ui`, où il n'y a pas d'API. Compose crée
le réseau `backend` avec un DNS : le nom du service `api` donne l'adresse du conteneur de l'API. C'est
aussi pourquoi `API_URL` dans `environment` doit remplacer l'`API_URL=http://127.0.0.1:8000` de mon `.env`.

**Q3. Multi-étapes.** Non : v3 fait 607 MB, v2 590 MB (17 MB de plus). L'essentiel de l'image, c'est
`python:3.12-slim` (environ 180 MB) et surtout les bibliothèques (couche pip de 407 MB : scipy, numpy,
scikit-learn). Ces bibliothèques sont nécessaires à l'exécution : l'étape `builder` ne permet pas de
les laisser derrière. La v3 ajoute même un environnement virtuel complet (pip, setuptools) copié
dans l'image finale. Mes dépendances sont toutes des roues précompilées : il n'y a aucun compilateur
à laisser dans le builder. Les deux étapes réduisent fortement la taille quand la construction
demande des outils lourds qui ne servent pas à l'exécution : `gcc` et les en-têtes pour compiler une
dépendance sans roue, un SDK Node ou Java pour construire un front-end ou un `.jar`. On ne copie alors
que le résultat (binaire, `dist/`, venv compilé).

**Q4. Modèle en volume.**
Avantages :
1. On change de modèle sans reconstruire l'image (il suffit de remplacer `models/sentiment.joblib` après `dvc repro`, puis de redémarrer) ;
2. L'image reste petite et générique ; le modèle, versionné par DVC, n'est pas dupliqué dans chaque image.

Inconvénients :
1. L'image seule ne suffit pas : sans volume elle ne démarre pas (panne 1 du T6), et il faut que le fichier soit présent sur la machine hôte ;
2. Le couple « code + modèle » n'est pas figé : deux serveurs peuvent servir des modèles différents avec la même image, et un retour arrière demande de gérer le fichier à part.

J'embarquerais le modèle dans l'image pour un déploiement immuable : plusieurs répliques
dans Kubernetes ou un service managé sans disque partagé, ou quand chaque version de l'image doit
correspondre à une version du modèle (traçabilité, retour arrière d'un seul `docker pull`).

**Q5. Hygiène et secrets.** Ce que j'ai vu au T3 sans `.dockerignore` :
1. **fuite de secret** : `.env` avec mes `API_KEYS` est dans l'image. Quiconque récupère l'image (registre, `docker save`) peut lire mes clés, même si je les supprime dans une couche suivante ;
2. **image et build énormes** : 2.25 GB de contexte envoyés à chaque build (4 minutes), image de 3.92 GB avec `.venv`, `.git` (tout l'historique) et `mlflow.db`. Cela fait aussi des invalidations de cache inutiles à chaque changement de fichier.

Pour une clé secrète, je ne la mets ni dans le Dockerfile (`ENV`, `ARG` restent dans l'historique de
l'image), ni dans Git. Je la fournis **à l'exécution** : `env_file: .env` (ignoré par Git, comme mes
`API_KEYS` ici), ou mieux les `secrets` de Compose (fichier monté en `/run/secrets/...`, lu par l'application),
ou le gestionnaire de secrets de la plateforme (GitHub Actions secrets, Kubernetes Secrets, coffre-fort cloud).

## 5. Difficultés rencontrées

| Difficulté | Message ou symptôme | Cause | Correction |
|---|---|---|---|
| Kit `appliquer_tp6.py` non fourni | pas de `smoke_test.py`, de tests de conformité ni de `ui/Dockerfile` | — | fichiers écrits à partir de la description de la marche à suivre |
| `COPY api ./api` seul ne suffit pas (repéré en lisant `api/model.py`, avant le build) | l'API importe `sentiment_app.predict` | le chargement du modèle a été déplacé dans le paquet au TP6 paquet | `COPY sentiment_app ./sentiment_app` |
| Image trop lourde avec `requirements.txt` | torch, shap, mlflow, dvc dans les dépendances | fichier de l'environnement de développement | `requirements-api.txt` et `ui/requirements-ui.txt` |
| L'interface a besoin d'une clé (repéré en lisant `ui/client.py`) | sans `API_KEY`, `/v1/predict` répond 401 (TP2) | le service `ui` de l'énoncé ne reçoit que `API_URL` | `env_file: .env` pour `ui` |
| PowerShell 5.1 : sortie de `docker logs` en rouge | `NativeCommandError` | Docker écrit sur la sortie d'erreur | sans conséquence ; `2>&1` puis conversion en texte |
| Accents dans les réponses JSON | `cassÃ©` au lieu de `cassé` | PowerShell 5.1 décode mal la réponse | l'API est correcte (vérifié dans les logs et avec Python) |
| `.env` à ne pas écraser | `Copy-Item .env.example .env` aurait effacé mes clés | `.env` existait depuis le TP2 | ajout des quatre variables à la fin, en UTF-8 sans BOM |

## 6. Répartition du travail

*À compléter : qui a fait quoi (l'énoncé demande au moins un commit par membre du binôme).*

# Kit du TP 2 : API de classification versionnée, protégée, et ses clients

Décompresser à la racine du dépôt `sentiment-app`, au même niveau que `api/`. Les fichiers
remplacent ou complètent ceux du TP 1 ; rien n'est supprimé.

| Fichier | Rôle |
| --- | --- |
| `api/v1.py` | Routes `/v1/health`, `/v1/predict`, `/v1/modele` |
| `api/securite.py` | Clé d'API (en-tête `X-API-Key`), rôles `client` et `admin`, 401 et 403 |
| `api/main.py` | Format d'erreur unique sous `/v1`, CORS configurable, `/predict` dépréciée |
| `api/schemas.py` | Schémas `ErreurV1` et `ModeleResponse` ajoutés |
| `.env.example` | Variables `API_KEYS`, `CORS_ORIGINS`, `API_URL`, `API_KEY` |
| `tests/test_v1.py` | 28 tests : versionnement, 401, 403, 422, 503, 500, CORS, configuration |
| `web/` | Client web sans dépendance, et ses 12 tests Node |
| `ui/graphiques_demo.py` | Les deux graphiques de la section 2.5 (TP 3) |
| `java/avis-service/` | Démonstration Spring Boot de la section 2.7 (5 tests JUnit) |
| `.github/workflows/ci.yml` | CI : Python (avec python-dotenv), client web, service Java |
| `tests/test_cadrage.py`, `tests/test_environment.py` | Variables `l` renommées : ruff 0.16 les refusait |
| `api/model.py`, `tests/test_api.py`, `tests/test_integration.py` | Libellé du modèle sans « TP2 », commentaires à la numérotation du programme |

## Mise en route

    copy .env.example .env            # puis remplacer les deux clés (16 caractères minimum)
    python -c "import secrets; print(secrets.token_urlsafe(24))"
    pytest -q                         # 124 passed, 1 xfailed
    uvicorn api.main:app --reload     # puis http://127.0.0.1:8000/docs, bouton Authorize

Client web, dans un second terminal :

    python -m http.server 5500 --directory web
    # ouvrir http://localhost:5500, saisir l'adresse de l'API et la clé client

Tests du client web : `node --test web/client.test.mjs` (12 tests).

Service Java (Java 21 et Maven) :

    mvn -f java/avis-service/pom.xml package
    $env:SENTIMENT_API_URL="http://127.0.0.1:8000"; $env:SENTIMENT_API_KEY="<clé client>"
    java -jar java/avis-service/target/avis-service-1.0.0.jar
    # POST http://localhost:8081/avis/analyse  {"texte": "..."}

Le service Java force HTTP/1.1 et le client HTTP du JDK (`ClientHttpConfig.java`) : sans cela,
un 401 de l'API devient une erreur 500, et uvicorn reçoit des requêtes corrompues (polycopié, 2.7).

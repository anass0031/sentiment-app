"""TP6 Docker : conformité des fichiers de conteneurisation (sans lancer Docker).

Le test de bout en bout, avec Docker, est scripts/smoke_test.py.
"""
import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
DOCKERFILE = RACINE / "Dockerfile"
COMPOSE = RACINE / "docker-compose.yml"


def instructions(chemin: Path) -> list[str]:
    """Lignes du Dockerfile sans commentaires, continuations « \\ » recollées."""
    texte = re.sub(r"\\\n\s*", " ", chemin.read_text(encoding="utf-8"))
    return [ligne.strip() for ligne in texte.splitlines() if ligne.strip() and not ligne.lstrip().startswith("#")]


def etape_finale(chemin: Path = DOCKERFILE) -> list[str]:
    """Instructions de la dernière étape (après le dernier FROM)."""
    lignes = instructions(chemin)
    debut = max(i for i, ligne in enumerate(lignes) if ligne.upper().startswith("FROM "))
    return lignes[debut:]


def index(lignes: list[str], motif: str) -> int:
    return next(i for i, ligne in enumerate(lignes) if re.search(motif, ligne))


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))


# --- .gitignore et .dockerignore ---------------------------------------------------------------

def test_gitignore_contient_env():
    lignes = (RACINE / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in [ligne.strip() for ligne in lignes]


@pytest.mark.parametrize("motif", [".env", ".venv", ".git", "models/"])
def test_dockerignore_exclut(motif):
    lignes = [ligne.strip() for ligne in (RACINE / ".dockerignore").read_text(encoding="utf-8").splitlines()]
    assert motif in lignes


def test_dockerignore_exclut_la_copie_du_modele_dans_le_paquet():
    """sentiment_app/modele/ contient une copie du modèle (roue du TP6 paquet) : pas dans l'image."""
    assert "sentiment_app/modele/" in (RACINE / ".dockerignore").read_text(encoding="utf-8").splitlines()


# --- Dockerfile de l'API -------------------------------------------------------------------------

def test_cache_dependances_avant_code():
    lignes = etape_finale(RACINE / "etapes" / "Dockerfile.v2")
    assert index(lignes, r"^COPY requirements") < index(lignes, r"^RUN pip install") < index(lignes, r"^COPY api")


def test_pip_sans_cache():
    assert "PIP_NO_CACHE_DIR=1" in " ".join(instructions(DOCKERFILE))


def test_utilisateur_non_root():
    users = [ligne for ligne in etape_finale() if ligne.upper().startswith("USER ")]
    assert users and users[-1].split()[1] not in ("root", "0")


def test_healthcheck_present():
    assert any(ligne.startswith("HEALTHCHECK") and "/health" in ligne for ligne in etape_finale())


def test_commande_forme_exec():
    cmd = [ligne for ligne in etape_finale() if ligne.startswith("CMD ")][-1]
    assert cmd.startswith('CMD ["') and "0.0.0.0" in cmd


def test_construction_en_deux_etapes():
    froms = [ligne for ligne in instructions(DOCKERFILE) if ligne.upper().startswith("FROM ")]
    assert len(froms) == 2 and " AS builder" in froms[0]
    assert any(ligne.startswith("COPY --from=builder") for ligne in etape_finale())


def test_image_contient_le_paquet_importe_par_l_api():
    """api/model.py importe sentiment_app : sans lui, le conteneur ne démarre pas."""
    copies = [ligne for ligne in etape_finale() if ligne.startswith("COPY ")]
    assert any("api" in ligne.split()[1] for ligne in copies)
    assert any("sentiment_app" in ligne.split()[1] for ligne in copies)


def test_chemin_du_modele_lu_dans_l_environnement(monkeypatch):
    import importlib
    predict = importlib.import_module("sentiment_app.predict")
    monkeypatch.setenv("MODEL_PATH", "/models/sentiment.joblib")
    assert predict.chemin_modele() == Path("/models/sentiment.joblib")
    assert "MODEL_PATH=/models/sentiment.joblib" in " ".join(etape_finale())


def test_versions_intermediaires_conservees():
    assert (RACINE / "etapes" / "Dockerfile.v1").exists()
    assert (RACINE / "etapes" / "Dockerfile.v2").exists()


# --- docker-compose.yml --------------------------------------------------------------------------

def test_services_api_ui_mlflow(compose):
    assert set(compose["services"]) == {"api", "ui", "mlflow"}


def test_api_modele_en_volume_lecture_seule(compose):
    api = compose["services"]["api"]
    assert "./models:/models:ro" in api["volumes"]
    assert api["environment"]["MODEL_PATH"] == "/models/sentiment.joblib"
    assert api["env_file"] == ".env"


def test_ui_attend_api_healthy_et_l_appelle_par_son_nom(compose):
    ui = compose["services"]["ui"]
    assert ui["depends_on"]["api"]["condition"] == "service_healthy"
    assert ui["environment"]["API_URL"] == "http://api:8000"


def test_mlflow_facultatif_avec_profil(compose):
    mlflow = compose["services"]["mlflow"]
    assert mlflow["profiles"] == ["tracking"]
    assert "mlflow-data" in compose["volumes"]


def test_ports_configurables(compose):
    assert compose["services"]["api"]["ports"] == ["${API_PORT:-8000}:8000"]
    assert compose["services"]["ui"]["ports"] == ["${UI_PORT:-8501}:8501"]


def test_env_example_documente_les_variables_du_tp6():
    texte = (RACINE / ".env.example").read_text(encoding="utf-8")
    for variable in ("API_PORT", "UI_PORT", "MLFLOW_PORT", "UVICORN_LOG_LEVEL"):
        assert re.search(rf"^{variable}=", texte, re.MULTILINE), variable

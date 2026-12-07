"""TP7 : le RAG se branche dans api/main.py sans casser l'API quand il est absent ou désactivé."""
import builtins

from fastapi import FastAPI

from api.main import brancher_rag


def routes(app: FastAPI) -> set[str]:
    return {getattr(r, "path", "") for r in app.routes}


def test_rag_desactive_par_la_variable(monkeypatch):
    monkeypatch.setenv("RAG_ACTIVE", "0")
    app = FastAPI()
    assert brancher_rag(app) is False
    assert not any(p.startswith("/v1/rag") for p in routes(app))


def test_rag_absent_n_empeche_pas_le_demarrage(monkeypatch):
    """Cas de l'image Docker du TP6 et de la CI : rag/ ou ses bibliothèques manquent."""
    vrai_import = builtins.__import__

    def import_sans_rag(nom, *args, **kwargs):
        if nom == "rag" or nom.startswith(("rag.", "api.rag_router")):
            raise ModuleNotFoundError(f"No module named '{nom}'")
        return vrai_import(nom, *args, **kwargs)

    monkeypatch.setenv("RAG_ACTIVE", "1")
    monkeypatch.setattr(builtins, "__import__", import_sans_rag)
    monkeypatch.setattr("importlib.import_module", lambda nom: import_sans_rag(nom))
    app = FastAPI()
    assert brancher_rag(app) is False
    assert not any(p.startswith("/v1/rag") for p in routes(app))

import importlib
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# TP7 : les tests de l'API ne chargent pas le RAG (modèle d'embedding, index) à chaque démarrage.
# Le RAG a ses propres tests (tests/test_rag.py) et test_tp7_branchement.py.
os.environ.setdefault("RAG_ACTIVE", "0")


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def cadrage_dir(root: Path) -> Path:
    return root / "docs" / "cadrage"

# TP 4 : scripts/verifier_livrable.py teste la roue INSTALLÉE. Comme pytest.ini met la racine
# dans sys.path, « import sentiment_app » trouverait les sources : on charge donc d'abord
# le paquet installé, en masquant la racine et src/ le temps de cet import.
if os.environ.get("VERIFICATION_LIVRABLE"):
    _chemins = sys.path[:]
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() not in (ROOT, ROOT / "src")]
    try:
        importlib.import_module("sentiment_app")
    finally:
        sys.path[:] = _chemins
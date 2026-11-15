"""La commande « sentiment » (TP6) : le paquet s'utilise sans connaître ses fichiers.

  sentiment --version
  sentiment predict "Livraison rapide, très satisfait"
  sentiment serve [--host 127.0.0.1] [--port 8000]
  sentiment ui
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from sentiment_app import __version__


def _predire(args: argparse.Namespace) -> int:
    """Même raccord que l'API (api/model.py) : le seuil d'abstention s'applique aussi ici."""
    from api.model import load_model

    try:
        classifieur = load_model()
    except FileNotFoundError as erreur:
        print(erreur, file=sys.stderr)
        return 1
    print(json.dumps(classifieur.predict(" ".join(args.texte)), ensure_ascii=False))
    return 0


def _servir(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("api.main:app", host=args.host, port=args.port)
    return 0


def _interface(args: argparse.Namespace) -> int:
    try:
        import streamlit  # noqa: F401
    except ImportError:
        print('Streamlit absent : pip install "sentiment-app[ui]"', file=sys.stderr)
        return 1
    page = Path(__file__).resolve().parents[1] / "ui" / "app.py"
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(page)])

SOUS_COMMANDES = {"predict", "serve", "ui", "--version", "-h", "--help"}


def _simple(argv: list[str]) -> int:
    """Forme du manuel (TP 4) : sentiment "texte" [--json] ; code 2 si le texte est vide."""
    from sentiment_app import predict

    parser = argparse.ArgumentParser(prog="sentiment", description="Classe le sentiment d'un avis en français.")
    parser.add_argument("texte", nargs="+", help="l'avis à classer")
    parser.add_argument("--json", action="store_true", help="sortie JSON")
    args = parser.parse_args(argv)
    try:
        r = predict(" ".join(args.texte))
    except ValueError as e:
        print(f"erreur : {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False) if args.json else f"{r['label']} (confiance {r['score']:.0%})")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] not in SOUS_COMMANDES:
        return _simple(argv)
    parser = argparse.ArgumentParser(prog="sentiment", description="Analyse de sentiment d'avis clients.")
    parser.add_argument("--version", action="version", version=f"sentiment-app {__version__}")
    commandes = parser.add_subparsers(dest="commande", required=True)

    predire = commandes.add_parser("predict", help="classe un avis, sans serveur")
    predire.add_argument("texte", nargs="+", help="l'avis à analyser")
    predire.set_defaults(fonction=_predire)

    servir = commandes.add_parser("serve", help="lance l'API")
    servir.add_argument("--host", default="127.0.0.1")
    servir.add_argument("--port", type=int, default=8000)
    servir.set_defaults(fonction=_servir)

    interface = commandes.add_parser("ui", help="lance la page Streamlit (l'API doit tourner)")
    interface.set_defaults(fonction=_interface)

    args = parser.parse_args(argv)
    return int(args.fonction(args))

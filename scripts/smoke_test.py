#!/usr/bin/env python
"""Test de réception du TP6 : démarre la pile Docker Compose et vérifie qu'elle répond.

Neuf vérifications :
  1. docker compose up --wait : api et ui démarrent et deviennent healthy
  2. GET /health répond 200
  3. le modèle est chargé depuis le volume /models
  4. POST /predict sur un avis positif -> POSITIVE
  5. POST /predict sur un avis négatif -> NEGATIVE
  6. un texte vide est refusé (422)
  7. l'interface Streamlit répond
  8. l'API ne tourne pas en root
  9. aucun fichier .env dans l'image
Puis docker compose down (sauf avec --keep).

Usage :
  python scripts/smoke_test.py              # construit les images, teste, arrête la pile
  python scripts/smoke_test.py --no-build   # réutilise les images existantes
  python scripts/smoke_test.py --keep       # laisse la pile démarrée à la fin
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
API = f"http://localhost:{os.environ.get('API_PORT', '8000')}"
UI = f"http://localhost:{os.environ.get('UI_PORT', '8501')}"
AVIS_POSITIF = "Livraison rapide, produit conforme, très satisfait"
AVIS_NEGATIF = "Produit cassé à l'arrivée, aucune réponse du service client"


def compose(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    """Lance `docker compose ...` à la racine du dépôt et capture sa sortie."""
    return subprocess.run(["docker", "compose", *args], cwd=RACINE, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


def http(methode: str, url: str, corps: dict | None = None) -> tuple[int, str]:
    """Renvoie (code HTTP, texte de la réponse). Une erreur HTTP n'est pas une exception ici."""
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    requete = urllib.request.Request(url, data=donnees, method=methode,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(requete, timeout=10) as reponse:
            return reponse.status, reponse.read().decode("utf-8")
    except urllib.error.HTTPError as erreur:
        return erreur.code, erreur.read().decode("utf-8", errors="replace")
    except OSError as erreur:
        return 0, str(erreur)


def label(texte: str) -> str:
    code, corps = http("POST", f"{API}/predict", {"text": texte})
    return json.loads(corps)["label"] if code == 200 else f"HTTP {code}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-build", action="store_true", help="réutiliser les images existantes")
    parser.add_argument("--keep", action="store_true", help="laisser la pile démarrée")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    resultats: list[tuple[str, bool, str]] = []

    def verifier(nom: str, ok: bool, detail: str = "") -> bool:
        resultats.append((nom, ok, detail))
        print(f"[{'OK' if ok else 'ÉCHEC'}] {nom}" + (f" : {detail}" if detail else ""), flush=True)
        return ok

    options = ["up", "-d", "--wait", "--wait-timeout", "120"] + ([] if args.no_build else ["--build"])
    print(f"docker compose {' '.join(options)} ...", flush=True)
    up = compose(*options)
    demarre = verifier("1. démarrage (api et ui healthy)", up.returncode == 0,
                       "" if up.returncode == 0 else up.stderr.strip().splitlines()[-1])
    try:
        if demarre:
            code, corps = http("GET", f"{API}/health")
            verifier("2. GET /health", code == 200, f"HTTP {code} {corps}")

            journaux = compose("logs", "api").stdout
            verifier("3. modèle chargé depuis /models", '"status":"OK"' in corps
                     and "Modèle chargé depuis /models/" in journaux)

            obtenu = label(AVIS_POSITIF)
            verifier("4. /predict avis positif", obtenu == "POSITIVE", obtenu)
            obtenu = label(AVIS_NEGATIF)
            verifier("5. /predict avis négatif", obtenu == "NEGATIVE", obtenu)

            code, _ = http("POST", f"{API}/predict", {"text": "   "})
            verifier("6. texte vide refusé", code == 422, f"HTTP {code}")

            code, corps = http("GET", f"{UI}/_stcore/health")
            verifier("7. interface Streamlit", code == 200, f"HTTP {code} {corps.strip()}")

            uid = compose("exec", "-T", "api", "id", "-u").stdout.strip()
            verifier("8. utilisateur non root", uid not in ("", "0"), f"uid {uid}")

            env = compose("exec", "-T", "api", "sh", "-c",
                          "find / -xdev -name .env -not -path '/proc/*' 2>/dev/null").stdout.strip()
            verifier("9. aucun .env dans l'image", env == "", env or "aucun")
    finally:
        if args.keep:
            print("Pile laissée démarrée (--keep) : docker compose down pour l'arrêter.")
        else:
            compose("down")
            print("docker compose down : pile arrêtée.")

    reussies = sum(ok for _, ok, _ in resultats)
    print(f"Résultat : {reussies}/9 vérifications réussies")
    return 0 if reussies == 9 else 1


if __name__ == "__main__":
    raise SystemExit(main())

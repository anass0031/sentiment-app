"""TP7 : vérification des prérequis (contrôle T0).

Usage, dans le dossier sentiment-app, environnement virtuel activé :
    python verif_tp7.py

N'écrit rien, n'envoie rien hors de votre machine. Code de sortie 0 si aucun ÉCHEC.
Variables lues (facultatives) : LLM_BASE_URL, LLM_MODEL, EMB_MODEL.
"""
from __future__ import annotations

import contextlib
import importlib
import importlib.metadata
import io
import json
import logging
import os
import shutil
import sys
import time
import urllib.error
import urllib.request

# Le modèle d'embedding doit être lu depuis le disque, sans réseau : on le vérifie ainsi.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TQDM_DISABLE", "1")

BASE = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
MODELE = os.getenv("LLM_MODEL", "qwen2.5:3b")
REPLI = "llama3.2:1b"
EMB = os.getenv("EMB_MODEL", "ibm-granite/granite-embedding-107m-multilingual")

bilan: list[str] = []


def ligne(etat: str, code: str, message: str) -> None:
    bilan.append(etat)
    print(f"  [{etat:9s}] {code}  {message}")


def http(chemin: str, corps: dict | None = None, delai: float = 5.0) -> dict:
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(BASE + chemin, data=donnees,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


print("== Prérequis du TP7 ==")

# P1 : Python
v = sys.version_info
if v >= (3, 11):
    ligne("OK", "P1", f"Python {v.major}.{v.minor}.{v.micro} (3.11 ou plus requis)")
else:
    ligne("ÉCHEC", "P1", f"Python {v.major}.{v.minor} : 3.11 ou plus requis")

# P2 : bibliothèques
manquants, versions = [], []
for module, nom in [("openai", "openai"), ("dotenv", "python-dotenv"), ("pydantic", "pydantic"),
                    ("sentence_transformers", "sentence-transformers"), ("chromadb", "chromadb"),
                    ("torch", "torch")]:
    try:
        importlib.import_module(module)
        versions.append(f"{nom} {importlib.metadata.version(nom)}")
    except Exception:  # noqa: BLE001  une bibliothèque cassée compte comme absente
        manquants.append(nom)
if manquants:
    ligne("ÉCHEC", "P2", "bibliothèques manquantes : " + ", ".join(manquants) + " (section 4)")
else:
    import pydantic
    if int(pydantic.VERSION.split(".")[0]) < 2:
        ligne("ÉCHEC", "P2", f"pydantic {pydantic.VERSION} : la version 2 est requise")
    else:
        ligne("OK", "P2", " | ".join(versions))

# P3 : serveur Ollama (API compatible OpenAI)
modeles: list[str] = []
try:
    modeles = [m["id"] for m in http("/models").get("data", [])]
    ligne("OK", "P3", f"serveur joignable sur {BASE} ({len(modeles)} modèle(s))")
except (urllib.error.URLError, OSError, ValueError) as err:
    ligne("ÉCHEC", "P3", f"serveur injoignable sur {BASE} ({type(err).__name__}) : "
                         "Ollama est-il installé et lancé ? (section 2)")

# P4 : modèle de langage téléchargé
if not modeles and "ÉCHEC" in bilan[-1:]:
    ligne("ÉCHEC", "P4", "non testé : serveur injoignable")
elif MODELE in modeles or MODELE + ":latest" in modeles:
    ligne("OK", "P4", f"modèle {MODELE} présent")
elif REPLI in modeles:
    ligne("ATTENTION", "P4", f"{MODELE} absent, mais {REPLI} présent : "
                             f"mettez LLM_MODEL={REPLI} dans .env le jour du TP")
    MODELE = REPLI
else:
    ligne("ÉCHEC", "P4", f"modèle {MODELE} absent : ollama pull {MODELE} (section 3)")

# P5 : une vraie génération, au format JSON
if bilan[-1] in ("OK", "ATTENTION"):
    try:
        t0 = time.perf_counter()
        rep = http("/chat/completions", {
            "model": MODELE, "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "Réponds uniquement en JSON."},
                         {"role": "user", "content": 'Renvoie {"ok": true}.'}],
        }, delai=180)
        duree = time.perf_counter() - t0
        contenu = rep["choices"][0]["message"]["content"]
        json.loads(contenu)
        ligne("OK", "P5", f"génération JSON valide en {duree:.1f} s (le premier appel charge le modèle)")
    except (urllib.error.URLError, OSError, KeyError, ValueError) as err:
        ligne("ÉCHEC", "P5", f"génération impossible ({type(err).__name__}: {err})")
else:
    ligne("ÉCHEC", "P5", "non testé : pas de modèle disponible")

# P6 : modèle d'embedding présent sur le disque (lu sans réseau)
try:
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)          # messages internes des bibliothèques : inutiles ici
    with contextlib.redirect_stderr(io.StringIO()):
        from sentence_transformers import SentenceTransformer
        t0 = time.perf_counter()
        emb = SentenceTransformer(EMB).float()
    e = emb.encode(["démarrer le serveur MLflow", "lancer l'interface de suivi des expériences",
                    "recette de la tarte aux pommes"], normalize_embeddings=True)
    proche, loin = float(e[0] @ e[1]), float(e[0] @ e[2])
    duree = time.perf_counter() - t0
    if proche > loin:
        ligne("OK", "P6", f"embeddings {EMB.split('/')[-1]} : dimension {e.shape[1]}, "
                          f"{duree:.1f} s, proche {proche:.2f} > loin {loin:.2f}")
    else:
        ligne("ATTENTION", "P6", f"modèle chargé mais similarités inattendues ({proche:.2f} <= {loin:.2f})")
except Exception as err:  # noqa: BLE001  tout échec de chargement a la même conséquence
    ligne("ÉCHEC", "P6", f"modèle d'embedding absent du disque ou illisible ({type(err).__name__}) : "
                         "téléchargez-le (section 5)")

# P7 : place sur le disque
libre = shutil.disk_usage(".").free / 1e9
if libre >= 3:
    ligne("OK", "P7", f"{libre:.0f} Go libres sur le disque du dépôt")
else:
    ligne("ATTENTION", "P7", f"seulement {libre:.1f} Go libres : prévoyez 3 Go pour l'index et les essais")

n_ok = bilan.count("OK")
print(f"\nRésultat : {n_ok}/{len(bilan)} vérifications réussies, "
      f"{bilan.count('ATTENTION')} attention, {bilan.count('ÉCHEC')} échec(s)")
sys.exit(1 if "ÉCHEC" in bilan else 0)

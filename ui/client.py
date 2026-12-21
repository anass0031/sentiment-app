"""Client HTTP de l'API (TP 3) : tout ce que l'interface sait de l'API passe par ce module.

L'interface n'importe jamais predict() ni le fichier .joblib : elle appelle la version /v1 de
l'API (TP 2), avec la clé lue dans API_KEY, et traduit chaque réponse en message lisible.
Elle teste le code stable des erreurs /v1, jamais leur texte.
"""
import os
from collections import Counter
from dataclasses import dataclass, field

import httpx
from dotenv import load_dotenv

load_dotenv()  # Streamlit ne lit pas .env de lui-même ; une variable déjà définie n'est pas remplacée
API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
API_KEY = os.environ.get("API_KEY", "")
VERDICTS = {
    "POSITIVE": "Avis positif",
    "NEGATIVE": "Avis négatif",
    "INDETERMINE": "Je ne sais pas : à faire vérifier par un humain",
}
INJOIGNABLE = "API injoignable : lancez d'abord uvicorn api.main:app"
REFUS = "Texte refusé : vide, fait d'espaces, ou de plus de 2000 caractères."
SANS_MODELE = "Modèle non chargé : python src/train.py, puis relancer l'API."
RAG_ABSENT = "L'assistant n'est pas disponible sur cette API : elle tourne sans le RAG (image Docker, ou RAG_ACTIVE=0)."
QUESTION_REFUSEE = "Question refusée : écrivez entre 3 et 500 caractères."
RAG_TROP_LONG = "Le modèle de langage n'a pas répondu à temps. Réessayez : le premier appel est le plus lent."
OLLAMA_ARRETE = "Le modèle de langage ne répond pas : ouvrez Ollama, puis reposez la question."
CLE = "Clé d'API absente, invalide ou sans droit : vérifiez API_KEY dans le fichier .env."

PANNES = (INJOIGNABLE, SANS_MODELE, CLE)


@dataclass
class Reponse:
    """Ce que l'interface affiche : un verdict, ou un message d'erreur lisible."""

    ok: bool
    label: str | None = None
    score: float | None = None
    message: str = ""


@dataclass
class EtatRag:
    """Le RAG vu par l'interface : disponible ou non, et ce qu'il interroge."""

    ok: bool
    message: str = ""
    chunks: int = 0
    modele: str = ""
    local: bool = True


@dataclass
class ReponseCours:
    """Une réponse de l'assistant du cours, ou un message d'erreur lisible."""

    ok: bool
    message: str = ""
    texte: str = ""
    hors_corpus: bool = False
    citations: list[dict] = field(default_factory=list)
    passages: list[dict] = field(default_factory=list)


def creer_session() -> httpx.Client:
    """La connexion à l'API. Les tests la remplacent par un client en mémoire."""
    return httpx.Client(base_url=API_URL, timeout=10, headers={"X-API-Key": API_KEY})


def _code(r: httpx.Response) -> str:
    """Le code stable d'une erreur /v1 (ENTREE_INVALIDE, NON_AUTHENTIFIE...), ou une chaîne vide."""
    try:
        return r.json()["erreur"]["code"]
    except (ValueError, KeyError, TypeError):
        return ""


def sante(session: httpx.Client) -> Reponse:
    try:
        r = session.get("/v1/health")
    except httpx.TransportError:
        return Reponse(False, message=INJOIGNABLE)
    if r.status_code == 200:
        return Reponse(True, message=r.json()["model"])
    return Reponse(False, message=SANS_MODELE if r.status_code == 503 else f"Erreur de l'API ({r.status_code}).")


def predire(session: httpx.Client, texte: str) -> Reponse:
    try:
        r = session.post("/v1/predict", json={"text": texte})
    except httpx.TransportError:
        return Reponse(False, message=INJOIGNABLE)
    if r.status_code == 200:
        corps = r.json()
        return Reponse(True, label=corps["label"], score=corps["score"])
    code = _code(r)
    if code == "ENTREE_INVALIDE":
        return Reponse(False, message=REFUS)
    if code == "MODELE_INDISPONIBLE":
        return Reponse(False, message=SANS_MODELE)
    if code in ("NON_AUTHENTIFIE", "ACCES_REFUSE"):
        return Reponse(False, message=CLE)
    return Reponse(False, message=f"Erreur interne de l'API ({r.status_code}).")


def predire_lot(session: httpx.Client, textes: list[str]) -> list[Reponse]:
    return [predire(session, texte) for texte in textes]


def etat_rag(session: httpx.Client) -> EtatRag:
    try:
        r = session.get("/v1/rag/stats")
    except httpx.TransportError:
        return EtatRag(False, message=INJOIGNABLE)
    if r.status_code != 200:
        return EtatRag(False, message=RAG_ABSENT if r.status_code == 404 else f"Erreur de l'API ({r.status_code}).")
    corps = r.json()
    return EtatRag(True, chunks=corps["chunks"], modele=corps["modele_llm"], local=corps["local"])


def interroger_cours(session: httpx.Client, question: str) -> ReponseCours:
    """Pose une question au RAG (TP7). Deux appels au modèle au plus : le délai est long."""
    if len(question.strip()) < 3:
        return ReponseCours(False, message=QUESTION_REFUSEE)
    try:
        r = session.post("/v1/rag/ask", json={"question": question.strip()}, timeout=250)
    except httpx.TimeoutException:
        return ReponseCours(False, message=RAG_TROP_LONG)
    except httpx.TransportError:
        return ReponseCours(False, message=INJOIGNABLE)
    if r.status_code != 200:
        messages = {404: RAG_ABSENT, 422: QUESTION_REFUSEE}
        return ReponseCours(False, message=messages.get(r.status_code, f"Erreur de l'API ({r.status_code})."))
    corps = r.json()
    texte = corps["answer"]["reponse"]
    if "(APIConnectionError)" in texte:
        return ReponseCours(False, message=OLLAMA_ARRETE)
    if "(APITimeoutError)" in texte:
        return ReponseCours(False, message=RAG_TROP_LONG)
    return ReponseCours(True, texte=texte, hors_corpus=corps["answer"]["hors_corpus"],
                        citations=corps["answer"]["citations"], passages=corps["sources"])


def resumer(reponses: list[Reponse]) -> dict[str, int]:
    """Nombre d'avis par verdict ; les refus et les erreurs sont comptés à part."""
    compte = Counter(r.label if r.ok else "REFUS OU ERREUR" for r in reponses)
    return dict(sorted(compte.items()))

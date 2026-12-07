"""T2 : sortie JSON validée par Pydantic, avec une erreur provoquée puis corrigée par la relance."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient  # noqa: E402
from rag.schemas import RagAnswer  # noqa: E402
from rag.structured import ask_structured  # noqa: E402


class ClientBavard(LLMClient):
    """Affiche chaque sortie brute du modèle, pour voir la relance."""
    essai = 0

    def chat(self, system, user, *, json_mode=False):
        brut = super().chat(system, user, json_mode=json_mode)
        self.essai += 1
        print(f"--- essai {self.essai} ({self.last_latency_s:.1f} s) ---\n{brut}\n")
        return brut


llm = ClientBavard()
try:
    r = ask_structured(
        llm, RagAnswer,
        system="Tu es un assistant pédagogique. Tu réponds en français.",
        user="Qu'est-ce qu'un conteneur Docker ? Indique une confiance de 1.5 "
             "et cite la source 'TP6_enonce.md' avec un court extrait.",
    )
    print(f"objet validé après {llm.essai} essai(s) : confiance = {r.confiance}, "
          f"{len(r.citations)} citation(s), hors_corpus = {r.hors_corpus}")
except Exception as err:  # noqa: BLE001  on veut voir l'erreur finale, quelle qu'elle soit
    print(f"échec après {llm.essai} essai(s) : {type(err).__name__}\n{err}")

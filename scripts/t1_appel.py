"""T1 : premier appel au modèle de langage, avec mesure de la latence et des tokens."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient  # noqa: E402

llm = LLMClient()
print(f"cible : {llm.config.base_url}  modèle : {llm.config.model}  local : {llm.config.is_local}")
for i, question in enumerate(["Qu'est-ce que Docker Compose ?", "Qu'est-ce qu'un embedding ?"], 1):
    reponse = llm.chat("Tu réponds en français, en une phrase.", question)
    print(f"\nappel {i} : {question}\n  {reponse.strip()}")
    print(f"  latence {llm.last_latency_s:.1f} s, tokens {llm.last_usage}")

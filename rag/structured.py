"""Appel LLM avec sortie JSON validée par un schéma Pydantic, et relance ciblée."""
from __future__ import annotations

import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from llm.client import LLMClient

T = TypeVar("T", bound=BaseModel)

CONSIGNE_FORMAT = (
    "Réponds UNIQUEMENT par un objet JSON valide, sans texte autour, "
    "conforme au schéma suivant :\n{schema}"
)


def ask_structured(llm: LLMClient, schema: type[T], system: str, user: str, *, essais: int = 2) -> T:
    """Renvoie une instance validée de `schema`, ou lève la dernière erreur après `essais` tentatives."""
    system_complet = system + "\n\n" + CONSIGNE_FORMAT.format(
        schema=json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )
    message = user
    derniere_erreur: Exception | None = None
    for _ in range(essais):
        brut = llm.chat(system_complet, message, json_mode=True)
        try:
            return schema.model_validate_json(brut)
        except (ValidationError, ValueError) as err:
            derniere_erreur = err
            # Relance : on renvoie la sortie fautive et l'erreur, le modèle corrige.
            message = (
                f"{user}\n\nTa réponse précédente était invalide :\n{brut}\n\n"
                f"Erreur de validation :\n{err}\n\nCorrige et renvoie uniquement le JSON."
            )
    assert derniere_erreur is not None
    raise derniere_erreur

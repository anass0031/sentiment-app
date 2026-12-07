"""Schémas Pydantic v2 de la réponse du RAG."""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class Citation(BaseModel):
    source: str = Field(description="Nom du fichier d'origine, ex. TP5_enonce.md")
    section: str = Field(default="", description="Titre de la section d'origine")
    extrait: str = Field(min_length=1, max_length=300, description="Passage recopié du contexte")


class RagAnswer(BaseModel):
    reponse: str = Field(min_length=1, description="Réponse en français, 1 à 5 phrases")
    citations: list[Citation] = Field(default_factory=list)
    confiance: float = Field(ge=0.0, le=1.0, description="0 = aucune, 1 = certaine")
    hors_corpus: bool = Field(default=False, description="Vrai si le contexte ne permet pas de répondre")

    @model_validator(mode="after")
    def coherence(self) -> "RagAnswer":
        """Une réponse dans le corpus doit citer ; une réponse hors corpus ne doit pas inventer de citation."""
        if not self.hors_corpus and not self.citations:
            raise ValueError("une réponse fondée sur le corpus doit comporter au moins une citation")
        if self.hors_corpus and self.citations:
            raise ValueError("une réponse hors corpus ne doit pas comporter de citation")
        return self

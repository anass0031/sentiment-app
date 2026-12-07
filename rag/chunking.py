"""Découpage d'un fichier Markdown en chunks porteurs de métadonnées."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TITRE = re.compile(r"^(#{1,3})\s+(.*)$")
FENCE = "`" * 3     # délimiteur de bloc de code Markdown
MOTS_MAX = 150        # ~ 300 tokens en prose, davantage avec du code (limite du modèle : 512)
CHEVAUCHEMENT = 20    # mots repris au début du chunk suivant


@dataclass
class Chunk:
    texte: str
    metadata: dict = field(default_factory=dict)


def sections_markdown(texte: str) -> list[tuple[str, str]]:
    """Renvoie [(titre, contenu)] en coupant aux titres de niveau 1 à 3."""
    sections: list[tuple[str, list[str]]] = [("(préambule)", [])]
    dans_code = False
    for ligne in texte.splitlines():
        if ligne.strip().startswith(FENCE):
            dans_code = not dans_code          # ne jamais couper dans un bloc de code
        m = TITRE.match(ligne) if not dans_code else None
        if m:
            sections.append((m.group(2).strip(), []))
        else:
            sections[-1][1].append(ligne)
    return [(t, "\n".join(lignes).strip()) for t, lignes in sections if "\n".join(lignes).strip()]


def fenetres(mots: list[str], taille: int, chev: int) -> list[str]:
    """Fenêtres glissantes sur une liste de mots."""
    if len(mots) <= taille:
        return [" ".join(mots)]
    out, debut = [], 0
    while debut < len(mots):
        out.append(" ".join(mots[debut : debut + taille]))
        if debut + taille >= len(mots):
            break
        debut += taille - chev
    return out


def decouper(texte: str, source: str, tp: str) -> list[Chunk]:
    """Découpe un document : par section, puis par fenêtre si la section est longue."""
    chunks: list[Chunk] = []
    for titre, contenu in sections_markdown(texte):
        for i, morceau in enumerate(fenetres(contenu.split(), MOTS_MAX, CHEVAUCHEMENT)):
            chunks.append(Chunk(
                texte=f"{titre}\n{morceau}",        # le titre dans le texte aide l'embedding
                metadata={"source": source, "tp": tp, "section": titre, "partie": i},
            ))
    for n, c in enumerate(chunks):
        c.metadata["chunk_id"] = f"{source}#{n}"
    return chunks

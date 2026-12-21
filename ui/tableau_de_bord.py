"""Onglet « Tableau de bord » : le modèle de sentiment (TP5), le RAG (TP7) et la session en cours.

Les mesures viennent de ui/donnees/tableau_de_bord.json, écrit par
scripts/exporter_tableau_de_bord.py ; l'interface ne lit jamais mlflow.db.
"""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DONNEES = Path(__file__).resolve().parent / "donnees" / "tableau_de_bord.json"
BLEU, GRIS = "#257de0", "#777777"   # lisibles sur fond clair et sur fond sombre
CIBLES = {"exactitude_citations": 0.8, "fidelite_mots_cles": 0.7, "abstention_hors_corpus": 0.8}
MESURES_RAG = {"rappel_k": "Bon passage retrouvé", "exactitude_citations": "Bonne source citée",
               "fidelite_mots_cles": "Mots-clés attendus présents",
               "abstention_hors_corpus": "Abstention hors du cours"}


def virgule(valeur: float, decimales: int = 2) -> str:
    return f"{valeur:.{decimales}f}".replace(".", ",")


def charger(chemin: Path = DONNEES) -> dict | None:
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def table_essais(essais: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{
        "Configuration": ("mots seuls" if e["ngram_max"] == 1 else f"n-grammes 1 à {e['ngram_max']}")
                         + f", min_df {e['min_df']}"
                         + (" (champion)" if e["champion"] else ""),
        "F1 macro": e["f1_macro"], "Étiquette": virgule(e["f1_macro"]),
        "Runs": e["runs"], "Champion": e["champion"],
    } for e in essais]).sort_values("F1 macro", ascending=False, ignore_index=True)


def table_rag(rag: dict) -> pd.DataFrame:
    return pd.DataFrame([{"Mesure": nom, "Résultat": rag[cle], "Étiquette": f"{rag[cle]:.0%}",
                          "Cible": CIBLES.get(cle)} for cle, nom in MESURES_RAG.items()])


def barres(table: pd.DataFrame, categorie: str, valeur: str, axe: alt.Axis, domaine: list[float],
           couleur=None, infobulle: list | None = None,
           x_valeur: float | None = None) -> alt.LayerChart:
    """Barres horizontales fines, détail au survol. La valeur est écrite au bout de la barre, ou en
    colonne à `x_valeur` quand un repère vertical la couperait."""
    base = alt.Chart(table).encode(
        y=alt.Y(f"{categorie}:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, ticks=False)),
        x=alt.X(f"{valeur}:Q", title=None, axis=axe, scale=alt.Scale(domain=domaine)),
        tooltip=infobulle or [categorie, valeur])
    return (base.mark_bar(size=18, cornerRadiusEnd=4).encode(color=couleur or alt.value(BLEU))
            + base.mark_text(align="left", dx=6, fontSize=13, color=GRIS).encode(
                text="Étiquette:N", **({} if x_valeur is None else {"x": alt.datum(x_valeur)})))


def graphique_essais(table: pd.DataFrame, seuil: float) -> alt.LayerChart:
    couleur = alt.condition("datum.Champion", alt.value(BLEU), alt.value(GRIS))
    axe = alt.Axis(values=[0, 0.25, 0.5, 0.75, 1], format=".2~f", labelExpr="replace(datum.label, '.', ',')")
    repere = alt.Chart(pd.DataFrame({"x": [seuil], "nom": [f"seuil {virgule(seuil)}"]}))
    trait = repere.mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=GRIS).encode(x="x:Q", tooltip=["nom"])
    nom = repere.mark_text(dy=-8, baseline="bottom", fontSize=12, color=GRIS).encode(
        x="x:Q", y=alt.value(0), text="nom")
    return (barres(table, "Configuration", "F1 macro", axe, [0, 1.08], couleur,
                   ["Configuration", "F1 macro", "Runs"], x_valeur=1) + trait + nom).properties(height=alt.Step(38))


def graphique_rag(table: pd.DataFrame) -> alt.LayerChart:
    axe = alt.Axis(values=[0, 0.25, 0.5, 0.75, 1], format=".0%")
    infobulle = ["Mesure", alt.Tooltip("Résultat:Q", format=".0%"), alt.Tooltip("Cible:Q", format=".0%")]
    cible = alt.Chart(table.dropna(subset=["Cible"])).mark_tick(
        thickness=2, size=28, color=GRIS).encode(y=alt.Y("Mesure:N", sort=None), x="Cible:Q", tooltip=infobulle)
    return (barres(table, "Mesure", "Résultat", axe, [0, 1.08], None, infobulle)
            + cible).properties(height=alt.Step(38))


def afficher_session(verdicts: list[str]) -> None:
    st.subheader("Avis analysés pendant cette session")
    if not verdicts:
        st.caption("Aucun pour l'instant : analysez un avis ou un fichier, le compte apparaît ici.")
        return
    noms = {"POSITIVE": "Positifs", "NEGATIVE": "Négatifs", "INDETERMINE": "À vérifier par un humain"}
    for colonne, (label, nom) in zip(st.columns(len(noms)), noms.items(), strict=True):
        colonne.metric(nom, verdicts.count(label))


def afficher(verdicts: list[str]) -> None:
    afficher_session(verdicts)
    donnees = charger()
    if donnees is None:
        st.info("Mesures absentes : python scripts/exporter_tableau_de_bord.py")
        return

    modele, rag = donnees["modele"], donnees["rag"]
    st.subheader("Modèle de sentiment")
    colonnes = st.columns(3)
    colonnes[0].metric("F1 macro", virgule(modele["f1_macro"]))
    colonnes[1].metric("Avis bien classés", f"{modele['accuracy']:.0%}")
    colonnes[2].metric("Négatifs détectés", f"{modele['recall_negative']:.0%}")
    st.caption(f"Version {donnees['version_champion']} du registre MLflow, mesurée sur {modele['n_test']} avis de test : "
               "un seul avis déplace le score de 2 à 3 points.")

    essais = table_essais(donnees["essais"])
    st.markdown("**F1 macro des configurations essayées**")
    st.altair_chart(graphique_essais(essais, modele["seuil_f1"]), use_container_width=True)

    st.subheader("Assistant du cours")
    mesures = table_rag(rag)
    st.markdown(f"**Résultats sur {rag['questions']} questions de test**")
    st.altair_chart(graphique_rag(mesures), use_container_width=True)
    st.caption("Trait gris : cible du TP7. Mesuré le " + "/".join(reversed(rag["date"].split("-")))
               + f" avec {rag['modele_llm']}.")

    with st.expander("Voir les chiffres"):
        st.dataframe(essais[["Configuration", "F1 macro", "Runs"]], hide_index=True, use_container_width=True)
        st.dataframe(mesures[["Mesure", "Résultat", "Cible"]], hide_index=True, use_container_width=True)



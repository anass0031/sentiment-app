"""Interface Streamlit (TP5, assistant et tableau de bord ajoutés après le TP7) : elle appelle l'API, jamais le modèle.

Lancer, API déjà démarrée dans un autre terminal : streamlit run ui/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # pour importer ui.client

import pandas as pd
import streamlit as st

from ui import assistant, client, tableau_de_bord

st.set_page_config(page_title="Analyse de sentiment")
st.title("Analyse de sentiment des avis")

session = client.creer_session()
etat = client.sante(session)
if etat.ok:
    st.caption(f"API prête : {etat.message}")
else:
    st.error(etat.message)

onglet_avis, onglet_lot, onglet_cours, onglet_bord = st.tabs(
    ["Un avis", "Un fichier d'avis", "Assistant du cours", "Tableau de bord"])
verdicts = st.session_state.setdefault("verdicts", [])  # avis saisis un par un
lots = st.session_state.setdefault("lots", {})  # réponses déjà obtenues, par fichier déposé

with onglet_avis:
    texte = st.text_area("Avis client")
    if st.button("Analyser"):
        reponse = client.predire(session, texte)
        if reponse.ok and reponse.label is not None and reponse.score is not None:
            verdicts.append(reponse.label)
            st.metric(client.VERDICTS[reponse.label], f"{reponse.score:.0%}")
            if reponse.label == "INDETERMINE":
                st.info("La confiance est sous le seuil d'abstention : un humain doit trancher.")
        elif reponse.message == client.REFUS:
            st.warning(reponse.message)
        else:
            st.error(reponse.message)

with onglet_lot:
    fichier = st.file_uploader("Fichier CSV avec une colonne text", type="csv")
    if fichier is not None:
        avis = pd.read_csv(fichier)
        if "text" not in avis.columns:
            st.error("Colonne text absente du fichier.")
        else:
            # Streamlit relance toute la page à chaque action : on ne rappelle pas l'API pour un
            # fichier déjà analysé, sauf si une panne a empêché de répondre.
            if fichier.file_id not in lots:
                reponses = client.predire_lot(session, avis["text"].astype(str).tolist())
                if not any(r.message in client.PANNES for r in reponses):
                    lots[fichier.file_id] = reponses
            else:
                reponses = lots[fichier.file_id]
            avis["verdict"] = [client.VERDICTS[r.label] if r.ok and r.label else r.message for r in reponses]
            avis["confiance"] = [r.score for r in reponses]
            st.dataframe(avis, use_container_width=True)
            st.subheader("Répartition des verdicts")
            st.bar_chart(avis["verdict"].value_counts())
            st.subheader("Distribution de la confiance")
            tranches = pd.cut(avis["confiance"], bins=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
                              labels=["0,5 à 0,6", "0,6 à 0,7", "0,7 à 0,8", "0,8 à 0,9", "0,9 à 1"])
            st.bar_chart(tranches.value_counts().sort_index())
            st.caption("Sous 0,6 : avis renvoyés à un humain.")
            st.download_button("Télécharger les résultats", avis.to_csv(index=False),
                               file_name="resultats.csv", mime="text/csv")

with onglet_cours:
    assistant.afficher(session)

with onglet_bord:
    tableau_de_bord.afficher(verdicts + [r.label for lot in lots.values() for r in lot if r.ok and r.label])

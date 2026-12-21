"""Onglet « Assistant du cours » (TP7) : une question, une réponse citée par le RAG de l'API."""
import re

import httpx
import pandas as pd
import streamlit as st

from ui import client


def brut(texte: str) -> str:
    """Neutralise le Markdown : une réponse du modèle ou un document du corpus ne doit pouvoir
    afficher ni image distante ni lien déguisé (injection indirecte, TP7 T8)."""
    return re.sub(r"([\\`*_{}\[\]()#+\-!|<>$~:])", r"\\\1", texte)


def afficher(session: httpx.Client) -> None:
    etat = client.etat_rag(session)
    if not etat.ok:
        st.info(etat.message)
        return
    st.caption(f"{etat.chunks} passages indexés, modèle {etat.modele}"
               + (", exécuté sur cette machine" if etat.local else ", hébergé à distance"))
    with st.form("question_cours"):
        question = st.text_input("Votre question sur le cours", max_chars=500,
                                 placeholder="Que garantit le mode JSON et que ne garantit-il pas ?")
        envoyee = st.form_submit_button("Poser la question")
    if envoyee:
        with st.spinner("Recherche dans le cours, puis rédaction de la réponse"):
            st.session_state["reponse_cours"] = (question, client.interroger_cours(session, question))
    if "reponse_cours" not in st.session_state:
        return

    posee, reponse = st.session_state["reponse_cours"]
    if not reponse.ok:
        st.error(reponse.message)
        return
    st.markdown(f"**{brut(posee)}**")
    if reponse.hors_corpus:
        st.warning("L'assistant s'abstient : il n'a pas pu appuyer de réponse sur le cours.")
    st.markdown(brut(reponse.texte))
    for citation in reponse.citations:
        st.markdown(f"> {brut(' '.join(citation['extrait'].split()))}")
        st.caption(brut(f"{citation['source']}, {citation['section']}"))
    if reponse.passages:
        with st.expander("Passages retrouvés dans le cours"):
            st.dataframe(pd.DataFrame(reponse.passages).rename(columns={
                "source": "Document", "section": "Section", "score": "Similarité"}),
                hide_index=True, use_container_width=True)

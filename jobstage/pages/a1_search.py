"""A1 — Search offers (city / contract type / sector / skills / keyword)."""

import math

import streamlit as st

from .. import queries as q
from ..components import offer_card
from ..config import C_OFF, DB_NAME, KNOWN_SKILLS, MAX_OFFERS_PER_PAGE, MONGO_URI
from ..db import distinct_values
from ..styles import hero, kpi_row, section


def render(user=None):
    st.markdown(hero(
        "Search offers",
        "Filter the catalogue by city, contract type, sector, skills or keyword.",
        tag="A1 · Search offers"), unsafe_allow_html=True)

    villes = ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "ville")
    types = ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "type")
    secteurs = ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "secteur")

    c1, c2, c3 = st.columns(3)
    ville = c1.selectbox("City", villes)
    type_ = c2.selectbox("Contract type", types)
    secteur = c3.selectbox("Sector", secteurs)

    c4, c5, c6 = st.columns([2, 2, 1])
    keyword = c4.text_input("Keyword", placeholder="e.g. Data, Développeur…")
    competences = c5.multiselect("Skills", KNOWN_SKILLS)
    per_page = c6.number_input("Per page", 5, 50, MAX_OFFERS_PER_PAGE, step=5)

    page = st.number_input("Page", 1, 100000, 1, step=1)

    filters = dict(
        ville=None if ville == "All" else ville,
        type_=None if type_ == "All" else type_,
        secteur=None if secteur == "All" else secteur,
        competences=competences or None,
        text=keyword or None,
    )
    skip = (int(page) - 1) * int(per_page)

    with st.spinner("Searching offers…"):
        results, total = q.search_offers(limit=int(per_page), skip=skip, **filters)

    pages = max(1, math.ceil((total or 0) / int(per_page)))
    kpi_row([
        ("Matching offers", f"{total:,}" if total is not None else "—", "🔎"),
        ("Shown", f"{len(results)}", "📄"),
        ("Page", f"{int(page)} / {pages:,}", "📑"),
    ])
    st.write("")

    section("Results", f"{len(results)} offers on this page")
    if not results:
        st.info("No offer matches these filters. Try widening your search.")
        return

    for offer in results:
        offer_card(offer)

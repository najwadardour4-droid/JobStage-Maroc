"""A5 — Most requested skills across the platform."""

import pandas as pd
import streamlit as st

from .. import charts
from .. import queries as q
from ..config import C_OFF, DB_NAME, MONGO_URI
from ..db import distinct_values
from ..styles import hero, section


def render(user=None):
    st.markdown(hero(
        "Most requested skills",
        "The skills employers ask for the most — globally or per sector.",
        tag="A5 · Skill demand"), unsafe_allow_html=True)

    c1, c2 = st.columns([2, 1])
    secteur = c1.selectbox("Sector", ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "secteur"))
    limit = c2.slider("Top N skills", 5, 26, 15)

    rows = q.top_skills(limit=int(limit), secteur=None if secteur == "All" else secteur)
    if not rows:
        st.info("No data available for this filter.")
        return

    df = pd.DataFrame(rows).rename(columns={"skill": "Skill", "count": "Offers"})
    section("Ranking", "Computed with $unwind + $group on the offers collection")
    st.plotly_chart(charts.bar(df, "Skill", "Offers", horizontal=True, height=460),
                    width="stretch")
    st.dataframe(df, width="stretch", hide_index=True)

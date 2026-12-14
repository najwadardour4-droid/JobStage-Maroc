"""A4 — Recommended offers based on the candidate's skills."""

import pandas as pd
import streamlit as st

from .. import charts
from .. import queries as q
from ..components import offer_card
from ..config import KNOWN_SKILLS
from ..styles import hero, section


def render(user):
    st.markdown(hero(
        "Recommended for you",
        "Offers ranked by how well they match your skills.",
        tag="A4 · Recommendations"), unsafe_allow_html=True)

    cid = user.get("candidat_id")
    if not cid:
        st.info("Your account is not linked to a candidate profile yet.")
        return

    skills = q.candidate_skills(cid)
    _skills_editor(cid, skills)
    skills = q.candidate_skills(cid)
    st.divider()

    section("Your recommendations", "Computed with $setIntersection on your skills")
    if not skills:
        st.warning("Add at least one skill above to receive recommendations.")
        return

    recs = q.recommended_offers(cid, limit=12)
    if not recs:
        st.info("No offer currently matches your skills.")
        return

    df = pd.DataFrame([{
        "label": (r.get("titre") or "")[:28],
        "match": r.get("match_count", 0),
    } for r in recs])
    st.plotly_chart(charts.bar(df, "label", "match", height=300), width="stretch")

    for offer in recs:
        offer_card(offer, offer.get("match_count"))


def _skills_editor(cid, skills):
    section("My skills", "Keep them up to date for better matches")
    if skills:
        chips = "".join(f"<span class='skill'>{s}</span>" for s in skills)
        st.markdown(f"<div style='margin-bottom:8px'>{chips}</div>",
                    unsafe_allow_html=True)
    with st.form("skills_form"):
        selected = st.multiselect("Skills", KNOWN_SKILLS, default=skills)
        submitted = st.form_submit_button("Save skills", type="primary")
    if submitted:
        q.update_candidate_skills(cid, selected)
        st.success("Your skills have been updated.")
        st.rerun()

"""Company — publish and manage offers."""

import pandas as pd
import streamlit as st

from .. import queries as q
from ..config import KNOWN_SKILLS, OFFER_TYPES, SECTORS
from ..styles import hero, kpi_row, section


def render(user):
    st.markdown(hero(
        "My offers",
        "Publish a new offer and keep track of the ones already online.",
        tag="Company"), unsafe_allow_html=True)

    eid = user.get("entreprise_id")
    if not eid:
        st.info("Your account is not linked to a company profile yet.")
        return

    offers = q.offers_for_company(eid, limit=200)
    totals = q.company_total_applications(eid)
    kpi_row([
        ("My offers", f"{len(offers):,}", "💼"),
        ("Applications received", f"{totals:,}", "📨"),
    ])
    st.write("")

    _create_form(eid)

    section("Published offers", "Most recent first")
    if not offers:
        st.info("You have not published any offer yet.")
        return
    df = pd.DataFrame([{
        "Title": o.get("titre"),
        "City": o.get("ville"),
        "Type": o.get("type"),
        "Sector": o.get("secteur"),
        "Salary": o.get("remuneration"),
        "Applications": o.get("nb_candidatures", 0),
        "Published": o.get("date_publication"),
    } for o in offers])
    st.dataframe(df, width="stretch", hide_index=True)


def _create_form(eid):
    with st.expander("➕ Publish a new offer", expanded=False):
        with st.form("create_offer"):
            titre = st.text_input("Job title", placeholder="e.g. Data Analyst")
            c1, c2, c3 = st.columns(3)
            ville = c1.text_input("City", value="Casablanca")
            type_ = c2.selectbox("Contract type", OFFER_TYPES)
            secteur = c3.selectbox("Sector", SECTORS)
            c4, c5 = st.columns(2)
            remuneration = c4.number_input("Monthly salary (MAD)", 0, 100000, 6000, step=500)
            duree = c5.number_input("Duration (months)", 0, 36, 6)
            competences = st.multiselect("Required skills", KNOWN_SKILLS)
            description = st.text_area("Description", max_chars=1000)
            submitted = st.form_submit_button("Publish offer", type="primary")

        if submitted:
            errors = []
            if not titre.strip():
                errors.append("Job title is required.")
            if not ville.strip():
                errors.append("City is required.")
            if not competences:
                errors.append("Select at least one required skill.")
            if errors:
                for err in errors:
                    st.error(err)
                return
            try:
                q.create_offer(eid, titre.strip(), ville.strip(), type_, secteur,
                               competences, int(remuneration), int(duree), description)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not create the offer: {exc}")
                return
            st.success("Offer published successfully.")
            st.rerun()

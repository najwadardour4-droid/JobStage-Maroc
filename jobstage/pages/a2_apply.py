"""A2 — Apply to an offer (topic transaction) + my applications."""

import pandas as pd
import streamlit as st

from .. import queries as q
from ..components import offer_card
from ..config import C_OFF, DB_NAME, MONGO_URI
from ..db import distinct_values
from ..styles import hero, section


def render(user):
    st.markdown(hero(
        "Apply to an offer",
        "Pick an open offer, write a short cover letter and submit your application.",
        tag="A2 · Apply"), unsafe_allow_html=True)

    cid = user.get("candidat_id")
    if not cid:
        st.info("Your account is not linked to a candidate profile yet.")
        return

    _apply_block(cid)
    st.divider()
    _my_applications(cid)


# --------------------------------------------------------------------------- #
#  Apply
# --------------------------------------------------------------------------- #
def _apply_block(cid):
    section("Find an offer to apply to", "Narrow the list then select one")

    c1, c2, c3 = st.columns(3)
    keyword = c1.text_input("Keyword", placeholder="e.g. Data")
    ville = c2.selectbox("City", ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "ville"))
    type_ = c3.selectbox("Contract type", ["All"] + distinct_values(MONGO_URI, DB_NAME, C_OFF, "type"))

    results, total = q.search_offers(
        ville=None if ville == "All" else ville,
        type_=None if type_ == "All" else type_,
        text=keyword or None, limit=40, with_total=True)

    if not results:
        st.warning("No offer found for these criteria.")
        return

    labels = {}
    for offer in results:
        comp = (offer.get("entreprise") or {}).get("nom", "")
        labels[str(offer["_id"])] = f"{offer.get('titre')} — {comp} ({offer.get('ville')})"

    choice = st.selectbox(f"Select an offer ({len(results)} shown)",
                          options=list(labels.keys()),
                          format_func=lambda k: labels[k])
    offer = next((o for o in results if str(o["_id"]) == choice), None)
    if not offer:
        return

    offer_card(offer)

    already = q.has_applied(offer["_id"], cid)
    if already:
        st.warning("You have already applied to this offer.")
        return

    with st.form("apply_form"):
        letter = st.text_area("Cover letter (optional)", max_chars=500,
                              placeholder="Why are you a good fit for this role?")
        submitted = st.form_submit_button("Submit application", type="primary")

    if submitted:
        ok, info = q.apply_to_offer(offer["_id"], cid, letter)
        if ok:
            note = " (sequential write — standalone MongoDB has no transactions)" \
                if info == "fallback" else ""
            st.success(f"Application submitted successfully{note}.")
            st.rerun()
        else:
            st.error(f"Could not submit the application: {info}")


# --------------------------------------------------------------------------- #
#  My applications
# --------------------------------------------------------------------------- #
def _my_applications(cid):
    section("My applications", "Every offer you have applied to")
    rows = q.candidate_applications(cid, limit=100)
    if not rows:
        st.info("You have not applied to any offer yet.")
        return

    df = pd.DataFrame([{
        "Offer": r.get("offre", {}).get("titre"),
        "Company": (r.get("offre", {}).get("entreprise") or {}).get("nom"),
        "City": r.get("offre", {}).get("ville"),
        "Applied on": r.get("date_candidature"),
        "Status": r.get("statut"),
    } for r in rows])
    st.dataframe(df, width="stretch", hide_index=True)

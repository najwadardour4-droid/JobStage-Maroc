"""A3 — Applications received (per offer, with status management)."""

import pandas as pd
import streamlit as st

from .. import queries as q
from ..config import APPLICATION_STATUSES
from ..styles import hero, kpi_row, section


def render(user):
    st.markdown(hero(
        "Applications received",
        "Review every application for your offers and update its status.",
        tag="A3 · Applications"), unsafe_allow_html=True)

    eid = user.get("entreprise_id")
    if not eid:
        st.info("Your account is not linked to a company profile yet.")
        return

    offers = q.offers_for_company(eid, limit=200)
    if not offers:
        st.info("You have no offer yet. Create one from the “My offers” page.")
        return

    # --- overview ---------------------------------------------------------- #
    total = q.company_total_applications(eid)
    stats = q.company_applications_stats(eid)
    pending = next((s["count"] for s in stats if s["statut"] == "En attente"), 0)
    kpi_row([
        ("My offers", f"{len(offers):,}", "💼"),
        ("Applications", f"{total:,}", "📨"),
        ("Pending review", f"{pending}", "⏳"),
    ])
    st.write("")

    section("Applications by offer", "Select an offer to review its applicants")
    labels = {str(o["_id"]): f"{o.get('titre')} · {o.get('nb_candidatures', 0)} applications"
              for o in offers}
    choice = st.selectbox("Offer", options=list(labels.keys()),
                          format_func=lambda k: labels[k])
    offer_id = q.oid(choice)

    apps = q.applications_for_offer(offer_id, limit=200)
    if not apps:
        st.info("No application received for this offer yet.")
        return

    c1, c2 = st.columns([2, 1])
    with c2:
        section("Status breakdown")
        cnt = {}
        for a in apps:
            cnt[a.get("statut")] = cnt.get(a.get("statut"), 0) + 1
        df = pd.DataFrame([{"Status": k, "Count": v} for k, v in cnt.items()])
        st.dataframe(df, width="stretch", hide_index=True)

    with c1:
        section("Applicants", "Enriched with the candidate profile ($lookup + $unwind)")
        rows = [{
            "Candidate": f"{(a.get('candidat') or {}).get('prenom', '')} "
                         f"{(a.get('candidat') or {}).get('nom', '')}".strip(),
            "Email": (a.get("candidat") or {}).get("email"),
            "City": (a.get("candidat") or {}).get("ville"),
            "Skills": ", ".join((a.get("candidat") or {}).get("competences", [])[:4]),
            "Applied on": a.get("date_candidature"),
            "Status": a.get("statut"),
        } for a in apps]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    # --- status update ----------------------------------------------------- #
    section("Update an application status", "Move a candidate through the pipeline")
    app_labels = {str(a["_id"]): f"{(a.get('candidat') or {}).get('prenom', '')} "
                                 f"{(a.get('candidat') or {}).get('nom', '')} — {a.get('statut')}"
                  for a in apps}
    with st.form("status_form"):
        col1, col2 = st.columns(2)
        with col1:
            app_choice = st.selectbox("Application", options=list(app_labels.keys()),
                                      format_func=lambda k: app_labels[k])
        with col2:
            new_status = st.selectbox("New status", APPLICATION_STATUSES)
        submitted = st.form_submit_button("Update status", type="primary")
    if submitted:
        q.update_application_status(q.oid(app_choice), new_status)
        st.success("Status updated.")
        st.rerun()

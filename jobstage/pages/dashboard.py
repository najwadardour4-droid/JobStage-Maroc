"""Role-aware dashboard with KPI cards and interactive charts."""

import pandas as pd
import streamlit as st

from .. import charts
from .. import queries as q
from ..components import offer_card
from ..config import C_CAND, C_CANDI, C_ENT, C_OFF, DB_NAME, MONGO_URI
from ..db import collection_counts
from ..styles import hero, kpi_row, section


def render(user):
    role = user.get("role")
    if role == "Admin":
        _admin()
    elif role == "Company":
        _company(user)
    else:
        _candidate(user)


# --------------------------------------------------------------------------- #
#  Admin
# --------------------------------------------------------------------------- #
def _admin():
    st.markdown(hero("Platform overview",
                     "Global KPIs across companies, offers, candidates and applications.",
                     tag="Admin dashboard"), unsafe_allow_html=True)
    counts = collection_counts(MONGO_URI, DB_NAME)
    kpi_row([
        ("Offers", f"{counts[C_OFF]:,}", "💼", "open + closed"),
        ("Companies", f"{counts[C_ENT]:,}", "🏢", "registered"),
        ("Candidates", f"{counts[C_CAND]:,}", "🎓", "profiles"),
        ("Applications", f"{counts[C_CANDI]:,}", "📨", "submitted"),
    ])
    st.write("")

    c1, c2 = st.columns(2)
    with c1:
        section("Offers by city", "Top 10 cities")
        df = pd.DataFrame(q.offers_by_city(10))
        st.plotly_chart(charts.bar(df, "ville", "count", height=330), width="stretch")
    with c2:
        section("Offers by contract type", "Distribution")
        df = pd.DataFrame(q.offers_by_type())
        st.plotly_chart(charts.donut(df, "type", "count", height=330), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        section("Applications per month", "Activity trend")
        df = pd.DataFrame(q.applications_by_month(12))
        st.plotly_chart(charts.line(df, "month", "count", height=330), width="stretch")
    with c4:
        section("Average salary by sector", "MAD / month")
        df = pd.DataFrame(q.average_salary_by_sector(10))
        st.plotly_chart(charts.bar(df, "secteur", "avg", horizontal=True, height=330),
                        width="stretch")

    section("Top companies", "By number of offers published")
    df = pd.DataFrame(q.top_companies_by_offers(8))
    if not df.empty:
        df.columns = ["Company", "Offers", "Applications"]
        st.dataframe(df, width="stretch", hide_index=True)


# --------------------------------------------------------------------------- #
#  Candidate
# --------------------------------------------------------------------------- #
def _candidate(user):
    st.markdown(hero(f"Welcome back, {user.get('full_name', '')}",
                     "Your job search at a glance.", tag="Candidate"), unsafe_allow_html=True)
    cid = user.get("candidat_id")
    if not cid:
        st.info("Your account is not linked to a candidate profile yet.")
        return

    total = q.count_candidate_applications(cid)
    recs = q.recommended_offers(cid, 6)
    status = q.candidate_status_counts(cid)
    skills = q.candidate_skills(cid)
    pending = next((s["count"] for s in status if s["statut"] == "En attente"), 0)
    kpi_row([
        ("My applications", f"{total:,}", "📨"),
        ("Recommended", f"{len(recs)}", "🎯", "skill-based"),
        ("My skills", f"{len(skills)}", "🧠"),
        ("Pending", f"{pending}", "⏳"),
    ])
    st.write("")

    c1, c2 = st.columns([1, 2])
    with c1:
        section("Applications by status")
        if status:
            df = pd.DataFrame(status)
            df.columns = ["Status", "Count"]
            st.plotly_chart(charts.donut(df, "Status", "Count", height=320), width="stretch")
        else:
            st.info("No application yet.")
    with c2:
        section("Recommended for you", "Best skill matches")
        if recs:
            df = pd.DataFrame(recs)
            df["label"] = df["titre"].str.slice(0, 26)
            st.plotly_chart(charts.bar(df, "label", "match_count", height=320), width="stretch")
        else:
            st.info("Add skills to your profile to get recommendations.")

    section("Latest recommendations")
    for offer in recs[:4]:
        offer_card(offer, offer.get("match_count"))


# --------------------------------------------------------------------------- #
#  Company
# --------------------------------------------------------------------------- #
def _company(user):
    st.markdown(hero(f"{user.get('full_name', '')}",
                     "Manage your offers and track the applications you receive.",
                     tag="Company"), unsafe_allow_html=True)
    eid = user.get("entreprise_id")
    if not eid:
        st.info("Your account is not linked to a company profile yet.")
        return

    n_offers = q.count_offers_for_company(eid)
    total_apps = q.company_total_applications(eid)
    stats = q.company_applications_stats(eid)
    pending = next((s["count"] for s in stats if s["statut"] == "En attente"), 0)
    kpi_row([
        ("My offers", f"{n_offers:,}", "💼"),
        ("Applications received", f"{total_apps:,}", "📨"),
        ("Pending review", f"{pending}", "⏳"),
        ("Avg / offer", f"{(total_apps / n_offers):.1f}" if n_offers else "0", "📈"),
    ])
    st.write("")

    c1, c2 = st.columns(2)
    with c1:
        section("Applications per offer", "Top offers")
        per = q.company_applications_per_offer(eid, 8)
        if per:
            df = pd.DataFrame(per)
            df["label"] = df["titre"].str.slice(0, 24)
            st.plotly_chart(charts.bar(df, "label", "count", height=330), width="stretch")
        else:
            st.info("No offer yet.")
    with c2:
        section("Applications by status")
        if stats:
            df = pd.DataFrame(stats)
            df.columns = ["Status", "Count"]
            st.plotly_chart(charts.donut(df, "Status", "Count", height=330), width="stretch")
        else:
            st.info("No application received yet.")

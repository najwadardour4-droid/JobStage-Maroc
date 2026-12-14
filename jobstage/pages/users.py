"""Admin — platform users."""

import pandas as pd
import streamlit as st

from .. import auth
from ..config import ROLES
from ..styles import hero, kpi_row, section


def render(user=None):
    st.markdown(hero(
        "Platform users",
        "Accounts created through the platform (auth store: `users`).",
        tag="Admin"), unsafe_allow_html=True)

    users = auth.all_users(limit=1000)
    counts = {r: sum(1 for u in users if u.get("role") == r) for r in ROLES}
    kpi_row([
        ("Total users", f"{len(users):,}", "👥"),
        ("Candidates", f"{counts.get('Candidate', 0):,}", "🎓"),
        ("Companies", f"{counts.get('Company', 0):,}", "🏢"),
        ("Admins", f"{counts.get('Admin', 0):,}", "👑"),
    ])
    st.write("")

    role = st.selectbox("Filter by role", ["All"] + list(ROLES))
    rows = users if role == "All" else [u for u in users if u.get("role") == role]

    section("Accounts", f"{len(rows)} user(s)")
    if not rows:
        st.info("No user for this filter.")
        return
    df = pd.DataFrame([{
        "Full name": u.get("full_name"),
        "Email": u.get("email"),
        "Role": u.get("role"),
        "Linked profile": "Yes" if (u.get("candidat_id") or u.get("entreprise_id")) else "—",
        "Created": u.get("created_at"),
    } for u in rows])
    st.dataframe(df, width="stretch", hide_index=True)

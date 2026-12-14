"""
app.py — JobStage · Morocco Job & Internship Platform.

Premium Streamlit application (PyMongo + bcrypt + Plotly) with three roles
(Candidate / Company / Admin), a role-based dashboard and the full feature set:

    A1  Search offers
    A2  Apply to an offer            (topic transaction)
    A3  Applications received        ($lookup + $unwind)
    A4  Recommended offers by skills ($setIntersection)
    A5  Most requested skills        ($unwind + $group)
    E3  Aggregation lab
    E4  Indexes & explain() executionStats

Run:
    streamlit run app.py
"""

import streamlit as st

from jobstage import auth
from jobstage.config import DB_NAME, MONGO_URI, ROLE_ADMIN, ROLE_CANDIDATE, ROLE_COMPANY
from jobstage.db import check_connection, server_info
from jobstage.pages import (
    a1_search,
    a2_apply,
    a3_applications,
    a4_recommended,
    a5_skills,
    company_offers,
    dashboard,
    e3_aggregation,
    e4_indexes,
    users,
)
from jobstage.pages import auth as auth_page
from jobstage.styles import brand, inject_theme, role_badge

# --------------------------------------------------------------------------- #
#  Page setup
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="JobStage — Morocco Jobs & Internships",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()

ALL_ROLES = (ROLE_CANDIDATE, ROLE_COMPANY, ROLE_ADMIN)

# Navigation: label, icon, render function and the roles allowed to see it.
NAV = [
    {"icon": "📊", "label": "Dashboard", "fn": dashboard.render, "roles": ALL_ROLES},
    {"icon": "🔎", "label": "Search offers (A1)", "fn": a1_search.render, "roles": ALL_ROLES},
    {"icon": "📨", "label": "Apply to an offer (A2)", "fn": a2_apply.render,
     "roles": (ROLE_CANDIDATE,)},
    {"icon": "🎯", "label": "Recommended (A4)", "fn": a4_recommended.render,
     "roles": (ROLE_CANDIDATE,)},
    {"icon": "📥", "label": "Applications received (A3)", "fn": a3_applications.render,
     "roles": (ROLE_COMPANY,)},
    {"icon": "💼", "label": "My offers", "fn": company_offers.render,
     "roles": (ROLE_COMPANY,)},
    {"icon": "🏆", "label": "Most requested skills (A5)", "fn": a5_skills.render,
     "roles": ALL_ROLES},
    {"icon": "🧪", "label": "Aggregation lab (E3)", "fn": e3_aggregation.render,
     "roles": (ROLE_ADMIN,)},
    {"icon": "⚡", "label": "Indexes & explain (E4)", "fn": e4_indexes.render,
     "roles": (ROLE_ADMIN,)},
    {"icon": "👥", "label": "Users", "fn": users.render, "roles": (ROLE_ADMIN,)},
]


# --------------------------------------------------------------------------- #
#  Connection guard
# --------------------------------------------------------------------------- #
_ok, _err = check_connection(MONGO_URI)
if not _ok:
    st.error("Cannot reach MongoDB. Please make sure the server is running.")
    st.code(f"URI   : {MONGO_URI}\nError : {_err}")
    st.stop()


# --------------------------------------------------------------------------- #
#  Auth gate
# --------------------------------------------------------------------------- #
if not auth.current_user():
    auth_page.render()
    st.stop()

user = auth.current_user()
role = user.get("role")
allowed = [n for n in NAV if role in n["roles"]]


# --------------------------------------------------------------------------- #
#  Sidebar
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown(brand("JobStage"), unsafe_allow_html=True)
    st.markdown(
        "<div class='card' style='padding:14px 16px;margin-bottom:10px'>"
        f"<div style='font-weight:700;color:#eaf2ff'>{user.get('full_name', '')}</div>"
        f"<div class='muted' style='font-size:12.5px'>{user.get('email', '')}</div>"
        f"<div style='margin-top:8px'>{role_badge(role)}</div></div>",
        unsafe_allow_html=True,
    )

    labels = [f"{n['icon']}  {n['label']}" for n in allowed]
    choice = st.radio("Navigation", labels, label_visibility="collapsed", key="nav")

    st.divider()
    if st.button("🚪  Sign out", width="stretch"):
        auth.logout()
        st.rerun()

    info = server_info(MONGO_URI)
    rs = info.get("replica_set") or "standalone"
    st.caption(f"DB **{DB_NAME}** · MongoDB {info.get('version', '?')} · {rs}")


# --------------------------------------------------------------------------- #
#  Page dispatch
# --------------------------------------------------------------------------- #
selected = allowed[labels.index(choice)]
selected["fn"](user)

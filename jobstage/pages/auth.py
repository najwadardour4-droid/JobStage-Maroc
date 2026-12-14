"""Login / registration screen (premium split layout)."""

import streamlit as st

from .. import auth
from ..config import KNOWN_SKILLS, OFFER_TYPES, SECTORS
from ..styles import brand

_TESTIMONIAL = """
<div class='auth-hero'>
  <h2>Find the right<br/>internship in Morocco.</h2>
  <p style='color:#eafff9;font-size:15px;line-height:1.6'>
    10 000+ offers, 1 500 companies and smart skill-based matching —
    all in one place.
  </p>
  <div class='q'>“JobStage matched me with a PFE in three days.
     The skill recommendations were spot on.”</div>
  <div class='who'>Najwa Dardour</div>
  <div class='role'>Data Analyst — Casablanca</div>
</div>
"""


def render():
    st.markdown("<div style='height:5vh'></div>", unsafe_allow_html=True)
    left, right = st.columns([1.05, 1], gap="large")

    with left:
        st.markdown(brand("JobStage"), unsafe_allow_html=True)
        st.markdown(
            "<div class='login-brand'>Welcome back</div>"
            "<div class='login-sub'>Sign in or create your account to continue.</div>",
            unsafe_allow_html=True,
        )
        tab_login, tab_register = st.tabs(["Sign in", "Create account"])
        with tab_login:
            _login_form()
        with tab_register:
            _register_form()

    with right:
        st.markdown(_TESTIMONIAL, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
#  Login
# --------------------------------------------------------------------------- #
def _login_form():
    with st.form("login_form", clear_on_submit=False):
        email = st.text_input("Email address", placeholder="you@example.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

    if submitted:
        if not email or not password:
            st.error("Please fill in both fields.")
            return
        user = auth.authenticate(email, password)
        if user:
            auth.login(user)
            st.success(f"Welcome back, {user.get('full_name', '')}!")
            st.rerun()
        else:
            st.error("Invalid email or password.")

    st.caption("Default administrator: **admin@jobstage.ma / Admin@123**")


# --------------------------------------------------------------------------- #
#  Register
# --------------------------------------------------------------------------- #
def _register_form():
    with st.form("register_form", clear_on_submit=False):
        role = st.radio("I am a", ["Candidate", "Company"], horizontal=True)
        full_name = st.text_input(
            "Full name / Company name", placeholder="e.g. Youssef El Amrani")
        email = st.text_input("Email address", placeholder="you@example.com")
        col1, col2 = st.columns(2)
        with col1:
            password = st.text_input("Password", type="password")
        with col2:
            confirm = st.text_input("Confirm password", type="password")

        ville = st.text_input("City", placeholder="e.g. Casablanca")

        competences, secteur, site_web = [], "", ""
        if role == "Candidate":
            competences = st.multiselect(
                "Your skills (used for recommendations)", KNOWN_SKILLS)
        else:
            secteur = st.selectbox("Sector", SECTORS)
            site_web = st.text_input("Website (optional)", placeholder="www.example.ma")

        submitted = st.form_submit_button("Create account", type="primary",
                                          width="stretch")

    if not submitted:
        return

    errors = auth.validate_registration(email, password, confirm, full_name)
    if role == "Company" and not secteur:
        errors.append("Please select a sector.")
    if errors:
        for err in errors:
            st.error(err)
        return

    if auth.email_exists(email):
        st.error("An account with this email already exists.")
        return

    try:
        if role == "Candidate":
            user = auth.register_candidate(email, password, full_name,
                                           ville=ville, competences=competences)
        else:
            user = auth.register_company(email, password, full_name,
                                         secteur=secteur, ville=ville, site_web=site_web)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Registration failed: {exc}")
        return

    auth.login(user)
    st.success("Account created — welcome to JobStage!")
    st.rerun()

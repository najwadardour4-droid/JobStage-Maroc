"""Global theme (dark navy + teal) and reusable UI components."""

import streamlit as st

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
  html, body, [class*="css"], .stApp {font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;}
  .stApp {background:
      radial-gradient(1100px 520px at 12% -8%, rgba(20,184,166,.16) 0%, transparent 55%),
      radial-gradient(900px 500px at 100% 0%, rgba(56,189,248,.12) 0%, transparent 50%),
      #0b1220;}
  .block-container {padding-top:1.6rem; padding-bottom:3rem; max-width:1400px;}

  /* ---------- Sidebar ---------- */
  [data-testid="stSidebar"] {background:#0d1526; border-right:1px solid #1c2a44;}
  [data-testid="stSidebar"] .block-container {padding-top:1rem;}
  .brand {display:flex; align-items:center; gap:10px; font-weight:800; font-size:20px;
          color:#eaf2ff; padding:6px 2px 14px;}
  .brand .dot {width:34px; height:34px; border-radius:10px;
          background:linear-gradient(135deg,#14b8a6,#0ea5e9); display:flex; align-items:center;
          justify-content:center; font-size:18px;}
  .role-badge {display:inline-block; padding:5px 12px; border-radius:999px; font-size:12px;
          font-weight:700; letter-spacing:.2px;}
  .role-badge.Candidate {background:rgba(20,184,166,.15); color:#2dd4bf;}
  .role-badge.Company   {background:rgba(56,189,248,.15); color:#7dd3fc;}
  .role-badge.Admin     {background:rgba(244,114,182,.15); color:#f9a8d4;}

  /* ---------- Hero ---------- */
  .hero {position:relative; overflow:hidden; border-radius:20px; padding:26px 30px;
         margin-bottom:20px; border:1px solid #1d2c49;
         background:linear-gradient(120deg,#0f1c33 0%,#122a3d 55%,#0e2f37 100%);}
  .hero:before {content:""; position:absolute; inset:0;
         background:radial-gradient(500px 200px at 88% 10%, rgba(20,184,166,.28), transparent 60%);
         pointer-events:none;}
  .hero h1 {margin:0; font-size:27px; font-weight:800; color:#f3f7ff; letter-spacing:-.3px;}
  .hero p {margin:8px 0 0; color:#93a4c0; font-size:15px; max-width:900px;}
  .hero .tag {display:inline-block; margin-bottom:10px; padding:4px 12px; border-radius:999px;
         font-size:12px; font-weight:700; color:#2dd4bf; background:rgba(20,184,166,.14);
         border:1px solid rgba(20,184,166,.3);}

  /* ---------- KPI ---------- */
  .kpi {background:linear-gradient(160deg,#111c31 0%,#0e1728 100%); border:1px solid #1d2c49;
        border-radius:16px; padding:16px 18px; height:100%;}
  .kpi .top {display:flex; align-items:center; justify-content:space-between; color:#8ea1bf;
        font-size:13px; font-weight:600;}
  .kpi .ico {width:34px; height:34px; border-radius:10px; display:flex; align-items:center;
        justify-content:center; font-size:17px; background:rgba(20,184,166,.14);}
  .kpi .v {font-size:27px; font-weight:800; color:#f3f7ff; margin-top:8px; letter-spacing:-.5px;}
  .kpi .d {font-size:12px; color:#5f708e; margin-top:2px;}

  /* ---------- Cards / pills ---------- */
  .card {background:#111c31; border:1px solid #1d2c49; border-radius:16px; padding:18px 20px;}
  .pill {display:inline-block; padding:3px 11px; border-radius:999px; font-size:12px; font-weight:700;}
  .pill.ok   {background:rgba(20,184,166,.16); color:#2dd4bf;}
  .pill.warn {background:rgba(245,158,11,.16); color:#fbbf24;}
  .pill.err  {background:rgba(239,68,68,.16);  color:#f87171;}
  .pill.info {background:rgba(56,189,248,.16); color:#7dd3fc;}
  .muted {color:#8ea1bf; font-size:13px;}
  .section-title {font-size:19px; font-weight:800; color:#eaf2ff; margin:6px 0 2px;}
  .section-sub {color:#8ea1bf; font-size:13.5px; margin-bottom:10px;}

  /* job listing row */
  .job {background:#111c31; border:1px solid #1d2c49; border-radius:14px; padding:16px 18px;
        margin-bottom:12px;}
  .job h4 {margin:0 0 4px; color:#f3f7ff; font-size:16px; font-weight:700;}
  .job .meta {color:#93a4c0; font-size:13px; margin-bottom:8px;}
  .skill {display:inline-block; background:#16233c; color:#9fb4d6; border:1px solid #23375a;
        border-radius:8px; padding:2px 9px; font-size:12px; margin:2px 4px 2px 0;}

  /* ---------- Widgets ---------- */
  div.stButton > button, [data-testid="stFormSubmitButton"] button {
        border-radius:11px; font-weight:600; border:1px solid #24365a;}
  div.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button {
        background:linear-gradient(135deg,#14b8a6,#0ea5e9); color:#03121a; border:none;}
  div.stButton > button[kind="primary"]:hover {filter:brightness(1.07);}
  [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
  [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
  [data-testid="stTextArea"] textarea {background:#0e1728 !important; border-color:#23375a !important;
        border-radius:11px !important;}
  [data-testid="stMetricValue"] {font-size:24px;}
  [data-testid="stDataFrame"] {border-radius:12px; overflow:hidden; border:1px solid #1d2c49;}
  .stTabs [data-baseweb="tab-list"] {gap:6px;}
  .stTabs [data-baseweb="tab"] {background:#111c31; border-radius:10px 10px 0 0; padding:8px 16px;}
  .stTabs [aria-selected="true"] {background:#16233c; color:#2dd4bf;}

  /* login */
  .login-brand {color:#eaf2ff; font-weight:800; font-size:24px; letter-spacing:-.3px;}
  .login-sub {color:#8ea1bf; font-size:14px; margin:6px 0 18px;}
  .auth-hero {border-radius:22px; padding:34px 32px; min-height:520px; color:#04231d;
        background:linear-gradient(165deg,#2dd4bf 0%,#14b8a6 55%,#0d9488 100%);}
  .auth-hero h2 {color:#fff; font-size:30px; line-height:1.14; margin:0 0 12px; font-weight:800;}
  .auth-hero .q {color:#f0fffb; font-size:15px; line-height:1.6; margin-top:22px;}
  .auth-hero .who {color:#fff; font-weight:700; margin-top:20px;}
  .auth-hero .role {color:#eafff9; font-size:13px;}
</style>
"""


def inject_theme():
    st.markdown(_CSS, unsafe_allow_html=True)


def brand(name="JobStage"):
    return (f"<div class='brand'><span class='dot'>🎓</span>{name}</div>")


def hero(title, subtitle="", tag=None):
    t = f"<span class='tag'>{tag}</span>" if tag else ""
    return f"<div class='hero'>{t}<h1>{title}</h1><p>{subtitle}</p></div>"


def kpi(label, value, icon="📊", delta=""):
    st.markdown(
        f"<div class='kpi'><div class='top'><span>{label}</span>"
        f"<span class='ico'>{icon}</span></div>"
        f"<div class='v'>{value}</div><div class='d'>{delta}</div></div>",
        unsafe_allow_html=True,
    )


def kpi_row(items):
    """items: list of (label, value, icon, delta). Rendered as equal columns."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        label, value = item[0], item[1]
        icon = item[2] if len(item) > 2 else "📊"
        delta = item[3] if len(item) > 3 else ""
        with col:
            kpi(label, value, icon, delta)


def pill(text, kind="ok"):
    return f"<span class='pill {kind}'>{text}</span>"


def section(title, subtitle=""):
    st.markdown(
        f"<div class='section-title'>{title}</div><div class='section-sub'>{subtitle}</div>",
        unsafe_allow_html=True,
    )


def role_badge(role):
    return f"<span class='role-badge {role}'>{role}</span>"

"""Reusable presentational components (job cards, badges)."""

import html

import streamlit as st


def _esc(value):
    return html.escape(str(value if value is not None else ""))


def offer_card_html(offer, match_count=None):
    entreprise = offer.get("entreprise") or {}
    skills = offer.get("competences_requises") or []
    skill_html = "".join(f"<span class='skill'>{_esc(s)}</span>" for s in skills[:6])
    salary = offer.get("remuneration")
    salary_txt = f"{salary:,} MAD".replace(",", " ") if salary else "—"
    match = (f"<span class='pill ok'>{match_count} skill match</span> "
             if match_count is not None else "")
    published = offer.get("date_publication")
    published_txt = published.strftime("%d %b %Y") if hasattr(published, "strftime") else "—"
    return (
        "<div class='job'>"
        f"<h4>{_esc(offer.get('titre'))}</h4>"
        f"<div class='meta'>🏢 {_esc(entreprise.get('nom'))} · 📍 {_esc(offer.get('ville'))}"
        f" · 🗂️ {_esc(offer.get('type'))} · 💰 {salary_txt}</div>"
        f"<div>{match}<span class='pill info'>{_esc(offer.get('secteur'))}</span>"
        f"<span class='pill ok'>{offer.get('nb_candidatures', 0)} applications</span>"
        f"<span class='muted' style='margin-left:6px'>· {published_txt}</span></div>"
        f"<div style='margin-top:8px'>{skill_html}</div>"
        "</div>"
    )


def offer_card(offer, match_count=None):
    st.markdown(offer_card_html(offer, match_count), unsafe_allow_html=True)

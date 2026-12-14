"""Authentication: bcrypt hashing, registration, login and session helpers."""

import re
from datetime import datetime

import bcrypt
import streamlit as st
from pymongo import DESCENDING

from .config import (
    C_CAND,
    C_ENT,
    C_USERS,
    ROLE_CANDIDATE,
    ROLE_COMPANY,
)
from .db import get_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8


# --------------------------------------------------------------------------- #
#  Password hashing
# --------------------------------------------------------------------------- #
def hash_password(raw: str) -> str:
    return bcrypt.hashpw(raw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(raw.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# --------------------------------------------------------------------------- #
#  Validation
# --------------------------------------------------------------------------- #
def validate_registration(email, password, confirm, full_name):
    errors = []
    if not EMAIL_RE.match((email or "").strip()):
        errors.append("Please enter a valid email address.")
    if len(password or "") < MIN_PASSWORD:
        errors.append(f"Password must contain at least {MIN_PASSWORD} characters.")
    if password != confirm:
        errors.append("The two passwords do not match.")
    if not (full_name or "").strip():
        errors.append("Full name is required.")
    return errors


# --------------------------------------------------------------------------- #
#  Users collection (separate auth store)
# --------------------------------------------------------------------------- #
def email_exists(email: str) -> bool:
    return get_db()[C_USERS].find_one({"email": (email or "").lower().strip()}) is not None


def create_user(email, password, full_name, role, **extra):
    doc = {
        "email": (email or "").lower().strip(),
        "password_hash": hash_password(password),
        "full_name": (full_name or "").strip(),
        "role": role,
        "created_at": datetime.now(),
    }
    doc.update(extra)
    doc["_id"] = get_db()[C_USERS].insert_one(doc).inserted_id
    return doc


def _split_name(full_name):
    parts = (full_name or "").strip().split()
    if len(parts) <= 1:
        return (parts[0] if parts else ""), ""
    return parts[0], " ".join(parts[1:])


def register_candidate(email, password, full_name, ville="", competences=None):
    """Create the auth user AND a linked `candidats` profile."""
    user = create_user(email, password, full_name, ROLE_CANDIDATE)
    prenom, nom = _split_name(full_name)
    profile = {
        "nom": nom or full_name,
        "prenom": prenom,
        "email": (email or "").lower().strip(),
        "telephone": "",
        "ville": ville or "",
        "formation": "",
        "ecole": "",
        "niveau": "",
        "competences": list(competences or []),
        "cv_url": "",
        "date_inscription": datetime.now(),
    }
    cid = get_db()[C_CAND].insert_one(profile).inserted_id
    get_db()[C_USERS].update_one({"_id": user["_id"]}, {"$set": {"candidat_id": cid}})
    user["candidat_id"] = cid
    return user


def register_company(email, password, company_name, secteur="", ville="", site_web=""):
    """Create the auth user AND a linked `entreprises` profile."""
    user = create_user(email, password, company_name, ROLE_COMPANY)
    profile = {
        "nom": company_name,
        "secteur": secteur or "",
        "ville": ville or "",
        "taille": "PME",
        "site_web": site_web or "",
        "email_contact": (email or "").lower().strip(),
        "note": 0.0,
        "nb_employes": 0,
        "date_creation": datetime.now(),
    }
    eid = get_db()[C_ENT].insert_one(profile).inserted_id
    get_db()[C_USERS].update_one({"_id": user["_id"]}, {"$set": {"entreprise_id": eid}})
    user["entreprise_id"] = eid
    return user


def all_users(role=None, limit=500):
    query = {"role": role} if role else {}
    return list(get_db()[C_USERS]
                .find(query, {"password_hash": 0})
                .sort("created_at", DESCENDING)
                .limit(limit))


def authenticate(email, password):
    user = get_db()[C_USERS].find_one({"email": (email or "").lower().strip()})
    if user and verify_password(password, user.get("password_hash", "")):
        return user
    return None


# --------------------------------------------------------------------------- #
#  Session
# --------------------------------------------------------------------------- #
def current_user():
    return st.session_state.get("user")


def login(user):
    st.session_state["user"] = {k: v for k, v in user.items() if k != "password_hash"}


def logout():
    st.session_state.pop("user", None)


def is_role(*roles):
    user = current_user()
    return bool(user) and user.get("role") in roles

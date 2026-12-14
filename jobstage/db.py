"""MongoDB connection and cached data helpers."""

import streamlit as st
from pymongo import MongoClient

from .config import (
    C_CAND,
    C_CANDI,
    C_ENT,
    C_OFF,
    DB_NAME,
    MONGO_URI,
)


@st.cache_resource(show_spinner=False)
def get_client(uri: str) -> MongoClient:
    return MongoClient(uri, serverSelectionTimeoutMS=4000)


def get_db(uri: str = MONGO_URI, name: str = DB_NAME):
    return get_client(uri)[name]


def check_connection(uri: str = MONGO_URI):
    """Return (ok, error_message)."""
    try:
        get_client(uri).admin.command("ping")
        return True, ""
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def server_info(uri: str = MONGO_URI):
    """Return a small dict describing the server (version, replica set name)."""
    try:
        info = get_client(uri).server_info()
        hello = {}
        for cmd in ("hello", "ismaster"):
            try:
                hello = get_client(uri).admin.command(cmd)
                break
            except Exception:  # noqa: BLE001
                continue
        return {
            "version": info.get("version", "?"),
            "replica_set": hello.get("setName"),
        }
    except Exception:  # noqa: BLE001
        return {"version": "?", "replica_set": None}


# --------------------------------------------------------------------------- #
#  Cached read helpers
# --------------------------------------------------------------------------- #
@st.cache_data(ttl=300, show_spinner=False)
def distinct_values(uri: str, dbname: str, coll: str, field: str):
    return sorted(get_client(uri)[dbname][coll].distinct(field))


@st.cache_data(ttl=300, show_spinner=False)
def collection_counts(uri: str, dbname: str):
    d = get_client(uri)[dbname]
    return {
        C_ENT: d[C_ENT].estimated_document_count(),
        C_OFF: d[C_OFF].estimated_document_count(),
        C_CAND: d[C_CAND].estimated_document_count(),
        C_CANDI: d[C_CANDI].estimated_document_count(),
    }


@st.cache_data(ttl=300, show_spinner=False)
def collection_stats(uri: str, dbname: str, coll: str):
    try:
        s = get_client(uri)[dbname].command("collStats", coll)
        return {k: s.get(k, 0) for k in ("count", "size", "storageSize", "avgObjSize")}
    except Exception:  # noqa: BLE001
        return {}


def human_bytes(n) -> str:
    if not n:
        return "0 B"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"

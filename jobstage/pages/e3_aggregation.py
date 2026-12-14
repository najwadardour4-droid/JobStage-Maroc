"""E3 — Aggregation lab (run the named pipelines, inspect their output)."""

import json

import pandas as pd
import streamlit as st

from ..queries import AGGREGATIONS
from ..db import get_db
from ..styles import hero, section


def _frames(records):
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].apply(lambda v: str(v) if not isinstance(v, (str, int, float, type(None))) else v)
    return df


def render(user=None):
    st.markdown(hero(
        "Aggregation lab",
        "Run production aggregation pipelines: $match, $unwind, $group, $lookup and more.",
        tag="E3 · Aggregations"), unsafe_allow_html=True)

    labels = {f"{i + 1}. {spec['name']}": spec for i, spec in enumerate(AGGREGATIONS)}
    choice = st.selectbox("Pipeline", options=list(labels.keys()))
    spec = labels[choice]

    section(spec["name"], spec["desc"])
    st.caption(f"Collection: **{spec['where']}**")
    with st.expander("Pipeline (JSON)", expanded=True):
        st.code(json.dumps(spec["pipeline"], indent=2, default=str), language="json")

    if st.button("Run aggregation", type="primary"):
        with st.spinner("Executing pipeline…"):
            try:
                records = list(get_db()[spec["where"]].aggregate(spec["pipeline"]))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Aggregation failed: {exc}")
                return
        st.success(f"{len(records)} document(s) returned.")
        df = _frames(records)
        if df.empty:
            st.info("The pipeline returned no document.")
        else:
            st.dataframe(df, width="stretch", hide_index=True)

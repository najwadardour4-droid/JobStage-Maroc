"""E4 — Indexes & explain() (executionStats before / after)."""

import pandas as pd
import streamlit as st

from .. import queries as q
from ..config import C_OFF
from ..styles import hero, kpi_row, section


def _metrics(d):
    return {
        "Winning stage": d.get("stage"),
        "Index used": d.get("index"),
        "Docs examined": d.get("docsExamined"),
        "Keys examined": d.get("keysExamined"),
        "Returned": d.get("nReturned"),
        "Execution (ms)": d.get("exec_ms"),
    }


def render(user=None):
    st.markdown(hero(
        "Indexes & query planner",
        "Compare the collection scan (COLLSCAN) against indexed execution (IXSCAN).",
        tag="E4 · Performance"), unsafe_allow_html=True)

    # --- existing indexes -------------------------------------------------- #
    section("Indexes on `offres`", "Created by the migration")
    idx_rows = q.list_indexes(C_OFF)
    st.dataframe(
        pd.DataFrame([{"Name": r["name"], "Keys": ", ".join(r["keys"].keys())}
                      for r in idx_rows]),
        width="stretch", hide_index=True)
    st.write("")

    # --- benchmark --------------------------------------------------------- #
    for spec in q.INDEX_SPECS:
        section(spec["label"],
                f"{spec['why']} — query {spec['query'] or '{}'}")

        try:
            before, after = q.benchmark_index(spec)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not run explain(): {exc}")
            continue

        kpi_row([
            ("Before — docs examined", f"{before.get('docsExamined'):,}"
             if before.get('docsExamined') is not None else "—", "🐢", "COLLSCAN"),
            ("After — docs examined", f"{after.get('docsExamined'):,}"
             if after.get('docsExamined') is not None else "—", "⚡", "IXSCAN"),
            ("Before — exec (ms)", f"{before.get('exec_ms')}", "⏱️"),
            ("After — exec (ms)", f"{after.get('exec_ms')}", "⏱️"),
        ])

        df = pd.DataFrame([
            {"Phase": "Before (no index)", **_metrics(before)},
            {"Phase": "After (with index)", **_metrics(after)},
        ]).set_index("Phase").T.fillna("—").astype(str)
        st.dataframe(df, width="stretch")
        st.write("")

    st.caption("“Before” is forced with hint {\"$natural\": 1}; “after” uses the "
               "index hint. Docs examined should drop dramatically.")

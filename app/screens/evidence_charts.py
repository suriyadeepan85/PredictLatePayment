"""Evidence and charts (specs/app.md 11.6; T-029 charts, T-028 tables).

Shows each business chart of the locked dataset from ``charts.json`` with its title, "How to
read it" and "What it means for the business". The app computes nothing: the charts and their
texts were made by notebook 09 from the saved models and the Evaluator's test populations. The
evidence tables sit under "Technical details for reviewers".
"""
from __future__ import annotations

import streamlit as st

from app.screens import common as C
from app.screens import model_evidence as ME
from app.screens import stage2_recheck as R

HOW = "How to read it"
MEANS = "What it means for the business"
INTRO = ("Each chart uses the test set: invoices the model never saw while it was built, scored "
         "once, with their real outcomes. Open invoices are a forecast only and are never in any "
         "chart.")
BEFORE_AFTER_TITLE = "Invoice-day check against 10-day check"


def charts_for(data: dict, ds: str) -> list[dict]:
    return list(((data.get("charts") or {}).get(ds)) or [])


def _chart(data: dict, c: dict) -> None:
    st.subheader(c.get("title", ""))
    path = C.chart_path(data, c.get("file", ""))
    if path.exists():
        st.image(str(path), width="stretch")
    else:
        st.warning(f"Chart image not found: {path.name}")
    st.markdown(f"**{HOW}**")
    st.write(c.get("how_to_read", ""))
    st.markdown(f"**{MEANS}**")
    st.write(c.get("business_meaning", ""))
    st.divider()


def render(data: dict, ds: str) -> None:
    st.header("Evidence and charts")
    st.write(INTRO)
    if ds == "ibm_set":
        st.caption(f"{C.TAG_SYNTHETIC}: {C.STAGE2_SYNTHETIC}")
    charts = charts_for(data, ds)
    if not charts:
        st.warning("The business charts are not available (charts.json is missing from the app "
                   "data folder).")
    for c in charts:
        _chart(data, c)
    if ds == "invoice_set":
        st.subheader(BEFORE_AFTER_TITLE)
        C.na_box(C.NA_REASONS["no_notes"])

    with st.expander(C.TECH_DETAILS, expanded=False):
        if ds == "ibm_set":
            R._whatif_panel(R._load_whatif())
        ME.render_details(data, ds)

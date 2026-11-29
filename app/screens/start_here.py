"""Start here (specs/app.md 3.1; business req. 4)."""
from __future__ import annotations

import streamlit as st

from app.screens import common as C

# Screens that are built; a step whose screen is not built is hidden (3.1).
BUILT = {"Dashboard", "Invoice detail", "Stage 2 re-check", "Model evidence"}

STEPS = [
    ("Set the demo date", "Use the demo clock in the sidebar. The dashboard shows invoices "
     "posted on or before that date.", "Dashboard"),
    ("The dashboard and labels", "See which invoices are Likely late, Watch or Likely on time, "
     "and the suggested action.", "Dashboard"),
    ("Open one invoice and read why", "Open an invoice to see the reasons behind its estimate.",
     "Invoice detail"),
    ("The Stage 2 re-check", "Compare History only with History plus notes for the same "
     "IBM-set invoice.", "Stage 2 re-check"),
    ("The model evidence", "Check how well the models did on validation data, and fairness.",
     "Model evidence"),
]


def _go(page: str):
    st.session_state["page"] = page


def render(data: dict) -> None:
    st.header("Start here")
    st.write(C.MASKED_LINE)

    st.subheader("What is predicted")
    st.write("Whether an invoice will be paid late.")
    st.subheader("What counts as late")
    st.write("Late means paid more than 3 days after the due date. This definition is fixed "
             "in this app.")
    st.subheader("When predictions are made")
    st.write("Stage 1 scores an invoice on its posting date. Stage 2 re-checks it ten days "
             "before the due date, using notes up to then.")
    st.subheader("Stage 1 and Stage 2")
    st.write(f"Stage 1 uses {C.SET1}; Stage 2 uses {C.SET2}. They are different invoices.")
    st.subheader("How to read a probability")
    st.write("A probability is an estimate, not a guarantee. Higher means the model sees more "
             "signs of late payment for this invoice.")
    st.subheader("Actions")
    st.markdown("\n".join(f"- **{a}**: {m}" for a, m in C.MEANINGS.items()))
    st.write("Only Likely late invoices get chase or review. Nothing is sent: a person decides "
             "and approves every message.")
    st.subheader("How to read the evidence")
    st.write("Validation figures come from the training period. Test-set figures, with real "
             "outcomes, come only from the independent evaluation. Open invoices are a "
             "forecast only, with no accuracy claim.")
    st.subheader("Source tags")
    st.markdown(f"- **{C.TAG_ACTUAL}**: invoices from the public datasets\n"
                f"- **{C.TAG_SYNTHETIC}**: generated notes, anchored to real dispute events\n"
                f"- **{C.TAG_WHATIF}**: a scenario, not a measured result")

    st.subheader("Five steps")
    n = 0
    for i, (title, text, page) in enumerate(STEPS, start=1):
        if page not in BUILT:
            continue
        n += 1
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"**{n}. {title}**: {text}")
        c2.button("Go", key=f"go_{i}", on_click=_go, args=(page,))

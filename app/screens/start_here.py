"""Start here: beginner walkthrough and dataset summary (specs/app.md 3.1 and 11.5)."""
from __future__ import annotations

import streamlit as st

from app import state as S
from app.screens import common as C
from app.screens import model_evidence as ME

# Five short steps, no jargon; each "Go" opens the page that shows it (11.5).
STEPS = [
    ("What today's run does", "Press \"Run today's batch\". The model scores every invoice in "
     "the batch, in front of you, and writes one line in the run log.", "Today's run"),
    ("How to read a chance", "Each invoice gets a chance of late payment, such as \"72%, about 7 "
     "in 10\". It is an estimate, not a guarantee. Invoices are sorted riskiest first.", "Invoices"),
    ("What the actions mean", "Open an invoice to see its band (High risk, Medium risk or Low "
     "risk), the suggested action and why: chase, review (check before acting) or monitor; in the "
     "Business View: Contact early, Check first or Keep an eye on. Nothing is ever sent.",
     "Invoices"),
    ("Where the proof is", "Charts show how the model did on invoices it never saw while it was "
     "built, with real outcomes.", "Evidence and charts"),
    ("What to trust, and what not yet", "Tested once, fairness checked, a person approves every "
     "message, and what this cannot do yet.", "Trust and limits"),
]

LATE_LINE = ("Late means paid more than 3 days after the due date. This definition is fixed in "
             "this app.")
INTRO = ("This app looks at unpaid invoices and estimates which ones are likely to be paid late, "
         "why, and what a collector could consider next. A person decides every action.")

WHY_TWO = {
    "invoice_set": ("Invoice-day check: early warning",
                    "Scored on the day the invoice is created, from payment history and the "
                    "invoice itself. Weeks to act: check the purchase order and contacts, watch "
                    "the account, plan cash."),
    "ibm_set": ("10-day check: new information",
                "Scored ten days before the due date, adding what the customer notes say by then "
                "(disputes, promises to pay, escalations). Decide: chase, resolve first, or hold."),
}

# Dataset facts. Counts are read from the app data and the Evaluator's file; the training
# cut-offs are from the model cards' integrity fields in metrics.json (data_cutoff).
SUMMARY = {
    "invoice_set": {
        "Source": "Public invoice data (a public Kaggle dataset of real business invoices).",
        "Main fields": "customer (masked), invoice number, amount and currency, posting date, due "
                       "date, payment terms, business unit, and the customer's payment history "
                       "(how often and how late earlier invoices were paid).",
        "What is predicted": "Whether each open invoice will be paid more than 3 days after its "
                             "due date.",
        "Masked or synthetic": "Customer names are masked as \"Customer 0001\" and so on. No "
                               "synthetic data; this set has no customer notes.",
    },
    "ibm_set": {
        "Source": "Public accounts-receivable data (the IBM set), plus synthetic customer notes.",
        "Main fields": "customer (masked), invoice number, amount (no currency is stated), "
                       "invoice date, due date, country, payment history, and the customer notes "
                       "logged up to the 10-day check.",
        "What is predicted": "Whether each invoice will be paid more than 3 days after its due "
                             "date, re-checked ten days before it is due.",
        "Masked or synthetic": "Customer names are masked. The notes are synthetic, anchored to "
                               "real dispute events, and personal details in them are masked.",
    },
}


def _go(page: str):
    st.session_state["page"] = page


def dataset_facts(data: dict, ds: str) -> dict:
    """Summary card rows for the locked dataset (counts read from the files)."""
    facts = dict(SUMMARY[ds])
    ev = ME.load_json(ME.evaluation_path()) or {}
    if ds == "invoice_set":
        v = data["stage1_view"]
        facts["Invoices"] = f"{len(v):,} open invoices, waiting for today's run."
        facts["Period"] = (f"Open invoices posted from {min(v['posting_date']):%B %Y} to "
                           f"{max(v['posting_date']):%B %Y} (shown as created today in the demo).")
        t = ev.get("stage1") or {}
        tested = (f" It was then tested once on {int(t['invoices']):,} later invoices with known "
                  f"outcomes." if t.get("invoices") else "")
        facts["Old and new invoices"] = ("The model learned from invoices dated and paid before "
                                         "October 2019." + tested + " The open invoices here were "
                                         "never used to build or test it; their outcome is not known.")
    else:
        rows = C.ibm_rows(data)
        facts["Invoices"] = (f"{len(rows):,} invoices still unpaid ten days before their due date, "
                             "each with its 10-day check today in the demo.")
        facts["Period"] = (f"Invoice dates from {rows['invoice_date'].min():%B %Y} to "
                           f"{rows['invoice_date'].max():%B %Y} (shown with today's dates in the demo).")
        facts["Old and new invoices"] = ("The model learned from invoices dated and paid before "
                                         "July 2013. These invoices are newer and were never used "
                                         "to build it; they were used once to measure it, and "
                                         "their outcomes are never shown here.")
    return facts


def _walkthrough() -> None:
    st.subheader("What this app does")
    st.write(INTRO)
    st.subheader("What \"late\" means")
    st.write(LATE_LINE)
    st.subheader("Two checks on one invoice's timeline")
    st.markdown(" → ".join(C.TIMELINE))


def render_unlocked(data: dict) -> None:
    """Before a dataset is locked: the welcome and the lock instruction."""
    st.header("Start here")
    st.write(C.MASKED_LINE)
    st.info("Choose a dataset in the sidebar and press Lock to begin. The app shows one dataset "
            "at a time.")
    _walkthrough()


def render(data: dict, ds: str) -> None:
    view = C.view_of(st.session_state)
    st.header("Start here")
    st.write(C.DOMAIN_LINE)
    st.write(C.MASKED_LINE)
    st.write(INTRO)
    st.subheader("What \"late\" means")
    st.write(LATE_LINE)
    st.subheader("Where this check sits")
    st.markdown(C.timeline_md(ds))
    st.caption(f"This dataset uses the {C.CHECK_NAMES[ds].lower()}.")

    st.subheader("Five steps")
    for i, (title, text, page) in enumerate(STEPS, start=1):
        c1, c2 = st.columns([5, 1])
        c1.markdown(f"**{i}. {title}**: {text}")
        c2.button("Go", key=f"go_{i}", on_click=_go, args=(page,))

    st.subheader("Actions")
    st.markdown("\n".join(f"- **{C.action_word(a, view)}**: {m}" for a, m in C.MEANINGS.items()))
    st.caption(f"Only {C.LABELS['high']} invoices get "
               f"{C.action_word(C.ACTION_CHASE, view)} or {C.action_word(C.ACTION_REVIEW, view)}. "
               "Nothing is sent: a person decides and approves every message.")
    st.subheader("Risk bands")
    st.markdown("\n".join(f"- **{C.LABELS[b]}**"
                           + (f": {C.GLOSS[b]}" if view == C.BUSINESS_VIEW else "")
                           for b in ("high", "medium", "low")))

    st.subheader(f"About {C.SET_NAMES[ds]}")
    with st.container(border=True):
        for k, v in dataset_facts(data, ds).items():
            st.markdown(f"**{k}**: {v}")

    st.subheader("Why two checks")
    left, right = st.columns(2)
    for col, key in ((left, "invoice_set"), (right, "ibm_set")):
        title, text = WHY_TWO[key]
        with col.container(border=True):
            st.markdown(f"**{title}**" + (" (this dataset)" if key == ds else ""))
            st.write(text)
    if ds == "invoice_set":
        C.na_box(C.NA_REASONS["no_notes"], "10-day check")

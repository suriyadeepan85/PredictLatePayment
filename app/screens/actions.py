"""Actions: worklist, simulated Outbox and action log (specs/app.md section 13; D-160, D-031).

Session-only: everything lives in ``st.session_state`` (``app.state`` actions helpers) and is
gone after a refresh. Nothing is emailed, posted or written to a file; the only way out is the
user's own "Download action log (CSV)" button, built in memory. Scores, bands and actions are
read from today's run (``C.current_table``); this page never scores.
"""
from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from app import ai_assist as A
from app import state as S
from app.screens import common as C
from app.screens import invoice_detail as D

SESSION_BANNER = "Kept for this session only. Nothing is sent to customers; download the log to keep it."
# 14.6 (D-166): the Outbox banner wording changes; the AI note is added to the page.
OUTBOX_BANNER = "Simulated: nothing is sent to customers"
AI_NOTE = "AI drafts are written by an AI service from masked invoice details."
WORKLIST_HEADING = "Worklist"
WORKLIST_CAPTION = (f"{C.LABELS['high']} invoices with no follow-up status yet, oldest due date "
                    "first. Open one to draft a reminder or set its status.")
OUTBOX_HEADING = "Outbox"
LOG_HEADING = "Action log"
LOG_CAPTION = ("Every draft created, approved, rejected, sent (simulated) and status change, "
               "newest first. Masked customer labels only.")
DOWNLOAD_LABEL = "Download action log (CSV)"
EMPTY_WORKLIST = "No High risk invoice is waiting for a status."
EMPTY_OUTBOX = "Nothing in the Outbox yet. Approve a draft, then press \"Send (simulated)\"."
EMPTY_LOG = "No actions yet in this session."

# 13: IT View shows the event codes, Business View plain words.
EVENT_COLUMN = {C.IT_VIEW: "event_code", C.BUSINESS_VIEW: "event"}


def worklist(df: pd.DataFrame, statuses: dict, ds: str, view: str = C.DEFAULT_VIEW) -> pd.DataFrame:
    """High risk invoices (label as on screen) with no status yet, oldest due date first. Columns:
    invoice, customer (masked), band label, action (the view's word), due date, amount."""
    w = df[(df["label"] == C.LABELS["high"])
           & ~df["invoice_id"].astype(str).isin([str(k) for k in statuses])]
    due = "shown_due" if "shown_due" in w else "due_date"
    w = w.sort_values([due, "invoice_id"], kind="stable")
    if ds == "invoice_set":
        amount_col, amounts = C.AMOUNT_USD_COL, [C.amount_text(a, c) for a, c in
                                                 zip(w["amount_usd"], w["cad_converted"])]
    else:
        amount_col, amounts = C.AMOUNT_NS_COL, [C.money(a) for a in w["amount_value"]]
    return pd.DataFrame({
        "Invoice ID": w["invoice_id"].astype(str).tolist(),
        "Customer": w["customer"].tolist(),
        "Label": w["label"].tolist(),
        "Action": [C.action_word(a, view) for a in w["action"]],
        "Due date": w[due].tolist(),
        amount_col: amounts,
    })


def outbox_table(items: list[dict]) -> pd.DataFrame:
    rows = sorted(items, key=lambda o: o["time"], reverse=True)
    return pd.DataFrame({"Invoice ID": [o["invoice_id"] for o in rows],
                         "Customer": [o["customer"] for o in rows],
                         "Time": [o["time"].replace("T", " ") for o in rows],
                         "Subject": [o["subject"] for o in rows]},
                        columns=["Invoice ID", "Customer", "Time", "Subject"])


# 14.5 (QA T-044 m2): the model name is IT View only. Business View shows this plain word in the
# log's Detail column; the stored log and the CSV keep the model name (14.6 audit).
MODEL_PLAIN = "AI model"
_MODEL_ID = re.compile(r"\bclaude-[\w.-]*\w")


def detail_for_view(detail: str, view: str = C.DEFAULT_VIEW) -> str:
    """The log detail as the view shows it: unchanged in IT View, without the model name in
    Business View."""
    text = str(detail)
    if view != C.BUSINESS_VIEW:
        return text
    for name in sorted({A.model_name(), A.DEFAULT_MODEL}, key=len, reverse=True):
        if name:
            text = text.replace(name, MODEL_PLAIN)
    return _MODEL_ID.sub(MODEL_PLAIN, text)


def log_table(log: list[dict], view: str = C.DEFAULT_VIEW) -> pd.DataFrame:
    ev = EVENT_COLUMN.get(view, "event_code")
    return pd.DataFrame({"Time": [r["time"].replace("T", " ") for r in log],
                         "Event": [r[ev] for r in log],
                         "Invoice ID": [r["invoice_id"] for r in log],
                         "Customer": [r["customer"] for r in log],
                         "Detail": [detail_for_view(r["detail"], view) for r in log],
                         "Note": [r["note"] for r in log]},
                        columns=["Time", "Event", "Invoice ID", "Customer", "Detail", "Note"])


def _open(invoice_id: str):
    ss = st.session_state
    ss["selected_invoice"] = str(invoice_id)
    ss["flt_label"], ss["flt_action"] = [], []      # so the invoice is in the Invoices table
    ss["page"] = "Invoices"


def _go_run():
    st.session_state["page"] = "Today's run"


def render(data: dict, ds: str) -> None:
    ss = st.session_state
    view = C.view_of(ss)
    acts = S.actions_for(ss, ds)
    st.header("Actions")
    st.info(SESSION_BANNER)
    st.caption(AI_NOTE)

    st.subheader(WORKLIST_HEADING)
    st.caption(WORKLIST_CAPTION)
    if not S.has_run(ss):
        C.notice(f"**{C.NOT_SCORED}.** Run today's batch to build the worklist.")
        st.button("Go to Today's run", key="act_go_run", on_click=_go_run)
    else:
        wl = worklist(C.current_table(ss, data), acts["status"], ds, view)
        if wl.empty:
            st.write(EMPTY_WORKLIST)
        else:
            st.caption(f"{len(wl):,} invoices waiting.")
            st.dataframe(wl, hide_index=True, width="stretch", key="act_worklist",
                         height=min(38 + 35 * len(wl), 360))
            a, b = st.columns([3, 1])
            a.selectbox("Open an invoice from the worklist", wl["Invoice ID"].tolist(),
                        key="act_pick")
            b.button("Open in Invoices", key="act_open", on_click=_open,
                     args=(ss.get("act_pick") or wl["Invoice ID"].iloc[0],))
            # 14.5: the call brief for the worklist row picked above.
            table = C.current_table(ss, data)
            pick = str(ss.get("act_pick") or wl["Invoice ID"].iloc[0])
            row = table[table["invoice_id"].astype(str) == pick]
            if len(row):
                row = row.iloc[0]
                D.call_brief_panel(row, D.facts_for(row, ds, data), prefix="act_brief")

    st.subheader(OUTBOX_HEADING)
    st.warning(OUTBOX_BANNER)
    if acts["outbox"]:
        st.dataframe(outbox_table(acts["outbox"]), hide_index=True, width="stretch",
                     key="act_outbox")
    else:
        st.write(EMPTY_OUTBOX)

    st.subheader(LOG_HEADING)
    st.caption(LOG_CAPTION)
    log = S.log_newest_first(ss, ds)
    if log:
        st.dataframe(log_table(log, view), hide_index=True, width="stretch", key="act_log")
    else:
        st.write(EMPTY_LOG)
    st.download_button(DOWNLOAD_LABEL, data=S.log_csv(ss, ds).encode("utf-8"),
                       file_name=f"action_log_{ds}.csv", mime="text/csv", key="act_download",
                       on_click="ignore")

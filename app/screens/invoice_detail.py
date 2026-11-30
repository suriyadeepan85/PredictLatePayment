"""Reminder draft panel for the invoice set (specs/app.md 3.7; business req. 6), shown in the
invoice detail on the Invoices page (11.4). Drafts come only from ``app.outreach.draft``."""
from __future__ import annotations

import importlib

import streamlit as st

from app import state as S
from app.screens import common as C

NOTICE = "Draft only. Nothing is sent. A person approves every message."
NO_DISPUTE_DATA = "Dispute status not available for the invoice set; check before approving"
CAP_MSG = "Draft limit reached for this session (5 drafts)."


def outreach_module():
    """The LLM Engineer's draft module (handover point, D-122)."""
    try:
        return importlib.import_module("app.outreach")
    except ImportError:
        return None


def _invoice_for_draft(row) -> dict:
    """The invoice as the customer sees it: its own amount and currency, never the USD
    conversion used for exposure (QA T-021 m1)."""
    return {
        "invoice_id": row["invoice_id"],
        "customer": row["customer"],
        "amount": round(float(row["amount"]), 2),
        "currency": str(row["currency"]).upper(),
        # The due date as shown on screen (the replay date, 11.2); payment terms are unchanged.
        "due_date": (row["shown_due"] if "shown_due" in row else row["due_date"]).isoformat(),
        "band": row["band"],
        "label": row["label"],
        "action": row["action"],
        "stage": 1,
    }


def state_currency(d: dict | None, invoice: dict) -> dict | None:
    """The draft module writes any currency other than USD as "currency not stated". For an
    invoice-set invoice whose currency is known (CAD), name it with the invoice's own amount
    (QA T-021 m1). IBM-set drafts ("currency not stated") are left as they are."""
    cur = str(invoice.get("currency", "")).upper()
    if not d or not d.get("text") or cur in ("", "USD", C.CURRENCY_NOT_STATED.upper()):
        return d
    amt = f"{float(invoice['amount']):,.2f}"
    return {**d, "text": d["text"].replace(f"{amt} (currency not stated)", f"{cur} {amt}")}


def draft_for(mod, invoice: dict, drafts_used: int) -> dict | None:
    try:
        d = mod.draft(invoice, drafts_used=drafts_used)
    except TypeError:          # a draft(invoice) without the optional count
        d = mod.draft(invoice)
    return state_currency(d, invoice)


def _make_draft(invoice: dict):
    ss = st.session_state
    mod = outreach_module()
    if mod is None or S.drafts_left(ss) <= 0:
        return
    d = draft_for(mod, invoice, ss["drafts_used"])
    if d and d.get("text"):
        S.count_draft(ss)
        ss["current_draft"] = {**d, "invoice_id": d.get("invoice_id", invoice["invoice_id"]),
                               "customer": d.get("customer", invoice["customer"])}
        ss["draft_text"] = d["text"]
    else:
        ss["draft_msg"] = "No draft was made for this invoice."


def _finish_draft(action: str):
    ss = st.session_state
    d = ss.get("current_draft")
    mod = outreach_module()
    if d and mod is not None and hasattr(mod, "log_draft"):
        mod.log_draft(d, action, ss["session_id"])
    ss["current_draft"] = None
    ss["draft_msg"] = ("Approved. Nothing was sent; copy the text into your own email if you "
                       "want to use it." if action == "approve" else "Draft discarded.")


BLOCKED_POINTER = "No reminder for this invoice: the reason is in the notices at the top of the page."


def blocked(reason: str) -> None:
    """A blocked reminder draft (12.4): the reason goes to the page's one notice block and the
    draft panel keeps a short pointer."""
    C.notice(reason)
    st.caption(BLOCKED_POINTER)


def not_high_chase_text(view: str | None = None) -> str:
    view = view or C.view_of(st.session_state)
    return (f"Reminders are offered only for {C.LABELS['high']} invoices with the action "
            f"\"{C.action_word(C.ACTION_CHASE, view)}\".")


def draft_panel(row) -> None:
    ss = st.session_state
    st.subheader("Reminder draft")
    if bool(row.get("due_on_receipt", False)):
        blocked(f"{C.DUE_ON_RECEIPT}: no reminder is offered.")
        return
    if row["band"] != "high" or row["action"] != C.ACTION_CHASE:
        blocked(not_high_chase_text())
        return
    st.caption(NO_DISPUTE_DATA)
    mod = outreach_module()
    if mod is None:
        st.info("Drafts are not available yet.")
        return
    msg = ss.pop("draft_msg", None)
    if msg:
        st.info(msg)
    current = ss.get("current_draft")
    if current and current.get("invoice_id") == row["invoice_id"]:
        st.markdown("**Template draft**")
        for w in current.get("warnings") or []:
            if w != NO_DISPUTE_DATA:
                st.warning(w)
        st.text_area("Edit the draft", key="draft_text", height=260)
        st.caption(NOTICE)
        a, b = st.columns(2)
        a.button("Approve", key="draft_approve", on_click=_finish_draft, args=("approve",))
        b.button("Discard", key="draft_discard", on_click=_finish_draft, args=("discard",))
        return
    if S.drafts_left(ss) <= 0:
        st.button("Draft reminder", key="draft_btn", disabled=True)
        blocked(CAP_MSG)
        return
    st.button("Draft reminder", key="draft_btn", on_click=_make_draft, args=(_invoice_for_draft(row),))
    st.caption(NOTICE)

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


# Unmasked names or identifiers from the app data (C.name_terms), set once per session by the
# app; used only to refuse free text that holds one, never shown.
NAMES_KEY = "_name_terms"


def _dataset() -> str:
    return st.session_state.get("dataset") or S.DATASET_KEYS[0]


def _make_draft(invoice: dict):
    ss = st.session_state
    mod = outreach_module()
    if mod is None or S.drafts_left(ss) <= 0:
        return
    d = draft_for(mod, invoice, ss["drafts_used"])
    if d and d.get("text"):
        S.count_draft(ss)
        current = {**d, "invoice_id": d.get("invoice_id", invoice["invoice_id"]),
                   "customer": d.get("customer", invoice["customer"])}
        # 13: every draft created goes to the session's action log.
        current["draft_id"] = S.draft_created(ss, _dataset(), current)
        ss["current_draft"] = current
        ss["draft_text"] = d["text"]
    else:
        ss["draft_msg"] = "No draft was made for this invoice."


APPROVED_MSG = ("Approved. Nothing was sent. Use \"Send (simulated)\" below to place it in the "
                "Outbox on the Actions page.")
NAME_IN_DRAFT = ("Not approved: the draft names a customer. Use the masked label only "
                 "(for example \"Customer 0001\").")


def _finish_draft(action: str):
    ss = st.session_state
    names = ss.get(NAMES_KEY, ())
    d = ss.get("current_draft")
    ds = _dataset()
    if d and d.get("draft_id"):
        try:
            if action == "approve":
                S.approve_draft(ss, ds, d["draft_id"], ss.get("draft_text", d.get("text", "")), names)
            else:
                S.reject_draft(ss, ds, d["draft_id"])
        except S.ActionError:
            if action == "approve":
                ss["draft_msg"] = NAME_IN_DRAFT
                return                       # the draft stays open for editing
    mod = outreach_module()
    if d and mod is not None and hasattr(mod, "log_draft"):
        mod.log_draft(d, action, ss["session_id"])
    ss["current_draft"] = None
    ss["draft_msg"] = APPROVED_MSG if action == "approve" else "Draft rejected."


# ---------------------------------------------------------------- send and status (13)

SEND_LABEL = "Send (simulated)"
SENT_MSG = "Placed in the Outbox on the Actions page (simulated: nothing leaves the app)."
STATUS_HEADING = "Follow-up status"
NAME_IN_NOTE = "Not saved: the note names a customer. Use the masked label only."


def _send(draft_id: str):
    ss = st.session_state
    try:
        S.send_simulated(ss, _dataset(), draft_id)
        ss["send_msg"] = SENT_MSG
    except S.ActionError:
        ss["send_msg"] = "Only an approved draft can be sent (simulated)."


def _set_status(invoice_id: str, customer: str):
    ss = st.session_state
    names = ss.get(NAMES_KEY, ())
    when = ss.get("fu_date") or ss["today"]
    try:
        rec = S.set_status(ss, _dataset(), invoice_id, customer, ss.get("fu_status"), when,
                           ss.get("fu_note", ""), names)
        ss["fu_msg"] = ("ok", f"Status set: {rec['status']} on {rec['date']}.")
        ss["fu_note"] = ""
    except S.ActionError as exc:
        text = NAME_IN_NOTE if "names a customer" in str(exc) else f"Not saved: {exc}."
        ss["fu_msg"] = ("error", text)


def followup_panel(row) -> None:
    """Send (simulated) for an approved draft, and the follow-up status control (13). Shown for
    every invoice in the detail, below the draft panel."""
    ss = st.session_state
    inv, cust = str(row["invoice_id"]), str(row["customer"])
    ds = _dataset()
    msg = ss.pop("send_msg", None)
    if msg:
        st.info(msg)
    pending = S.approved_unsent(ss, ds, inv)
    if pending is not None:
        st.caption(f"Approved draft ready: {pending['subject']}")
        st.button(SEND_LABEL, key="draft_send", on_click=_send, args=(pending["draft_id"],),
                  type="primary")
    sent = [o for o in S.actions_for(ss, ds)["outbox"] if o["invoice_id"] == inv]
    if sent:
        st.caption(f"Sent (simulated) {len(sent)} time(s); last at {sent[-1]['time'][11:16]}.")

    st.subheader(STATUS_HEADING)
    cur = S.status_of(ss, ds, inv)
    st.caption(f"Current status: {cur['status']} on {cur['date']}" if cur else
               "No status yet.")
    m = ss.pop("fu_msg", None)
    if m:
        (st.success if m[0] == "ok" else st.error)(m[1])
    if ss.get("fu_for") != (ds, inv):          # a new invoice gets a fresh form (review R-m2)
        ss["fu_for"] = (ds, inv)
        ss["fu_note"] = ""
        ss["fu_date"] = ss["today"]
        ss.pop("fu_status", None)
    if "fu_date" not in ss:
        ss["fu_date"] = ss["today"]
    a, b = st.columns(2)
    a.selectbox("Status", list(S.STATUS_OPTIONS), key="fu_status")
    b.date_input("Date", key="fu_date")
    st.text_input("Short note (no customer names; masked labels only)", key="fu_note",
                  max_chars=S.NOTE_MAX)
    st.button("Set status", key="fu_set", on_click=_set_status, args=(inv, cust))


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
        b.button("Reject", key="draft_discard", on_click=_finish_draft, args=("discard",))
        return
    if S.drafts_left(ss) <= 0:
        st.button("Draft reminder", key="draft_btn", disabled=True)
        blocked(CAP_MSG)
        return
    st.button("Draft reminder", key="draft_btn", on_click=_make_draft, args=(_invoice_for_draft(row),))
    st.caption(NOTICE)

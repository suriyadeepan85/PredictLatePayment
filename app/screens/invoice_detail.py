"""Reminder draft panel for the invoice set (specs/app.md 3.7; business req. 6), shown in the
invoice detail on the Invoices page (11.4). Drafts come only from ``app.outreach.draft``."""
from __future__ import annotations

import importlib

import streamlit as st

from app import ai_assist as A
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
    ss.pop("ai_draft_msg", None)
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


def draft_panel(row, facts: dict | None = None) -> None:
    """``facts``: the masked facts for an AI draft (``ai_facts``); None offers the template only."""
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
        current_draft_block(current, "draft", facts, skip_warnings=(NO_DISPUTE_DATA,))
        return
    if S.drafts_left(ss) <= 0:
        st.button("Draft reminder", key="draft_btn", disabled=True)
        blocked(CAP_MSG)
        return
    new_draft_buttons("draft", _invoice_for_draft(row), facts)


# ---------------------------------------------------------------- AI drafts and call brief (14)
# Every AI call goes through app.ai_assist (the only module with network code, 14.2). These
# helpers only build the masked facts, keep the session cap and log the 14.6 events.

AI_MSG_KEY = "ai_draft_msg"
AI_BUTTON = "AI draft"
REGENERATE = "Regenerate"
TONE_LABEL = "Tone"
RECIPIENT_LABEL = "Send to"
AI_CAP_MSG = f"AI limit reached for this session ({S.AI_CALL_CAP} AI calls). The template draft is still offered."
SAW_IT = "Model: {model} · " + A.MASKED_ONLY + ". The text below is exactly what was sent."
SAW_BUSINESS = ("These are the only invoice details the AI was given. No customer names, customer "
                "keys or note text were sent.")
SYSTEM_CAPTION = "Instructions sent with it (the same for every invoice):"
BRIEF_HEADING = "Call brief"
BRIEF_BUTTON = "Write call brief"
BRIEF_AGAIN = "Rewrite call brief"
BRIEF_AI = "AI call brief"
BRIEF_TEMPLATE = "Template call brief"
BRIEF_CAPTION = ("Read-only. Use the copy icon at the top right of the box to copy it. For the "
                 "collector only; never sent to the customer.")
BRIEF_INTRO = ("A one-page summary to read before a call: why it is High risk, history, open "
               "issues, talking points and what to ask for.")
BADGE_HTML = ('<span style="background:#7C3AED;color:#fff;border-radius:10px;padding:2px 10px;'
              'font-size:0.85em;font-weight:600">{text}</span>')


def ai_facts(row, reasons: list | None, signals: dict | None, ds: str) -> dict:
    """The masked facts behind an AI draft or call brief (14.3): what the invoice detail shows,
    taken field by field. Never the customer key, a name or note text."""
    ss = st.session_state
    due = row["shown_due"] if "shown_due" in row else row["due_date"]
    return {
        "customer": str(row["customer"]),
        "invoice_id": str(row["invoice_id"]),
        "amount": round(float(row["amount"]), 2),
        "currency": str(row["currency"]).upper() if ds == "invoice_set" else C.CURRENCY_NOT_STATED,
        "due_date": due,
        "today": ss["today"],
        "band_label": str(row["label"]),
        "probability": float(row["probability"]),
        "reasons": [str(r.get("text", "")) for r in reasons or []],
        "signals": dict(signals) if (signals and ds == "ibm_set") else None,
    }


def facts_for(row, ds: str, data: dict) -> dict:
    """``ai_facts`` with the reasons and signals of today's run (as in "Why this invoice")."""
    ss = st.session_state
    inv = str(row["invoice_id"])
    if ds == "invoice_set":
        reasons = C.session_scores(ss, data)["reasons"].get(row["invoice_id"]) or []
        return ai_facts(row, reasons, None, ds)
    sc = C.session_ibm_scores(ss, data)
    bs = (sc.get("b") or {}).get(inv)
    reasons = (bs or sc["a"][inv])["reasons"]
    return ai_facts(row, reasons, bs["signals"] if bs else None, ds)


def _ai_meta(res: dict, tone: str, recipient: str) -> dict:
    return {"status": res["status"], "model": res["model"], "payload_text": res["payload_text"],
            "system": res["system"], "checks_passed": list(res["checks_passed"]),
            "checks_failed": list(res["checks_failed"]), "tone": tone, "recipient": recipient}


def _ai_call(kind: str, facts: dict, tone: str, recipient: str) -> dict:
    """Build the payload and call the AI once (never raises). Counts the call toward the cap."""
    ss = st.session_state
    names = ss.get(NAMES_KEY, ())
    try:
        payload = A.build_payload(kind=kind, tone=tone, recipient=recipient, names=names, **facts)
    except Exception:
        return A._result(kind, None, error="facts refused")
    res = A.generate(kind, payload, names=names, calls_left=S.ai_calls_left(ss))
    if res["called"]:
        S.count_ai_call(ss)
    return res


def _log_fallback(res: dict, ds: str, invoice_id, customer, what: str) -> None:
    ss = st.session_state
    if res["status"] == "blocked":
        S.log_event(ss, ds, "ai_draft_blocked", invoice_id, customer,
                    f"{what}: {res['model']}; failed: {', '.join(res['checks_failed'])}")
    else:
        S.log_event(ss, ds, "ai_unavailable", invoice_id, customer,
                    f"{what}: {res['error'] or res['status']}")


def _ai_rewrite(regenerate: bool, facts: dict) -> None:
    """Ask the AI for the current draft's text. A checked reply replaces the body and subject
    shown; anything else shows the template text again (14.2, 14.4)."""
    ss = st.session_state
    cur = ss.get("current_draft")
    if not cur or not cur.get("draft_id"):
        return
    ds = _dataset()
    tone = ss.get("ai_tone") or A.TONES[0]
    recipient = ss.get("ai_recipient") or A.RECIPIENTS[0]
    cur = {**cur, "template_text": cur.get("template_text", cur.get("text", ""))}
    res = _ai_call("draft", facts, tone, recipient)
    did = cur["draft_id"]
    if res["source"] == "ai":
        text = res["text"]
        S.set_draft_text(ss, ds, did, text, "ai")
        S.log_event(ss, ds, "ai_draft_regenerated" if regenerate else "ai_draft_created",
                    cur["invoice_id"], cur["customer"],
                    f"draft {did}: {res['model']}; tone {tone}; to {recipient}")
        ss.pop(AI_MSG_KEY, None)
    else:
        text = cur["template_text"]
        S.set_draft_text(ss, ds, did, text, "template")
        _log_fallback(res, ds, cur["invoice_id"], cur["customer"], f"draft {did}")
        msg = res["message"]
        if res["checks_failed"]:
            msg += f" ({', '.join(res['checks_failed'])})"
        ss[AI_MSG_KEY] = msg
    ss["current_draft"] = {**cur, "text": text, "source": res["source"],
                           "ai": _ai_meta(res, tone, recipient)}
    ss["draft_text"] = text


def _make_ai_draft(invoice: dict, facts: dict) -> None:
    """The template draft first (outreach rules, the 5-draft limit and the log), then the AI
    text in its place when it passes every check."""
    ss = st.session_state
    _make_draft(invoice)
    cur = ss.get("current_draft")
    if cur and cur.get("invoice_id") == invoice["invoice_id"] and cur.get("draft_id"):
        _ai_rewrite(False, facts)


def _tone_recipient(prefix: str) -> None:
    a, b = st.columns(2)
    a.selectbox(TONE_LABEL, list(A.TONES), key="ai_tone")
    b.selectbox(RECIPIENT_LABEL, list(A.RECIPIENTS), key="ai_recipient")


def new_draft_buttons(prefix: str, invoice: dict, facts: dict | None) -> None:
    """"Draft reminder" (template) and, when facts are given, "AI draft" with tone and recipient."""
    ss = st.session_state
    if facts is None:
        st.button("Draft reminder", key=f"{prefix}_btn", on_click=_make_draft, args=(invoice,))
        st.caption(NOTICE)
        return
    _tone_recipient(prefix)
    a, b = st.columns(2)
    a.button("Draft reminder", key=f"{prefix}_btn", on_click=_make_draft, args=(invoice,))
    left = S.ai_calls_left(ss)
    b.button(AI_BUTTON, key=f"{prefix}_ai_btn", on_click=_make_ai_draft, args=(invoice, facts),
             disabled=left <= 0, type="primary",
             help="Writes the reminder with an AI model from masked invoice details. "
                  "Checked in code before it is shown; a person still approves it.")
    if left <= 0:
        st.caption(AI_CAP_MSG)
    st.caption(NOTICE)


def ai_badge() -> None:
    st.markdown(BADGE_HTML.format(text=A.BADGE), unsafe_allow_html=True)
    st.caption(A.GENERATED_BY)


def ai_panels(meta: dict | None) -> None:
    """"What the AI saw" (the exact payload sent) and "Checks passed" (14.3, 14.4, 14.5)."""
    if not meta or not meta.get("payload_text"):
        return
    view = C.view_of(st.session_state)
    with st.expander(A.SAW_HEADING, expanded=False):
        st.caption(SAW_IT.format(model=meta["model"]) if view == C.IT_VIEW else SAW_BUSINESS)
        st.code(meta["payload_text"], language="json")
        if view == C.IT_VIEW and meta.get("system"):
            st.caption(SYSTEM_CAPTION)
            st.code(meta["system"], language=None, wrap_lines=True)
    if meta.get("status") in ("ok", "blocked"):
        with st.expander(A.CHECKS_HEADING, expanded=False):
            lines = [f"- {c}: passed" for c in meta.get("checks_passed") or []]
            lines += [f"- {c}: failed, so the AI text was not shown" for c in
                      meta.get("checks_failed") or []]
            st.markdown("\n".join(lines))


def current_draft_block(current: dict, prefix: str, facts: dict | None,
                        skip_warnings: tuple = ()) -> None:
    """The open draft: badge or template heading, the text, AI controls and panels, Approve and
    Reject. Approval, send (simulated), status and the log are unchanged (14.5)."""
    ss = st.session_state
    if current.get("source") == "ai":
        ai_badge()
    else:
        st.markdown("**Template draft**")
    msg = ss.get(AI_MSG_KEY)
    if msg and current.get("ai"):
        st.warning(msg)
    for w in current.get("warnings") or []:
        if w not in skip_warnings:
            st.warning(w)
    st.text_area("Edit the draft", key="draft_text", height=260)
    st.caption(NOTICE)
    if current.get("ai") and facts is not None:
        _tone_recipient(prefix)
        left = S.ai_calls_left(ss)
        st.button(REGENERATE, key=f"{prefix}_regen", on_click=_ai_rewrite, args=(True, facts),
                  disabled=left <= 0)
        if left <= 0:
            st.caption(AI_CAP_MSG)
        ai_panels(current.get("ai"))
    a, b = st.columns(2)
    a.button("Approve", key=f"{prefix}_approve", on_click=_finish_draft, args=("approve",))
    b.button("Reject", key=f"{prefix}_discard", on_click=_finish_draft, args=("discard",))


def _make_brief(ds: str, facts: dict) -> None:
    ss = st.session_state
    tone = ss.get("ai_tone") or A.TONES[0]
    recipient = ss.get("ai_recipient") or A.RECIPIENTS[0]
    res = _ai_call("brief", facts, tone, recipient)
    inv, cust = facts["invoice_id"], facts["customer"]
    if res["source"] == "ai":
        text = res["text"]
    else:
        try:
            payload = A.build_payload(kind="brief", tone=tone, recipient=recipient,
                                      names=ss.get(NAMES_KEY, ()), **facts)
            text = A.template_brief(payload)
        except Exception:
            text = ""
        _log_fallback(res, ds, inv, cust, "call brief")
    if not text:
        return
    S.save_brief(ss, ds, inv, {"text": text, "source": res["source"], "message": res["message"]
                               + (f" ({', '.join(res['checks_failed'])})" if res["checks_failed"] else ""),
                               "ai": _ai_meta(res, tone, recipient), "time": S._now()})
    S.log_event(ss, ds, "call_brief_created", inv, cust,
                f"{res['source']}: {res['model']}" if res["source"] == "ai" else "template")


def call_brief_panel(row, facts: dict, prefix: str = "brief") -> None:
    """Call brief for a High risk invoice (14.1, 14.5): an expander with read-only text and the
    copy icon. Shown in the invoice detail and from the Actions worklist."""
    if str(row["label"]) != C.LABELS["high"]:
        return
    ss = st.session_state
    ds = _dataset()
    b = S.brief_of(ss, ds, facts["invoice_id"])
    with st.expander(f"{BRIEF_HEADING}: invoice {facts['invoice_id']}", expanded=b is not None):
        st.caption(BRIEF_INTRO)
        if b is not None:
            if b["source"] == "ai":
                st.markdown(BADGE_HTML.format(text=BRIEF_AI), unsafe_allow_html=True)
                st.caption(A.GENERATED_BY)
            else:
                st.markdown(f"**{BRIEF_TEMPLATE}**")
                if b.get("message"):
                    st.warning(b["message"].replace("AI draft", "AI call brief"))
            st.code(b["text"], language=None, wrap_lines=True)
            st.caption(BRIEF_CAPTION)
            meta = b.get("ai") or {}       # no nested expanders: headed blocks instead
            if meta.get("payload_text"):
                view = C.view_of(ss)
                st.markdown(f"**{A.SAW_HEADING}**")
                st.caption(SAW_IT.format(model=meta["model"]) if view == C.IT_VIEW else SAW_BUSINESS)
                st.code(meta["payload_text"], language="json")
                if meta.get("status") in ("ok", "blocked"):
                    st.markdown(f"**{A.CHECKS_HEADING}**")
                    lines = [f"- {c}: passed" for c in meta.get("checks_passed") or []]
                    lines += [f"- {c}: failed, so the AI text was not shown" for c in
                              meta.get("checks_failed") or []]
                    st.markdown("\n".join(lines))
        left = S.ai_calls_left(ss)
        st.button(BRIEF_AGAIN if b is not None else BRIEF_BUTTON, key=f"{prefix}_btn_{facts['invoice_id']}",
                  on_click=_make_brief, args=(ds, facts))
        if left <= 0:
            st.caption(f"AI limit reached for this session ({S.AI_CALL_CAP} AI calls): a template "
                       "brief is written instead.")

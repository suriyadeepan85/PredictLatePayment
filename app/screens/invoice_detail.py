"""Invoice detail with reasons, action and the Draft panel (specs/app.md 3.4, 3.5, 3.7;
business req. 6)."""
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


def _back():
    st.session_state["page"] = "Dashboard"


def _invoice_for_draft(row) -> dict:
    """The invoice as the customer sees it: its own amount and currency, never the USD
    conversion used for exposure (QA T-021 m1)."""
    return {
        "invoice_id": row["invoice_id"],
        "customer": row["customer"],
        "amount": round(float(row["amount"]), 2),
        "currency": str(row["currency"]).upper(),
        "due_date": row["due_date"].isoformat(),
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


def draft_panel(row) -> None:
    ss = st.session_state
    st.subheader("Reminder draft")
    if row["band"] != "high" or row["action"] != C.ACTION_CHASE:
        st.caption("Reminders are offered only for Likely late invoices with the action \"chase\".")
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
        st.warning(CAP_MSG)
        return
    st.button("Draft reminder", key="draft_btn", on_click=_make_draft, args=(_invoice_for_draft(row),))
    st.caption(NOTICE)


def render(data: dict) -> None:
    ss = st.session_state
    st.header("Invoice detail")
    df = C.current_stage1_table(ss, data)
    if df.empty:
        st.info("No invoices are posted on or before the demo date.")
        return
    ids = df["invoice_id"].tolist()
    if ss.get("selected_invoice") not in ids:
        ss["selected_invoice"] = ids[0]
    ss["detail_pick"] = ss["selected_invoice"]
    st.selectbox("Invoice", ids, key="detail_pick",
                 on_change=lambda: ss.__setitem__("selected_invoice", ss["detail_pick"]))
    row = df[df["invoice_id"] == ss["selected_invoice"]].iloc[0]
    sc = C.session_scores(ss, data)

    st.subheader("Invoice")
    st.caption(f"Stage 1, {C.SET1} · {C.TAG_ACTUAL}")
    amount = C.amount_text(row["amount_usd"], row["cad_converted"]) + " USD"
    st.markdown(
        f"- Customer: **{row['customer']}**\n"
        f"- Invoice ID: {row['invoice_id']}\n"
        f"- Amount: {amount}\n"
        f"- Posting date: {row['posting_date']:%b %d, %Y} · Due date: {row['due_date']:%b %d, %Y} "
        f"({row['due_text']})\n"
        f"- Status: Open; outcome not yet known\n"
        f"- Payment history: history group \"{row['hist_group']}\", {int(row['invoice_count'])} earlier paid invoices"
    )
    if row["cad_converted"]:
        st.caption(f"{C.TAG_CAD} at {data['cad_to_usd']} USD per CAD.")

    st.subheader("Assessment")
    st.markdown(f"{C.coloured(row['label'])} · {C.coloured(row['action'])}", unsafe_allow_html=True)
    st.markdown(
        f"- Probability of late payment: **{row['probability']:.3f}** (an estimate, not a guarantee)\n"
        f"- Label: **{row['label']}**\n"
        f"- Action: **{row['action']}**: {row['action_meaning']}"
        + (f" ({row['action_reason']})" if row["action_reason"] else "") + "\n"
        f"- Exposure (amount × probability): {C.money(row['exposure'])} USD\n"
        f"- Model: Stage 1, logistic regression\n"
        f"- Assessed as of the posting date ({row['posting_date']:%b %d, %Y}); scored at {sc['scored_at']}",
        unsafe_allow_html=True,
    )
    if not S.cutoffs_at_default(ss):
        st.caption(C.FAIRNESS_CAPTION)

    st.subheader("Why this estimate")
    reasons = sc["reasons"].get(row["invoice_id"]) or []
    groups = C.reasons_by_group(reasons)
    for g in ("Payment history", "This invoice"):
        if groups.get(g):
            st.markdown(f"**{g}**")
            st.markdown("\n".join(f"- {t}" for t in groups[g]))
    texts = [r.get("text", "") for r in reasons]
    if len(reasons) < 3 and C.NO_OTHER_FACTOR not in texts:
        st.caption(C.NO_OTHER_FACTOR)

    st.subheader("Operational context")
    st.write("No notes or dispute data for the invoice set")

    draft_panel(row)
    st.button("Back to dashboard", key="detail_back", on_click=_back)

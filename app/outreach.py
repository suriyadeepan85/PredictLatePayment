"""Reminder drafts for high-risk invoices (template version).

Spec: specs/app.md sections 3.7, 4.3, 4.8, 5; decisions D-031, D-127; Q-003.
No Bedrock call: the draft is filled from app/prompts/outreach_template.txt.
A later LLM version swaps in behind the same ``draft(...)`` function.

The AI drafts, a person approves, nothing is sent (D-031). Only masked
customer labels ("Customer 0001") are accepted; names, outcomes and note
text never reach a draft or the log.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = APP_DIR / "prompts" / "outreach_template.txt"
DEFAULT_LOG_PATH = APP_DIR.parent / "logs" / "outreach_drafts.jsonl"

SOURCE = "template"
DRAFT_CAP = 5  # per session (I8)
ACTIONS = ("approve", "discard")

MASKED_LABEL = re.compile(r"^Customer \d{4}$")

# Words that must never appear in a reminder (A8: no legal or threat language).
BANNED_WORDS = (
    "legal", "lawyer", "attorney", "court", "lawsuit", "sue", "litigation",
    "collection agency", "debt collector", "penalty", "penalties", "threat",
    "consequences", "final notice", "final warning", "immediately",
    "demand", "suspend", "terminate", "credit rating", "blacklist",
    "overdue fee", "late fee", "failure to pay",
)

# Refusal reasons, worded for the Draft panel (specs/app.md 3.7).
REASON_DISPUTE = "Open dispute: no reminder"
REASON_CAP = f"Draft limit reached: {DRAFT_CAP} drafts per session"
REASON_NOT_HIGH = "Reminders are offered only for high-band (Likely late) invoices"
REASON_REVIEW = "Review: check before acting; no reminder for this invoice"
REASON_NOT_CHASE = "Reminders are offered only for invoices with the action 'chase'"

WARN_NO_DISPUTE_DATA = (
    "Dispute status not available for the invoice set; check before approving"
)
WARN_NO_DISPUTE_DATA_STAGE2 = (
    "Dispute status not available (no notes for this invoice); check before approving"
)
WARN_ESCALATION = "Escalation requested in the notes; check before approving"
DRAFT_NOTICE = "Draft only. Nothing is sent. A person approves every message."

_OPEN_DISPUTE_KEYS = {"open_dispute", "s1", "s1_open_dispute"}
_ESCALATION_KEYS = {"escalation", "escalation_requested", "s4", "s4_escalation"}


# ---------------------------------------------------------------- helpers

def _norm_key(key: Any) -> str:
    return re.sub(r"[\s\-]+", "_", str(key).strip().lower())


def _signal(invoice: dict, keys: set[str]) -> str | None:
    """Return the signal value ("yes" / "no" / "not available") or None if absent."""
    signals = invoice.get("signals") or {}
    for k, v in signals.items():
        if _norm_key(k) in keys:
            return str(v).strip().lower()
    return None


def _is_high(invoice: dict) -> bool:
    band = str(invoice.get("band", "")).strip().lower()
    label = str(invoice.get("label", "")).strip().lower()
    return band == "high" or label == "likely late"


def _action(invoice: dict) -> str:
    return str(invoice.get("action", "")).strip().lower()


def _check_label(label: Any) -> str:
    label = str(label or "").strip()
    if not MASKED_LABEL.match(label):
        raise ValueError("customer must be a masked label like 'Customer 0001'")
    return label


def _format_amount(invoice: dict) -> str:
    amount = float(invoice["amount"])
    currency = str(invoice.get("currency", "USD")).strip()
    if currency.upper() == "USD":
        return f"USD {amount:,.2f}"
    return f"{amount:,.2f} (currency not stated)"


def _format_date(value: Any) -> str:
    if isinstance(value, str):
        value = dt.date.fromisoformat(value[:10])
    elif isinstance(value, dt.datetime) or hasattr(value, "to_pydatetime"):
        value = value.date() if isinstance(value, dt.datetime) else value.to_pydatetime().date()
    return f"{value:%B} {value.day}, {value.year}"


def _load_template() -> str:
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def banned_words_in(text: str) -> list[str]:
    """Banned words found in text (whole words, case-insensitive)."""
    low = text.lower()
    return [w for w in BANNED_WORDS if re.search(rf"\b{re.escape(w)}\b", low)]


# ---------------------------------------------------------------- public API

def refusal_reason(invoice: dict, drafts_used: int = 0) -> str | None:
    """Why no draft is offered for this invoice, or None if a draft is allowed."""
    if _signal(invoice, _OPEN_DISPUTE_KEYS) == "yes":
        return REASON_DISPUTE
    if drafts_used >= DRAFT_CAP:
        return REASON_CAP
    if not _is_high(invoice):
        return REASON_NOT_HIGH
    action = _action(invoice)
    if action.startswith("review"):
        return REASON_REVIEW
    if action != "chase":
        return REASON_NOT_CHASE
    return None


def draft(invoice: dict, drafts_used: int = 0) -> dict | None:
    """Template reminder for one invoice.

    ``invoice`` keys: ``invoice_id``, ``customer`` (masked label), ``amount``,
    ``currency`` ("USD" for the invoice set, anything else is shown as
    "currency not stated"), ``due_date``, ``band`` ("high") or ``label``
    ("Likely late"), ``action`` ("chase"), optional ``signals`` (Stage 2,
    from ``score("model_b", ...)``) and ``stage`` (1 or 2).
    ``drafts_used``: drafts already made this session (cap 5).

    Returns ``{"text", "source": "template", "invoice_id", "customer",
    "warnings", "notice"}``, or ``None`` when refused (open dispute, cap
    reached, not high band, "review", not "chase"); ``refusal_reason`` gives
    the reason.
    """
    if refusal_reason(invoice, drafts_used) is not None:
        return None

    customer = _check_label(invoice.get("customer"))
    invoice_id = str(invoice["invoice_id"])
    text = _load_template().format(
        customer=customer,
        invoice_id=invoice_id,
        amount=_format_amount(invoice),
        due_date=_format_date(invoice["due_date"]),
    )
    found = banned_words_in(text)
    if found:  # guard: the template itself must stay clean
        raise ValueError(f"draft contains banned words: {found}")

    warnings: list[str] = []
    dispute = _signal(invoice, _OPEN_DISPUTE_KEYS)
    if dispute != "no":
        stage = str(invoice.get("stage", "1" if dispute is None else "2"))
        warnings.append(WARN_NO_DISPUTE_DATA if stage == "1" else WARN_NO_DISPUTE_DATA_STAGE2)
    if _signal(invoice, _ESCALATION_KEYS) == "yes":
        warnings.append(WARN_ESCALATION)

    return {
        "text": text,
        "source": SOURCE,
        "invoice_id": invoice_id,
        "customer": customer,
        "warnings": warnings,
        "notice": DRAFT_NOTICE,
    }


def log_draft(draft: dict, action: str, session_id: str,
              log_path: str | os.PathLike | None = None) -> dict:
    """Append one JSON line to logs/outreach_drafts.jsonl and return the record.

    Fields: time (UTC), session_id, invoice_id, customer (masked label),
    source, action. No draft text, names or note text (specs/app.md 4.8).
    """
    action = str(action).strip().lower()
    if action not in ACTIONS:
        raise ValueError(f"action must be one of {ACTIONS}")
    record = {
        "time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "session_id": str(session_id),
        "invoice_id": str(draft["invoice_id"]),
        "customer": _check_label(draft.get("customer")),
        "source": str(draft.get("source", SOURCE)),
        "action": action,
    }
    path = Path(log_path or os.environ.get("OUTREACH_LOG_PATH") or DEFAULT_LOG_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    return record

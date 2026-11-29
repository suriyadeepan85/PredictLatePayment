"""Tests A8 and A9 (specs/app.md section 7) for app/outreach.py, template version."""
import datetime as dt
import json
import re

import pytest

from app import outreach
from app.outreach import BANNED_WORDS, DRAFT_CAP, draft, log_draft, refusal_reason

NAME = "Acme Holdings Ltd"           # a name that must never reach a draft or log
NOTE = "Customer says the amount is wrong and will not pay until fixed."


def stage1(**kw):
    inv = {"invoice_id": "1930475812", "customer": "Customer 0042", "amount": 12345.6,
           "currency": "USD", "due_date": "2026-12-15", "band": "high", "action": "chase",
           "stage": 1}
    inv.update(kw)
    return inv


def stage2(signals, **kw):
    inv = {"invoice_id": "8812-4471", "customer": "Customer 0007", "amount": 980.0,
           "currency": "not stated", "due_date": dt.date(2013, 5, 20), "band": "high",
           "action": "chase", "stage": 2, "signals": signals}
    inv.update(kw)
    return inv


# ---------------------------------------------------------------- A8 Draft content

def test_a8_right_invoice_amount_due_date():
    d = draft(stage1())
    assert d["source"] == "template"
    assert "1930475812" in d["text"]
    assert "USD 12,345.60" in d["text"]
    assert "December 15, 2026" in d["text"]
    assert "Customer 0042" in d["text"]
    assert not re.search(r"\{\w+\}", d["text"])          # every placeholder filled


def test_a8_stage2_amount_currency_not_stated():
    d = draft(stage2({"open_dispute": "no", "escalation": "no"}))
    assert "980.00 (currency not stated)" in d["text"]
    assert "USD" not in d["text"] and "May 20, 2013" in d["text"]
    assert d["warnings"] == []


@pytest.mark.parametrize("inv", [stage1(), stage2({"open_dispute": "no"})])
def test_a8_no_banned_words(inv):
    text = draft(inv)["text"].lower()
    for w in BANNED_WORDS:
        assert not re.search(rf"\b{re.escape(w)}\b", text), w


def test_a8_template_is_a_text_file_and_guarded(monkeypatch):
    assert outreach.TEMPLATE_PATH.name == "outreach_template.txt"
    monkeypatch.setattr(outreach, "_load_template",
                        lambda: "Pay {invoice_id} {amount} {due_date} {customer} or face legal action")
    with pytest.raises(ValueError):
        draft(stage1())


def test_a8_unmasked_customer_refused():
    with pytest.raises(ValueError):
        draft(stage1(customer=NAME))


# ---------------------------------------------------------------- A9 Draft rules

def test_a9_sixth_draft_refused():
    for used in range(DRAFT_CAP):
        assert draft(stage1(), drafts_used=used) is not None
    assert draft(stage1(), drafts_used=DRAFT_CAP) is None
    assert refusal_reason(stage1(), drafts_used=DRAFT_CAP).startswith("Draft limit reached")


@pytest.mark.parametrize("key", ["open_dispute", "Open dispute", "S1"])
def test_a9_open_dispute_returns_none(key):
    inv = stage2({key: "yes", "escalation": "no"})
    assert draft(inv) is None
    assert refusal_reason(inv) == "Open dispute: no reminder"


@pytest.mark.parametrize("kw,reason", [
    ({"band": "medium", "action": "monitor"}, outreach.REASON_NOT_HIGH),
    ({"band": "low", "action": "monitor"}, outreach.REASON_NOT_HIGH),
    ({"action": "review: check before acting"}, outreach.REASON_REVIEW),
    ({"action": "review"}, outreach.REASON_REVIEW),
])
def test_a9_non_high_and_review_refused(kw, reason):
    assert draft(stage1(**kw)) is None
    assert refusal_reason(stage1(**kw)) == reason


def test_a9_label_likely_late_accepted():
    inv = stage1(); inv.pop("band"); inv["label"] = "Likely late"
    assert draft(inv) is not None


def test_a9_warnings():
    assert draft(stage1())["warnings"] == [outreach.WARN_NO_DISPUTE_DATA]
    d = draft(stage2({"open_dispute": "no", "escalation": "yes"}))
    assert d["warnings"] == [outreach.WARN_ESCALATION]
    d = draft(stage2({"open_dispute": "not available", "escalation": "not available"}))
    assert d["warnings"] == [outreach.WARN_NO_DISPUTE_DATA_STAGE2]


def test_a9_one_log_line_per_draft_no_name_no_note(tmp_path):
    log = tmp_path / "logs" / "outreach_drafts.jsonl"
    inv = stage2({"open_dispute": "no"}, customer_name=NAME, notes=[NOTE])
    drafts = [draft(stage1()), draft(inv), draft(stage1(invoice_id="77"))]
    for d, action in zip(drafts, ["approve", "discard", "approve"]):
        log_draft(d, action, "sess-1", log_path=log)
    raw = log.read_text(encoding="utf-8")
    lines = raw.splitlines()
    assert len(lines) == 3
    recs = [json.loads(x) for x in lines]
    assert [r["invoice_id"] for r in recs] == ["1930475812", "8812-4471", "77"]
    assert [r["action"] for r in recs] == ["approve", "discard", "approve"]
    for r in recs:
        assert set(r) == {"time", "session_id", "invoice_id", "customer", "source", "action"}
        assert r["source"] == "template" and r["session_id"] == "sess-1"
        assert re.fullmatch(r"Customer \d{4}", r["customer"])
    assert NAME not in raw and NOTE not in raw and "Hello" not in raw
    for d in drafts:
        assert NAME not in d["text"] and NOTE not in d["text"]


def test_a9_log_rejects_bad_action_and_unmasked(tmp_path):
    log = tmp_path / "x.jsonl"
    d = draft(stage1())
    with pytest.raises(ValueError):
        log_draft(d, "send", "s", log_path=log)
    with pytest.raises(ValueError):
        log_draft({**d, "customer": NAME}, "approve", "s", log_path=log)
    assert not log.exists()

"""TEST DOUBLE for src.model.predict (T-011). Used only by tests/test_app.py,
injected into sys.modules as "src.model.predict"; never imported by the app.

Follows the spec signature (specs/app.md section 5):
score(model, rows, notes=None) -> DataFrame[invoice_id, probability, reasons].
Probabilities are fixed per fixture invoice so the tests can check hand sums.
"""
from __future__ import annotations

import pandas as pd

IS_TEST_DOUBLE = True
CALLS: list[tuple[str, int]] = []

PROBS = {"1001": 0.20, "1002": 0.50, "1003": 0.30, "1004": 0.15,
         "1005": 0.10, "1006": 0.06, "1007": 0.02, "1008": 0.05, "1009": 0.40}

REASONS_1002 = [
    {"group": "Payment history", "text": "Paid late on 4 of the last 5 invoices", "contribution": 0.9},
    {"group": "Payment history", "text": "Average 9 days late over the last year", "contribution": 0.5},
    {"group": "This invoice", "text": "Invoice amount is unusually large for this customer",
     "contribution": 0.3},
    {"group": "This invoice", "text": "Short payment terms", "contribution": 0.1},
]
REASONS_OTHER = [{"group": "Payment history", "text": "Paid late recently", "contribution": 0.2}]


# Stage 2 (T-019). Fixture thresholds for model_a and model_b: medium 0.3, high 0.5.
PROBS_A = {"2000": 0.90, "2001": 0.45, "2002": 0.55, "2003": 0.35}
PROBS_B = {"2000": 0.90, "2001": 0.62, "2002": 0.40, "2003": 0.80}
NA = "not available"
_NO_NOTES = {"has_invoice_note": "no", "open_dispute": NA, "missing_po_or_contact": NA,
             "promise_to_pay": NA, "escalation": NA, "open_claim": NA, "dispute_reason": NA,
             "promised_days_vs_due": NA, "contacts_30d": "0", "tone": NA}
SIGNALS = {
    "2001": {**_NO_NOTES, "has_invoice_note": "yes", "open_dispute": "no",
             "missing_po_or_contact": "yes", "promise_to_pay": "no", "escalation": "no",
             "open_claim": "no", "dispute_reason": "not stated", "contacts_30d": "2", "tone": "neutral"},
    "2002": dict(_NO_NOTES),
    "2003": {**_NO_NOTES, "has_invoice_note": "yes", "open_dispute": "yes",
             "missing_po_or_contact": "no", "promise_to_pay": "no", "escalation": "yes",
             "open_claim": "no", "dispute_reason": "wrong amount", "contacts_30d": "1",
             "tone": "negative"},
}
LABEL = "Synthetic note, anchored to a real dispute event"


def _note(nid, date, inv, scope, text):
    return {"note_id": nid, "note_date": date, "invoice_id": inv, "scope": scope,
            "author_role": "collector", "channel": "email", "note_text": text, "source_label": LABEL}


NOTES = {
    # account note first in time; the screen must still list "this invoice" first
    "2001": [_note("N1", "2020-01-05", None, "customer account", "Account review call held."),
             _note("N2", "2020-02-01", "2001", "this invoice", "Customer asked for the PO number.")],
    "2002": [],
    "2003": [_note("N3", "2020-02-10", "2003", "this invoice", "Customer disputes the amount.")],
}
REASONS_B = {
    "2001": [{"group": "Payment history", "text": "Paid late recently"},
             {"group": "Notes", "text": "A missing PO or contact detail was noted"}],
}
NOTES_LOADED: list[tuple[str, str]] = []


def load_notes(path, expected_sha256):
    NOTES_LOADED.append((str(path), expected_sha256))
    return pd.DataFrame({"note_id": ["N1", "N2", "N3"]})


def score(model, rows, notes=None):
    CALLS.append((model, len(rows)))
    ids = rows["invoice_id"].astype(str)
    if model == "model_a":
        return pd.DataFrame({"invoice_id": ids.tolist(), "probability": [PROBS_A[i] for i in ids],
                             "reasons": [REASONS_OTHER for _ in ids]}, index=rows.index)
    if model == "model_b":
        if notes is None:
            raise ValueError("model_b needs the masked notes")
        return pd.DataFrame({"invoice_id": ids.tolist(), "probability": [PROBS_B[i] for i in ids],
                             "reasons": [REASONS_B.get(i, REASONS_OTHER) for i in ids],
                             "signals": [SIGNALS[i] for i in ids],
                             "notes": [NOTES[i] for i in ids]}, index=rows.index)
    if model != "stage1":
        raise ValueError(model)
    return pd.DataFrame({
        "invoice_id": ids.tolist(),
        "probability": [PROBS[i] for i in ids],
        "reasons": [REASONS_1002 if i == "1002" else REASONS_OTHER for i in ids],
    })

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
         "1005": 0.10, "1006": 0.06, "1007": 0.02, "1008": 0.05}

REASONS_1002 = [
    {"group": "Payment history", "text": "Paid late on 4 of the last 5 invoices"},
    {"group": "Payment history", "text": "Average 9 days late over the last year"},
    {"group": "This invoice", "text": "Invoice amount is unusually large for this customer"},
    {"group": "This invoice", "text": "Short payment terms"},
]
REASONS_OTHER = [{"group": "Payment history", "text": "Paid late recently"}]


def score(model, rows, notes=None):
    if model != "stage1":
        raise NotImplementedError("fixture double covers Stage 1 only")
    CALLS.append((model, len(rows)))
    ids = rows["invoice_id"].astype(str)
    return pd.DataFrame({
        "invoice_id": ids.tolist(),
        "probability": [PROBS[i] for i in ids],
        "reasons": [REASONS_1002 if i == "1002" else REASONS_OTHER for i in ids],
    })

"""Small fixture app-data folder for the screen tests (T-011), in the shapes of
specs/app.md section 2. Synthetic values only; masked labels only.

To be replaced by folders written by app/precompute.py ``build``/``write`` once
T-010 lands (spec 4.10).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

FIRST_REPLAY = "2020-03-01"

# invoice_id, label, posting, due, amount, currency, business_code, hist_group, hist_n_paid
STAGE1 = [
    ("1001", "Customer 0001", "2020-03-01", "2020-03-31", 1000.0, "CAD", "CA02", "enough", 12),
    ("1002", "Customer 0002", "2020-03-01", "2020-03-15", 5000.0, "USD", "U001", "enough", 30),
    ("1003", "Customer 0003", "2020-03-02", "2020-04-01", 2000.0, "USD", "U013", "limited", 3),
    ("1004", "Customer 0004", "2020-03-02", "2020-04-01", 800.0, "USD", "XX99", "none", 0),
    ("1005", "Customer 0001", "2020-03-03", "2020-04-02", 3000.0, "USD", "U001", "enough", 13),
    ("1006", "Customer 0005", "2020-03-05", "2020-04-04", 400.0, "USD", "U001", "limited", 2),
    ("1007", "Customer 0002", "2020-03-08", "2020-04-07", 10000.0, "USD", "U001", "enough", 31),
    ("1008", "Customer 0006", "2020-03-20", "2020-04-19", 600.0, "CAD", "CA02", "enough", 8),
]


def _group(invoices, check="ok"):
    return {"invoices": invoices, "late_rate": 0.2, "flag_rate": 0.2, "false_alarm_rate": 0.1,
            "miss_rate": 0.3, "false_alarm_ratio": 1.0, "flag_vs_own_late": 1.0, "check": check}


def _fairness(model, groups):
    return {"rule": "D-102", "model": model, "fold": "fixture fold", "flag_share": 0.2,
            "limits": {"false_alarm_ratio": 1.25, "flag_vs_own_late": 1.25}, "groups": groups}


FAIRNESS = {
    "stage1": _fairness("stage1_logistic", {
        "business_code": {"U001": _group(400), "CA02": _group(40), "U013": _group(20, "REVIEW"),
                          "ALL": _group(460)},
        "hist_group": {"enough": _group(300), "limited": _group(100), "none": _group(60),
                       "ALL": _group(460)},
    }),
    "model_a": _fairness("model_a_logistic", {
        "country_code": {"406": _group(50, "REVIEW"), "407": _group(50), "ALL": _group(100)},
        "hist_group": {"enough": _group(100), "ALL": _group(100)},
    }),
    "model_b": _fairness("model_b_logistic", {
        "country_code": {"406": _group(50), "407": _group(50), "ALL": _group(100)},
        "hist_group": {"enough": _group(100), "ALL": _group(100)},
    }),
}

THRESHOLDS = {
    "stage1": {"high": 0.141, "medium": 0.059, "fold": "fixture fold"},
    "model_a": {"high": 0.5, "medium": 0.3, "fold": "fixture fold"},
    "model_b": {"high": 0.5, "medium": 0.3, "fold": "fixture fold"},
    "cad_to_usd": 0.75,
}

MANIFEST = {"first_replay_posting_date": FIRST_REPLAY, "precompute_date": "2026-11-28",
            "sha256": {"notes_masked.csv": "fixture", "stage1_logistic.joblib": "fixture",
                       "model_a_logistic.joblib": "fixture", "model_b_logistic.joblib": "fixture"}}


def stage1_rows() -> pd.DataFrame:
    df = pd.DataFrame(STAGE1, columns=["invoice_id", "customer_label", "invoice_date", "due_date",
                                       "amount", "currency", "business_code", "hist_group",
                                       "hist_n_paid"])
    df["invoice_date"] = pd.to_datetime(df["invoice_date"])
    df["due_date"] = pd.to_datetime(df["due_date"])
    df["log_amount"] = [math.log1p(a) for a in df["amount"]]
    df["terms_days"] = (df["due_date"] - df["invoice_date"]).dt.days
    df["payment_terms"] = "NAH4"
    return df


def stage2_rows() -> pd.DataFrame:
    return pd.DataFrame({
        "invoice_id": ["2001", "2002"], "customer_label": ["Customer 0007", "Customer 0008"],
        "amount": [1200.0, 900.0],
        "invoice_date": pd.to_datetime(["2020-01-20", "2020-01-25"]),
        "due_date": pd.to_datetime(["2020-02-20", "2020-03-01"]),
        "stage2_date": pd.to_datetime(["2020-02-10", "2020-02-20"]),
        "country_code": ["406", "407"], "hist_group": ["enough", "enough"],
    })


def write_fixture_dir(out: Path) -> Path:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    stage1_rows().to_parquet(out / "stage1_rows.parquet", index=False)
    stage2_rows().to_parquet(out / "stage2_rows.parquet", index=False)
    for name, obj in [("fairness.json", FAIRNESS), ("thresholds.json", THRESHOLDS),
                      ("manifest.json", MANIFEST)]:
        (out / name).write_text(json.dumps(obj, indent=2), encoding="utf-8")
    return out

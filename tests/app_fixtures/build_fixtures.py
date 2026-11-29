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
        "business_code": {"U001": _group(400), "CA02": _group(40),
                          "U013": {**_group(20, "REVIEW"), "false_alarm_ratio": 2.5,
                                   "flag_vs_own_late": 1.8},
                          "ALL": _group(460)},
        "hist_group": {"enough": _group(300), "limited": _group(100), "none": _group(60),
                       "ALL": _group(460)},
    }),
    "model_a": _fairness("model_a_logistic", {
        "country_code": {"406": _group(50, "REVIEW"), "407": _group(50), "ALL": _group(100)},
        "hist_group": {"enough": _group(100), "ALL": _group(100)},
    }),
    "model_b": _fairness("model_b_logistic", {
        "country_code": {"406": _group(50), "407": {**_group(29), "flag_vs_own_late": None},
                         "ALL": _group(100)},
        "hist_group": {"enough": _group(100), "ALL": _group(100)},
    }),
}


def _stage(fold, invoices, late, auc, pr_auc, cutoff, high_flagged, high_late, precision, recall,
           top_flagged, top_late, capture, mean_pred, actual, calibration, card):
    return {"fold": fold, "invoices": invoices, "late": late, "auc": auc, "pr_auc": pr_auc,
            "high_cutoff": cutoff, "precision_high": precision, "recall_high": recall,
            "high_counts": {"flagged": high_flagged, "late_flagged": high_late},
            "top20": {"flagged": top_flagged, "late_in_top20": top_late, "late_total": late,
                      "capture": capture},
            "mean_predicted": mean_pred, "actual_late_rate": actual, "calibration": calibration,
            "card_validation": card}


def _cal(group, invoices, mean_pred, actual):
    return {"group": group, "invoices": invoices, "mean_predicted": mean_pred, "actual_rate": actual}


def _integrity(model, population):
    return {"evaluation_period": f"fixture period {model}", "data_cutoff": "fixture cut-off",
            "outcome_definition": "paid more than 3 days after the due date",
            "model_version": {"model": model, "bundle_sha256": "f" * 8, "data_sha256": "e" * 8},
            "population": population, "method": "time-based rolling validation, last fold",
            "test_set_status": "not yet evaluated",
            "limitations": [f"fixture limitation {model}"]}


# metrics.json in the 2.2 shape (plus T-016's extras). Distinct values so each figure on the
# page can be traced to one place in the file. Stage 1 top-20% counts are whole; Stage 2 ones
# are fractional (20% of 121), as on the real IBM fold.
METRICS = {
    "stage1": _stage("5 (fixture fold, training period)", 500, 80, 0.8123, 0.5432, 0.2034,
                     100, 52, 0.52, 0.65, 100, 52, 0.65, 0.1412, 0.16,
                     [_cal("0.0-0.1", 300, 0.0412, 0.0533), _cal("0.7-0.8", 25, 0.7412, 0.72)],
                     {"auc": 0.7901, "pr_auc": 0.5012, "top20_capture": 0.6123}),
    "stage1_xgboost": _stage("5 (fixture fold, training period)", 500, 80, 0.8211, 0.53, 0.25,
                             100, 51, 0.51, 0.6375, 100, 51, 0.6375, 0.15, 0.16,
                             [_cal("0.0-0.1", 300, 0.04, 0.05)],
                             {"auc": 0.8044, "pr_auc": 0.4877, "top20_capture": 0.6011}),
    "model_a": _stage("4 (fixture fold A)", 121, 50, 0.7701, 0.6602, 0.6111, 25, 18, 0.72, 0.36,
                      24.2, 15.6, 0.312, 0.401, 0.4132,
                      [_cal("0.3-0.4", 40, 0.3511, 0.375)],
                      {"auc": 0.7555, "pr_auc": 0.6444, "top20_capture": 0.3333}),
    "model_b": _stage("4 (fixture fold B)", 121, 50, 0.7902, 0.6952, 0.6789, 25, 20, 0.8, 0.4,
                      24.2, 17.2, 0.344, 0.3987, 0.4132,
                      [_cal("0.7-0.8", 12, 0.7533, 0.8333)],
                      {"auc": 0.7811, "pr_auc": 0.6789, "top20_capture": 0.3567}),
    "b_vs_a": {
        "auc": {"a": 0.7701, "b": 0.7902, "diff": 0.0201, "diff_pp": 2.01, "ci_low": -0.012,
                "ci_high": 0.051, "resamples": 1000, "includes_zero": True},
        "pr_auc": {"a": 0.6602, "b": 0.6952, "diff": 0.035, "diff_pp": 3.5, "ci_low": 0.004,
                   "ci_high": 0.066, "resamples": 1000, "includes_zero": False},
        # no stored flag: the page falls back to the interval ends
        "top20_capture": {"a": 0.312, "b": 0.344, "diff": 0.032, "diff_pp": 3.2,
                          "ci_low": -0.02, "ci_high": 0.08, "resamples": 1000},
        "late_caught_diff": 2, "late_caught": {"a": 15.6, "b": 17.2}, "seed": 42,
    },
    "integrity": {
        "stage1": _integrity("stage1_logistic", "fixture invoice set, 500 invoices"),
        "stage1_xgboost": _integrity("stage1_xgboost", "fixture invoice set, 500 invoices"),
        "model_a": _integrity("model_a_logistic", "fixture IBM set, 121 invoices"),
        "model_b": _integrity("model_b_logistic", "fixture IBM set, 121 invoices"),
    },
}

THRESHOLDS = {
    "stage1": {"high": 0.141, "medium": 0.059, "fold": "fixture fold"},
    "model_a": {"high": 0.5, "medium": 0.3, "fold": "fixture fold"},
    "model_b": {"high": 0.5, "medium": 0.3, "fold": "fixture fold"},
    "cad_to_usd": 0.75,
}

MANIFEST = {"first_replay_posting_date": FIRST_REPLAY, "precompute_date": "2026-11-28",
            "notes_masked_sha256": "fixture-notes-sha",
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
    """2000 is a training-period invoice (excluded from the screen, D-137); 2001 to 2003 are
    test-period invoices. 2001 has notes (chase), 2002 has none, 2003 has an open dispute."""
    return pd.DataFrame({
        "invoice_id": ["2000", "2001", "2003", "2002"],
        "customer_label": ["Customer 0009", "Customer 0007", "Customer 0010", "Customer 0008"],
        "customer_key": ["k" * 16, "a" * 16, "c" * 16, "b" * 16],
        "amount": [700.0, 1200.0, 500.0, 900.0],
        "invoice_date": pd.to_datetime(["2013-03-01", "2020-01-20", "2020-01-22", "2020-01-25"]),
        "due_date": pd.to_datetime(["2013-03-31", "2020-02-20", "2020-02-25", "2020-03-01"]),
        "stage2_date": pd.to_datetime(["2013-03-21", "2020-02-10", "2020-02-15", "2020-02-20"]),
        "country_code": ["406", "406", "407", "407"], "hist_group": ["enough"] * 4,
    })


WHATIF = {
    "tag": "What-if (hypothetical)",
    "label": ("Upper bound: the value of knowing early that a dispute was logged, read by a "
              "near-perfect rules-based reader. Validation on the training period."),
    "metric": "AUC", "x_axis": "Share of disputes logged by the Stage 2 day",
    "curve": [{"noted_share": s, "model_b_auc": a, "auc_min": a - 0.004, "auc_max": a + 0.005}
              for s, a in [(0.0, 0.781), (0.2, 0.785), (0.4, 0.8), (0.6, 0.81), (0.7, 0.816),
                           (0.8, 0.826), (1.0, 0.848)]],
    "range_note": "auc_min and auc_max: range over 5 note generations (fixture)",
    "app_default_noted_share": 0.7, "app_default_source": "A-008",
    "flat_lines": {"model_a": {"auc": 0.79, "label": "Model A, history only (no notes)"},
                   "ceiling": {"auc": 0.867, "label": "evaluation-only ceiling model"}},
}


def write_fixture_dir(out: Path) -> Path:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    stage1_rows().to_parquet(out / "stage1_rows.parquet", index=False)
    stage2_rows().to_parquet(out / "stage2_rows.parquet", index=False)
    for name, obj in [("fairness.json", FAIRNESS), ("thresholds.json", THRESHOLDS),
                      ("manifest.json", MANIFEST), ("metrics.json", METRICS),
                      ("whatif.json", WHATIF)]:
        (out / name).write_text(json.dumps(obj, indent=2), encoding="utf-8")
    return out

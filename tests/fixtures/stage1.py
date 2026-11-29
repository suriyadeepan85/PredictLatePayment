"""Synthetic Stage 1 fixtures (specs/app.md 4.10). No raw data, no notebook models.

- make_a():               a small frame in the shape of `load_a` output plus `currency`
                          (240 paid training invoices, 6 open replay invoices, generic IDs only)
- make_stage1_bundle(a):  a tiny logistic bundle in the real {"model", "numeric", "categorical"}
                          shape, with fixed coefficients (FIXED_COEF) and intercept
- fixture_fairness(), fixture_metrics(): small dicts in the real file shapes (2.1, 2.2)
- write_app_fixture(app_data_dir, model_dir): fixture folders written by precompute build + write,
                          for AppTest (APP_DATA_DIR, MODEL_DIR)
"""
import datetime as dt
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.model import train as T

INTERCEPT = -1.5
# Fixed coefficient per model input (applied to every transformed column of that input).
FIXED_COEF = {"log_amount": 0.5, "terms_days": -0.3, "hist_n_paid": -0.1, "hist_late_share": 1.2,
              "hist_avg_days_late": 0.4, "hist_days_since_last_late": -0.2, "hist_std_days_late": 0.1,
              "hist_last_late": 0.8}
MISSING_COEF = 0.3
CAT_COEF = {("payment_terms", "NAA8"): 0.6, ("payment_terms", "NAH4"): -0.4,
            ("business_code", "U001"): -0.2, ("business_code", "CA02"): 0.7,
            ("hist_group", "none"): 0.9, ("hist_group", "limited"): 0.2, ("hist_group", "enough"): -0.5}
REPLAY_IDS = [f"9{i:09d}" for i in range(1, 7)]


def make_a(seed=7):
    rng = np.random.default_rng(seed)
    n_train, customers = 240, [f"C{i:03d}" for i in range(1, 9)]
    start = pd.Timestamp("2019-01-02")
    rows = []
    for i in range(n_train):
        cust = customers[i % len(customers)]
        inv = start + pd.Timedelta(days=int(i * 270 / n_train))
        terms = 10 if i % 3 else 30
        late_prone = cust in ("C001", "C002", "C003")
        days_late = int(rng.integers(4, 25)) if rng.random() < (0.6 if late_prone else 0.1) else int(rng.integers(-5, 3))
        rows.append({"invoice_id": f"1{i:09d}", "customer_id": cust, "invoice_date": inv,
                     "due_date": inv + pd.Timedelta(days=terms), "baseline_date": inv,
                     "clear_date": inv + pd.Timedelta(days=terms + days_late),
                     "amount": float(round(rng.uniform(50, 20000), 2)),
                     "payment_terms": "NAA8" if terms == 10 else "NAH4",
                     "business_code": "CA02" if cust in ("C001", "C005") else "U001",
                     "currency": "CAD" if cust in ("C001", "C005") else "USD", "is_open": 0})
    # 6 open replay invoices; C009 is new (no history)
    replay = [("C001", 1500.0), ("C002", 250.0), ("C004", 9800.0), ("C005", 1000.0), ("C006", 75.5), ("C009", 4000.0)]
    for j, (cust, amt) in enumerate(replay):
        inv = pd.Timestamp("2020-03-02") + pd.Timedelta(days=j)
        rows.append({"invoice_id": REPLAY_IDS[j], "customer_id": cust, "invoice_date": inv,
                     "due_date": inv + pd.Timedelta(days=30), "baseline_date": inv, "clear_date": pd.NaT,
                     "amount": amt, "payment_terms": "NAH4" if j % 2 else "NAA8",
                     "business_code": "CA02" if cust in ("C001", "C005") else "U001",
                     "currency": "CAD" if cust in ("C001", "C005") else "USD", "is_open": 1})
    a = pd.DataFrame(rows)
    a["terms_days"] = (a["due_date"] - a["baseline_date"]).dt.days
    codes = {c: f"Customer {i:04d}" for i, c in enumerate(sorted(a["customer_id"].unique()), 1)}
    a["customer_label"] = a["customer_id"].map(codes)
    a["days_late"] = (a["clear_date"] - a["due_date"]).dt.days
    a["late"] = np.where(a["clear_date"].notna(), (a["days_late"] > 3).astype(float), np.nan)
    a["set"] = np.where(a["is_open"] == 1, "replay", "train")
    return a


def _coef_for(name):
    kind, _, rest = name.partition("__")
    if kind == "num":
        return MISSING_COEF if rest.startswith("missingindicator_") else FIXED_COEF[rest]
    for (col, val), c in CAT_COEF.items():
        if rest == f"{col}_{val}":
            return c
    return 0.0       # infrequent bucket


def make_stage1_bundle(a=None):
    """Real bundle shape; the transformer is fitted on the fixture's training rows, then the
    logistic coefficients are overwritten with fixed values."""
    a = make_a() if a is None else a
    feat = T.stage1_frame(a)
    train = feat[feat["set"] == "train"]
    pipe = T.make_lr()
    cols = T.NUMERIC_STAGE1 + T.CATEGORICAL_STAGE1
    pipe.fit(train[cols], train["late"].astype(int))
    names = pipe.named_steps["pre"].get_feature_names_out()
    lr = pipe.named_steps["model"]
    lr.coef_ = np.array([[_coef_for(n) for n in names]])
    lr.intercept_ = np.array([INTERCEPT])
    return {"model": pipe, "numeric": list(T.NUMERIC_STAGE1), "categorical": list(T.CATEGORICAL_STAGE1)}


def _fair_row(check="ok", invoices=50):
    return {"invoices": invoices, "late_rate": 0.2, "flag_rate": 0.2, "false_alarm_rate": 0.1, "miss_rate": 0.3,
            "false_alarm_ratio": 1.0, "flag_vs_own_late": 1.0, "check": check}


def fixture_fairness(model="stage1_logistic", groups=("business_code", "hist_group")):
    g = {"business_code": {"CA02": _fair_row("REVIEW", 20), "U001": _fair_row(), "ALL": _fair_row(invoices=70)},
         "hist_group": {"enough": _fair_row(), "limited": _fair_row(), "none": _fair_row("REVIEW", 5),
                        "ALL": _fair_row(invoices=70)},
         "country_code": {"391": _fair_row(), "406": _fair_row("REVIEW"), "ALL": _fair_row(invoices=70)}}
    return {"rule": "D-102", "model": model, "fold": "5 (fixture)", "flag_share": 0.2,
            "limits": {"false_alarm_ratio": 1.25, "flag_vs_own_late": 1.25}, "groups": {k: g[k] for k in groups}}


def fixture_metrics(stage2_scores=None):
    """Metrics in the real file shape. `high_cutoff` is computed from the fixture scores with the
    D-105 rule, so it equals what precompute recomputes (T-024, m-R1): stage 1 from FIXTURE_SCORES,
    model_a and model_b from `stage2_scores` ({"model_a": ..., "model_b": ...}) when given."""
    from app import precompute as PC
    stage = {"fold": "5 (fixture)", "invoices": 100, "late": 20, "auc": 0.8, "pr_auc": 0.5, "high_cutoff": 0.3,
             "precision_high": 0.5, "recall_high": 0.6,
             "top20": {"flagged": 20, "late_in_top20": 12, "late_total": 20, "capture": 0.6},
             "mean_predicted": 0.2, "actual_late_rate": 0.2,
             "calibration": [{"group": "0-0.1", "invoices": 50, "mean_predicted": 0.05, "actual_rate": 0.06}],
             "card_validation": {"auc": 0.8, "pr_auc": 0.5, "top20_capture": 0.6}}
    diff = {"a": 0.79, "b": 0.82, "diff": 0.03, "diff_pp": 3.0, "ci_low": -0.01, "ci_high": 0.07, "resamples": 1000}
    def with_cut(scores):
        return dict(stage, high_cutoff=PC.cutoffs(scores, "f")["high"])
    cut = {"stage1": with_cut(FIXTURE_SCORES[0]), "stage1_xgboost": dict(stage),
           "model_a": dict(stage), "model_b": dict(stage)}
    for k, sc in (stage2_scores or {}).items():
        cut[k] = with_cut(sc)
    return {**cut,
            "b_vs_a": {"auc": diff, "pr_auc": diff, "top20_capture": diff, "late_caught_diff": 3},
            "integrity": {"stage1": {"evaluation_period": "fixture", "data_cutoff": "fixture",
                                     "outcome_definition": "paid more than 3 days after due", "model_version": "fixture",
                                     "population": "fixture", "method": "fixture", "limitations": ["fixture"]}}}


FIXTURE_SCORES = (np.linspace(0.0, 0.99, 100), "5 (fixture)")   # cut-offs 0.792 / 0.495


def build_fixture(with_metrics=True):
    from app import precompute as PC
    a = make_a()
    b = make_stage1_bundle(a)
    files = PC.build({"a": a}, {"stage1": b}, {"stage1": fixture_fairness()},
                     fixture_metrics() if with_metrics else None, hashes={"stage1": "0" * 64},
                     run_date=dt.date(2026, 11, 28), stage1_scores=FIXTURE_SCORES)
    return files, b


def write_app_fixture(app_data_dir, model_dir):
    """Write fixture APP_DATA_DIR and MODEL_DIR folders (for AppTest)."""
    from app import precompute as PC
    files, b = build_fixture()
    files.pop("_report")
    PC.write(files, app_data_dir)
    Path(model_dir).mkdir(parents=True, exist_ok=True)
    joblib.dump(b, Path(model_dir) / "stage1_logistic.joblib")
    return Path(app_data_dir), Path(model_dir)

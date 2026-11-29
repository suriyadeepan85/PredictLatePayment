"""Synthetic Stage 2 fixtures (specs/app.md 4.10, step 3a). No raw data, no notebook models.

- make_b():                 a small frame in the shape of `load_b` output (generic IDs only):
                            4 customers, 160 invoices in 2012 to 2013, about a quarter disputed
- fixture_notes(b, tmp):    the "pinned" notes for the fixture, made exactly as precompute
                            regenerates them (seed 42, 70% noted, masked), written as
                            `<tmp>/notes_masked.csv`; returns (path, sha256, rules)
- make_stage2_bundles(b, masked): Model A and Model B logistic bundles in the real shape, fitted
                            transformers with fixed coefficients (FIXED_COEF_B)
- build_stage2_fixture(tmp): precompute `build(stage=2)` on the fixture frames
"""
import datetime as dt
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.load import CUT_B
from src.model import predict as P
from src.model import train as T

ROOT = Path(__file__).resolve().parents[2]
INTERCEPT_B = -0.4
FIXED_COEF_B = {"log_amount": 0.2, "paperless": -0.3, "hist_n_paid": -0.1, "hist_late_share": 1.0,
                "hist_avg_days_late": 0.3, "hist_days_since_last_late": -0.2, "hist_std_days_late": 0.1,
                "hist_last_late": 0.5,
                "has_invoice_note": 0.2, "s1_open_dispute": 1.5, "s2_po_or_contact": 0.4, "s3_promise": -0.6,
                "s3_days_promise_vs_due": 0.05, "s4_escalation": 0.7, "s5_contacts_30d": 0.1, "s6_tone": -0.3,
                "s7_open_claim": 0.3}
MISSING_COEF_B = 0.25
CAT_COEF_B = {("country_code", "391"): -0.2, ("country_code", "406"): 0.3,
              ("hist_group", "none"): 0.4, ("hist_group", "enough"): -0.2}
CUSTOMERS = ["1001-AAAAA", "1002-BBBBB", "1003-CCCCC", "1004-DDDDD"]


def make_b(seed=11):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2012-01-02")
    rows = []
    for i in range(160):
        cust = CUSTOMERS[i % len(CUSTOMERS)]
        inv = start + pd.Timedelta(days=int(i * 700 / 160))
        due = inv + pd.Timedelta(days=30)
        disputed = int(rng.random() < 0.25)
        # about a third paid before the Stage 2 date (left out by D-103), the rest after
        if rng.random() < 0.33 and not disputed:
            clear = inv + pd.Timedelta(days=int(rng.integers(1, 19)))
        else:
            clear = due + pd.Timedelta(days=int(rng.integers(-8, 25)) + (10 if disputed else 0))
        rows.append({"invoice_id": f"{5000000000 + i * 7919:010d}", "customer_id": cust,
                     "invoice_date": inv, "due_date": due, "clear_date": clear,
                     "amount": float(round(rng.uniform(20, 120), 2)),
                     "country_code": ["391", "406", "770", "818"][i % 4 if i % 5 else (i + 1) % 4],
                     "paperless": int(rng.random() < 0.5), "disputed": disputed})
    b = pd.DataFrame(rows)
    for c in ("invoice_date", "due_date", "clear_date"):
        b[c] = b[c].astype("datetime64[us]")
    b["terms_days"] = (b["due_date"] - b["invoice_date"]).dt.days
    b["stage2_date"] = b["due_date"] - pd.Timedelta(days=10)
    b["days_late"] = (b["clear_date"] - b["due_date"]).dt.days
    b["late"] = (b["days_late"] > 3).astype(float)
    b["set"] = np.where(b["invoice_date"] < CUT_B, "train", "test")
    return b


def rules():
    from src.data.masking import load_rules
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Using the public demo salt")
        return load_rules(str(ROOT / "config" / "masking.yaml"))


def pinned_masked(b, cfg=None):
    from app import precompute as PC
    masked, _ = PC.regenerate_pinned_notes(b, cfg or rules())
    return masked


def write_notes_csv(masked, folder):
    """Write masked notes the way the committed file is stored (text columns, dates YYYY-MM-DD)."""
    from app import precompute as PC
    path = Path(folder) / "notes_masked.csv"
    PC._as_text(masked).to_csv(path, index=False)
    return path, P.file_sha256(path)


def fixture_notes(b, folder):
    cfg = rules()
    path, sha = write_notes_csv(pinned_masked(b, cfg), folder)
    return path, sha, cfg


def _coef_for(name, categorical):
    kind, _, rest = name.partition("__")
    if kind == "num":
        if rest.startswith("missingindicator_"):
            return MISSING_COEF_B
        return FIXED_COEF_B[rest]
    for (col, val), c in CAT_COEF_B.items():
        if rest == f"{col}_{val}":
            return c
    return 0.0


def _fixed_bundle(frame, numeric, categorical):
    pipe = T.make_lr(numeric, categorical)
    pipe.fit(frame[numeric + categorical], frame["late"].astype(int))
    names = pipe.named_steps["pre"].get_feature_names_out()
    lr = pipe.named_steps["model"]
    lr.coef_ = np.array([[_coef_for(n, categorical) for n in names]])
    lr.intercept_ = np.array([INTERCEPT_B])
    return {"model": pipe, "numeric": list(numeric), "categorical": list(categorical)}


def make_stage2_bundles(b, masked):
    """Model A and Model B bundles, transformers fitted on the fixture's training population."""
    from app import precompute as PC
    frame = PC.stage2_training_frame(b, masked)
    tr = frame[frame["set"] == "train"]
    inputs = T.ibm_inputs()
    return {k: _fixed_bundle(tr, *inputs[k]) for k in ("model_a", "model_b")}


def logistic_by_hand(bundle, frame):
    """Probability from the logistic formula on the bundle's transformed inputs (A7-style check)."""
    pre, lr = bundle["model"].named_steps["pre"], bundle["model"].named_steps["model"]
    X = pre.transform(frame[list(bundle["numeric"]) + list(bundle["categorical"])])
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X, float)
    z = X @ lr.coef_[0] + lr.intercept_[0]
    return 1 / (1 + np.exp(-z))


STAGE2_SCORES = {"model_a": np.linspace(0.1, 0.9, 50), "model_b": np.linspace(0.0, 0.98, 50)}


def stage2_inputs(folder, b=None, masked_override=None, notes_path=None):
    """Everything `build(stage=2)` needs, from fixtures. `masked_override` replaces the notes file
    content (e.g. one changed row); `notes_path` overrides the recorded path."""
    from fixtures.stage1 import fixture_fairness, make_a, make_stage1_bundle
    b = make_b() if b is None else b
    cfg = rules()
    masked = pinned_masked(b, cfg)
    path, sha = write_notes_csv(masked if masked_override is None else masked_override, folder)
    committed = P.load_notes(path, sha)
    a = make_a()
    bundles = {"stage1": make_stage1_bundle(a), **make_stage2_bundles(b, masked)}
    fairness = {"stage1": fixture_fairness(),
                "model_a": fixture_fairness("model_a_logistic", ("country_code", "hist_group")),
                "model_b": fixture_fairness("model_b_logistic", ("country_code", "hist_group"))}
    notes = {"masked": committed, "sha256": sha, "path": str(notes_path or path), "rules": cfg}
    return {"frames": {"a": a, "b": b}, "bundles": bundles, "fairness": fairness, "notes": notes}


def build_stage2_fixture(folder, **kw):
    from app import precompute as PC
    from fixtures.stage1 import FIXTURE_SCORES, fixture_metrics
    inp = stage2_inputs(folder, **kw)
    files = PC.build(inp["frames"], inp["bundles"], inp["fairness"], fixture_metrics(STAGE2_SCORES), inp["notes"],
                     hashes={"stage1": "0" * 64, "model_a": "1" * 64, "model_b": "2" * 64},
                     run_date=dt.date(2026, 11, 29), stage=2, stage1_scores=FIXTURE_SCORES,
                     stage2_scores=STAGE2_SCORES)
    return files, inp

"""One-time test-set evaluation (T-027; specs/agents/evaluator.md sections 3 to 5).

Scores the frozen, saved models once on their held-out test sets. Nothing here trains or tunes.
High cut-offs come from `models/validation_metrics.json` (validation folds), never from the test set.

Rules fixed before any test score was looked at (Evaluator, Nov 29, 2026):
- M1 passes when Stage 1 (the app's logistic model) has a higher test AUC AND a higher top-20% capture
  than the "late last time" baseline on the same invoices.
- M2 passes when Model B's test AUC is higher than Model A's on the same IBM test invoices AND the paired
  bootstrap 95% interval of the AUC difference (1,000 resamples, seed 42) lies above zero. A higher point
  estimate whose interval includes zero is reported as "not shown" and does not pass.
- M3 (leakage alarm, contract section 6 rule 7) passes when Model B's test AUC is below 0.95 and Model B
  does not beat the ceiling model (Disputed flag given directly) on AUC.
- M4 (D-102, which replaced D-022) passes when no group of an app model (Stage 1 logistic: business_code
  and history group; Model B: country_code and history group) is REVIEW. Invoices are flagged at the saved
  validation high cut-off (score >= cut-off). The literal "top 20% of the scored invoices" view is also
  reported, for information.
- M5 passes when a second, independent scoring run (bundles reloaded, populations rebuilt) gives identical
  metrics.
"""
import hashlib

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.model import train as T

LEAKAGE_AUC = 0.95
STAGE1_FAIRNESS_GROUPS = ("business_code", "hist_group")
STAGE2_FAIRNESS_GROUPS = ("country_code", "hist_group")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---- pure helpers ----

def split_metrics(y, score, cutoff, label, model_version, share=0.2):
    """One model's entry, same keys as validation_metrics.json plus `split` and `model_version`.
    `cutoff` is the saved validation high cut-off (None for the baseline, which has none)."""
    y = np.asarray(y, float); s = np.asarray(score, float)
    top = T.top_share_counts(y, s, share)
    if cutoff is None:
        pr = {"precision": None, "recall": None, "flagged": None, "late_flagged": None}
    else:
        pr = T.precision_recall_at(y, s, cutoff)
    return {"fold": label, "split": "test", "invoices": int(len(y)), "late": T._count(y.sum()),
            "auc": T._num(roc_auc_score(y, s)), "pr_auc": T._num(average_precision_score(y, s)),
            "high_cutoff": None if cutoff is None else round(float(cutoff), 6),
            "precision_high": T._num(pr["precision"]) if pr["precision"] is not None else None,
            "recall_high": T._num(pr["recall"]) if pr["recall"] is not None else None,
            "high_counts": {"flagged": pr["flagged"], "late_flagged": pr["late_flagged"]},
            "top20": {**top, "capture": T._num(top["capture"])},
            "mean_predicted": T._num(s.mean()), "actual_late_rate": T._num(y.mean()),
            "calibration": [{**g, "mean_predicted": T._num(g["mean_predicted"]), "actual_rate": T._num(g["actual_rate"])}
                            for g in T.calibration_groups(y, s)],
            "model_version": dict(model_version)}


def rates_at_cutoff(df, score_col, group_col, cutoff):
    """Like train.group_rates, but an invoice is flagged when its score >= a fixed cut-off
    (the saved validation cut-off), so the test set never sets the flag line."""
    f = df[score_col] >= cutoff
    y = df["late"] == 1

    def agg(idx):
        fy, yy = f.loc[idx], y.loc[idx]
        return pd.Series({"invoices": len(idx), "late_rate": yy.mean(), "flag_rate": fy.mean(),
                          "false_alarm_rate": (fy & ~yy).sum() / max((~yy).sum(), 1),
                          "miss_rate": (~fy & yy).sum() / max(yy.sum(), 1)})
    overall = agg(df.index).rename("ALL")
    out = pd.DataFrame({k: agg(g.index) for k, g in df.groupby(group_col, observed=True)}).T
    out.loc["ALL"] = overall
    out["false_alarm_ratio"] = out["false_alarm_rate"] / overall["false_alarm_rate"] if overall["false_alarm_rate"] else np.nan
    return out


def ceiling_recovery(a, b, ceiling):
    """Share of the ceiling's gain over Model A that Model B recovers: (B - A) / (ceiling - A).
    None when the ceiling does not beat Model A (no gain to recover)."""
    gain = ceiling - a
    if not np.isfinite(gain) or gain <= 0:
        return None
    return (b - a) / gain


def m2_status(diff, ci_low, ci_high):
    """'pass' (higher and the interval lies above zero), 'not shown' (higher, interval includes zero), 'fail'."""
    if diff > 0 and ci_low > 0:
        return "pass"
    if diff > 0:
        return "not shown"
    return "fail"


def leakage_alarm(auc_b, auc_ceiling, limit=LEAKAGE_AUC):
    """True when Model B looks too good: AUC at or above `limit`, or above the ceiling model."""
    return bool(auc_b >= limit or auc_b > auc_ceiling)


def any_review(fairness_tables):
    """Groups that fail D-102 across {group type: table from train.fairness_check}, as 'type value' strings."""
    return [f"{gt} {k}" for gt, t in fairness_tables.items() for k, r in t.iterrows()
            if k != "ALL" and r["check"] == "REVIEW"]


def strip_versions(m):
    """Metrics without model_version blocks, for comparing two runs."""
    if isinstance(m, dict):
        return {k: strip_versions(v) for k, v in m.items() if k != "model_version"}
    if isinstance(m, list):
        return [strip_versions(v) for v in m]
    return m


# ---- populations and scoring (reads files; used by notebook 08) ----

def build_populations(root, notes_path, notes_sha256):
    """Test populations exactly as docs/data_contract.md says. Returns dict with:
    a_test (invoice set, set == "test"), b_test (IBM Stage 2 population, test period, D-103),
    fills (training late rates for the "late last time" baseline, as train.fit_predict computes them)."""
    from src.data.load import load_a, load_b, CUT_A, CUT_B
    from src.model.predict import load_notes, note_features, customer_key
    a = T.stage1_frame(load_a(f"{root}/data/raw/customer_invoices.csv"))
    a_train = T.known_by(a[a["set"] == "train"], CUT_A)
    a_test = a[a["set"] == "test"].copy()
    b = load_b(f"{root}/data/raw/ibm_ar.csv")
    notes = load_notes(notes_path, notes_sha256)
    rows = b[["invoice_id", "customer_id", "invoice_date", "due_date"]].copy()
    rows["customer_key"] = rows["customer_id"].map(customer_key)
    feats = note_features(rows, notes)
    feats.insert(0, "invoice_id", rows["invoice_id"].to_numpy())
    bf = T.ibm_frame(b, feats)
    b_train = T.known_by(T.stage2_population(bf[bf["set"] == "train"]), CUT_B)
    b_test = T.stage2_population(bf[bf["set"] == "test"]).copy()
    return {"a_test": a_test, "b_test": b_test, "a_train_n": len(a_train), "b_train_n": len(b_train),
            "fills": {"stage1": float(a_train["late"].mean()), "ibm": float(b_train["late"].mean())}}


def score_bundle(bundle, df):
    """Probabilities from a saved bundle (logistic Pipeline or XGBoost with stored categories)."""
    num, cat = list(bundle["numeric"]), list(bundle["categorical"])
    if "categories" in bundle:
        X = T.xgb_matrix(df, num, cat, bundle["categories"])
    else:
        X = df[num + cat]
    return bundle["model"].predict_proba(X)[:, 1]

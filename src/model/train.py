"""Stage 1 training and validation (specs/agents/ml_engineer.md, specs/features.md).

Only the training period is used here. The test set is scored once, by the Evaluator.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from src.features.history import build_history

SEED = 42
NUMERIC_STAGE1 = ["log_amount", "terms_days", "hist_n_paid", "hist_late_share", "hist_avg_days_late",
                  "hist_days_since_last_late", "hist_std_days_late", "hist_last_late"]
CATEGORICAL_STAGE1 = ["payment_terms", "business_code", "hist_group"]
# Chosen on folds 1-4 of the rolling validation (Nov 27): depth 3 to 6 all within 0.01 AUC; this one was best.
XGB_PARAMS = dict(n_estimators=400, learning_rate=0.05, max_depth=5, subsample=0.8,
                  colsample_bytree=0.8, min_child_weight=20, reg_lambda=5, tree_method="hist",
                  random_state=SEED, n_jobs=4, eval_metric="aucpr")


def stage1_frame(a):
    """Add Stage 1 features (specs/features.md section 3) to the output of load_a."""
    df = a.copy()
    df["log_amount"] = np.log1p(df["amount"])
    return df.join(build_history(df, asof_col="invoice_date"))


def known_by(df, cutoff):
    """Rows whose outcome was known before the cut-off (paid before it). Used for training only."""
    return df[df["clear_date"] < cutoff]


def top_share_capture(y, score, share=0.2):
    """Share of all late invoices that fall in the top `share` of scores. Ties at the cut-off are
    shared in proportion (the expected value under random tie-breaking), so row order never matters."""
    y = np.asarray(y, float); s = np.asarray(score, float)
    k = share * len(y)
    thr = np.sort(s)[::-1][int(np.ceil(k)) - 1]
    above = s > thr; tied = s == thr
    take = (k - above.sum()) / max(tied.sum(), 1)
    return (y[above].sum() + take * y[tied].sum()) / max(y.sum(), 1)


def metrics(y, score):
    y = np.asarray(y, float); score = np.asarray(score, float)
    return {"auc": roc_auc_score(y, score), "pr_auc": average_precision_score(y, score),
            "top20_capture": top_share_capture(y, score),
            "brier": float(np.mean((score - y) ** 2)), "mean_pred": float(score.mean()), "actual_rate": float(y.mean())}


def baseline_score(df, fill):
    """'Late last time' rule. Customers with no history get the training late rate."""
    return df["hist_last_late"].fillna(fill).to_numpy()


def make_lr(numeric=NUMERIC_STAGE1, categorical=CATEGORICAL_STAGE1):
    pre = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                          ("scale", StandardScaler())]), numeric),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), categorical),
    ])
    # No class weighting: weighting inflated probabilities about 2x (review R-03), and cash at risk needs real probabilities.
    return Pipeline([("pre", pre), ("model", LogisticRegression(max_iter=2000, C=1.0))])


def xgb_matrix(df, numeric=NUMERIC_STAGE1, categorical=CATEGORICAL_STAGE1, categories=None):
    X = df[numeric + categorical].copy()
    for c in categorical:
        cats = categories[c] if categories else sorted(X[c].astype(str).unique())
        X[c] = pd.Categorical(X[c].astype(str), categories=cats)
    return X


def make_xgb(y):
    # No scale_pos_weight, for calibrated probabilities (review R-03).
    return XGBClassifier(**XGB_PARAMS, enable_categorical=True)


def fit_predict(kind, tr, va, numeric=NUMERIC_STAGE1, categorical=CATEGORICAL_STAGE1):
    """Fit one model on tr and score va. Returns (model, scores, extra)."""
    y = tr["late"].to_numpy(int)
    if kind == "baseline":
        fill = y.mean()
        return None, baseline_score(va, fill), {"fill": fill}
    if kind == "logistic":
        m = make_lr(numeric, categorical).fit(tr[numeric + categorical], y)
        return m, m.predict_proba(va[numeric + categorical])[:, 1], {}
    if kind == "xgboost":
        cats = {c: sorted(tr[c].astype(str).unique()) for c in categorical}
        m = make_xgb(y).fit(xgb_matrix(tr, numeric, categorical, cats), y)
        return m, m.predict_proba(xgb_matrix(va, numeric, categorical, cats))[:, 1], {"categories": cats}
    raise ValueError(kind)


def rolling_validation(train_df, n_splits=5, kinds=("baseline", "logistic", "xgboost"),
                       numeric=NUMERIC_STAGE1, categorical=CATEGORICAL_STAGE1, label=None):
    """TimeSeriesSplit inside the training period. Each fold trains only on invoices paid
    before the fold's first validation invoice date."""
    d = train_df.sort_values("invoice_date").reset_index(drop=True)
    rows, preds = [], []
    for k, (tr_i, va_i) in enumerate(TimeSeriesSplit(n_splits=n_splits).split(d), start=1):
        va = d.iloc[va_i]
        cut = va["invoice_date"].min()
        tr = known_by(d.iloc[tr_i], cut)
        for kind in kinds:
            _, s, _ = fit_predict(kind, tr, va, numeric, categorical)
            rows.append({"fold": k, "model": kind, "inputs": label, "train_n": len(tr), "valid_n": len(va),
                         "valid_from": cut.date(), **metrics(va["late"], s)})
            if k == n_splits:
                preds.append(pd.Series(s, index=va.index, name=f"{label}_{kind}" if label else kind))
    last_valid = d.iloc[va_i].join(pd.concat(preds, axis=1))
    return pd.DataFrame(rows), last_valid


def group_rates(df, score_col, group_col, flag_share=0.2):
    """Flag the top `flag_share` by score; report rates by group (input to the D-102 check)."""
    f = df[score_col].rank(method="first", ascending=False) <= flag_share * len(df)   # exactly the top share
    y = df["late"] == 1
    def agg(g):
        fy, yy = f.loc[g.index], y.loc[g.index]
        return pd.Series({"invoices": len(g), "late_rate": yy.mean(), "flag_rate": fy.mean(),
                          "false_alarm_rate": (fy & ~yy).sum() / max((~yy).sum(), 1),
                          "miss_rate": (~fy & yy).sum() / max(yy.sum(), 1)})
    overall = agg(df).rename("ALL")
    out = df.groupby(group_col).apply(agg)
    out.loc["ALL"] = overall
    out["false_alarm_ratio"] = out["false_alarm_rate"] / overall["false_alarm_rate"]
    return out


FAIRNESS_RULE = "D-102"
FAIRNESS_LIMIT = 1.25


def fairness_check(rates):
    """D-102: a group is REVIEW if its false-alarm rate is above 1.25 times the overall rate
    AND its flag rate is above 1.25 times its own real late rate. `rates` comes from group_rates."""
    out = rates.copy()
    out["flag_vs_own_late"] = out["flag_rate"] / out["late_rate"]
    fail = (out["false_alarm_ratio"] > FAIRNESS_LIMIT) & (out["flag_vs_own_late"] > FAIRNESS_LIMIT)
    out["check"] = np.where(fail, "REVIEW", "ok")
    return out


def fairness_table(df, score_col, group_col, flag_share=0.2):
    """group_rates followed by the D-102 check."""
    return fairness_check(group_rates(df, score_col, group_col, flag_share))


def fairness_report(tables, model, fold, flag_share=0.2):
    """JSON-ready record of D-102 tables: {group type: DataFrame from fairness_table}, for the app."""
    def num(v):
        v = float(v)
        return round(v, 4) if np.isfinite(v) else None
    cols = ["late_rate", "flag_rate", "false_alarm_rate", "miss_rate", "false_alarm_ratio", "flag_vs_own_late"]
    groups = {}
    for group_type, t in tables.items():
        groups[group_type] = {str(k): {"invoices": int(r["invoices"]), **{c: num(r[c]) for c in cols},
                                       "check": str(r["check"])} for k, r in t.iterrows()}
    return {"rule": FAIRNESS_RULE, "model": model, "fold": fold, "flag_share": flag_share,
            "limits": {"false_alarm_ratio": FAIRNESS_LIMIT, "flag_vs_own_late": FAIRNESS_LIMIT}, "groups": groups}


# ---- Dataset B (IBM): Model A, Model B (Stage 2), ceiling (D-064, D-071, D-073; specs/features.md) ----
HIST_NUMERIC = ["hist_n_paid", "hist_late_share", "hist_avg_days_late", "hist_days_since_last_late",
                "hist_std_days_late", "hist_last_late"]
IBM_INPUTS = {
    "model_a": (["log_amount", "paperless"] + HIST_NUMERIC, ["country_code", "hist_group"]),
}


def ibm_inputs():
    from src.features.notes import SIGNAL_NUMERIC, SIGNAL_CATEGORICAL
    num_a, cat_a = IBM_INPUTS["model_a"]
    return {"model_a": (num_a, cat_a),
            "model_b": (num_a + SIGNAL_NUMERIC, cat_a + SIGNAL_CATEGORICAL),
            "ceiling": (num_a + ["disputed"], cat_a)}


def ibm_frame(b, note_features):
    """IBM invoices with Stage 1-style inputs (history frozen at the invoice date) plus note signals."""
    df = b.copy()
    df["log_amount"] = np.log1p(df["amount"])
    df = df.join(build_history(df, asof_col="invoice_date"))
    return df.merge(note_features, on="invoice_id", how="left")


def stage2_population(df):
    """Invoices still unpaid on their Stage 2 date (D-103)."""
    return df[df["clear_date"] > df["stage2_date"]]


# ---- Evidence metrics (specs/app.md 2.2, step 2a). Pure helpers on (y, score) arrays; validation folds only ----
CALIBRATION_EDGES = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)


def _num(v, nd=4):
    v = float(v)
    return round(v, nd) if np.isfinite(v) else None


def _count(v):
    """Integer when the value is a whole number (no ties at the cut-off), else rounded to 2 places."""
    v = float(v)
    return int(round(v)) if abs(v - round(v)) < 1e-9 else round(v, 2)


def high_cutoff(score, share=0.2):
    """D-105 default high cut-off: the (1 - share) quantile of the fold's scores (same as precompute)."""
    return float(np.quantile(np.asarray(score, float), 1 - share))


def precision_recall_at(y, score, cutoff):
    """Invoices with score >= cutoff are flagged. Precision = late share of the flagged;
    recall = share of all late invoices that are flagged. None when undefined."""
    y = np.asarray(y, float); s = np.asarray(score, float)
    f = s >= cutoff
    flagged, late_flagged, late = int(f.sum()), float(y[f].sum()), float(y.sum())
    return {"flagged": flagged, "late_flagged": _count(late_flagged),
            "precision": late_flagged / flagged if flagged else None,
            "recall": late_flagged / late if late else None}


def top_share_counts(y, score, share=0.2):
    """Counts behind top_share_capture: invoices in the top `share`, late invoices among them
    (tie-aware, as top_share_capture), all late invoices, and the capture."""
    y = np.asarray(y, float)
    cap = top_share_capture(y, score, share)
    late = float(y.sum())
    return {"flagged": _count(share * len(y)), "late_in_top20": _count(cap * late),
            "late_total": _count(late), "capture": float(cap)}


def calibration_groups(y, score, edges=CALIBRATION_EDGES):
    """Probability groups [lo, hi) (the last one includes hi): invoices, mean predicted, actual late rate.
    Empty groups are left out."""
    y = np.asarray(y, float); s = np.asarray(score, float)
    out = []
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        m = (s >= lo) & ((s <= hi) if i == len(edges) - 2 else (s < hi))
        if m.any():
            out.append({"group": f"{lo:.1f}-{hi:.1f}", "invoices": int(m.sum()),
                        "mean_predicted": float(s[m].mean()), "actual_rate": float(y[m].mean())})
    return out


EVIDENCE_METRICS = {"auc": roc_auc_score, "pr_auc": average_precision_score, "top20_capture": top_share_capture}


def paired_bootstrap(y, score_a, score_b, metrics=None, resamples=1000, seed=SEED, level=0.95):
    """B minus A on the same invoices. Each resample draws invoices with replacement (fixed seed) and
    scores both models on the same draw; the interval is the percentile interval of the differences.
    Draws with only one class are redrawn. Returns {metric: {a, b, diff, diff_pp, ci_low, ci_high, resamples}}."""
    metrics = metrics or EVIDENCE_METRICS
    y = np.asarray(y, float); a = np.asarray(score_a, float); b = np.asarray(score_b, float)
    rng = np.random.default_rng(seed)
    n = len(y)
    diffs = {k: [] for k in metrics}
    done = 0
    while done < resamples:
        i = rng.integers(0, n, n)
        yi = y[i]
        if yi.min() == yi.max():
            continue
        for k, f in metrics.items():
            diffs[k].append(f(yi, b[i]) - f(yi, a[i]))
        done += 1
    q = ((1 - level) / 2 * 100, (1 + level) / 2 * 100)
    out = {}
    for k, f in metrics.items():
        va, vb = float(f(y, a)), float(f(y, b))
        lo, hi = np.percentile(diffs[k], q)
        out[k] = {"a": va, "b": vb, "diff": vb - va, "diff_pp": (vb - va) * 100,
                  "ci_low": float(lo), "ci_high": float(hi), "resamples": resamples}
    return out


def evidence_metrics(y, score, fold, card_validation, share=0.2):
    """One model's entry in validation_metrics.json (specs/app.md 2.2), from its last-fold scores."""
    y = np.asarray(y, float); s = np.asarray(score, float)
    cut = high_cutoff(s, share)
    pr = precision_recall_at(y, s, cut)
    top = top_share_counts(y, s, share)
    return {"fold": fold, "invoices": int(len(y)), "late": _count(y.sum()),
            "auc": _num(roc_auc_score(y, s)), "pr_auc": _num(average_precision_score(y, s)),
            "high_cutoff": round(cut, 6), "precision_high": _num(pr["precision"]), "recall_high": _num(pr["recall"]),
            "high_counts": {"flagged": pr["flagged"], "late_flagged": pr["late_flagged"]},
            "top20": {**top, "capture": _num(top["capture"])},
            "mean_predicted": _num(s.mean()), "actual_late_rate": _num(y.mean()),
            "calibration": [{**g, "mean_predicted": _num(g["mean_predicted"]), "actual_rate": _num(g["actual_rate"])}
                            for g in calibration_groups(y, s)],
            "card_validation": dict(card_validation)}


def b_vs_a(y, score_a, score_b, resamples=1000, seed=SEED, share=0.2):
    """The b_vs_a block of validation_metrics.json: bootstrap differences plus late_caught_diff
    (late invoices in the top `share`, B minus A, on the same invoices)."""
    boot = paired_bootstrap(y, score_a, score_b, resamples=resamples, seed=seed)
    out = {k: {kk: (_num(vv, 6) if kk != "resamples" else vv) for kk, vv in v.items()} for k, v in boot.items()}
    for k in out:
        out[k]["includes_zero"] = bool(out[k]["ci_low"] <= 0 <= out[k]["ci_high"])
    la = top_share_counts(y, score_a, share)["late_in_top20"]
    lb = top_share_counts(y, score_b, share)["late_in_top20"]
    out["late_caught_diff"] = _count(lb - la)
    out["late_caught"] = {"a": la, "b": lb}
    out["seed"] = seed
    return out


def merge_json(path, update):
    """Read a JSON file if it exists, replace the given top-level keys (`integrity` is merged per stage),
    write it back. Lets notebooks 06 and 07 each write their own part of validation_metrics.json."""
    import json, os
    cur = json.load(open(path)) if os.path.exists(path) else {}
    for k, v in update.items():
        if isinstance(v, dict) and isinstance(cur.get(k), dict) and k == "integrity":
            cur[k] = {**cur[k], **v}
        else:
            cur[k] = v
    with open(path, "w") as f:
        json.dump(cur, f, indent=2)
    return cur

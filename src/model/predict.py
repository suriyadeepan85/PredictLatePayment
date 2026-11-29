"""In-app scoring (specs/app.md sections 4.2, 5; D-119, D-120, D-122).

`score(...)` is the single scoring entry point for the app. Today it calls the in-app logistic
bundle; it is the hook for a SageMaker endpoint later (no visible switch until one exists, D-120).
Screens get probabilities and reasons only from `score(...)`.

Reasons (specs/app.md 3.4): the positive terms of the logistic model, coefficient x transformed
value, summed per model input (a numeric input and its missing-value indicator count as one),
largest first, up to 5, mapped to words by `app/reason_words.yaml`.
"""
import functools
import hashlib
import math
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORDS_PATH = ROOT / "app" / "reason_words.yaml"
MODELS = {"stage1": "stage1_logistic", "model_a": "model_a_logistic", "model_b": "model_b_logistic"}
GROUPS = ("Payment history", "This invoice", "Notes")
MAX_REASONS = 5


def model_dir():
    return Path(os.environ.get("MODEL_DIR", ROOT / "models"))


def load_bundle(path) -> dict:
    """Read a model bundle `{"model", "numeric", "categorical", ...}` written by notebooks 06 and 07."""
    b = joblib.load(path)
    if not isinstance(b, dict) or not {"model", "numeric", "categorical"} <= set(b):
        raise ValueError(f"{path}: not a model bundle (needs model, numeric, categorical)")
    return b


@functools.lru_cache(maxsize=None)
def _cached_bundle(path_str):
    return load_bundle(path_str)


@functools.lru_cache(maxsize=None)
def load_words(path=str(WORDS_PATH)) -> dict:
    with open(path) as f:
        words = yaml.safe_load(f)
    for name, entry in words["features"].items():
        if entry.get("group") not in GROUPS:
            raise ValueError(f"reason_words: {name} has group {entry.get('group')!r}, not one of {GROUPS}")
    return words


def clear_cache():
    _cached_bundle.cache_clear()
    load_words.cache_clear()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_notes(path, expected_sha256) -> pd.DataFrame:
    """Masked notes for Stage 2 (specs/app.md 4.7). Refuses any raw-notes path, any file not named
    notes_masked.csv, and any file whose SHA-256 differs from the manifest."""
    p = str(path)
    if "notes_raw" in p:
        raise ValueError("Refused: raw notes path (only notes_masked.csv may be read)")
    if not p.endswith("notes_masked.csv"):
        raise ValueError("Refused: notes are read only from a file named notes_masked.csv")
    if file_sha256(p) != expected_sha256:
        raise ValueError("Refused: notes file SHA-256 differs from manifest.json")
    return pd.read_csv(p, dtype=str)


# ---- logistic internals ----

def _parts(bundle):
    pipe = bundle["model"]
    return pipe.named_steps["pre"], pipe.named_steps["model"]


def _source_of(out_name, numeric, categorical):
    """Model input that a transformed column comes from: 'num__x', 'num__missingindicator_x', 'cat__x_VALUE'."""
    kind, _, rest = out_name.partition("__")
    if kind == "num":
        return rest[len("missingindicator_"):] if rest.startswith("missingindicator_") else rest
    matches = [c for c in categorical if rest.startswith(c + "_")]
    if not matches:
        raise ValueError(f"cannot map transformed column {out_name!r} to a model input")
    return max(matches, key=len)


def contributions(bundle, rows) -> pd.DataFrame:
    """Per-invoice logistic terms (coefficient x transformed value), summed per model input.
    Index as `rows`, one column per model input. The intercept is not included."""
    pre, lr = _parts(bundle)
    cols = list(bundle["numeric"]) + list(bundle["categorical"])
    X = pre.transform(rows[cols])
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X, float)
    terms = X * lr.coef_[0]
    names = pre.get_feature_names_out()
    src = [_source_of(n, bundle["numeric"], bundle["categorical"]) for n in names]
    out = pd.DataFrame(terms, index=rows.index, columns=names).T.groupby(np.array(src), sort=False).sum().T
    return out.reindex(columns=cols, fill_value=0.0)


def _is_missing(v):
    return v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NA or v is pd.NaT


def _template_values(row):
    """Row values plus derived, display-ready fields used by reason_words.yaml."""
    v = {k: (None if _is_missing(x) else x) for k, x in row.items()}
    n, share = v.get("hist_n_paid"), v.get("hist_late_share")
    if n is not None:
        v["hist_n_paid"] = int(n)
    if n is not None and share is not None:
        v["hist_n_late"] = int(round(float(share) * int(n)))
    avg = v.get("hist_avg_days_late")
    if avg is not None:
        d = int(round(float(avg)))
        v["avg_days_text"] = ("on the due date on average" if d == 0 else
                              f"{abs(d)} day{'s' if abs(d) != 1 else ''} {'after' if d > 0 else 'before'} the due date on average")
    amt = v.get("amount")
    if amt is not None:
        cur = v.get("currency")
        v["amount_text"] = f"{float(amt):,.2f}" + (f" {cur}" if cur else "")
    for k in ("hist_days_since_last_late", "hist_std_days_late", "terms_days"):
        if v.get(k) is not None:
            v[k] = int(round(float(v[k])))
    return v


def _value_key(x):
    if isinstance(x, (float, np.floating)) and float(x).is_integer():
        return str(int(x))
    return str(x)


def reason_text(feature, row, words=None):
    """(group, text) for one model input on one invoice, from reason_words.yaml."""
    words = words or load_words()
    entry = words["features"].get(feature)
    if entry is None:
        return "This invoice", f"{feature}"
    vals = _template_values(row)
    raw = vals.get(feature)
    if raw is None and "text_missing" in entry:
        tmpl = entry["text_missing"]
    elif raw is not None and _value_key(raw) in (entry.get("values") or {}):
        tmpl = entry["values"][_value_key(raw)]
    else:
        tmpl = entry["text"]
    try:
        text = tmpl.format_map(vals)
    except (KeyError, ValueError, TypeError):
        text = entry.get("fallback", feature)
    return entry["group"], text


def reasons(bundle, rows, words=None, max_reasons=MAX_REASONS) -> list:
    """For each row (in order), a list of up to `max_reasons` dicts `{"group", "text", "feature",
    "contribution"}`: positive logistic terms only, largest first. Empty list if none is positive
    (the screen then shows "No other factor raised this estimate")."""
    words = words or load_words()
    contrib = contributions(bundle, rows)
    out = []
    for (idx, c), (_, row) in zip(contrib.iterrows(), rows.iterrows()):
        pos = c[c > 0].sort_values(ascending=False, kind="mergesort").head(max_reasons)
        items = []
        for feat, val in pos.items():
            group, text = reason_text(feat, row, words)
            items.append({"group": group, "text": text, "feature": feat, "contribution": round(float(val), 6)})
        out.append(items)
    return out


def _local_score(bundle, rows):
    cols = list(bundle["numeric"]) + list(bundle["categorical"])
    missing = [c for c in cols if c not in rows.columns]
    if missing:
        raise ValueError(f"rows lack model inputs: {missing}")
    return bundle["model"].predict_proba(rows[cols])[:, 1]


def score(model, rows, notes=None, *, bundle=None) -> pd.DataFrame:
    """Score invoices with an in-app model. The single scoring entry point (D-120).

    model: "stage1" (Stage 1 logistic), "model_a" (Stage 2 History only) or "model_b" (Stage 2
    History plus notes; Stage 2 build step 3a, not yet available).
    rows: DataFrame with `invoice_id` and the bundle's input columns (e.g. app/data/stage1_rows.parquet).
    bundle: optional preloaded bundle (tests); otherwise read from MODEL_DIR and cached.

    Returns one row per input row, same order and index: `invoice_id`, `probability` (float),
    `reasons` (list of {"group", "text", "feature", "contribution"}).
    """
    if model not in MODELS:
        raise ValueError(f"model must be one of {sorted(MODELS)}")
    if model == "model_b":
        # Hook for Stage 2 (specs/app.md step 3a): extract + aggregate on masked notes up to the
        # Stage 2 date, then score and return `signals` and `notes` as well.
        raise NotImplementedError("model_b scoring with live notes is Stage 2 build step 3a")
    if bundle is None:
        bundle = _cached_bundle(str(model_dir() / f"{MODELS[model]}.joblib"))
    if len(rows) == 0:
        return pd.DataFrame({"invoice_id": pd.Series(dtype=str), "probability": pd.Series(dtype=float),
                             "reasons": pd.Series(dtype=object)})
    # SageMaker hook (D-120): when an endpoint exists, the probability call goes here instead.
    prob = _local_score(bundle, rows)
    return pd.DataFrame({"invoice_id": rows["invoice_id"].astype(str).to_numpy(),
                         "probability": prob.astype(float),
                         "reasons": reasons(bundle, rows)}, index=rows.index)

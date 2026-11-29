"""In-app scoring (specs/app.md sections 4.2, 5; D-119, D-120, D-122).

`score(...)` is the single scoring entry point for the app. Today it calls the in-app logistic
bundle; it is the hook for a SageMaker endpoint later (no visible switch until one exists, D-120).
Screens get probabilities and reasons only from `score(...)`.

Reasons (specs/app.md 3.4): the positive terms of the logistic model, coefficient x transformed
value, summed per model input (a numeric input and its missing-value indicator count as one),
largest first, up to 5, mapped to words by `app/reason_words.yaml`.

Stage 2 (step 3a; D-117, D-120, D-125): `score("model_b", rows, notes)` reads the masked notes
(`load_notes`), runs the rules reader (`extract`, cached by file hash) and `aggregate` exactly as
notebook 07 did for training, so only notes dated on or before each invoice's Stage 2 date count.
Notes join to invoices on `invoiceNumber` and, for the customer-level signals, on `customer_key`
(a salted hash of the IBM customer number, used as a join key; see `customer_key`).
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
    _SIGNAL_CACHE.clear()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_notes_path(path):
    """Notes safety (specs/app.md 4.7): only a file named notes_masked.csv, never a raw-notes path."""
    p = str(path)
    if "notes_raw" in p:
        raise ValueError("Refused: raw notes path (only notes_masked.csv may be read)")
    if not p.endswith("notes_masked.csv"):
        raise ValueError("Refused: notes are read only from a file named notes_masked.csv")
    return p


def load_notes(path, expected_sha256) -> pd.DataFrame:
    """Masked notes for Stage 2 (specs/app.md 4.7). Refuses any raw-notes path, any file not named
    notes_masked.csv, and any file whose SHA-256 differs from the manifest. All columns are read as
    text; an empty `invoiceNumber` (customer-level note) becomes missing. The file's SHA-256 is kept
    in `df.attrs["sha256"]` (cache key for the note reader)."""
    p = check_notes_path(path)
    if file_sha256(p) != expected_sha256:
        raise ValueError("Refused: notes file SHA-256 differs from manifest.json")
    df = pd.read_csv(p, dtype=str)
    df.attrs["sha256"] = expected_sha256
    return df


CUSTOMER_KEY_SALT = "lpp-ibm-customer"


def customer_key(customer_number) -> str:
    """Salted hash used as a join key for an IBM customer number (16 hex characters). Lets
    `score("model_b")` link an invoice to its customer's notes without the customer number in an
    app file. Not secret, because the salt and the IBM customer numbers are public in this repo;
    never shown on screen (the screen shows the masked label)."""
    return hashlib.sha256(f"{CUSTOMER_KEY_SALT}|{customer_number}".encode()).hexdigest()[:16]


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
    for k in ("hist_days_since_last_late", "hist_std_days_late", "terms_days", "s3_days_promise_vs_due",
              "s5_contacts_30d"):
        if v.get(k) is not None:
            v[k] = int(round(float(v[k])))
    if v.get("s1_reason") is not None:
        v["s1_reason"] = REASON_DISPLAY.get(v["s1_reason"], v["s1_reason"])
    return v


REASON_DISPLAY = {"no_note": "no note on this invoice", "none": "not stated"}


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
    elif raw is None and entry.get("group") == "Notes":
        return entry["group"], f"{entry.get('fallback', feature)}: not available (no note to read)"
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


# ---- Stage 2 notes (model_b) ----

NOTE_SOURCE_LABEL = "Synthetic note, anchored to a real dispute event"
NOTE_COLUMNS = ["note_id", "note_date", "invoice_id", "scope", "author_role", "channel", "note_text", "source_label"]
STAGE2_DAYS_BEFORE_DUE = 10          # D-103; the same rule as src.features.notes.aggregate
YES_NO_SIGNALS = {"open_dispute": "s1_open_dispute", "missing_po_or_contact": "s2_po_or_contact",
                  "promise_to_pay": "s3_promise", "escalation": "s4_escalation", "open_claim": "s7_open_claim"}
TONE_WORDS = {-1.0: "negative", 0.0: "neutral", 1.0: "positive"}
_SIGNAL_CACHE = {}


def _notes_hash(notes):
    sha = notes.attrs.get("sha256")
    if sha:
        return sha
    return hashlib.sha256(pd.util.hash_pandas_object(notes, index=False).values.tobytes()).hexdigest()


def note_signals(notes) -> pd.DataFrame:
    """Rules-reader output, one row per note (`src.features.notes.extract`, reader="rules"),
    cached by the notes file's SHA-256."""
    from src.features.notes import extract
    key = _notes_hash(notes)
    if key not in _SIGNAL_CACHE:
        _SIGNAL_CACHE[key] = extract(notes, reader="rules")
    return _SIGNAL_CACHE[key]


def _keyed_notes(notes):
    """Copy of the notes with `customerID` replaced by `customer_key(customerID)`, cached by hash."""
    key = ("keyed", _notes_hash(notes))
    if key not in _SIGNAL_CACHE:
        n = notes.copy()
        n["customerID"] = n["customerID"].map(customer_key)
        n["note_ts"] = pd.to_datetime(n["note_date"])
        _SIGNAL_CACHE[key] = n
    return _SIGNAL_CACHE[key]


def note_features(rows, notes) -> pd.DataFrame:
    """Model B note inputs for `rows` (index as rows), built exactly as for training:
    `aggregate(notes, extract(notes), invoices)` with the invoice's customer given by `customer_key`.
    Only notes dated on or before each invoice's Stage 2 date (due date minus 10 days) count."""
    from src.features.notes import aggregate
    need = ["invoice_id", "customer_key", "invoice_date", "due_date"]
    missing = [c for c in need if c not in rows.columns]
    if missing:
        raise ValueError(f"model_b rows lack {missing} (use app/data/stage2_rows.parquet)")
    inv = pd.DataFrame({"invoice_id": rows["invoice_id"].astype(str).to_numpy(),
                        "customer_id": rows["customer_key"].astype(str).to_numpy(),
                        "invoice_date": pd.to_datetime(rows["invoice_date"]).to_numpy(),
                        "due_date": pd.to_datetime(rows["due_date"]).to_numpy()})
    feats = aggregate(_keyed_notes(notes).drop(columns=["note_ts"]), note_signals(notes), inv)
    feats.index = rows.index
    return feats.drop(columns=["invoice_id"])


def _yes_no(v):
    return "not available" if _is_missing(v) else ("yes" if float(v) >= 0.5 else "no")


def signals_for(f) -> dict:
    """Display signals for one invoice from its note inputs. Yes/no signals are "yes", "no" or
    "not available" (no note to read; missing is never "no"). Display only: the model input is unchanged."""
    out = {"has_invoice_note": "yes" if f.get("has_invoice_note") == 1.0 else "no"}
    out.update({name: _yes_no(f.get(col)) for name, col in YES_NO_SIGNALS.items()})
    r = f.get("s1_reason")
    out["dispute_reason"] = "not available" if r in (None, "no_note") or _is_missing(r) else REASON_DISPLAY.get(r, r)
    d = f.get("s3_days_promise_vs_due")
    out["promised_days_vs_due"] = "not available" if _is_missing(d) else str(int(round(float(d))))
    c = f.get("s5_contacts_30d")
    out["contacts_30d"] = "0" if _is_missing(c) else str(int(round(float(c))))
    t = f.get("s6_tone")
    out["tone"] = "not available" if _is_missing(t) else TONE_WORDS.get(float(t), "not available")
    return out


def notes_for(row, notes) -> list:
    """Masked notes behind one invoice's signals: its own notes and its customer's notes, dated on or
    before the Stage 2 date (due date minus 10 days), oldest first. `scope` is "this invoice",
    "another invoice" or "customer account". The customer number is not returned."""
    cut = pd.Timestamp(row["due_date"]) - pd.Timedelta(days=STAGE2_DAYS_BEFORE_DUE)
    key = str(row["customer_key"])
    inv_id = str(row["invoice_id"])
    n = _keyed_notes(notes)
    sel = n[((n["customerID"] == key) | (n["invoiceNumber"] == inv_id)) & (n["note_ts"] <= cut)]
    sel = sel.sort_values(["note_ts", "note_id"], kind="mergesort")
    out = []
    for r in sel.itertuples(index=False):
        linked = r.invoiceNumber if isinstance(r.invoiceNumber, str) and r.invoiceNumber else None
        out.append({"note_id": r.note_id, "note_date": r.note_ts.date().isoformat(),
                    "invoice_id": linked,
                    "scope": "this invoice" if linked == inv_id else ("another invoice" if linked else "customer account"),
                    "author_role": r.author_role, "channel": r.channel, "note_text": r.note_text,
                    "source_label": NOTE_SOURCE_LABEL})
    return out


def score(model, rows, notes=None, *, bundle=None) -> pd.DataFrame:
    """Score invoices with an in-app model. The single scoring entry point (D-120).

    model: "stage1" (Stage 1 logistic), "model_a" (Stage 2 History only) or "model_b" (Stage 2
    History plus notes, D-117).
    rows: DataFrame with `invoice_id` and the bundle's input columns (app/data/stage1_rows.parquet,
    or app/data/stage2_rows.parquet for model_a and model_b).
    notes: model_b only, the masked notes from `load_notes(...)` (required).
    bundle: optional preloaded bundle (tests); otherwise read from MODEL_DIR and cached.

    Returns one row per input row, same order and index: `invoice_id`, `probability` (float),
    `reasons` (list of {"group", "text", "feature", "contribution"}); for model_b also `signals`
    (dict, see `signals_for`) and `notes` (list of dicts, see `notes_for`).
    """
    if model not in MODELS:
        raise ValueError(f"model must be one of {sorted(MODELS)}")
    if model == "model_b" and notes is None:
        raise ValueError("model_b needs the masked notes: score('model_b', rows, notes=load_notes(...))")
    if bundle is None:
        bundle = _cached_bundle(str(model_dir() / f"{MODELS[model]}.joblib"))
    if len(rows) == 0:
        out = pd.DataFrame({"invoice_id": pd.Series(dtype=str), "probability": pd.Series(dtype=float),
                            "reasons": pd.Series(dtype=object)})
        if model == "model_b":
            out["signals"] = pd.Series(dtype=object)
            out["notes"] = pd.Series(dtype=object)
        return out
    X = rows
    if model == "model_b":
        feats = note_features(rows, notes)
        X = rows.drop(columns=[c for c in feats.columns if c in rows.columns]).join(feats)
    # SageMaker hook (D-120): when an endpoint exists, the probability call goes here instead.
    prob = _local_score(bundle, X)
    out = pd.DataFrame({"invoice_id": rows["invoice_id"].astype(str).to_numpy(),
                        "probability": prob.astype(float),
                        "reasons": reasons(bundle, X)}, index=rows.index)
    if model == "model_b":
        out["signals"] = [signals_for(f) for f in feats.to_dict("records")]
        out["notes"] = [notes_for(r, notes) for _, r in rows.iterrows()]
    return out

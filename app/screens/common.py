"""Shared loading and view logic for the screens (specs/app.md 2, 3.3 to 3.5).

Rules kept here (specs/agents/app_engineer.md section 3):
- probabilities and reasons come only from ``src.model.predict.score(...)``;
- fairness results are only read (the ``check`` field), never recomputed;
- no metric is computed; bands, exposure and totals are display arithmetic.
"""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import importlib
import json
import os
from pathlib import Path

import pandas as pd

from app import state as S

# ---------------------------------------------------------------- wording (verbatim from the spec)

APP_NAME = "Late Payment Risk"
SET1 = "the invoice set"
SET2 = "the IBM set"
STATUS_SCORING = "Scoring: live, in-app model"
STATUS_DRAFTS = "Drafts: template"
TAG_ACTUAL = "Actual (public data)"
TAG_SYNTHETIC = "Synthetic"
TAG_WHATIF = "What-if (hypothetical)"
TAG_CAD = "CAD converted"
MASKED_LINE = "All data is public or synthetic; customer names are masked."
# Contract section 6 rule 8 (review T-022 M1): shown in view above every Stage 2 result.
STAGE2_SYNTHETIC = ("Stage 2 figures use synthetic notes anchored to real dispute events; "
                    "the gain is an upper bound.")

LABELS = {"high": "Likely late", "medium": "Watch", "low": "Likely on time"}
BAND_ORDER = {"high": 0, "medium": 1, "low": 2}

ACTION_CHASE = "chase"
ACTION_REVIEW = "review: check before acting"
ACTION_MONITOR = "monitor"
MEANINGS = {
    ACTION_CHASE: "Consider a proactive payment reminder or customer follow-up",
    ACTION_REVIEW: "Investigate the invoice before deciding on a collection action",
    ACTION_MONITOR: "No immediate intervention is required",
}
REVIEW_REASONS = {
    "business_code": "this business unit is flagged far more often than it pays late",
    "hist_group": "this payment-history group is flagged far more often than it pays late",
    "country_code": "this country is flagged far more often than it pays late",
}
REVIEW_UNCHECKED = "this group could not be checked for fairness"
STAGE1_GROUPS = ["business_code", "hist_group"]

# ---------------------------------------------------------------- colour (T-026)
# The one place that holds colours. Colour carries meaning, never the only signal: the
# label or action text is always shown beside it.

COLOURS = {
    LABELS["high"]: "#DC2626",       # Likely late: red
    LABELS["medium"]: "#D97706",     # Watch: amber
    LABELS["low"]: "#16A34A",        # Likely on time: green
    ACTION_CHASE: "#2563EB",         # blue
    ACTION_REVIEW: "#7C3AED",        # purple
    ACTION_MONITOR: "#6B7280",       # grey
}
BAND_COLOURS = {b: COLOURS[LABELS[b]] for b in LABELS}


def cell_style(value) -> str:
    """CSS for a pandas Styler cell holding a label or an action; "" for any other value."""
    colour = COLOURS.get(str(value))
    return f"color: {colour}; font-weight: 600" if colour else ""


def style_labels_actions(styler, subset=None):
    """Colour the label and action text of a Styler (``subset`` limits the cells)."""
    return styler.map(cell_style, subset=subset) if subset is not None else styler.map(cell_style)


def coloured(text: str) -> str:
    """The text in its colour as an HTML span (for st.markdown(..., unsafe_allow_html=True)).
    Text without a colour is returned unchanged."""
    colour = COLOURS.get(str(text))
    if not colour:
        return str(text)
    return f'<span style="color:{colour};font-weight:600">{text}</span>'


def band_card_css() -> str:
    """CSS giving each summary band card (container key ``band_<band>``) a coloured left border."""
    rules = "".join(f".st-key-band_{b}{{border-left:6px solid {c};padding-left:0.75rem;}}"
                    for b, c in BAND_COLOURS.items())
    return f"<style>{rules}</style>"


EXPOSURE_COL = "Exposure (amount × probability)"
EXPOSURE_LINE = ("Exposure = amount (USD) × probability of late payment; "
                 "an expected amount, not a loss")
FAIRNESS_CAPTION = "Fairness checked at 20% flagged"
NO_OTHER_FACTOR = "No other factor raised this estimate"
DISPUTE_NA = "not available"

# Column names in stage1_rows.parquet, with accepted aliases (see the T-011
# handoff: to be reconciled with T-010's final shapes).
STAGE1_ALIASES = {
    "customer": ["customer_label", "masked_label", "customer"],
    "invoice_id": ["invoice_id"],
    "posting_date": ["posting_date", "invoice_date"],
    "due_date": ["due_date"],
    "amount": ["amount"],
    "currency": ["currency", "invoice_currency"],
    "business_code": ["business_code"],
    "hist_group": ["hist_group"],
    "invoice_count": ["invoice_count", "hist_n_paid"],
}


# ---------------------------------------------------------------- loading

class AppDataError(RuntimeError):
    """An app data file is missing or has the wrong shape."""


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _to_date(value) -> dt.date:
    return pd.Timestamp(value).date()


CAD_TO_USD_FALLBACK = 0.75     # A-009; used only with a visible warning (review T-022 m-R6)
WARN_NO_CURRENCY_COLUMN = ("stage1_rows.parquet has no currency column: every amount is shown as "
                           "USD, so CAD invoices may be misstated. Re-run precompute.")
WARN_NO_RATE = (f"thresholds.json has no cad_to_usd rate: CAD amounts use {CAD_TO_USD_FALLBACK} "
                "USD per CAD. Re-run precompute.")


def warn_missing_currency(n: int) -> str:
    return (f"{n:,} invoices have no currency in stage1_rows.parquet and are shown as USD, so "
            "they may be misstated. Re-run precompute.")


def canonical_stage1(rows: pd.DataFrame, warnings: list | None = None) -> pd.DataFrame:
    """Rename stage1_rows columns to the names the screens use. A missing currency is shown
    as USD only with a warning appended to ``warnings`` (review T-022 m-R6)."""
    warnings = warnings if warnings is not None else []
    out = pd.DataFrame(index=rows.index)
    for name, aliases in STAGE1_ALIASES.items():
        col = next((a for a in aliases if a in rows.columns), None)
        if col is None:
            if name == "currency":
                out[name] = "USD"
                warnings.append(WARN_NO_CURRENCY_COLUMN)
                continue
            raise AppDataError(f"stage1_rows.parquet has no column for '{name}' (tried {aliases})")
        out[name] = rows[col]
    out["invoice_id"] = out["invoice_id"].astype(str)
    out["posting_date"] = pd.to_datetime(out["posting_date"]).dt.date
    out["due_date"] = pd.to_datetime(out["due_date"]).dt.date
    blank = out["currency"].isna() | out["currency"].astype(str).str.strip().eq("")
    if blank.any():
        warnings.append(warn_missing_currency(int(blank.sum())))
        out.loc[blank, "currency"] = "USD"
    out["currency"] = out["currency"].astype(str).str.strip().str.upper()
    return out


@functools.lru_cache(maxsize=32)
def _file_sha256_cached(path: str, mtime_ns: int, size: int) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_sha256(path) -> str:
    """SHA-256 of a file, re-read only when its size or modification time changes; "" if absent."""
    p = Path(path)
    if not p.exists():
        return ""
    st_ = p.stat()
    return _file_sha256_cached(str(p.resolve()), st_.st_mtime_ns, st_.st_size)


def stage1_model_key(manifest: dict | None) -> str:
    """Cache key part for the Stage 1 bundle: the bundle file's SHA-256 if it is on disk,
    else the hash recorded in manifest.json, else the model folder path."""
    sha = file_sha256(S.model_dir() / "stage1_logistic.joblib")
    if sha:
        return sha
    rec = ((manifest or {}).get("bundles_sha256") or {}).get("stage1_logistic")
    return str(rec or S.model_dir())


def load_app_data(data_dir: str) -> dict:
    """Read the app data folder (spec section 2). Wrapped in st.cache_resource by
    the app so it is read once per process."""
    d = Path(data_dir)
    needed = ["stage1_rows.parquet", "fairness.json", "thresholds.json", "manifest.json"]
    missing = [f for f in needed if not (d / f).exists()]
    if missing:
        raise AppDataError(f"App data folder {d} is missing: {', '.join(missing)}")
    rows = pd.read_parquet(d / "stage1_rows.parquet")
    manifest = _read_json(d / "manifest.json")
    first = manifest.get("first_replay_posting_date")
    warnings: list[str] = []
    view = canonical_stage1(rows, warnings)
    if first is None:
        raise AppDataError("manifest.json has no first_replay_posting_date")
    stage2 = pd.read_parquet(d / "stage2_rows.parquet") if (d / "stage2_rows.parquet").exists() else None
    stage2_default = None
    if stage2 is not None and "stage2_date" in stage2.columns and len(stage2):
        # D-137: the Stage 2 screen shows only test-period invoices, so the default
        # assessment date is the earliest Stage 2 date among them.
        test = stage2_test_rows(stage2, manifest)
        dates = test["stage2_date"] if len(test) else stage2["stage2_date"]
        stage2_default = _to_date(pd.to_datetime(dates).min())
    thresholds = _read_json(d / "thresholds.json")
    if thresholds.get("cad_to_usd") is None:
        warnings.append(WARN_NO_RATE)
        rate = CAD_TO_USD_FALLBACK
    else:
        rate = float(thresholds["cad_to_usd"])
    return {
        "stage1_rows": rows,
        "stage1_view": view,
        "stage2_rows": stage2,
        "stage2_default": stage2_default,
        "fairness": _read_json(d / "fairness.json"),
        "thresholds": thresholds,
        "manifest": manifest,
        "first_replay": _to_date(first),
        "cad_to_usd": rate,
        "warnings": warnings,
        "stage1_rows_sha256": file_sha256(d / "stage1_rows.parquet"),
    }


# ---------------------------------------------------------------- Stage 2 (3.6; D-137, A-010)

# D-137 test-period boundary of the IBM set. One source (review T-022 / QA T-021 m5): the
# manifest's ``stage2_test_start`` when precompute writes it, else this constant (equal to
# src/data/load.py CUT_B, D-068). No other app file holds the date.
STAGE2_TEST_START = "2013-07-01"
STAGE2_TEST_KEY = "stage2_test_start"
CURRENCY_NOT_STATED = "currency not stated"


def stage2_test_start(manifest: dict | None) -> dt.date:
    """Test-period boundary: the manifest's value if it holds one, else STAGE2_TEST_START."""
    v = (manifest or {}).get(STAGE2_TEST_KEY)
    return _to_date(v) if v else _to_date(STAGE2_TEST_START)


def stage2_test_rows(rows: pd.DataFrame, manifest: dict | None) -> pd.DataFrame:
    """Only the test-period invoices (never trained on), D-137."""
    start = pd.Timestamp(stage2_test_start(manifest))
    return rows[pd.to_datetime(rows["invoice_date"]) >= start]


def stage2_defaults(thresholds: dict, model: str) -> tuple[float, float]:
    """(medium, high) default cut-offs of a Stage 2 model; no sliders (3.6)."""
    t = thresholds[model]
    return float(t["medium"]), float(t["high"])


def amount_not_stated(x: float) -> str:
    """IBM-set amounts: no currency is stated, so none is shown or converted (A-010)."""
    return f"{money(x)} ({CURRENCY_NOT_STATED})"


def stage1_defaults(thresholds: dict) -> tuple[float, float]:
    """(medium, high) default cut-offs for Stage 1 from thresholds.json."""
    t = thresholds["stage1"]
    return float(t["medium"]), float(t["high"])


# ---------------------------------------------------------------- scoring (handover point, D-122)

def predict_module():
    """The ML Engineer's scoring module. Imported lazily so tests can supply a
    marked test double in sys.modules."""
    os.environ.setdefault("MODEL_DIR", str(S.model_dir()))
    return importlib.import_module("src.model.predict")


def score_stage1(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Call score("stage1", rows). Returns (invoice_id, probability) and a dict
    invoice_id -> reasons list."""
    out = predict_module().score("stage1", rows)
    out = out.copy()
    out["invoice_id"] = out["invoice_id"].astype(str)
    reasons = {}
    if "reasons" in out.columns:
        reasons = dict(zip(out["invoice_id"], out["reasons"]))
    return out[["invoice_id", "probability"]], reasons


# ---------------------------------------------------------------- view logic

def band_of(p: float, medium: float, high: float) -> str:
    if p >= high:
        return "high"
    if p >= medium:
        return "medium"
    return "low"


def amount_usd(amount: float, currency: str, rate: float) -> float:
    return float(amount) * rate if str(currency).upper() == "CAD" else float(amount)


def action_for(band: str, group_values: dict, table: dict | None) -> dict:
    """Action label (spec 3.5). ``table`` is the ``groups`` mapping of the
    fairness file of the model that made the score. Reads only ``check``."""
    if band != "high":
        return {"action": ACTION_MONITOR, "meaning": MEANINGS[ACTION_MONITOR], "reason": ""}
    table = table or {}
    unchecked = False
    for col, value in group_values.items():
        groups = table.get(col) or {}
        key = str(value)
        if key == "ALL" or key not in groups:
            unchecked = True
            continue
        if str(groups[key].get("check", "")).upper() == "REVIEW":
            return {"action": ACTION_REVIEW, "meaning": MEANINGS[ACTION_REVIEW],
                    "reason": REVIEW_REASONS.get(col, "this group is flagged far more often than it pays late")}
    if unchecked:
        return {"action": ACTION_REVIEW, "meaning": MEANINGS[ACTION_REVIEW], "reason": REVIEW_UNCHECKED}
    return {"action": ACTION_CHASE, "meaning": MEANINGS[ACTION_CHASE], "reason": ""}


def due_text(due: dt.date, today: dt.date) -> str:
    days = (due - today).days
    if days > 0:
        return f"{days} days until due"
    if days == 0:
        return "due today"
    return f"{-days} days overdue"


def stage1_table(view: pd.DataFrame, scores: pd.DataFrame, demo_date: dt.date,
                 medium: float, high: float, rate: float, fairness_groups: dict | None) -> pd.DataFrame:
    """Invoices posted on or before the demo date, with probability, bands,
    exposure, label and action; sorted by band (high first), then exposure."""
    df = view[view["posting_date"] <= demo_date].merge(scores, on="invoice_id", how="inner")
    df["amount_usd"] = [amount_usd(a, c, rate) for a, c in zip(df["amount"], df["currency"])]
    df["cad_converted"] = df["currency"].eq("CAD")
    df["exposure"] = df["amount_usd"] * df["probability"]
    df["band"] = [band_of(p, medium, high) for p in df["probability"]]
    df["label"] = df["band"].map(LABELS)
    acts = [action_for(b, {g: r[g] for g in STAGE1_GROUPS}, fairness_groups)
            for b, (_, r) in zip(df["band"], df.iterrows())]
    df["action"] = [a["action"] for a in acts]
    df["action_meaning"] = [a["meaning"] for a in acts]
    df["action_reason"] = [a["reason"] for a in acts]
    df["due_text"] = [due_text(d, demo_date) for d in df["due_date"]]
    df["dispute"] = DISPUTE_NA
    df["_order"] = df["band"].map(BAND_ORDER)
    df = df.sort_values(["_order", "exposure"], ascending=[True, False], kind="stable")
    return df.drop(columns="_order").reset_index(drop=True)


def summary(df: pd.DataFrame) -> dict:
    """Counts and totals per band (display arithmetic on the shown table)."""
    out = {}
    for b in ("high", "medium", "low"):
        part = df[df["band"] == b]
        out[b] = {"count": int(len(part)), "value": float(part["amount_usd"].sum())}
    out["total_value"] = float(df["amount_usd"].sum())
    out["total_exposure"] = float(df["exposure"].sum())
    out["follow_up"] = out["high"]["count"]
    high_exp = float(df.loc[df["band"] == "high", "exposure"].sum())
    out["high_exposure_share"] = high_exp / out["total_exposure"] if out["total_exposure"] > 0 else 0.0
    return out


def high_band_line(s: dict) -> str:
    return f"Likely late: {s['high']['count']} invoices, {s['high_exposure_share']:.0%} of total exposure"


def money(x: float) -> str:
    return f"{x:,.2f}"


def amount_text(amount: float, cad: bool) -> str:
    return f"{money(amount)} ({TAG_CAD})" if cad else money(amount)


def display_table(df: pd.DataFrame) -> pd.DataFrame:
    """Table columns in spec order (3.3)."""
    return pd.DataFrame({
        "Customer": df["customer"],
        "Invoice ID": df["invoice_id"],
        "Posting date": df["posting_date"],
        "Due date": df["due_date"],
        "Days until due / overdue": df["due_text"],
        "Amount (USD)": [amount_text(a, c) for a, c in zip(df["amount_usd"], df["cad_converted"])],
        "Probability": df["probability"].round(3),
        EXPOSURE_COL: df["exposure"].round(2),
        "Label": df["label"],
        "Action": df["action"],
        "Dispute status": df["dispute"],
    })


def capacity_mask(n_rows: int, capacity: int) -> list[bool]:
    """Which rows of the sorted table the capacity box highlights (the first N)."""
    n = max(int(capacity), 0)
    return [i < n for i in range(n_rows)]


def reasons_by_group(reasons: list | None) -> dict:
    """Group score() reasons under "Payment history" and "This invoice" (and
    "Notes" for Stage 2)."""
    groups: dict[str, list[str]] = {}
    for r in reasons or []:
        groups.setdefault(r.get("group", "This invoice"), []).append(r.get("text", ""))
    return groups


def stage1_scores_now(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict, str]:
    """score("stage1", rows) with the time it was scored."""
    scores, reasons = score_stage1(rows)
    return scores, reasons, dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def session_scores(ss, data: dict) -> dict:
    """Stage 1 scores, fixed for the session (3.3: sliders never rescore). The app passes
    ``data["stage1_scorer"]``, a process-wide cache keyed on the data and model hashes
    (review T-022 m-R7), so a new session does not rescore; without it, score here."""
    if "stage1_scores" not in ss:
        scorer = data.get("stage1_scorer") or (lambda: stage1_scores_now(data["stage1_rows"]))
        scores, reasons, scored_at = scorer()
        ss["stage1_scores"] = {"scores": scores, "reasons": reasons, "scored_at": scored_at}
    return ss["stage1_scores"]


def current_stage1_table(ss, data: dict) -> pd.DataFrame:
    """The Stage 1 table for this session's demo date and cut-offs."""
    sc = session_scores(ss, data)
    cut = ss["cutoffs"]
    groups = (data["fairness"].get("stage1") or {}).get("groups")
    return stage1_table(data["stage1_view"], sc["scores"], ss["stage1_date"], cut["medium"],
                        cut["high"], data["cad_to_usd"], groups)

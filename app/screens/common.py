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
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

from app import state as S

# ---------------------------------------------------------------- wording (verbatim from the spec)

APP_NAME = "Late Payment Risk"
SET1 = "the invoice set"
SET2 = "the IBM set"
STATUS_SCORING = "Scoring: live, in-app model"
STATUS_DRAFTS = "Drafts: template or AI"
TAG_ACTUAL = "Actual (public data)"
TAG_SYNTHETIC = "Synthetic"
TAG_WHATIF = "What-if (hypothetical)"
TAG_CAD = "CAD converted"
MASKED_LINE = "All data is public or synthetic; customer names are masked."
# Contract section 6 rule 8 (review T-022 M1): shown in view above every Stage 2 result.
STAGE2_SYNTHETIC = ("10-day check figures use synthetic notes anchored to real dispute events; "
                    "the gain is an upper bound.")

# Spec 12.2 (D-156): the single source of band labels, the same in both views.
LABELS = {"high": "High risk", "medium": "Medium risk", "low": "Low risk"}
# Business View and its detail text add the gloss (12.2).
GLOSS = {"high": "High risk (likely late)", "medium": "Medium risk (watch)",
         "low": "Low risk (likely on time)"}
BAND_ORDER = {"high": 0, "medium": 1, "low": 2}

# Spec 12.1 (D-155): the view toggle. Wording only; never a number, band or action.
IT_VIEW = "IT View"
BUSINESS_VIEW = "Business View"
VIEWS = (IT_VIEW, BUSINESS_VIEW)
DEFAULT_VIEW = IT_VIEW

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

BAND_COLOURS = {"high": "#DC2626", "medium": "#D97706", "low": "#16A34A"}   # red, amber, green
ACTION_COLOURS = {ACTION_CHASE: "#2563EB", ACTION_REVIEW: "#7C3AED", ACTION_MONITOR: "#6B7280"}

# Spec 12.2: the action stays a separate column and chip; its word depends on the view. The
# stored action (``ACTION_*``) never changes; only the word on screen does.
ACTION_WORDS = {
    IT_VIEW: {ACTION_CHASE: "chase", ACTION_REVIEW: "review", ACTION_MONITOR: "monitor"},
    BUSINESS_VIEW: {ACTION_CHASE: "Contact early", ACTION_REVIEW: "Check first",
                    ACTION_MONITOR: "Keep an eye on"},
}

COLOURS = {}
for _b, _c in BAND_COLOURS.items():
    COLOURS[LABELS[_b]] = _c
    COLOURS[GLOSS[_b]] = _c
for _a, _c in ACTION_COLOURS.items():
    COLOURS[_a] = _c
    for _words in ACTION_WORDS.values():
        COLOURS[_words[_a]] = _c


def view_of(state) -> str:
    """The session's view mode; IT View when unset (D-155)."""
    v = (state or {}).get("view_mode") if hasattr(state, "get") else None
    return v if v in VIEWS else DEFAULT_VIEW


def action_word(action: str, view: str = DEFAULT_VIEW) -> str:
    """The word shown for a stored action in this view; unknown values are shown unchanged."""
    return ACTION_WORDS.get(view, ACTION_WORDS[DEFAULT_VIEW]).get(str(action), str(action))


def label_word(label: str, view: str = DEFAULT_VIEW, detail: bool = False) -> str:
    """The band label as shown: "High risk" in tables, filters and cards (both views); with the
    gloss in Business View detail text (12.2). Other labels (due on receipt) unchanged."""
    if view == BUSINESS_VIEW and detail:
        for b, lab in LABELS.items():
            if label == lab:
                return GLOSS[b]
    return str(label)


def chip_text(label: str, action: str, view: str = DEFAULT_VIEW) -> str:
    """"High risk · review" (IT) or "High risk · Check first" (Business), band and action apart."""
    return f"{label} · {action_word(action, view)}"


def chip_html(label: str, action: str, view: str = DEFAULT_VIEW, detail: bool = False) -> str:
    return f"{coloured(label_word(label, view, detail))} · {coloured(action_word(action, view))}"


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
        "stage2_rows_sha256": file_sha256(d / "stage2_rows.parquet"),
        "charts": load_charts(d),
        "data_dir": str(d),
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


def summary(df: pd.DataFrame, value_col: str = "amount_usd") -> dict:
    """Counts and totals per band (display arithmetic on the shown table). ``value_col`` is
    the USD amount for the invoice set and the plain amount for the IBM set (A-010)."""
    out = {}
    for b in ("high", "medium", "low"):
        part = df[df["band"] == b]
        out[b] = {"count": int(len(part)), "value": float(part[value_col].sum())}
    out["total_value"] = float(df[value_col].sum())
    out["total_exposure"] = float(df["exposure"].sum())
    out["follow_up"] = out["high"]["count"]
    high_exp = float(df.loc[df["band"] == "high", "exposure"].sum())
    out["high_exposure_share"] = high_exp / out["total_exposure"] if out["total_exposure"] > 0 else 0.0
    return out


def high_band_line(s: dict) -> str:
    return f"{LABELS['high']}: {s['high']['count']} invoices, {s['high_exposure_share']:.0%} of total exposure"


def money(x: float) -> str:
    return f"{x:,.2f}"


def amount_text(amount: float, cad: bool) -> str:
    return f"{money(amount)} ({TAG_CAD})" if cad else money(amount)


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


# ================================================================ first UX cut (spec 11, D-149)

# ---------------------------------------------------------------- wording (verbatim from 11)

DATASET_NAMES = {"invoice_set": "Invoice-day check: the invoice set",
                 "ibm_set": "10-day check: the IBM set"}
SET_NAMES = {"invoice_set": SET1, "ibm_set": SET2}
SHOWING = {k: f"Showing: {v}" for k, v in SET_NAMES.items()}
CHECK_NAMES = {"invoice_set": "Invoice-day check", "ibm_set": "10-day check"}
TIMELINE = ["Invoice created", "Invoice-day check", "10 days before due: 10-day check",
            "Due date", "Paid or late"]
STORY = "Imagine the model went live today. Tonight's batch is waiting."
REPLAY_BANNER = {
    "invoice_set": ("Demo replay: each open invoice is shown as if it was created today. Its due "
                    "date moves by the same number of days, so its payment terms don't change. "
                    "The model's inputs come from the invoice's real dates, so the scores are "
                    "exactly what they were on the real date."),
    "ibm_set": ("Demo replay: each invoice is shown as if its 10-day check is today. Its invoice "
                "date, due date and notes move by the same number of days. The scores are exactly "
                "what they were on the real dates."),
}
NOT_SCORED = "Not scored yet"
RUN_BUTTON = "Run today's batch"
DUE_ON_RECEIPT = "Due on receipt: no time for early action"
DUE_ON_RECEIPT_REASON = "payment terms of zero days leave no time for early action"
NA_TITLE = "Not applicable for this dataset"
NA_REASONS = {
    "no_notes": "No customer notes in this data, so no 10-day check.",
    "no_usd": "The IBM set states no currency, so amounts are not converted to USD.",
}
ORIGINAL_DATES = "Original dates (for reviewers)"
TECH_DETAILS = "Technical details for reviewers"
CHANCE_HELP = ("The model's estimate of the chance this invoice is paid more than 3 days after "
               "its due date. An estimate, not a guarantee.")
EXPOSURE_HELP = "Amount × chance of late payment: an expected amount, not a loss."
MODEL_NAMES = {"stage1": "Invoice-day check (logistic regression)",
               "model_a": "Invoice-day check, history only (logistic regression)",
               "model_b": "10-day check, history plus notes (logistic regression)"}
COLOURS[DUE_ON_RECEIPT] = "#6B7280"

# ---------------------------------------------------------------- plain words (11.8)
# Raw field names never reach the screen; the test list below is checked on every page.
PLAIN_NAMES = {
    "customer_label": "customer", "customer_key": "customer", "invoice_id": "invoice number",
    "posting_date": "posting date", "invoice_date": "invoice date", "due_date": "due date",
    "stage2_date": "10-day check date", "business_code": "business unit",
    "hist_group": "payment history available", "hist_n_paid": "earlier paid invoices",
    "country_code": "country", "log_amount": "invoice amount", "terms_days": "payment terms (days)",
    "payment_terms": "payment terms", "hist_late_share": "share of past invoices paid late",
    "hist_avg_days_late": "average days paid late", "hist_days_since_last_late":
    "days since the last late payment", "hist_std_days_late": "how much lateness varies",
    "hist_last_late": "last invoice paid late", "paperless": "paperless billing",
}
RAW_COLUMNS = tuple(PLAIN_NAMES) + ("name_customer", "cust_number", "clear_date", "days_late",
                                    "set == 'test'")
HISTORY_WORDS = {"enough": "enough payment history", "limited": "limited payment history",
                 "none": "no payment history on record"}
_RAW_PATTERN = re.compile(r"\b(business_code|hist_group|country_code)\s+(\S+)")


def plain(text) -> str:
    """Replace raw field names in file text (integrity notes, limitations) with plain words,
    e.g. "hist_group none" -> "payment history: none"."""
    t = str(text)

    def group(m):
        name = {"business_code": "business unit", "hist_group": "payment history",
                "country_code": "country"}[m.group(1)]
        return f"{name}: {m.group(2)}" if m.group(1) == "hist_group" else f"{name} {m.group(2)}"
    t = _RAW_PATTERN.sub(group, t)
    t = t.replace("set == 'test'", "test set")
    for raw in sorted(PLAIN_NAMES, key=len, reverse=True):
        t = re.sub(rf"\b{re.escape(raw)}\b", PLAIN_NAMES[raw], t)
    return t


def history_words(value) -> str:
    return HISTORY_WORDS.get(str(value), f"payment history: {value}")


def about_in_10(p: float) -> str:
    """"about 7 in 10" for 0.72 (11.8)."""
    p = float(p)
    if p < 0.05:
        return "less than 1 in 10"
    if p >= 0.95:
        return "more than 9 in 10"
    return f"about {int(Decimal(str(p * 10)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))} in 10"


def chance_text(p) -> str:
    """"72%, about 7 in 10"; "not available" when there is no score."""
    if p is None or (isinstance(p, float) and p != p):
        return DISPUTE_NA
    p = float(p)
    pc = "under 1%" if p < 0.005 else f"{int(Decimal(str(p * 100)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))}%"
    return f"{pc}, {about_in_10(p)}"


# ---------------------------------------------------------------- charts (11.6)

def load_charts(d: Path) -> dict | None:
    """charts.json written by precompute next to the PNGs (T-029); None when absent."""
    p = Path(d) / "charts" / "charts.json"
    return _read_json(p) if p.exists() else None


def chart_path(data: dict, file: str) -> Path:
    return Path(data.get("data_dir") or S.app_data_dir()) / "charts" / Path(file).name


# ---------------------------------------------------------------- replay (11.2): display only

_ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def shift_iso_dates(text: str, days: int) -> str:
    """Move every YYYY-MM-DD date in a note's text by the invoice's replay shift."""
    def mv(m):
        try:
            return (dt.date.fromisoformat(m.group(1)) + dt.timedelta(days=days)).isoformat()
        except ValueError:
            return m.group(1)
    return _ISO_DATE.sub(mv, str(text))


def shift_notes(notes: list | None, days: int) -> list:
    """Copies of the notes with their dates (and dates in their text) moved by ``days``."""
    out = []
    for n in notes or []:
        m = dict(n)
        if m.get("note_date"):
            m["note_date"] = (dt.date.fromisoformat(str(m["note_date"])[:10])
                              + dt.timedelta(days=days)).isoformat()
        m["note_text"] = shift_iso_dates(m.get("note_text", ""), days)
        out.append(m)
    return out


def _due_on_receipt(df: pd.DataFrame, start_col: str) -> None:
    """Zero-day terms (11.2): own label, action monitor, never a draft; kept in all counts."""
    dor = pd.Series([a == b for a, b in zip(df[start_col], df["due_date"])], index=df.index)
    df["due_on_receipt"] = dor
    df.loc[dor, "label"] = DUE_ON_RECEIPT
    df.loc[dor, "action"] = ACTION_MONITOR
    df.loc[dor, "action_meaning"] = MEANINGS[ACTION_MONITOR]
    df.loc[dor, "action_reason"] = DUE_ON_RECEIPT_REASON


def invoice_set_table(view: pd.DataFrame, scores: pd.DataFrame, today: dt.date, medium: float,
                      high: float, rate: float, fairness_groups: dict | None) -> pd.DataFrame:
    """Every open invoice of the invoice set, scored and shown as created today. Scores come
    from the real rows; the shift only moves the dates on screen."""
    df = stage1_table(view, scores, dt.date.max, medium, high, rate, fairness_groups)
    df["shift_days"] = [(today - d).days for d in df["posting_date"]]
    df["shown_posting"] = today
    df["shown_due"] = [d + dt.timedelta(days=s) for d, s in zip(df["due_date"], df["shift_days"])]
    df["due_text"] = [due_text(d, today) for d in df["shown_due"]]
    _due_on_receipt(df, "posting_date")
    df["chance"] = [chance_text(p) for p in df["probability"]]
    return df


def ibm_table(rows: pd.DataFrame, a_probs: dict, b_probs: dict | None, today: dt.date,
              medium: float, high: float, thresholds: dict, fairness: dict) -> pd.DataFrame:
    """The IBM set's test-period invoices with their 10-day check today. The invoice-day score
    (Model A, its saved cut-offs) is the earlier result; today's score is Model B, banded with
    the session's cut-offs. Without Model B, the invoice-day score sets the band."""
    df = rows.copy()
    df["invoice_id"] = df["invoice_id"].astype(str)
    df["customer"] = df["customer_label"]
    for c in ("invoice_date", "due_date", "stage2_date"):
        df[c] = pd.to_datetime(df[c]).dt.date
    df["shift_days"] = [(today - d).days for d in df["stage2_date"]]
    df["shown_invoice"] = [d + dt.timedelta(days=s) for d, s in zip(df["invoice_date"], df["shift_days"])]
    df["shown_due"] = [d + dt.timedelta(days=s) for d, s in zip(df["due_date"], df["shift_days"])]
    df["shown_check"] = today
    df["days_ago"] = [(c - i).days for c, i in zip(df["stage2_date"], df["invoice_date"])]
    df["due_text"] = [due_text(d, today) for d in df["shown_due"]]
    a_med, a_high = stage2_defaults(thresholds, "model_a")
    a_groups = (fairness.get("model_a") or {}).get("groups")
    b_groups = (fairness.get("model_b") or {}).get("groups")
    df["prob_a"] = [float(a_probs[i]) for i in df["invoice_id"]]
    df["band_a"] = [band_of(p, a_med, a_high) for p in df["prob_a"]]
    df["prob_b"] = [float(b_probs[i]) for i in df["invoice_id"]] if b_probs else float("nan")
    df["probability"] = df["prob_b"] if b_probs else df["prob_a"]
    df["band"] = ([band_of(p, medium, high) for p in df["prob_b"]] if b_probs else df["band_a"])
    groups = b_groups if b_probs else a_groups
    acts = [action_for(b, {"country_code": r["country_code"], "hist_group": r["hist_group"]}, groups)
            for b, (_, r) in zip(df["band"], df.iterrows())]
    df["label"] = df["band"].map(LABELS)
    df["action"] = [a["action"] for a in acts]
    df["action_meaning"] = [a["meaning"] for a in acts]
    df["action_reason"] = [a["reason"] for a in acts]
    df["amount_value"] = df["amount"].astype(float)
    df["exposure"] = df["amount_value"] * df["probability"]
    df["move"] = [band_move(a, b) if b_probs else DISPUTE_NA for a, b in zip(df["band_a"], df["band"])]
    # 12.3: Model A's own band, label and action (its saved cut-offs and fairness table), for the
    # "Invoice-day" and "Side by side" views. Display only: the same rule as the detail.
    acts_a = [action_for(b, {"country_code": r["country_code"], "hist_group": r["hist_group"]}, a_groups)
              for b, (_, r) in zip(df["band_a"], df.iterrows())]
    df["label_a"] = df["band_a"].map(LABELS)
    df["action_a"] = [a["action"] for a in acts_a]
    df["exposure_a"] = df["amount_value"] * df["prob_a"]
    _due_on_receipt(df, "invoice_date")
    dor = df["due_on_receipt"]
    df.loc[dor, "label_a"] = DUE_ON_RECEIPT
    df.loc[dor, "action_a"] = ACTION_MONITOR
    df["chance_a"] = [chance_text(p) for p in df["prob_a"]]
    df["chance"] = [chance_text(p) for p in df["prob_b"]] if b_probs else DISPUTE_NA
    df["_order"] = df["band"].map(BAND_ORDER)
    df = df.sort_values(["_order", "exposure"], ascending=[True, False], kind="stable")
    return df.drop(columns="_order").reset_index(drop=True)


MOVES = ("Moved up a band", "Moved down a band", "Same band")


def band_move(before: str, after: str) -> str:
    """Up means riskier (towards High risk)."""
    if BAND_ORDER[after] < BAND_ORDER[before]:
        return MOVES[0]
    if BAND_ORDER[after] > BAND_ORDER[before]:
        return MOVES[1]
    return MOVES[2]


def move_counts(df: pd.DataFrame) -> dict:
    return {m: int((df["move"] == m).sum()) for m in MOVES}


def before_after_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Band counts on the invoice day (history only) against today (history plus notes)."""
    return pd.DataFrame({
        "Label": [LABELS[b] for b in ("high", "medium", "low")],
        "Invoice-day check (before notes)": [int((df["band_a"] == b).sum()) for b in ("high", "medium", "low")],
        "10-day check today (with notes)": [int((df["band"] == b).sum()) for b in ("high", "medium", "low")],
    })


# ---------------------------------------------------------------- screen tables (11.4)

AMOUNT_USD_COL = "Amount (USD)"
AMOUNT_NS_COL = f"Amount ({CURRENCY_NOT_STATED})"
CHANCE_COL = "Chance of late payment"
CHANCE_A_COL = "Invoice-day chance"
CHANCE_B_COL = "Today's chance"
LABEL_A_COL = "Invoice-day label"
ACTION_A_COL = "Invoice-day action"


def display_table(df: pd.DataFrame, view: str = DEFAULT_VIEW) -> pd.DataFrame:
    """Invoice-set table: core columns only (12.4); full detail in the invoice detail. Label is
    the band label in both views; Action is the view's word for the stored action (12.2)."""
    return pd.DataFrame({
        "Invoice ID": df["invoice_id"],
        "Customer": df["customer"],
        "Label": df["label"],
        "Action": [action_word(a, view) for a in df["action"]],
        CHANCE_COL: df["chance"] if "chance" in df else [chance_text(p) for p in df["probability"]],
        AMOUNT_USD_COL: [amount_text(a, c) for a, c in zip(df["amount_usd"], df["cad_converted"])],
        "Due date": df["shown_due"] if "shown_due" in df else df["due_date"],
        EXPOSURE_COL: df["exposure"].round(2),
    })


def ibm_display_table(df: pd.DataFrame, view: str = DEFAULT_VIEW,
                      score_view: str = S.DEFAULT_SCORE_VIEW) -> pd.DataFrame:
    """IBM-set table for the chosen stored score (12.3): the 10-day check (default, with the
    invoice-day chance as the earlier result), the invoice-day score only, or both with the
    band move. Never re-scores."""
    base = {"Invoice ID": df["invoice_id"], "Customer": df["customer"]}
    tail = {AMOUNT_NS_COL: [money(a) for a in df["amount_value"]], "Due date": df["shown_due"]}
    if score_view == S.SCORE_VIEWS[1]:
        return pd.DataFrame({**base, "Label": df["label_a"],
                             "Action": [action_word(a, view) for a in df["action_a"]],
                             CHANCE_A_COL: df["chance_a"], **tail,
                             EXPOSURE_COL: df["exposure_a"].round(2)})
    if score_view == S.SCORE_VIEWS[2]:
        return pd.DataFrame({**base, CHANCE_A_COL: df["chance_a"], LABEL_A_COL: df["label_a"],
                             ACTION_A_COL: [action_word(a, view) for a in df["action_a"]],
                             CHANCE_B_COL: df["chance"], "Label": df["label"],
                             "Action": [action_word(a, view) for a in df["action"]],
                             "Change": df["move"], **tail})
    return pd.DataFrame({**base, "Label": df["label"],
                         "Action": [action_word(a, view) for a in df["action"]],
                         CHANCE_B_COL: df["chance"], CHANCE_A_COL: df["chance_a"], **tail,
                         EXPOSURE_COL: df["exposure"].round(2)})


def not_scored_table(ds: str, view: pd.DataFrame, today: dt.date) -> pd.DataFrame:
    """Before the run: the invoices waiting, with replay dates and "Not scored yet"."""
    if ds == "invoice_set":
        shift = [(today - d).days for d in view["posting_date"]]
        return pd.DataFrame({
            "Customer": view["customer"].tolist(), "Invoice ID": view["invoice_id"].tolist(),
            "Posting date": [today] * len(view),
            "Due date": [d + dt.timedelta(days=s) for d, s in zip(view["due_date"], shift)],
            "Status": NOT_SCORED})
    s2 = pd.to_datetime(view["stage2_date"]).dt.date
    shift = [(today - d).days for d in s2]
    return pd.DataFrame({
        "Customer": view["customer_label"].tolist(), "Invoice ID": view["invoice_id"].astype(str).tolist(),
        "10-day check": [today] * len(view),
        "Due date": [d + dt.timedelta(days=s) for d, s in
                     zip(pd.to_datetime(view["due_date"]).dt.date, shift)],
        "Status": NOT_SCORED})


def reasons_frame(reasons: list | None) -> pd.DataFrame:
    """Rows for the "Why this invoice" chart: the score's own reasons and contributions
    (display of model output, not a metric). Reasons without a contribution are skipped."""
    rows = [{"Reason": r.get("text", ""), "Group": r.get("group", ""),
             "Push": float(r["contribution"])}
            for r in reasons or [] if r.get("contribution") is not None]
    return pd.DataFrame(rows, columns=["Reason", "Group", "Push"])


# ---------------------------------------------------------------- dataset helpers

def dataset_defaults(thresholds: dict, ds: str) -> tuple[float, float]:
    """Default (medium, high) cut-offs of the model that sets today's bands."""
    return stage1_defaults(thresholds) if ds == "invoice_set" else stage2_defaults(thresholds, "model_b")


def ibm_rows(data: dict) -> pd.DataFrame:
    """The 320 test-period invoices of the IBM set (D-137)."""
    rows = data.get("stage2_rows")
    if rows is None or not len(rows):
        return pd.DataFrame()
    return stage2_test_rows(rows, data.get("manifest"))


def ibm_scores_now(rows: pd.DataFrame, notes) -> dict:
    """Model A (invoice-day score) and Model B (today's score, with the masked notes) for the
    test-period invoices, through score(...). Model B is None when the notes are missing."""
    mod = predict_module()
    a = mod.score("model_a", rows)
    out = {"a": {str(i): {"probability": float(p), "reasons": r}
                 for i, p, r in zip(a["invoice_id"], a["probability"], a["reasons"])},
           "b": None, "scored_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
    if notes is not None:
        b = mod.score("model_b", rows, notes)
        out["b"] = {str(i): {"probability": float(p), "reasons": r, "signals": s, "notes": n}
                    for i, p, r, s, n in zip(b["invoice_id"], b["probability"], b["reasons"],
                                              b["signals"], b["notes"])}
    return out


def session_ibm_scores(ss, data: dict) -> dict:
    """IBM-set scores, fixed for the session. Notes come from the start-up check; a refused
    file leaves Model B out and records the error type."""
    if "ibm_scores" not in ss:
        notes, err = None, None
        try:
            loader = data.get("load_notes")
            if loader is None:
                raise AppDataError("no notes loader")
            notes = loader()
        except Exception as exc:          # shown as the error type only
            err = type(exc).__name__
        scorer = data.get("ibm_scorer") or ibm_scores_now
        res = dict(scorer(ibm_rows(data), notes))
        res["notes_error"] = err
        ss["ibm_scores"] = res
    return ss["ibm_scores"]


def current_table(ss, data: dict) -> pd.DataFrame:
    """Today's table for the locked dataset and this session's cut-offs (after the run)."""
    cut = ss["cutoffs"]
    if ss["dataset"] == "invoice_set":
        sc = session_scores(ss, data)
        groups = (data["fairness"].get("stage1") or {}).get("groups")
        return invoice_set_table(data["stage1_view"], sc["scores"], ss["today"], cut["medium"],
                                 cut["high"], data["cad_to_usd"], groups)
    sc = session_ibm_scores(ss, data)
    a = {k: v["probability"] for k, v in sc["a"].items()}
    b = {k: v["probability"] for k, v in sc["b"].items()} if sc.get("b") else None
    return ibm_table(ibm_rows(data), a, b, ss["today"], cut["medium"], cut["high"],
                     data["thresholds"], data["fairness"])


# ---------------------------------------------------------------- shared screen parts

NOTICE_HEADING = "**Notices**"
NOTICES_KEY = "_notices"


def notices_begin(state) -> None:
    """Start collecting this run's notices (12.4): one block per page."""
    state[NOTICES_KEY] = []


def notice(text: str) -> None:
    """Add a line to the page's one notice block ("Not scored yet", "Not applicable for this
    dataset", blocked reminder drafts, drafts left). Without a collector it is shown in place."""
    import streamlit as st
    items = st.session_state.get(NOTICES_KEY)
    if isinstance(items, list):
        if text not in items:
            items.append(text)
        return
    st.caption(text)


def notices_render(container, state) -> None:
    """Write the collected notices into the page's notice container, as one markdown element."""
    items = state.pop(NOTICES_KEY, None) or []
    if not items:
        return
    with container:
        st_ = __import__("streamlit")
        st_.markdown("<style>.st-key-notice_block{background:#F3F4F6;border-radius:6px;"
                     "padding:0.5rem 0.9rem;}</style>", unsafe_allow_html=True)
        with st_.container(key="notice_block"):
            st_.markdown(NOTICE_HEADING + "\n\n" + "\n".join(f"- {x}" for x in items))


def na_box(reason: str, what: str = "") -> None:
    """"Not applicable for this dataset" with its reason (11.1), in the page's notice block."""
    notice((f"{what}: " if what else "") + f"**{NA_TITLE}**. {reason}")


# ---------------------------------------------------------------- status strip and goal line (12.4, 12.6)

GOAL_LINE = {
    BUSINESS_VIEW: ("Spot invoices likely to be paid late, early enough to act, see why, and decide "
                    "what to do. A person approves every action."),
    IT_VIEW: ("Two logistic regression models (history only, and history plus notes) score every "
              "open invoice, on invoice day and 10 days before the due date, with per-invoice "
              "reasons, cut-offs set on validation data, results from a single test, and a person "
              "approving every action."),
}
# Spec 12.6 v0.6.1 (D-161): the IT View line is worded per dataset. GOAL_LINE[IT_VIEW] is the
# IBM-set line; the invoice set has one model and no 10-day check.
GOAL_LINE_IT = {
    "invoice_set": ("A logistic regression model scores every open invoice on its invoice day, "
                    "with per-invoice reasons, cut-offs set on validation data, results from a "
                    "single test, and a person approving every action."),
    "ibm_set": GOAL_LINE[IT_VIEW],
}
DOMAIN_LINE = ("Built for commercial insurance billing; this demo uses public business-to-business "
               "invoice data and synthetic collector notes. The approach carries over, and the "
               "models are retrained on client data.")
XGBOOST_NOTE = ("Stage 1 XGBoost figures come from the offline test evaluation "
                "(`reports/evaluation/metrics.json`), not live in-app scoring.")
STRIP_MARK = "status-strip"


def currency_caveat(ds: str, rate: float) -> str:
    return f"USD, CAD at {rate:g}" if ds == "invoice_set" else CURRENCY_NOT_STATED


def batch_state(state) -> str:
    log = state.get("run_log") or []
    if not log:
        return "not run"
    last = log[-1]
    when = str(last.get("time", ""))[11:16] or str(last.get("time", ""))
    return f"run at {when}, {int(last.get('scored', 0)):,} scored"


def status_strip_text(state, ds: str, rate: float) -> str:
    return " · ".join([SHOWING[ds], f"View: {view_of(state)}", f"Batch: {batch_state(state)}",
                       f"Currency: {currency_caveat(ds, rate)}"])


def status_strip(state, ds: str, rate: float) -> None:
    """The compact strip at the top of every page after the lock (12.4)."""
    import streamlit as st
    st.markdown(f'<div class="{STRIP_MARK}" style="background:#EFF6FF;border:1px solid #BFDBFE;'
                f'border-radius:6px;padding:0.35rem 0.8rem;font-size:0.9rem;color:#1E3A8A">'
                f'{status_strip_text(state, ds, rate)}</div>', unsafe_allow_html=True)


def goal_line(state, ds: str | None = None) -> str:
    """The goal line for the view; in IT View, worded for the locked dataset (12.6 v0.6.1)."""
    view = view_of(state)
    if view == IT_VIEW:
        ds = ds or (state.get("dataset") if hasattr(state, "get") else None)
        return GOAL_LINE_IT.get(ds, GOAL_LINE[IT_VIEW])
    return GOAL_LINE[view]


def dataset_banner(ds: str) -> None:
    import streamlit as st
    st.info(SHOWING[ds])


def timeline_md(ds: str) -> str:
    """invoice created -> invoice-day check -> 10-day check -> due date -> paid or late, with
    the locked dataset's check in bold."""
    mark = {"invoice_set": 1, "ibm_set": 2}[ds]
    return " → ".join(f"**{s}**" if i == mark else s for i, s in enumerate(TIMELINE))


# ---------------------------------------------------------------- IT View context (12.1)

def model_context(data: dict, ds: str, cutoffs: dict) -> list[str]:
    """Model name, bundle SHA-256 prefix and cut-offs in use, read from manifest.json and the
    session's cut-offs (IT View)."""
    sha = (data.get("manifest") or {}).get("bundles_sha256") or {}
    keys = ([("stage1", "stage1_logistic")] if ds == "invoice_set"
            else [("model_a", "model_a_logistic"), ("model_b", "model_b_logistic")])
    lines = []
    for name, key in keys:
        h = str(sha.get(key) or "")
        lines.append(f"{MODEL_NAMES[name]}: bundle `{key}`, SHA-256 `{h[:12] or 'not recorded'}`")
    lines.append(f"Cut-offs in use: medium {cutoffs['medium']:.3f}, high {cutoffs['high']:.3f}")
    if ds == "ibm_set":
        a_med, a_high = stage2_defaults(data["thresholds"], "model_a")
        lines.append(f"Invoice-day score (Model A) keeps its saved cut-offs: medium {a_med:.3f}, "
                     f"high {a_high:.3f}")
    return lines


# ---------------------------------------------------------------- actions (13)

def name_terms(data: dict) -> tuple:
    """Unmasked customer names or identifiers held in the app data, used only to refuse a note or
    an edited draft that contains one (13: masking rules apply to free text). Never shown. The
    app data holds masked labels only, so this is usually just the hashed customer keys."""
    out: set[str] = set()
    for key in ("stage1_rows", "stage2_rows"):
        frame = data.get(key)
        if frame is None:
            continue
        for col in frame.columns:
            c = str(col).lower()
            if c == "customer_label":
                continue
            if "name" in c or c in ("customer_key", "cust_number"):
                out.update(str(v).strip() for v in frame[col].dropna().unique() if str(v).strip())
    return tuple(sorted(out))

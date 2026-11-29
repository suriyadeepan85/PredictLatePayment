"""Precompute the app's data files (specs/app.md sections 2, 4.9, 4.10; D-120).

Runs on the owner's machine, where the raw data is. Prepares only inputs that need raw data;
it writes no scores. Structure (M4):
  load_inputs(paths) -> inputs   the only function that touches disk
  build(...)          -> files   pure; all checks; stops (raises PrecomputeError) on any failure
  write(files, out_dir)          writes app/data/

Stage 1 part (build step 1a): stage1_rows.parquet, thresholds.json (stage1), fairness.json
(stage1, plus model_a / model_b when given), metrics.json (when given), manifest.json.
Stage 2 part (build step 3a, stage=2): stage2_rows.parquet (D-103 population, Model A inputs),
thresholds for model_a / model_b, whatif.json, the pinned-notes check (D-125), the N6 and pattern
checks (4.7), the notes file's SHA-256 in manifest.json, and a live-vs-training score check.
The raw notes are regenerated in memory only, never written.

Run:  python3 -m app.precompute            (Stage 1 and 2; writes app/data/, prints the report)
      python3 -m app.precompute --stage 1  (Stage 1 only)
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.model import predict as P  # noqa: E402
from src.model import train as T    # noqa: E402

CAD_TO_USD = 0.75          # coordinator, Nov 28, T-007; A-009 (owner approved, Nov 28)
FLAG_SHARE = 0.2           # D-102
HIGH_Q, MEDIUM_Q = 0.80, 0.50   # D-105: high = riskiest 20%, medium = next 30%
LABEL_RE = re.compile(r"^Customer \d{4,}$")
FAIRNESS_MODELS = {"stage1": "stage1_logistic", "model_a": "model_a_logistic", "model_b": "model_b_logistic"}
METRICS_STAGES = ("stage1", "stage1_xgboost", "model_a", "model_b")
METRICS_STAGE_KEYS = ("fold", "invoices", "late", "auc", "pr_auc", "high_cutoff", "precision_high",
                      "recall_high", "top20", "mean_predicted", "actual_late_rate", "calibration", "card_validation")
METRICS_TOP_KEYS = ("b_vs_a", "integrity")
METRICS_TOP20_KEYS = ("flagged", "late_in_top20", "late_total", "capture")
METRICS_CALIBRATION_KEYS = ("group", "invoices", "mean_predicted", "actual_rate")
METRICS_B_VS_A = ("auc", "pr_auc", "top20_capture")
METRICS_DIFF_KEYS = ("a", "b", "diff", "diff_pp", "ci_low", "ci_high", "resamples")
METRICS_INTEGRITY_KEYS = ("evaluation_period", "data_cutoff", "outcome_definition", "model_version",
                          "population", "method", "limitations")

# Column allow-lists per app file (specs/app.md section 2, R6). Anything else stops the build.
STAGE1_ALLOWED = [
    "customer_label", "invoice_id", "posting_date", "due_date", "amount", "currency",
    "business_code", "hist_group", "hist_n_paid",
    # Stage 1 bundle inputs (specs/features.md section 3), as of each posting date
    "log_amount", "terms_days", "payment_terms", "hist_late_share", "hist_avg_days_late",
    "hist_days_since_last_late", "hist_std_days_late", "hist_last_late",
]
# stage2_rows.parquet (specs/app.md section 2) plus `customer_key`, a salted hash used as a join key
# for the customer-level note signals (predict.customer_key; see reports/T-018_handoff.md, open point 1).
# It is not secret, because the salt and the IBM customer numbers are public in this repo; it is
# never shown on screen.
STAGE2_ALLOWED = [
    "customer_label", "customer_key", "invoice_id", "amount", "invoice_date", "due_date", "stage2_date",
    "country_code", "hist_group", "hist_n_paid",
    # Model A inputs (src.model.train.IBM_INPUTS), history frozen at the invoice date
    "log_amount", "paperless", "hist_late_share", "hist_avg_days_late", "hist_days_since_last_late",
    "hist_std_days_late", "hist_last_late",
]
NOTES_SEED, NOTES_LATE_SHARE = 42, 0.3       # pinned set: 70% of disputes noted by the Stage 2 day (A-008, D-104)
NOTES_RULES = "config/masking.yaml"
STAGE2_FOLD = "4 (last rolling-validation fold, training period; note generation seed 42, 70% noted)"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+\s*@\s*[A-Za-z0-9.-]+\.[A-Za-z]{2,}|example\.com", re.I)
PHONE_RE = re.compile(r"\b555[-. ]?\d{2,4}\b|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b|\b\d{3}[-. ]\d{4}\b")
MATCH_TOL = 1e-6
# Hand-written from D-112 (notebook 07 section 3, validation folds 2 to 4, logistic regression,
# 5 note generations) until the Evaluator's test curve exists (R11). Figures, not scores (D-073).
WHATIF = {
    "tag": "What-if (hypothetical)",
    "label": ("Upper bound: the value of knowing early that a dispute was logged, read by a near-perfect "
              "rules-based reader. Validation on the training period."),
    "metric": "AUC",
    "x_axis": "Share of disputes logged by the Stage 2 day",
    "curve": [
        {"noted_share": 0.0, "model_b_auc": 0.781, "auc_min": 0.777, "auc_max": 0.784},
        {"noted_share": 0.2, "model_b_auc": 0.785, "auc_min": 0.782, "auc_max": 0.792},
        {"noted_share": 0.4, "model_b_auc": 0.800, "auc_min": 0.795, "auc_max": 0.803},
        {"noted_share": 0.6, "model_b_auc": 0.810, "auc_min": 0.804, "auc_max": 0.815},
        {"noted_share": 0.7, "model_b_auc": 0.816, "auc_min": 0.809, "auc_max": 0.825},
        {"noted_share": 0.8, "model_b_auc": 0.826, "auc_min": 0.821, "auc_max": 0.837},
        {"noted_share": 1.0, "model_b_auc": 0.848, "auc_min": 0.843, "auc_max": 0.852},
    ],
    "range_note": "auc_min and auc_max: range over 5 note generations (seeds 42, 7, 123, 2024, 99)",
    "app_default_noted_share": 0.7,
    "app_default_source": "A-008",
    "flat_lines": {"model_a": {"auc": 0.790, "label": "Model A, history only (no notes)"},
                   "ceiling": {"auc": 0.867, "label": "evaluation-only ceiling model"}},
    "evaluation": "validation, rolling folds 2 to 4 of the training period (D-111); not the test set",
    "source": "D-112 (PROPOSED); notebooks/07_stage2_models.ipynb sections 1 and 3; docs/img/stage2_notes_curve.png",
    "switch_over": "If reports/evaluation/metrics.json holds a Stage 2 curve, show it instead, labelled as the test set (R11)",
}

FORBIDDEN_EXACT = {"name_customer", "customer_name", "clear_date", "days_late", "late", "disputed", "set",
                   "settled_date", "settleddate", "payment_date", "paid_date", "customer_id", "cust_number"}
FORBIDDEN_PATTERN = re.compile(r"(clear|settle|payment_date|paid_date|pay_date|name_customer|disput)", re.I)
# JSON files hold aggregates (e.g. a count named "late"); keys there may not name a customer,
# a payment date or the Disputed flag.
FORBIDDEN_JSON = {"name_customer", "customer_name", "customer_id", "cust_number", "clear_date", "days_late", "disputed"}


class PrecomputeError(RuntimeError):
    """Precompute stops: nothing is written."""


# ------------------------------------------------------------------ disk

def default_paths(root=ROOT):
    m = Path(root) / "models"
    return {
        "a": Path(root) / "data/raw/customer_invoices.csv",
        "bundles": {k: m / f"{v}.joblib" for k, v in FAIRNESS_MODELS.items()},
        "fairness": {"stage1": m / "stage1_fairness.json", "model_a": m / "stage2a_fairness.json",
                     "model_b": m / "stage2_fairness.json"},
        "metrics": m / "validation_metrics.json",
        "b": Path(root) / "data/raw/ibm_ar.csv",
        "notes": Path(root) / "data/synthetic/notes_masked.csv",
        "notes_rules": Path(root) / NOTES_RULES,
    }


def load_inputs(paths, stage=1):
    """Read everything precompute needs. The only function that touches disk.
    Missing optional files (Stage 2 fairness, metrics before step 2a) come back as None."""
    from src.data.load import load_a
    a = load_a(paths["a"], check_sha=True)                      # SHA-256 enforced
    # load_a drops the currency; read only the two columns needed (never the name column).
    cur = pd.read_csv(paths["a"], usecols=["doc_id", "invoice_currency"]).drop_duplicates()
    cur = cur.assign(invoice_id=cur["doc_id"].astype("int64").astype(str)).drop_duplicates("invoice_id")
    a = a.merge(cur[["invoice_id", "invoice_currency"]].rename(columns={"invoice_currency": "currency"}),
                on="invoice_id", how="left", validate="one_to_one")
    bundles, hashes = {}, {}
    for k, p in paths["bundles"].items():
        if Path(p).exists():
            hashes[k] = P.file_sha256(p)
            if k == "stage1" or stage >= 2:
                bundles[k] = P.load_bundle(p)
    fairness = {k: (json.load(open(p)) if Path(p).exists() else None) for k, p in paths["fairness"].items()}
    metrics = json.load(open(paths["metrics"])) if Path(paths["metrics"]).exists() else None
    frames, notes = {"a": a}, None
    if stage >= 2:
        import warnings
        from src.data.load import load_b
        from src.data.masking import load_rules
        frames["b"] = load_b(paths["b"], check_sha=True)            # SHA-256 enforced
        npath = P.check_notes_path(paths["notes"])                   # refuses notes_raw paths
        sha = P.file_sha256(npath)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Using the public demo salt")
            rules = load_rules(str(paths["notes_rules"]))            # the masking used for training
        notes = {"masked": P.load_notes(npath, sha), "sha256": sha, "path": str(npath), "rules": rules}
    return {"frames": frames, "bundles": bundles, "fairness": fairness, "metrics": metrics,
            "notes": notes, "hashes": hashes}


def write(files, out_dir):
    """Write the built files. Parquet for frames, JSON for dicts. Keys starting with '_' are not written."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, obj in files.items():
        if name.startswith("_"):
            continue
        path = out / name
        if isinstance(obj, pd.DataFrame):
            obj.to_parquet(path, index=False)
        else:
            path.write_text(json.dumps(obj, indent=2, default=str))
        written.append(str(path))
    return written


# ------------------------------------------------------------------ checks (pure)

def check_fairness(fairness):
    """Copy, never recompute (2.1). Stage 1 required; model_a / model_b checked when present."""
    if not fairness or fairness.get("stage1") is None:
        raise PrecomputeError("fairness: stage1 fairness file is missing")
    for key, f in fairness.items():
        if f is None:
            continue
        if key not in FAIRNESS_MODELS:
            raise PrecomputeError(f"fairness: unknown file {key!r}")
        if f.get("rule") != T.FAIRNESS_RULE:
            raise PrecomputeError(f"fairness[{key}]: rule {f.get('rule')!r} is not {T.FAIRNESS_RULE}")
        if f.get("flag_share") != FLAG_SHARE:
            raise PrecomputeError(f"fairness[{key}]: flag_share {f.get('flag_share')!r} is not {FLAG_SHARE}")
        if f.get("model") != FAIRNESS_MODELS[key]:
            raise PrecomputeError(f"fairness[{key}]: model {f.get('model')!r} is not {FAIRNESS_MODELS[key]}")
        if not isinstance(f.get("groups"), dict) or not f["groups"]:
            raise PrecomputeError(f"fairness[{key}]: no groups")


def check_metrics(metrics, stages=METRICS_STAGES, hashes=None):
    """Every key of spec 2.2 must be present (copied, never recomputed). When an integrity entry records
    a bundle SHA-256, it must equal the bundle precompute found, so the figures describe the served model."""
    missing = [k for k in METRICS_TOP_KEYS if k not in metrics]
    for s in stages:
        if s not in metrics:
            missing.append(s)
            continue
        m = metrics[s]
        missing += [f"{s}.{k}" for k in METRICS_STAGE_KEYS if k not in m]
        if isinstance(m.get("top20"), dict):
            missing += [f"{s}.top20.{k}" for k in METRICS_TOP20_KEYS if k not in m["top20"]]
        for i, g in enumerate(m.get("calibration") or []):
            missing += [f"{s}.calibration[{i}].{k}" for k in METRICS_CALIBRATION_KEYS if k not in g]
    bva = metrics.get("b_vs_a")
    if isinstance(bva, dict):
        for k in METRICS_B_VS_A:
            if k not in bva:
                missing.append(f"b_vs_a.{k}")
            else:
                missing += [f"b_vs_a.{k}.{d}" for d in METRICS_DIFF_KEYS if d not in bva[k]]
        if "late_caught_diff" not in bva:
            missing.append("b_vs_a.late_caught_diff")
    integ = metrics.get("integrity")
    if isinstance(integ, dict):
        if "stage1" not in integ:
            missing.append("integrity.stage1")
        for st, rec in integ.items():
            missing += [f"integrity.{st}.{k}" for k in METRICS_INTEGRITY_KEYS if k not in rec]
    if missing:
        raise PrecomputeError(f"metrics: missing keys {missing}")
    by_model = {v: (hashes or {}).get(k) for k, v in FAIRNESS_MODELS.items()}
    for st, rec in (integ or {}).items():
        mv = rec.get("model_version")
        if isinstance(mv, dict) and mv.get("bundle_sha256") and by_model.get(mv.get("model")):
            if mv["bundle_sha256"] != by_model[mv["model"]]:
                raise PrecomputeError(f"metrics: integrity.{st} describes bundle {mv['bundle_sha256'][:12]}..., "
                                      f"but {mv['model']}.joblib is {by_model[mv['model']][:12]}...; re-run the notebooks")


def _bad_key(name):
    n = str(name).lower()
    return n in FORBIDDEN_EXACT or bool(FORBIDDEN_PATTERN.search(n))


def check_frame(name, df, allowed):
    """Allow-list, forbidden columns and masked labels (A2, R6)."""
    bad = [c for c in df.columns if _bad_key(c)]
    if bad:
        raise PrecomputeError(f"{name}: forbidden columns {bad}")
    extra = [c for c in df.columns if c not in allowed]
    if extra:
        raise PrecomputeError(f"{name}: columns outside the allow-list {extra}")
    if "customer_label" in df.columns:
        lab = df["customer_label"].astype(str)
        if not lab.str.match(LABEL_RE).all():
            raise PrecomputeError(f"{name}: customer_label holds values that are not masked labels")


def check_json_keys(name, obj, path=""):
    """No forbidden key anywhere in a JSON app file."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_JSON or FORBIDDEN_PATTERN.search(str(k)):
                raise PrecomputeError(f"{name}: forbidden key {path}{k}")
            check_json_keys(name, v, f"{path}{k}.")
    elif isinstance(obj, list):
        for v in obj:
            check_json_keys(name, v, path)


def check_notes_safety(masked, contacts, cfg):
    """N6 (`leftover_pii` with the regenerated contacts) and a pattern check for emails and phone
    numbers (4.7, A6). Returns counts; stops if anything is found."""
    from src.data.masking import leftover_pii
    text = masked["note_text"].fillna("").astype(str)
    n6 = len(leftover_pii(masked, contacts, cfg))
    emails = int(text.str.contains(EMAIL_RE).sum())
    phones = int(text.str.contains(PHONE_RE).sum())
    if n6 or emails or phones:
        raise PrecomputeError(f"notes safety: N6 found {n6} notes with personal data, pattern check found "
                              f"{emails} emails and {phones} phone numbers; nothing written")
    return {"N6 personal data left after masking": n6, "email pattern hits": emails, "phone pattern hits": phones}


def _as_text(df):
    """Masked notes as the committed CSV holds them: every column text, dates YYYY-MM-DD, missing ''."""
    d = df.copy()
    if "note_date" in d.columns and not pd.api.types.is_string_dtype(d["note_date"]):
        d["note_date"] = pd.to_datetime(d["note_date"]).dt.strftime("%Y-%m-%d")
    return d.astype(object).where(d.notna(), "").astype(str).reset_index(drop=True)


def regenerate_pinned_notes(b, cfg):
    """The pinned Model B training notes (D-125), in memory only: generate_notes(seed 42, 70% noted),
    then mask_notes. Returns (masked, contacts). The raw notes are never written."""
    from src.data.notes_generate import generate_notes
    from src.data.masking import mask_notes
    raw, contacts = generate_notes(b, seed=NOTES_SEED, late_noted_share=NOTES_LATE_SHARE)
    masked = mask_notes(raw, contacts, cfg)
    del raw
    return masked, contacts


def check_pinned_notes(committed, regenerated):
    """Stop unless the committed masked file equals the seed-42 regeneration row for row (A17)."""
    c, r = _as_text(committed), _as_text(regenerated)
    if list(c.columns) != list(r.columns):
        raise PrecomputeError(f"pinned notes: columns {list(c.columns)} differ from the regeneration {list(r.columns)}")
    if len(c) != len(r):
        raise PrecomputeError(f"pinned notes: {len(c)} rows in the file, {len(r)} in the seed-42 regeneration")
    diff = (c != r).any(axis=1)
    if diff.any():
        raise PrecomputeError(f"pinned notes: {int(diff.sum())} rows differ from the seed-42 regeneration "
                              f"(first: row {int(diff.idxmax())}, note {c.loc[diff.idxmax(), 'note_id']})")
    return {"rows": int(len(c)), "matches_seed42_regeneration": True}


def check_reader(masked):
    """Stop unless extract(masked, reader="rules") equals the default reader's signals (4.7)."""
    from src.features.notes import extract
    a, b = extract(masked, reader="rules"), extract(masked)
    if not a.equals(b):
        raise PrecomputeError("notes: the rules reader differs from the default reader")
    return a


# ------------------------------------------------------------------ transforms (pure)

def make_labels(a_customers, b_customers=()):
    """Masked labels keyed on the customer number, made once and shared by both sets (D-017, D-044).
    The invoice set is numbered first (sorted), then the IBM set continues, so adding Stage 2 never
    renumbers Stage 1. Keys are (set, customer number)."""
    keys = [("invoice_set", c) for c in sorted(set(map(str, a_customers)))]
    keys += [("ibm_set", c) for c in sorted(set(map(str, b_customers)))]
    return {k: f"Customer {i:04d}" for i, k in enumerate(keys, 1)}


def cutoffs(scores, fold):
    """D-105 defaults from last-fold scores: high = riskiest 20%, medium = next 30%."""
    s = np.asarray(scores, float)
    return {"high": round(float(np.quantile(s, HIGH_Q)), 6), "medium": round(float(np.quantile(s, MEDIUM_Q)), 6),
            "fold": fold, "invoices": int(len(s)), "rule": "D-105: high = riskiest 20%, medium = next 30%"}


def check_cutoffs_match(key, high, metrics):
    """Stop when a recomputed high cut-off differs from metrics.json's `high_cutoff` by more than
    MATCH_TOL, so the bands and the evidence page never describe different cut-offs (T-022 m-R1).
    Nothing to compare when metrics.json is absent or has no entry for `key`."""
    ref = (metrics or {}).get(key, {}).get("high_cutoff")
    if ref is None:
        return
    if not abs(high - ref) <= MATCH_TOL:
        raise PrecomputeError(f"cut-off: {key} high cut-off {high} recomputed here differs from metrics.json "
                              f"high_cutoff {ref} by more than {MATCH_TOL}; re-run the notebooks; nothing written")


def stage1_last_fold_scores(a_feat, bundle):
    """Logistic scores on the last rolling-validation fold (training period only), with the
    same inputs as the Stage 1 bundle."""
    train = a_feat[a_feat["set"] == "train"].copy()
    _, last = T.rolling_validation(train, kinds=("logistic",), numeric=list(bundle["numeric"]),
                                   categorical=list(bundle["categorical"]))
    return last["logistic"].to_numpy(), int(len(last)), int(last["late"].sum())


def stage1_rows(a_feat, labels):
    """Replay (open) invoices of the invoice set with masked labels and Stage 1 inputs."""
    r = a_feat[a_feat["set"] == "replay"].copy()
    r["customer_label"] = [labels[("invoice_set", str(c))] for c in r["customer_id"]]
    r = r.rename(columns={"invoice_date": "posting_date"})
    r = r.sort_values(["posting_date", "invoice_id"], kind="mergesort").reset_index(drop=True)
    return r[STAGE1_ALLOWED]


def _cut_b():
    from src.data.load import CUT_B
    return CUT_B


def stage2_frame(b, note_features=None):
    """IBM set with Model A inputs (and note inputs when given), as notebook 07 built it."""
    nf = note_features if note_features is not None else pd.DataFrame({"invoice_id": pd.Series(dtype=str)})
    return T.ibm_frame(b, nf)


def stage2_rows(b, labels):
    """IBM-set invoices in the D-103 population (unpaid on their Stage 2 date), masked label,
    customer join key (a salted hash; not secret, never shown on screen) and Model A inputs. No outcome, no Disputed flag, no set label."""
    d = T.stage2_population(stage2_frame(b)).copy()
    d["customer_label"] = [labels[("ibm_set", str(c))] for c in d["customer_id"]]
    d["customer_key"] = d["customer_id"].astype(str).map(P.customer_key)
    d = d.sort_values(["stage2_date", "invoice_id"], kind="mergesort").reset_index(drop=True)
    return d[STAGE2_ALLOWED]


def stage2_training_frame(b, masked):
    """Notebook 07's `build(0.7)` for seed 42: note features from `masked`, D-103 population."""
    from src.features.notes import extract, aggregate
    feats = aggregate(masked, extract(masked), b)
    return T.stage2_population(stage2_frame(b, feats))


def stage2_last_fold_scores(train, bundle, label):
    """Logistic scores on fold 4 of notebook 07's rolling validation (4 folds, training period)."""
    _, last = T.rolling_validation(train, n_splits=4, kinds=("logistic",), numeric=list(bundle["numeric"]),
                                   categorical=list(bundle["categorical"]), label=label)
    return last[f"{label}_logistic"], last


def live_vs_training(rows, train_frame, bundles, notes):
    """Score the Stage 2 rows through the live path (`predict.score`, notes read from the committed
    file) and compare with each bundle applied to the training-path frame (notebook 07 features).
    Returns max absolute differences per model; scores are not written."""
    ref = train_frame.set_index("invoice_id")
    out = {}
    for m in ("model_a", "model_b"):
        live = P.score(m, rows, notes if m == "model_b" else None, bundle=bundles[m]).set_index("invoice_id")["probability"]
        cols = list(bundles[m]["numeric"]) + list(bundles[m]["categorical"])
        want = pd.Series(bundles[m]["model"].predict_proba(ref[cols])[:, 1], index=ref.index).reindex(live.index)
        if want.isna().any():
            raise PrecomputeError(f"live check: {int(want.isna().sum())} Stage 2 rows not in the training-path frame")
        out[m] = float((live - want).abs().max())
    return out


def build(frames, bundles, fairness, metrics=None, notes=None, *, hashes=None, run_date=None,
          stage=1, stage1_scores=None, stage2_scores=None):
    """Build the app files from loaded inputs. Pure: no disk access. Raises PrecomputeError.

    frames: {"a": load_a output plus `currency`}; bundles: {"stage1": bundle, ...};
    fairness: {"stage1": dict, "model_a": dict|None, "model_b": dict|None}; metrics: dict|None;
    hashes: {bundle key: sha256}; stage1_scores: optional (scores, fold label) to skip retraining.
    Stage 2 (stage=2): frames["b"] (load_b output), bundles model_a and model_b, fairness for
    model_a and model_b, notes {"masked", "sha256", "path", "rules"}; stage2_scores: optional
    {"model_a": scores, "model_b": scores} to skip the fold-4 retraining (tests).
    Returns {file name: DataFrame|dict} plus "_report" (not written).
    """
    check_fairness(fairness)
    if metrics is not None:
        check_metrics(metrics, hashes=hashes)
    if stage >= 2:
        missing = [k for k in ("model_a", "model_b") if bundles.get(k) is None or fairness.get(k) is None]
        if missing or frames.get("b") is None or notes is None:
            raise PrecomputeError(f"stage 2 needs the IBM frame, the notes and the bundles and fairness files "
                                  f"for model_a and model_b (missing: {missing or 'b or notes'})")

    a = frames["a"]
    for bad in [c for c in a.columns if c in ("name_customer", "customer_name")]:
        a = a.drop(columns=bad)          # names never go further than here
    if "currency" not in a.columns:
        raise PrecomputeError("frames['a'] needs a currency column")
    b1 = bundles["stage1"]
    inputs = list(b1["numeric"]) + list(b1["categorical"])
    if not set(inputs) <= set(STAGE1_ALLOWED):
        raise PrecomputeError(f"stage1 bundle inputs outside the allow-list: {sorted(set(inputs) - set(STAGE1_ALLOWED))}")

    a_feat = T.stage1_frame(a)
    labels = make_labels(a["customer_id"], frames["b"]["customer_id"] if stage >= 2 else ())
    rows = stage1_rows(a_feat, labels)
    check_frame("stage1_rows.parquet", rows, STAGE1_ALLOWED)
    if rows.empty:
        raise PrecomputeError("stage1_rows: no replay invoices")
    if set(rows["currency"].dropna()) - {"USD", "CAD"} or rows["currency"].isna().any():
        raise PrecomputeError("stage1_rows: currency must be USD or CAD on every row")

    fold = "5 (last rolling-validation fold, training period)"
    if stage1_scores is None:
        scores, n_fold, late_fold = stage1_last_fold_scores(a_feat, b1)
    else:
        scores, fold = stage1_scores
        n_fold, late_fold = len(scores), None
    thresholds = {"stage1": cutoffs(scores, fold),
                  "model_a": None, "model_b": None,       # filled by the Stage 2 part
                  "cad_to_usd": CAD_TO_USD,
                  "cad_to_usd_source": "Approximate 2019 to 2020 average (coordinator, Nov 28, T-007; A-009)"}
    check_cutoffs_match("stage1", thresholds["stage1"]["high"], metrics)

    fair_out = {k: fairness.get(k) for k in FAIRNESS_MODELS}
    manifest = {
        "precompute_date": (run_date or dt.date.today()).isoformat(),
        "stage": stage,
        "first_replay_posting_date": rows["posting_date"].min().date().isoformat(),
        "bundles_sha256": {FAIRNESS_MODELS[k]: v for k, v in (hashes or {}).items()},
        "notes_masked_sha256": None,      # set by the Stage 2 part (D-125)
        "files": ["stage1_rows.parquet", "thresholds.json", "fairness.json"] + (["metrics.json"] if metrics else []),
    }
    files = {"stage1_rows.parquet": rows, "thresholds.json": thresholds, "fairness.json": fair_out,
             "manifest.json": manifest}
    if metrics is not None:
        files["metrics.json"] = metrics
    stage2_report = None
    if stage >= 2:
        stage2_report = _build_stage2(frames["b"], bundles, notes, labels, thresholds, manifest, files,
                                      metrics, stage2_scores)
    for name, obj in files.items():
        if isinstance(obj, dict):
            check_json_keys(name, obj)

    # Report only (nothing written): replay high-band share with today's model and default cut-offs.
    prob = P.score("stage1", rows, bundle=b1)["probability"]
    hi, med = thresholds["stage1"]["high"], thresholds["stage1"]["medium"]
    files["_report"] = {
        "replay_rows": int(len(rows)), "customers": int(rows["customer_label"].nunique()),
        "currency_counts": rows["currency"].value_counts().to_dict(),
        "last_fold_invoices": n_fold, "last_fold_late": late_fold,
        "cutoffs": {"high": hi, "medium": med},
        "replay_high_share": round(float((prob >= hi).mean()), 4),
        "replay_medium_share": round(float(((prob >= med) & (prob < hi)).mean()), 4),
        "replay_low_share": round(float((prob < med).mean()), 4),
        "replay_mean_probability": round(float(prob.mean()), 4),
        "columns": list(rows.columns),
        "first_replay_posting_date": manifest["first_replay_posting_date"],
        "fairness_tables": [k for k, v in fair_out.items() if v is not None],
        "metrics_stages": [k for k in METRICS_STAGES if metrics and k in metrics],
    }
    if stage2_report is not None:
        files["_report"]["stage2"] = stage2_report
    return files


def _build_stage2(b, bundles, notes, labels, thresholds, manifest, files, metrics, stage2_scores):
    """Stage 2 part of build (step 3a). Adds stage2_rows.parquet and whatif.json to `files`, fills the
    Stage 2 thresholds and the manifest's notes hash. Pure; raises PrecomputeError."""
    try:
        P.check_notes_path(notes["path"])
    except ValueError as e:
        raise PrecomputeError(str(e)) from None
    committed, cfg = notes["masked"], notes["rules"]
    if not notes.get("sha256"):
        raise PrecomputeError("notes: SHA-256 of the committed file is required (manifest.json)")
    for bad in [c for c in b.columns if c in ("name_customer", "customer_name")]:
        b = b.drop(columns=bad)
    bA, bB = bundles["model_a"], bundles["model_b"]
    a_inputs = list(bA["numeric"]) + list(bA["categorical"])
    if not set(a_inputs) <= set(STAGE2_ALLOWED):
        raise PrecomputeError(f"model_a inputs outside the stage2 allow-list: {sorted(set(a_inputs) - set(STAGE2_ALLOWED))}")
    if "disputed" in list(bB["numeric"]) + list(bB["categorical"]):
        raise PrecomputeError("model_b bundle uses the Disputed flag (that is the ceiling model, D-073)")

    # Pinned notes (D-125): regenerate seed 42 in memory, mask, compare row for row; reader; N6 and patterns.
    regen, contacts = regenerate_pinned_notes(b, cfg)
    pinned = check_pinned_notes(committed, regen)
    check_reader(committed)
    safety = check_notes_safety(committed, contacts, cfg)
    del contacts

    rows = stage2_rows(b, labels)
    check_frame("stage2_rows.parquet", rows, STAGE2_ALLOWED)
    if rows.empty:
        raise PrecomputeError("stage2_rows: no invoices unpaid on their Stage 2 date")
    # A5: every row unpaid on its Stage 2 date (checked against the outcome, which is not written).
    paid = b.set_index("invoice_id")["clear_date"].reindex(rows["invoice_id"]).to_numpy()
    if not (paid > rows["stage2_date"].to_numpy()).all():
        raise PrecomputeError("stage2_rows: an invoice paid on or before its Stage 2 date reached the file (D-103)")

    # Training-path frame exactly as notebook 07 (in-memory regenerated notes); live-path check.
    train_frame = stage2_training_frame(b, regen)
    match = live_vs_training(rows, train_frame, bundles, committed)
    bad = {k: v for k, v in match.items() if not v <= MATCH_TOL}
    if bad:
        raise PrecomputeError(f"live scores differ from the training path by more than {MATCH_TOL}: {bad}")

    # D-105 cut-offs from fold-4 scores (notebook 07's rolling validation).
    fold_info = {}
    for key, bun in (("model_a", bA), ("model_b", bB)):
        if stage2_scores is not None:
            sc, fold_ids = np.asarray(stage2_scores[key], float), None
        else:
            s_, last = stage2_last_fold_scores(train_frame[train_frame["set"] == "train"], bun, key)
            sc, fold_ids = s_.to_numpy(), last["invoice_id"].astype(str).tolist()
        thresholds[key] = cutoffs(sc, STAGE2_FOLD)
        check_cutoffs_match(key, thresholds[key]["high"], metrics)
        ref = (metrics or {}).get(key, {}).get("high_cutoff")
        fold_info[key] = {"fold_invoices": int(len(sc)), "high": thresholds[key]["high"],
                          "medium": thresholds[key]["medium"], "validation_metrics_high_cutoff": ref,
                          "high_matches_validation_metrics": (None if ref is None else
                                                              bool(abs(thresholds[key]["high"] - ref) <= MATCH_TOL)),
                          "_fold_ids": fold_ids}
    # Live vs training path on the fold-4 invoices alone (the notebook's evidence population).
    fold_ids = fold_info["model_b"].pop("_fold_ids"); fold_info["model_a"].pop("_fold_ids")
    fold_match = None
    if fold_ids:
        fr = rows[rows["invoice_id"].isin(fold_ids)]
        fold_match = {"invoices": int(len(fr)), **live_vs_training(fr, train_frame, bundles, committed)}

    files["stage2_rows.parquet"] = rows
    files["whatif.json"] = WHATIF
    check_json_keys("whatif.json", WHATIF)
    manifest["notes_masked_sha256"] = notes["sha256"]
    manifest["first_stage2_date"] = rows["stage2_date"].min().date().isoformat()
    manifest["files"] += ["stage2_rows.parquet", "whatif.json"]
    for name in ("thresholds.json", "manifest.json"):
        check_json_keys(name, files[name])
    return {
        "stage2_rows": int(len(rows)), "customers": int(rows["customer_label"].nunique()),
        "stage2_date_range": [rows["stage2_date"].min().date().isoformat(), rows["stage2_date"].max().date().isoformat()],
        "invoice_date_range": [rows["invoice_date"].min().date().isoformat(), rows["invoice_date"].max().date().isoformat()],
        "training_period_rows": int((rows["invoice_date"] < _cut_b()).sum()),
        "notes_masked_sha256": notes["sha256"], "pinned_notes": pinned, "notes_safety": safety,
        "reader": "rules (equals the default reader)",
        "live_vs_training_max_abs_diff": match, "live_vs_training_fold4": fold_match,
        "thresholds": fold_info, "columns": list(rows.columns),
    }


CHARTS_SRC = ROOT / "docs" / "img" / "business"
CHART_DATASETS = ("invoice_set", "ibm_set")
CHART_KEYS = ("file", "title", "how_to_read", "business_meaning")


def check_charts(src_dir):
    """Key check for the business charts (T-029): charts.json lists both datasets, every chart has its four
    keys with text, and every named PNG exists. Returns the parsed charts.json. Stops on any failure."""
    src = Path(src_dir)
    if not (src / "charts.json").exists():
        raise PrecomputeError(f"charts: {src / 'charts.json'} is missing; run notebooks/09_business_charts.ipynb")
    charts = json.loads((src / "charts.json").read_text())
    problems = []
    for ds in CHART_DATASETS:
        if not isinstance(charts.get(ds), list) or not charts[ds]:
            problems.append(f"{ds}: no charts")
            continue
        for c in charts[ds]:
            for k in CHART_KEYS:
                if not isinstance(c.get(k), str) or not c[k].strip():
                    problems.append(f"{ds}/{c.get('file')}: missing {k}")
            if c.get("file") and not (src / c["file"]).is_file():
                problems.append(f"{ds}: file {c['file']} not found")
    if problems:
        raise PrecomputeError(f"charts: {problems}")
    return charts


def copy_charts(src_dir, out_dir):
    """Copy charts.json and the PNGs it names to app/data/charts/ (the app shows them and computes nothing)."""
    import shutil
    charts = check_charts(src_dir)
    dest = Path(out_dir) / "charts"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(src_dir) / "charts.json", dest / "charts.json")
    names = [c["file"] for ds in CHART_DATASETS for c in charts[ds]]
    for f in names:
        shutil.copyfile(Path(src_dir) / f, dest / f)
    return [str(dest / "charts.json")] + [str(dest / f) for f in names]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "app" / "data"))
    ap.add_argument("--stage", type=int, default=2, choices=(1, 2))
    args = ap.parse_args(argv)
    inputs = load_inputs(default_paths(), stage=args.stage)
    files = build(inputs["frames"], inputs["bundles"], inputs["fairness"], inputs["metrics"], inputs["notes"],
                  hashes=inputs["hashes"], stage=args.stage)
    report = files.pop("_report")
    for p in write(files, args.out):
        print("wrote", p)
    for p in copy_charts(CHARTS_SRC, args.out):
        print("copied", p)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()

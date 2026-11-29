"""Precompute the app's data files (specs/app.md sections 2, 4.9, 4.10; D-120).

Runs on the owner's machine, where the raw data is. Prepares only inputs that need raw data;
it writes no scores. Structure (M4):
  load_inputs(paths) -> inputs   the only function that touches disk
  build(...)          -> files   pure; all checks; stops (raises PrecomputeError) on any failure
  write(files, out_dir)          writes app/data/

Stage 1 part (build step 1a): stage1_rows.parquet, thresholds.json (stage1), fairness.json
(stage1, plus model_a / model_b when given), metrics.json (when given), manifest.json.
Stage 2 hooks (build step 3a) are marked "STAGE 2 HOOK".

Run:  python3 -m app.precompute            (writes app/data/, prints the report)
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
        # STAGE 2 HOOK: "b": data/raw/ibm_ar.csv, "notes": data/synthetic/notes_masked.csv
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
    notes = None   # STAGE 2 HOOK: P.load_notes(...) plus regeneration inputs for the pinned-notes check
    return {"frames": {"a": a}, "bundles": bundles, "fairness": fairness, "metrics": metrics,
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


def build(frames, bundles, fairness, metrics=None, notes=None, *, hashes=None, run_date=None,
          stage=1, stage1_scores=None):
    """Build the app files from loaded inputs. Pure: no disk access. Raises PrecomputeError.

    frames: {"a": load_a output plus `currency`}; bundles: {"stage1": bundle, ...};
    fairness: {"stage1": dict, "model_a": dict|None, "model_b": dict|None}; metrics: dict|None;
    hashes: {bundle key: sha256}; stage1_scores: optional (scores, fold label) to skip retraining.
    Returns {file name: DataFrame|dict} plus "_report" (not written).
    """
    check_fairness(fairness)
    if metrics is not None:
        check_metrics(metrics, hashes=hashes)
    if stage >= 2:
        raise NotImplementedError("STAGE 2 HOOK: stage2_rows, pinned-notes check, N6 and pattern checks, whatif")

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
    labels = make_labels(a["customer_id"])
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
                  "model_a": None, "model_b": None,       # STAGE 2 HOOK
                  "cad_to_usd": CAD_TO_USD,
                  "cad_to_usd_source": "Approximate 2019 to 2020 average (coordinator, Nov 28, T-007; A-009)"}

    fair_out = {k: fairness.get(k) for k in FAIRNESS_MODELS}
    manifest = {
        "precompute_date": (run_date or dt.date.today()).isoformat(),
        "stage": stage,
        "first_replay_posting_date": rows["posting_date"].min().date().isoformat(),
        "bundles_sha256": {FAIRNESS_MODELS[k]: v for k, v in (hashes or {}).items()},
        "notes_masked_sha256": None,      # STAGE 2 HOOK (D-125)
        "files": ["stage1_rows.parquet", "thresholds.json", "fairness.json"] + (["metrics.json"] if metrics else []),
    }
    files = {"stage1_rows.parquet": rows, "thresholds.json": thresholds, "fairness.json": fair_out,
             "manifest.json": manifest}
    if metrics is not None:
        files["metrics.json"] = metrics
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
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "app" / "data"))
    ap.add_argument("--stage", type=int, default=1)
    args = ap.parse_args(argv)
    inputs = load_inputs(default_paths(), stage=args.stage)
    files = build(inputs["frames"], inputs["bundles"], inputs["fairness"], inputs["metrics"], inputs["notes"],
                  hashes=inputs["hashes"], stage=args.stage)
    report = files.pop("_report")
    for p in write(files, args.out):
        print("wrote", p)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()

"""Model evidence (specs/app.md 3.8; business req. 8; D-120).

Every figure on this page is read from ``metrics.json`` (spec 2.2),
``fairness.json`` (2.1) and ``thresholds.json`` in the app data folder, or from the
Evaluator's ``reports/evaluation/metrics.json`` once it exists. The page computes
no metric (specs/agents/app_engineer.md rule 2): it only formats stored values
(rounding, percent signs) and compares stored values with stored limits or with
zero to choose a wording.

The builders below are pure (dict in, rows or text out) so tests can check that
each figure equals the file.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from app import state as S
from app.screens import common as C

# ---------------------------------------------------------------- calibration sentence (D-140)
# Shown for a probability group whose average estimate is below its actual late rate by more
# than CALIBRATION_LOW_GAP (a share: 0.05 = 5 percentage points) and which holds at least
# CALIBRATION_LOW_MIN_INVOICES invoices.
CALIBRATION_LOW_TEXT = "Estimates in this range run a little low"
CALIBRATION_LOW_GAP = 0.05
CALIBRATION_LOW_MIN_INVOICES = 30

# ---------------------------------------------------------------- wording (spec 3.8, verbatim where quoted)

VALIDATION_LABEL = "Validation on the training period"
TEST_WAITING = "waiting for the Evaluator"
OPEN_FORECAST = "forecast only, no accuracy claim"
NOT_RELIABLE = "not statistically reliable"
INTERVAL_EXCLUDES_ZERO = "interval excludes zero"
SMALL_SAMPLE = "small sample"
SMALL_SAMPLE_UNDER = 30          # coordinator, Nov 28, T-007
DISCLOSURE = ("Stage 1 (the invoice set) and Stage 2 (the IBM set) are different invoices; "
              "their figures are not compared directly.")
NOT_DEFINED = "not defined"
# Contract section 6 rule 8 (review T-022 M1): in view above every Stage 2 result block.
STAGE2_SYNTHETIC = C.STAGE2_SYNTHETIC
STAGE2_KEYS = ("model_a", "model_b")

PLAIN = {
    "auc": "How well the model ranks a late invoice above an on-time one: 0.5 is a coin toss, "
           "1.0 is perfect.",
    "pr_auc": "How well the model finds late invoices without raising false alarms, over all "
              "cut-offs; a model with no skill scores about the actual late rate.",
    "precision_high": "Of the invoices labelled Likely late, the share actually late.",
    "recall_high": "Of all late invoices, the share labelled Likely late.",
    "top20_capture": "Share of all late invoices found by checking the riskiest 20%.",
    "predicted_vs_actual": "Average estimate against the real late rate; an average estimate "
                           "below the real rate means the probabilities run low.",
    "invoices": "Invoices with a known outcome in this fold; open (replay) invoices are never "
                "in any metric.",
    "high_cutoff": "Probability at or above which an invoice is labelled Likely late.",
}

STAGES = {
    "stage1": "Stage 1: logistic regression (the invoice set)",
    "model_b": "Stage 2: Model B, history plus notes (the IBM set)",
    "model_a": "Stage 2: Model A, history only (the IBM set)",
}
CARD_LABEL = {
    "stage1": "Model card: average of the 5 validation folds",
    "stage1_xgboost": "Model card: average of the 5 validation folds",
    "model_a": "Model card: average of folds 2 to 4",
    "model_b": "Model card: average of folds 2 to 4 (and of 5 note generations)",
}
FAIRNESS_TABLES = {
    "stage1": "Stage 1 logistic regression",
    "model_a": "Stage 2 Model A (history only)",
    "model_b": "Stage 2 Model B (history plus notes)",
}
GROUP_NAMES = {"business_code": "Business unit", "hist_group": "History group",
               "country_code": "Country"}
B_VS_A_METRICS = {"auc": "AUC", "pr_auc": "PR-AUC", "top20_capture": "Top-20% capture"}
INTEGRITY_FIELDS = [
    ("evaluation_period", "Evaluation period"),
    ("data_cutoff", "Data cut-off"),
    ("outcome_definition", "Outcome definition"),
    ("model_version", "Model version"),
    ("population", "Population"),
    ("method", "Method"),
    ("test_set_status", "Test-set status"),
]


# ---------------------------------------------------------------- formatting (display only)

def f3(v) -> str:
    return NOT_DEFINED if v is None else f"{float(v):.3f}"


def f2(v) -> str:
    return NOT_DEFINED if v is None else f"{float(v):.2f}"


def pct(v) -> str:
    return NOT_DEFINED if v is None else f"{float(v):.1%}"


def count(v) -> str:
    """Whole counts with thousands separators; a fractional count keeps one decimal."""
    v = float(v)
    return f"{int(v):,}" if v.is_integer() else f"{v:,.1f}"


def signed3(v) -> str:
    return f"{float(v):+.3f}"


def signed_pp(v_share) -> str:
    """A share difference shown in percentage points (display scaling only)."""
    return f"{float(v_share) * 100:+.1f} pp"


def whole(*values) -> bool:
    return all(v is not None and float(v).is_integer() for v in values)


# ---------------------------------------------------------------- file access

def evaluation_path() -> Path:
    """The Evaluator's test-set file (O4). EVALUATION_METRICS_PATH overrides the default."""
    return Path(os.environ.get("EVALUATION_METRICS_PATH")
                or S.REPO_ROOT / "reports" / "evaluation" / "metrics.json")


def load_json(path: Path):
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def load_metrics() -> dict | None:
    return load_json(Path(S.app_data_dir()) / "metrics.json")


# ---------------------------------------------------------------- builders (pure)

def progression(evaluation: dict | None) -> list[tuple[str, str]]:
    test = ("done: figures with real outcomes, from the Evaluator" if evaluation is not None
            else TEST_WAITING)
    return [
        ("Training", "done"),
        ("Validation", f"done: {VALIDATION_LABEL}"),
        ("Test set", test),
        ("Open invoices", OPEN_FORECAST),
    ]


def worked_capture(m: dict) -> str:
    """The top-20% capture as a worked calculation with the file's counts. When the
    20% counts are not whole (20% of the fold is not a whole number of invoices), the
    whole counts at the high cut-off are used instead, named as such."""
    t = m.get("top20") or {}
    if whole(t.get("flagged"), t.get("late_in_top20"), t.get("late_total")):
        return (f"Of the {count(t['late_total'])} invoices that turned out late on the last fold, "
                f"{count(t['late_in_top20'])} were in the riskiest 20% ({count(t['flagged'])} "
                f"invoices): {count(t['late_in_top20'])} ÷ {count(t['late_total'])} = "
                f"{pct(t['capture'])}.")
    h = m.get("high_counts") or {}
    head = (f"Top-20% capture is {pct(t.get('capture'))}. 20% of this fold is not a whole "
            "number of invoices, so the worked counts use the high cut-off instead")
    if whole(h.get("flagged"), h.get("late_flagged"), m.get("late")):
        return (f"{head}: of the {count(m['late'])} invoices that turned out late on the last "
                f"fold, {count(h['late_flagged'])} were labelled Likely late "
                f"({count(h['flagged'])} invoices at or above the high cut-off): "
                f"{count(h['late_flagged'])} ÷ {count(m['late'])} = {pct(m['recall_high'])}.")
    return head + "."


def precision_worked(m: dict) -> str:
    h = m.get("high_counts") or {}
    if whole(h.get("flagged"), h.get("late_flagged")):
        return (f"{count(h['late_flagged'])} of the {count(h['flagged'])} invoices labelled "
                f"Likely late were late: {pct(m['precision_high'])}.")
    return ""


def side_by_side(metrics: dict, key: str) -> pd.DataFrame:
    """One model's figures: last fold beside the card's fold-averaged figure, with a
    plain line for each."""
    m = metrics[key]
    card = m.get("card_validation") or {}
    rows = [
        ("AUC", f3(m["auc"]), f3(card.get("auc")), PLAIN["auc"]),
        ("PR-AUC", f3(m["pr_auc"]), f3(card.get("pr_auc")), PLAIN["pr_auc"]),
        ("Top-20% capture", pct(m["top20"]["capture"]), pct(card.get("top20_capture")),
         PLAIN["top20_capture"]),
        ("Precision at the high cut-off", pct(m["precision_high"]), "", PLAIN["precision_high"]),
        ("Recall at the high cut-off", pct(m["recall_high"]), "", PLAIN["recall_high"]),
        ("High cut-off", f3(m["high_cutoff"]), "", PLAIN["high_cutoff"]),
        ("Predicted vs actual late rate",
         f"{pct(m['mean_predicted'])} vs {pct(m['actual_late_rate'])}", "",
         PLAIN["predicted_vs_actual"]),
        ("Invoices evaluated", f"{count(m['invoices'])} ({count(m['late'])} late)", "",
         PLAIN["invoices"]),
    ]
    return pd.DataFrame(rows, columns=["Measure", "Last fold", CARD_LABEL.get(key, "Model card"),
                                       "What it means"])


def interval_includes_zero(line: dict) -> bool:
    """Read the stored flag; if absent, compare the stored interval ends with zero."""
    if "includes_zero" in line:
        return bool(line["includes_zero"])
    return float(line["ci_low"]) <= 0.0 <= float(line["ci_high"])


def b_vs_a_table(b_vs_a: dict) -> pd.DataFrame:
    rows = []
    for k, name in B_VS_A_METRICS.items():
        line = b_vs_a.get(k)
        if not line:
            continue
        share = k == "top20_capture"
        val = pct if share else f3
        diff_pp = (f"{float(line['diff_pp']):+.1f} pp" if "diff_pp" in line
                   else signed_pp(line["diff"]))
        rows.append({
            "Measure": name,
            "Model A (history only)": val(line["a"]),
            "Model B (history plus notes)": val(line["b"]),
            "Difference (B minus A)": signed3(line["diff"]),
            "Difference (percentage points)": diff_pp,
            "95% interval": (f"{signed3(line['ci_low'])} to {signed3(line['ci_high'])} "
                             f"({signed_pp(line['ci_low'])} to {signed_pp(line['ci_high'])})"),
            "Reading": NOT_RELIABLE if interval_includes_zero(line) else INTERVAL_EXCLUDES_ZERO,
        })
    return pd.DataFrame(rows)


def practical_line(b_vs_a: dict, invoices) -> str:
    n = b_vs_a.get("late_caught_diff")
    if n is None:
        return ""
    n = float(n)
    on = f" on the same {count(invoices)} invoices" if invoices is not None else ""
    if n == 0:
        return f"In practice: Model B and Model A find the same number of late invoices in their riskiest 20%{on}."
    word = "more" if n > 0 else "fewer"
    noun = "invoice" if abs(n) == 1 else "invoices"
    return (f"In practice: Model B finds {count(abs(n))} {word} late {noun} than Model A in its "
            f"riskiest 20%{on}.")


def runs_low(r: dict) -> bool:
    """D-140: the group's stored average estimate is below its stored actual late rate by more
    than the gap, and the group is large enough. A comparison of stored values, not a metric."""
    try:
        gap = float(r["actual_rate"]) - float(r["mean_predicted"])
        n = float(r["invoices"])
    except (KeyError, TypeError, ValueError):
        return False
    return gap > CALIBRATION_LOW_GAP + 1e-12 and n >= CALIBRATION_LOW_MIN_INVOICES


def _calibration_note(r: dict) -> str:
    notes = []
    if float(r["invoices"]) < SMALL_SAMPLE_UNDER:
        notes.append(SMALL_SAMPLE)
    if runs_low(r):
        notes.append(CALIBRATION_LOW_TEXT)
    return "; ".join(notes)


def calibration_table(m: dict) -> pd.DataFrame:
    rows = [{"Probability group": r["group"], "Invoices": count(r["invoices"]),
             "Average estimate": pct(r["mean_predicted"]), "Actual late rate": pct(r["actual_rate"]),
             "Note": _calibration_note(r)}
            for r in m.get("calibration") or []]
    return pd.DataFrame(rows, columns=["Probability group", "Invoices", "Average estimate",
                                       "Actual late rate", "Note"])


def calibration_line(m: dict) -> str:
    """Does a 70% estimate mean about 70% late? Read from the group holding 0.7."""
    row = next((r for r in m.get("calibration") or [] if str(r["group"]).startswith("0.7")), None)
    if row is None:
        return ("Does a 70% estimate mean about 70% late? Compare the average estimate with the "
                "actual late rate in each group.")
    note = f", {SMALL_SAMPLE}" if float(row["invoices"]) < SMALL_SAMPLE_UNDER else ""
    return (f"Does a 70% estimate mean about 70% late? In the {row['group']} group "
            f"({count(row['invoices'])} invoices{note}), the average estimate is "
            f"{pct(row['mean_predicted'])} and {pct(row['actual_rate'])} turned out late."
            + (f" {CALIBRATION_LOW_TEXT}." if runs_low(row) else ""))


def why_flagged(row: dict, limits: dict) -> str:
    """The two D-102 conditions with the stored ratios. A group is REVIEW only when
    both hold; the check itself is read from the file, never recomputed."""
    fa, fo = row.get("false_alarm_ratio"), row.get("flag_vs_own_late")
    lf = limits.get("false_alarm_ratio")
    lo = limits.get("flag_vs_own_late")
    cond1 = (f"false alarms {f2(fa)} times the overall rate (limit {f2(lf)})")
    cond2 = (f"flagged at {f2(fo)} times its own late rate (limit {f2(lo)})")
    if str(row.get("check", "")).upper() == "REVIEW":
        return f"Both conditions hold: {cond1}; {cond2}."
    above1 = None not in (fa, lf) and float(fa) > float(lf)
    above2 = None not in (fo, lo) and float(fo) > float(lo)
    if above1 and not above2:
        return f"Only one condition holds: {cond1}, but {cond2}."
    if above2 and not above1:
        return f"Only one condition holds: {cond2}, but {cond1}."
    return ""


def fairness_rule_line(fair: dict) -> str:
    """The D-102 rule in words, with the limits stored in the fairness file."""
    first = next((f for f in fair.values() if isinstance(f, dict) and f.get("limits")), {})
    lim = first.get("limits") or {}
    return (f"{VALIDATION_LABEL}. A group is REVIEW when both hold: its false-alarm rate is "
            f"above {f2(lim.get('false_alarm_ratio'))} times the overall (ALL) rate, and it is "
            f"flagged at more than {f2(lim.get('flag_vs_own_late'))} times its own late rate. "
            "Likely late invoices in a REVIEW group show the action \"review\". "
            f"\"{SMALL_SAMPLE}\": under {SMALL_SAMPLE_UNDER} invoices.")


def fairness_table(f: dict) -> pd.DataFrame:
    limits = f.get("limits") or {}
    rows = []
    for col, groups in (f.get("groups") or {}).items():
        overall = groups.get("ALL") or {}
        ordered = [k for k in groups if k != "ALL"] + (["ALL"] if "ALL" in groups else [])
        for value in ordered:
            r = groups[value]
            is_all = value == "ALL"
            rows.append({
                "Group type": GROUP_NAMES.get(col, col),
                "Group": "ALL (every invoice)" if is_all else str(value),
                "Invoices": count(r["invoices"]),
                "Late rate": pct(r.get("late_rate")),
                "Flag rate": pct(r.get("flag_rate")),
                "Flag rate, ALL": pct(overall.get("flag_rate")),
                "False-alarm rate": pct(r.get("false_alarm_rate")),
                "False-alarm rate, ALL": pct(overall.get("false_alarm_rate")),
                "False-alarm ratio (vs ALL)": f2(r.get("false_alarm_ratio")),
                "Flag rate ÷ own late rate": f2(r.get("flag_vs_own_late")),
                "Status": "REVIEW" if str(r.get("check", "")).upper() == "REVIEW" else "OK",
                "Why": "" if is_all else why_flagged(r, limits),
                "Sample": SMALL_SAMPLE if float(r["invoices"]) < SMALL_SAMPLE_UNDER else "",
            })
    return pd.DataFrame(rows)


def integrity_rows(entry: dict) -> pd.DataFrame:
    rows = []
    for k, label in INTEGRITY_FIELDS:
        if k not in entry:
            continue
        v = entry[k]
        if isinstance(v, dict):
            v = "; ".join(f"{kk}: {vv}" for kk, vv in v.items())
        rows.append({"Item": label, "Value": str(v)})
    return pd.DataFrame(rows, columns=["Item", "Value"])


def choice_line(metrics: dict) -> str:
    lr = (metrics["stage1"].get("card_validation") or {}).get("top20_capture")
    xgb = (metrics["stage1_xgboost"].get("card_validation") or {}).get("top20_capture")
    return (f"Why the app uses logistic regression (D-119): averaged over the validation folds it "
            f"catches {pct(lr)} of late invoices in the riskiest 20%, against {pct(xgb)} for "
            f"XGBoost, and it gives one probability per invoice.")


def xgb_table(metrics: dict) -> pd.DataFrame:
    rows = []
    for name, key in [("Logistic regression (used by the app)", "stage1"),
                      ("XGBoost (comparison only)", "stage1_xgboost")]:
        m = metrics[key]
        card = m.get("card_validation") or {}
        rows.append({"Model": name, "AUC, last fold": f3(m["auc"]),
                     "PR-AUC, last fold": f3(m["pr_auc"]),
                     "Top-20% capture, last fold": pct(m["top20"]["capture"]),
                     "AUC, card average": f3(card.get("auc")),
                     "PR-AUC, card average": f3(card.get("pr_auc")),
                     "Top-20% capture, card average": pct(card.get("top20_capture"))})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- render

def _table(df: pd.DataFrame) -> None:
    st.dataframe(df, hide_index=True, width="stretch")


def _synthetic_caption() -> None:
    st.caption(f"{C.TAG_SYNTHETIC}: {STAGE2_SYNTHETIC}")


def _model_block(metrics: dict, key: str) -> None:
    m = metrics[key]
    if key in STAGE2_KEYS:
        _synthetic_caption()
    st.markdown(f"**{STAGES[key]}**")
    st.caption(f"{VALIDATION_LABEL}. Fold: {m['fold']}")
    _table(side_by_side(metrics, key))
    st.write(worked_capture(m))
    p = precision_worked(m)
    if p:
        st.write(f"Precision at the high cut-off: {p}")


def render(data: dict) -> None:
    st.header("Model evidence")
    st.write(C.MASKED_LINE)
    metrics = load_metrics()
    evaluation = load_json(evaluation_path())

    # Progression
    st.subheader("Where the evidence stands")
    for i, (step, status) in enumerate(progression(evaluation), start=1):
        st.markdown(f"{i}. **{step}**: {status}")
    if evaluation is not None:
        st.markdown("**Test set (Evaluator, real outcomes)**")
        st.json(evaluation)

    if metrics is None:
        st.warning("Validation figures are not loaded yet (metrics.json is missing from the "
                   "app data folder).")
        return

    st.info(f"Every figure below unless marked otherwise: {VALIDATION_LABEL}. "
            "Open invoices are a forecast only and are never in any metric.")

    # Stage 1 and Stage 2 side by side
    st.subheader("How effective is each stage?")
    st.caption(DISCLOSURE)
    left, right = st.columns(2)
    with left:
        st.caption(C.TAG_ACTUAL)
        _model_block(metrics, "stage1")
        t = data.get("thresholds", {}).get("stage1") or {}
        if "high" in t:
            st.caption(f"The app's default high cut-off (thresholds.json): {f3(t['high'])}")
    with right:
        _model_block(metrics, "model_b")
        _model_block(metrics, "model_a")

    # Does Stage 2 add value
    st.subheader("Does Stage 2 add value?")
    st.caption(f"{VALIDATION_LABEL}. Model A against Model B on the same IBM-set invoices only. "
               f"{DISCLOSURE}")
    _synthetic_caption()
    bva = metrics.get("b_vs_a") or {}
    _table(b_vs_a_table(bva))
    res = next((v.get("resamples") for v in bva.values() if isinstance(v, dict) and "resamples" in v),
               None)
    st.caption("95% bootstrap interval on the same invoices"
               + (f", {count(res)} resamples" if res is not None else "")
               + f". \"{NOT_RELIABLE}\" means the interval includes zero, so the difference "
               "could be chance.")
    line = practical_line(bva, metrics["model_b"].get("invoices"))
    if line:
        st.write(line)

    # Calibration
    st.subheader("Calibration: do the probabilities mean what they say?")
    st.caption(VALIDATION_LABEL)
    for key in ("stage1", "model_b", "model_a"):
        m = metrics[key]
        if key in STAGE2_KEYS:
            _synthetic_caption()
        st.markdown(f"**{STAGES[key]}** (fold: {m['fold']})")
        _table(calibration_table(m))
        st.write(calibration_line(m))

    # Fairness
    st.subheader("Fairness (D-102)")
    fair = data.get("fairness") or {}
    st.caption(fairness_rule_line(fair))
    for key, name in FAIRNESS_TABLES.items():
        f = fair.get(key)
        if not f:
            st.caption(f"{name}: fairness table not loaded yet")
            continue
        if key in STAGE2_KEYS:
            _synthetic_caption()
        st.markdown(f"**{name}** (fold: {f.get('fold', '')}; flagged share {pct(f.get('flag_share'))})")
        _table(fairness_table(f))

    # XGBoost vs logistic
    if "stage1_xgboost" in metrics:
        st.subheader("XGBoost against logistic regression (Stage 1)")
        st.caption(f"{VALIDATION_LABEL}. Fold: {metrics['stage1_xgboost']['fold']}")
        _table(xgb_table(metrics))
        st.write(choice_line(metrics))

    # Integrity
    st.subheader("Can I trust the evaluation?")
    st.write("Test-set status: " + ("figures with real outcomes from the Evaluator, shown above"
                                    if evaluation is not None else TEST_WAITING))
    integrity = metrics.get("integrity") or {}
    names = {**STAGES, "stage1_xgboost": "Stage 1: XGBoost (comparison only)"}
    for key in ("stage1", "model_a", "model_b", "stage1_xgboost"):
        entry = integrity.get(key)
        if not entry:
            continue
        with st.expander(names.get(key, key), expanded=key == "stage1"):
            _table(integrity_rows(entry))
            lims = entry.get("limitations") or []
            if lims:
                st.markdown("**Limitations**\n" + "\n".join(f"- {x}" for x in lims))

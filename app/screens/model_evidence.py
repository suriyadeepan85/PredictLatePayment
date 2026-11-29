"""Model evidence tables (specs/app.md 3.8 and 11.6; business req. 8; D-120).

Since the first UX cut (11.6) these tables sit under "Technical details for reviewers" on the
Evidence and charts page, filtered to the locked dataset (11.1).

Every figure on this page is read from ``metrics.json`` (spec 2.2),
``fairness.json`` (2.1) and ``thresholds.json`` in the app data folder, or from the
Evaluator's ``reports/evaluation/metrics.json`` (test set, T-027). When that file holds the
Stage 1, Model A and Model B blocks, test figures lead and validation figures sit beside them,
labelled; otherwise the page shows validation only. The page computes
no metric (specs/agents/app_engineer.md rule 2): it only formats stored values
(rounding, percent signs) and compares stored values with stored limits or with
zero to choose a wording.

The builders below are pure (dict in, rows or text out) so tests can check that
each figure equals the file.
"""
from __future__ import annotations

import json
import os
import re
from decimal import ROUND_HALF_UP, Decimal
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

# ---------------------------------------------------------------- test-set wording (T-027, D-143)
# Shown when the Evaluator's reports/evaluation/metrics.json exists and holds the three stage
# blocks; otherwise the page shows validation only, as before T-028.
TEST_LABEL = "Test set (unseen invoices, real outcomes)"
TEST_DONE = "done: real outcomes, scored once (Nov 29)"
TEST_INCOMPLETE = ("The test-set file was found but does not hold the Stage 1, Model A and "
                   "Model B figures, so only validation figures are shown.")
TEST_REQUIRED = ("invoices", "late", "auc", "pr_auc", "top20", "mean_predicted",
                 "actual_late_rate")
TEST_BANNER = (f"Each result leads with the {TEST_LABEL}. Figures beside them marked "
               f"\"{VALIDATION_LABEL}\" are the earlier check, for comparison. Open invoices are "
               "a forecast only and are never in any metric.")
RELIABLE = "statistically reliable"
# Review T-025 n2: Model A uses no notes, so its results carry this caption, not the
# synthetic-notes one (which stays on Model B, the A vs B comparison and Model B's tables).
MODEL_A_CAPTION = "History only: no notes used; shown as the baseline for Stage 2."
VAL_LAST = f"{VALIDATION_LABEL} (last fold)"
BASELINE_COL = "Baseline for comparison (test set)"
BASELINE_NAME = {"stage1": "stage1_baseline", "model_a": "ibm_baseline",
                 "model_b": "ibm_baseline"}
BASELINE_LINE = ("Baseline: \"late last time\" (a customer's last invoice was late), scored on the "
                 "same test invoices; it has no cut-off, so no precision or recall.")
NO_CUTOFF = "no cut-off"
NOT_LOADED = "not loaded"
# D-146 (owner, Nov 29). {n} is the number of REVIEW groups in the test fairness file.
D146_LINE = ("Accepted with a condition: {n} invoice-day check groups fail our fairness rule; "
             "the app always routes them to review, never chase.")
# D-145 (owner, Nov 29). {val_late}: Model B's validation late rate; {test_flag}: Model B's test
# flag rate at that cut-off (fairness file, ALL row). Both read from the files.
D145_NOTE = ("The 'Likely late' line for history plus notes (today's score) was set on validation "
             "data where {val_late} of "
             "invoices were late, so on the test set it flags only {test_flag}. It was not moved "
             "after seeing test results.")
CEILING_LINE = ("Share of the evaluation-only reference model's gain that Model B recovers, "
                "(B minus A) ÷ (reference minus A); the evaluation-only reference model is given "
                "information the app never sees and is for evaluation only "
                "(test AUC {auc}): AUC {r_auc}, PR-AUC {r_pr}, top-20% capture {r_top}.")
XGB_TEST_LINE = ("On the test set: XGBoost AUC {x_auc} against {l_auc} for logistic regression; "
                 "top-20% capture {x_top} against {l_top}. The app's choice was made on validation "
                 "and was not changed after seeing test results.")
NUMBER_WORDS = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
                7: "seven", 8: "eight", 9: "nine", 10: "ten"}
TEST_INTEGRITY_FIELDS = [
    ("outcome_definition", "Outcome definition"),
    ("invoice_set_population", "Stage 1 test population"),
    ("ibm_population", "Stage 2 test population"),
    ("cutoffs", "Cut-offs"),
    ("notes", "Notes (Stage 2)"),
]
TEST_STATUS = "Test-set status: scored once with real outcomes; the figures are shown above."


# ---------------------------------------------------------------- formatting (display only)

def _half_up(v, places: int, scale: int = 1) -> str:
    """Round the stored decimal half up, as the Evaluator's report does (0.6435 shows 0.644, not
    the binary-float 0.643), so one stored value never shows two ways on the page."""
    d = Decimal(str(v)) * scale
    return f"{d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP):.{places}f}"


def f3(v) -> str:
    return NOT_DEFINED if v is None else _half_up(v, 3)


def f2(v) -> str:
    return NOT_DEFINED if v is None else _half_up(v, 2)


def pct(v) -> str:
    return NOT_DEFINED if v is None else _half_up(v, 1, 100) + "%"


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

def test_ready(evaluation) -> bool:
    """The Evaluator's file holds the Stage 1, Model A and Model B test blocks."""
    if not isinstance(evaluation, dict):
        return False
    return all(isinstance(evaluation.get(k), dict)
               and all(f in evaluation[k] for f in TEST_REQUIRED)
               for k in ("stage1", "model_a", "model_b"))


def progression(evaluation: dict | None) -> list[tuple[str, str]]:
    test = TEST_DONE if test_ready(evaluation) else TEST_WAITING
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


def b_vs_a_table(b_vs_a: dict, reliable: str = INTERVAL_EXCLUDES_ZERO) -> pd.DataFrame:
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
            "Reading": NOT_RELIABLE if interval_includes_zero(line) else reliable,
        })
    return pd.DataFrame(rows)


def practical_line(b_vs_a: dict, invoices) -> str:
    n = b_vs_a.get("late_caught_diff")
    if n is None:
        return ""
    n = float(n)
    on = f" on the same {count(invoices)} invoices" if invoices is not None else ""
    if n == 0:
        return ("In practice: history plus notes and history only find the same number of late "
                f"invoices in their riskiest 20%{on}.")
    word = "more" if n > 0 else "fewer"
    noun = "invoice" if abs(n) == 1 else "invoices"
    return (f"In practice: history plus notes finds {count(abs(n))} {word} late {noun} than "
            f"history only in its riskiest 20%{on}.")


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


def fairness_rule_line(fair: dict, label: str = VALIDATION_LABEL) -> str:
    """The D-102 rule in words, with the limits stored in the fairness file."""
    first = next((f for f in fair.values() if isinstance(f, dict) and f.get("limits")), {})
    lim = first.get("limits") or {}
    return (f"{label}. A group is REVIEW when both hold: its false-alarm rate is "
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


def integrity_rows(entry: dict, test_status: str | None = None) -> pd.DataFrame:
    """``test_status``: the Evaluator file's status, shown in place of the stored validation-time
    "not yet evaluated" once the test file exists (QA T-032 m2)."""
    rows = []
    for k, label in INTEGRITY_FIELDS:
        if k not in entry:
            continue
        v = entry[k]
        if k == "test_set_status" and test_status:
            v = test_status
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



# ---------------------------------------------------------------- test-set builders (pure, T-028)

def _with_counts(share, part, total) -> str:
    """A stored share with its stored whole counts, e.g. "63.8% (1,078 of 1,690)". Counts that
    are not whole (an expected count under tied scores) are left out."""
    if share is None:
        return NOT_DEFINED
    if whole(part, total):
        return f"{pct(share)} ({count(part)} of {count(total)})"
    return pct(share)


def _capture_cell(m: dict | None) -> str:
    if not m:
        return NOT_LOADED
    t = m.get("top20") or {}
    return _with_counts(t.get("capture"), t.get("late_in_top20"), t.get("late_total"))


def _cut(m: dict | None, field: str) -> str:
    """Precision or recall at the high cut-off with its counts; "no cut-off" for a baseline."""
    if not m:
        return NOT_LOADED
    if m.get("high_cutoff") is None:
        return NO_CUTOFF
    h = m.get("high_counts") or {}
    total = h.get("flagged") if field == "precision_high" else m.get("late")
    return _with_counts(m.get(field), h.get("late_flagged"), total)


def _num(m: dict | None, field: str) -> str:
    return NOT_LOADED if not m else f3(m.get(field))


def _pred_actual(m: dict | None) -> str:
    return (NOT_LOADED if not m
            else f"{pct(m.get('mean_predicted'))} vs {pct(m.get('actual_late_rate'))}")


def _invoices(m: dict | None) -> str:
    return NOT_LOADED if not m else f"{count(m['invoices'])} ({count(m['late'])} late)"


def test_side_by_side(evaluation: dict, metrics: dict | None, key: str) -> pd.DataFrame:
    """One model: test figures first, validation (last fold and card average) beside them, and
    the rule baseline on the same test invoices."""
    t = evaluation[key]
    v = (metrics or {}).get(key)
    card = (v or {}).get("card_validation") or {}
    b = evaluation.get(BASELINE_NAME[key])
    card_col = f"{VALIDATION_LABEL} ({CARD_LABEL.get(key, 'Model card')})"
    no_card = NOT_LOADED if not v else ""
    cut_b = NO_CUTOFF if b else NOT_LOADED
    rows = [
        ("AUC", _num(t, "auc"), _num(v, "auc"), f3(card.get("auc")) if v else NOT_LOADED,
         _num(b, "auc"), PLAIN["auc"]),
        ("PR-AUC", _num(t, "pr_auc"), _num(v, "pr_auc"),
         f3(card.get("pr_auc")) if v else NOT_LOADED, _num(b, "pr_auc"), PLAIN["pr_auc"]),
        ("Top-20% capture", _capture_cell(t), _capture_cell(v),
         pct(card.get("top20_capture")) if v else NOT_LOADED, _capture_cell(b),
         PLAIN["top20_capture"]),
        ("Precision at the high cut-off", _cut(t, "precision_high"), _cut(v, "precision_high"),
         no_card, _cut(b, "precision_high") if b else NOT_LOADED, PLAIN["precision_high"]),
        ("Recall at the high cut-off", _cut(t, "recall_high"), _cut(v, "recall_high"), no_card,
         _cut(b, "recall_high") if b else NOT_LOADED, PLAIN["recall_high"]),
        ("High cut-off", _num(t, "high_cutoff"), _num(v, "high_cutoff"), no_card, cut_b,
         PLAIN["high_cutoff"] + " Saved on validation; never set on the test set."),
        ("Predicted vs actual late rate", _pred_actual(t), _pred_actual(v), no_card,
         _pred_actual(b), PLAIN["predicted_vs_actual"]),
        ("Invoices evaluated", _invoices(t), _invoices(v), no_card, _invoices(b),
         PLAIN["invoices"]),
    ]
    return pd.DataFrame(rows, columns=["Measure", TEST_LABEL, VAL_LAST, card_col, BASELINE_COL,
                                       "What it means"])


def test_worked_capture(m: dict) -> str:
    """Test top-20% capture as a worked calculation with the file's whole counts."""
    t = m.get("top20") or {}
    if not whole(t.get("late_in_top20"), t.get("late_total")):
        return f"Test set: top-20% capture is {pct(t.get('capture'))}."
    return (f"Test set: of the {count(t['late_total'])} invoices that turned out late, "
            f"{count(t['late_in_top20'])} were in the riskiest 20% of the {count(m['invoices'])} "
            f"invoices: {count(t['late_in_top20'])} ÷ {count(t['late_total'])} = "
            f"{pct(t['capture'])}.")


def test_cutoff_worked(m: dict) -> list[str]:
    """Precision and recall at the saved high cut-off, worked with the file's counts."""
    h = m.get("high_counts") or {}
    if m.get("high_cutoff") is None or not whole(h.get("flagged"), h.get("late_flagged"),
                                                  m.get("late")):
        return []
    fl, lf, late = count(h["flagged"]), count(h["late_flagged"]), count(m["late"])
    return [
        (f"Test set, precision at the saved high cut-off ({f3(m['high_cutoff'])}): {lf} of the "
         f"{fl} invoices labelled Likely late were late: {lf} ÷ {fl} = {pct(m['precision_high'])}."),
        (f"Test set, recall at the same cut-off: {lf} of the {late} late invoices were labelled "
         f"Likely late: {lf} ÷ {late} = {pct(m['recall_high'])}."),
    ]


def test_practical_line(b_vs_a: dict, invoices, late) -> str:
    """The late-caught difference with both counts, and whether it is statistically reliable."""
    line = practical_line(b_vs_a, invoices)
    if not line:
        return ""
    lc = b_vs_a.get("late_caught") or {}
    if whole(lc.get("a"), lc.get("b"), late):
        line = (line[:-1] + f" ({count(lc['b'])} against {count(lc['a'])} of {count(late)} "
                "late).")
    top = b_vs_a.get("top20_capture")
    if isinstance(top, dict):
        word = NOT_RELIABLE if interval_includes_zero(top) else RELIABLE
        line += f" This difference is {word}."
    return line


def ceiling_line(evaluation: dict) -> str:
    r = evaluation.get("ceiling_recovery") or {}
    c = evaluation.get("ceiling") or {}
    if not r:
        return ""
    return CEILING_LINE.format(auc=f3(c.get("auc")), r_auc=pct(r.get("auc")),
                               r_pr=pct(r.get("pr_auc")), r_top=pct(r.get("top20_capture")))


def review_count(fair_stage1: dict) -> int:
    """Number of REVIEW groups, read from the file's list (or its REVIEW checks)."""
    if isinstance(fair_stage1.get("review"), list):
        return len(fair_stage1["review"])
    return sum(1 for groups in (fair_stage1.get("groups") or {}).values()
               for k, r in groups.items() if k != "ALL" and str(r.get("check")).upper() == "REVIEW")


def d146_line(evaluation: dict) -> str:
    f = ((evaluation.get("fairness") or {}).get("stage1")) or {}
    n = review_count(f)
    return D146_LINE.format(n=NUMBER_WORDS.get(n, str(n)))


def _all_flag_rate(fair: dict | None):
    for groups in ((fair or {}).get("groups") or {}).values():
        if "ALL" in groups:
            return groups["ALL"].get("flag_rate")
    return None


def d145_note(evaluation: dict, metrics: dict | None) -> str:
    """Model B's validation late rate (app metrics.json) and its test flag rate (the test
    fairness file's ALL row), both read from the files."""
    val = ((metrics or {}).get("model_b") or {}).get("actual_late_rate")
    flag = _all_flag_rate((evaluation.get("fairness") or {}).get("model_b"))
    val_t = NOT_DEFINED if val is None else f"{float(val):.0%}"
    return D145_NOTE.format(val_late=val_t, test_flag=pct(flag))


def fairness_heading(name: str, f: dict, label: str) -> str:
    """Table heading: which check, and how invoices were flagged (share or saved cut-off)."""
    how = (f"flagged share {pct(f.get('flag_share'))}" if f.get("flag_share") is not None
           else f"flag rule: {f.get('flag_rule', NOT_DEFINED)}")
    return f"**{name}** ({label}; {how})"


def test_xgb_table(evaluation: dict, metrics: dict | None) -> pd.DataFrame:
    rows = []
    for name, key in [("Logistic regression (used by the app)", "stage1"),
                      ("XGBoost (comparison only)", "stage1_xgboost")]:
        t = evaluation.get(key) or {}
        v = (metrics or {}).get(key) or {}
        card = v.get("card_validation") or {}
        rows.append({"Model": name,
                     "AUC, test": f3(t.get("auc")),
                     "Top-20% capture, test": _capture_cell(t) if t else NOT_LOADED,
                     "AUC, validation card average": f3(card.get("auc")),
                     "Top-20% capture, validation card average": pct(card.get("top20_capture"))})
    return pd.DataFrame(rows)


def xgb_test_line(evaluation: dict) -> str:
    lr, xg = evaluation.get("stage1") or {}, evaluation.get("stage1_xgboost") or {}
    if not xg:
        return ""
    return XGB_TEST_LINE.format(x_auc=f3(xg.get("auc")), l_auc=f3(lr.get("auc")),
                                x_top=pct((xg.get("top20") or {}).get("capture")),
                                l_top=pct((lr.get("top20") or {}).get("capture")))


def test_integrity_rows(evaluation: dict) -> pd.DataFrame:
    ig = evaluation.get("integrity") or {}
    rows = [{"Item": label, "Value": str(ig[k])} for k, label in TEST_INTEGRITY_FIELDS if k in ig]
    for key, name in (("stage1", "Stage 1 logistic"), ("stage1_xgboost", "Stage 1 XGBoost"),
                      ("model_a", "Model A"), ("model_b", "Model B"), ("ceiling", "Ceiling")):
        mv = (evaluation.get(key) or {}).get("model_version") or {}
        if mv.get("bundle_sha256"):
            rows.append({"Item": f"Model version: {name}",
                         "Value": f"{mv.get('model', key)}; bundle_sha256: {mv['bundle_sha256']}"})
    return pd.DataFrame(rows, columns=["Item", "Value"])


# ---------------------------------------------------------------- render

def _table(df: pd.DataFrame) -> None:
    st.dataframe(df, hide_index=True, width="stretch")


def _synthetic_caption() -> None:
    st.caption(f"{C.TAG_SYNTHETIC}: {STAGE2_SYNTHETIC}")


def _model_a_caption() -> None:
    st.caption(MODEL_A_CAPTION)


def _stage2_caption(key: str) -> None:
    """Model B carries the synthetic-notes caption; Model A the history-only one."""
    if key == "model_a":
        _model_a_caption()
    elif key in STAGE2_KEYS:
        _synthetic_caption()


def _model_block(metrics: dict, key: str) -> None:
    m = metrics[key]
    _stage2_caption(key)
    st.markdown(f"**{STAGES[key]}**")
    st.caption(f"{VALIDATION_LABEL}. Fold: {m['fold']}")
    _table(side_by_side(metrics, key))
    st.write(worked_capture(m))
    p = precision_worked(m)
    if p:
        st.write(f"Precision at the high cut-off: {p}")


def _test_model_block(evaluation: dict, metrics: dict | None, key: str) -> None:
    t = evaluation[key]
    _stage2_caption(key)
    st.markdown(f"**{STAGES[key]}**")
    val_fold = ((metrics or {}).get(key) or {}).get("fold")
    st.caption(f"{TEST_LABEL}: {t.get('fold', '')}"
               + (f". Beside it, {VALIDATION_LABEL}: fold {val_fold}" if val_fold else ""))
    _table(test_side_by_side(evaluation, metrics, key))
    st.write(test_worked_capture(t))
    for line in test_cutoff_worked(t):
        st.write(line)
    if key == "model_b":
        st.info(d145_note(evaluation, metrics))


def _group(title: str):
    """A bordered group with a bold title. The details sit inside the page's "Technical details
    for reviewers" expander (11.6), and Streamlit does not nest expanders."""
    c = st.container(border=True)
    c.markdown(f"**{title}**")
    return c


def _calibration_tables(source: dict, label: str, keys=("stage1", "model_b", "model_a")) -> None:
    for key in keys:
        m = source.get(key)
        if not m:
            continue
        _stage2_caption(key)
        st.markdown(f"**{STAGES[key]}** ({label}; fold: {m.get('fold', '')})")
        _table(calibration_table(m))
        st.write(calibration_line(m))


def _fairness_tables(fair: dict, label: str, keys=tuple(FAIRNESS_TABLES)) -> None:
    for key in keys:
        name = FAIRNESS_TABLES[key]
        f = fair.get(key)
        if not f:
            st.caption(f"{name}: fairness table not loaded yet")
            continue
        _stage2_caption(key)
        st.markdown(fairness_heading(name, f, label))
        _table(fairness_table(f))


def evaluator_test_status(evaluation: dict | None) -> str | None:
    """The Evaluator file's own test-set status (verdict.test_set_use), else the done line."""
    if not test_ready(evaluation):
        return None
    use = ((evaluation.get("verdict") or {}).get("test_set_use"))
    return f"{use}; {TEST_DONE}" if use else TEST_DONE


def _integrity_groups(metrics: dict, keys, test_status: str | None = None) -> None:
    integrity = metrics.get("integrity") or {}
    names = {**STAGES, "stage1_xgboost": "Stage 1: XGBoost (comparison only)"}
    for key in keys:
        entry = integrity.get(key)
        if not entry:
            continue
        with _group(names.get(key, key)):
            _table(integrity_rows(entry, test_status).map(C.plain))
            lims = entry.get("limitations") or []
            if lims:
                st.markdown("**Limitations**\n" + "\n".join(f"- {C.plain(x)}" for x in lims))


# Which stored blocks belong to which dataset (11.1: nothing from the other dataset).
DATASET_KEYS = {"invoice_set": ("stage1",), "ibm_set": ("model_b", "model_a")}
NAMES_LINE = "In these tables, \"Stage 1\" is the invoice-day check and \"Stage 2\" the 10-day check."
TEST_INTEGRITY_BY_SET = {"invoice_set": ("outcome_definition", "invoice_set_population", "cutoffs"),
                         "ibm_set": ("outcome_definition", "ibm_population", "cutoffs", "notes")}
MODEL_VERSIONS_BY_SET = {"invoice_set": (("stage1", "Stage 1 logistic"), ("stage1_xgboost", "Stage 1 XGBoost")),
                         "ibm_set": (("model_a", "Model A"), ("model_b", "Model B"), ("ceiling", "Ceiling"))}


def _no_flag_count(text: str) -> str:
    """The Evaluator's population line counts the hidden dispute flag ("102 disputed"); the
    word and its count stay off every screen (QA T-032 m1 test)."""
    return re.sub(r";\s*[\d,]+ disputed", "", text)


def test_integrity_rows_for(evaluation: dict, ds: str) -> pd.DataFrame:
    """The test integrity fields and model versions of one dataset, in plain words."""
    ig = evaluation.get("integrity") or {}
    labels = dict(TEST_INTEGRITY_FIELDS)
    rows = [{"Item": labels[k], "Value": _no_flag_count(C.plain(ig[k]))}
            for k in TEST_INTEGRITY_BY_SET[ds] if k in ig]
    for key, name in MODEL_VERSIONS_BY_SET[ds]:
        mv = (evaluation.get(key) or {}).get("model_version") or {}
        if mv.get("bundle_sha256"):
            rows.append({"Item": f"Model version: {name}",
                         "Value": f"{mv.get('model', key)}; bundle_sha256: {mv['bundle_sha256']}"})
    return pd.DataFrame(rows, columns=["Item", "Value"])


def render_details(data: dict, ds: str) -> None:
    """The evidence tables (T-028) for the locked dataset, shown inside the "Technical details
    for reviewers" expander of the Evidence and charts page (11.6)."""
    st.caption(NAMES_LINE)
    metrics = load_metrics()
    evaluation = load_json(evaluation_path())
    st.markdown("**Where the evidence stands**")
    for i, (step, status) in enumerate(progression(evaluation), start=1):
        st.markdown(f"{i}. **{step}**: {status}")
    if test_ready(evaluation):
        _render_test(data, metrics, evaluation, ds)
        return
    if evaluation is not None:
        st.warning(TEST_INCOMPLETE)
    _render_validation(data, metrics, ds)


def _render_test(data: dict, metrics: dict | None, evaluation: dict, ds: str) -> None:
    """Test figures lead; validation figures sit beside them, labelled."""
    ibm = ds == "ibm_set"
    keys = DATASET_KEYS[ds]
    if metrics is None:
        st.warning("Validation figures are not loaded (metrics.json is missing from the app data "
                   "folder); only test-set figures are shown.")
    st.info(TEST_BANNER)

    st.subheader("How effective is the model?")
    st.caption(BASELINE_LINE)
    if not ibm:
        st.caption(C.TAG_ACTUAL)
    for key in keys:
        _test_model_block(evaluation, metrics, key)
        if key == "stage1":
            t = data.get("thresholds", {}).get("stage1") or {}
            if "high" in t:
                st.caption(f"The app's default high cut-off (thresholds.json): {f3(t['high'])}")

    if ibm:
        st.subheader("Does the 10-day check add value?")
        st.caption(f"{TEST_LABEL}. Model A against Model B on the same IBM-set invoices only.")
        _synthetic_caption()
        bva = evaluation.get("b_vs_a") or {}
        _table(b_vs_a_table(bva, RELIABLE))
        res = next((v.get("resamples") for v in bva.values() if isinstance(v, dict) and "resamples" in v),
                   None)
        st.caption("95% bootstrap interval on the same invoices"
                   + (f", {count(res)} resamples" if res is not None else "")
                   + f". \"{RELIABLE}\" means the interval excludes zero; \"{NOT_RELIABLE}\" means it "
                   "includes zero, so the difference could be chance.")
        mb = evaluation["model_b"]
        line = test_practical_line(bva, mb.get("invoices"), mb.get("late"))
        if line:
            st.write(line)
        cl = ceiling_line(evaluation)
        if cl:
            st.write(cl)
        vbva = (metrics or {}).get("b_vs_a")
        if vbva:
            st.markdown(f"**{VALIDATION_LABEL}** (for comparison)")
            _synthetic_caption()
            _table(b_vs_a_table(vbva))
            vline = practical_line(vbva, (metrics.get("model_b") or {}).get("invoices"))
            if vline:
                st.write(vline)

    st.subheader("Calibration: do the probabilities mean what they say?")
    st.caption(TEST_LABEL)
    _calibration_tables(evaluation, TEST_LABEL, keys)
    if metrics:
        with _group(f"{VALIDATION_LABEL}: calibration tables"):
            _calibration_tables(metrics, VALIDATION_LABEL, keys)

    st.subheader("Fairness (D-102)")
    tfair = evaluation.get("fairness") or {}
    st.caption(fairness_rule_line(tfair, TEST_LABEL))
    if not ibm:
        st.warning(d146_line(evaluation))
    _fairness_tables(tfair, TEST_LABEL, keys)
    vfair = data.get("fairness") or {}
    if vfair:
        with _group(f"{VALIDATION_LABEL}: fairness tables"):
            st.caption(fairness_rule_line(vfair))
            _fairness_tables(vfair, VALIDATION_LABEL, keys)

    if not ibm and "stage1_xgboost" in evaluation:
        st.subheader("XGBoost against logistic regression")
        _table(test_xgb_table(evaluation, metrics))
        if metrics and "stage1_xgboost" in metrics:
            st.write(choice_line(metrics))
        st.write(xgb_test_line(evaluation))

    st.subheader("Can I trust the evaluation?")
    st.write(TEST_STATUS)
    with _group(TEST_LABEL):
        _table(test_integrity_rows_for(evaluation, ds))
    if metrics:
        _integrity_groups(metrics, keys + (("stage1_xgboost",) if not ibm else ()),
                          evaluator_test_status(evaluation))


def _render_validation(data: dict, metrics: dict | None, ds: str) -> None:
    """No usable test-set file: validation figures only (the page before T-028)."""
    ibm = ds == "ibm_set"
    keys = DATASET_KEYS[ds]
    if metrics is None:
        st.warning("Validation figures are not loaded yet (metrics.json is missing from the "
                   "app data folder).")
        return
    st.info(f"Every figure below unless marked otherwise: {VALIDATION_LABEL}. "
            "Open invoices are a forecast only and are never in any metric.")

    st.subheader("How effective is the model?")
    if not ibm:
        st.caption(C.TAG_ACTUAL)
    for key in keys:
        _model_block(metrics, key)
        if key == "stage1":
            t = data.get("thresholds", {}).get("stage1") or {}
            if "high" in t:
                st.caption(f"The app's default high cut-off (thresholds.json): {f3(t['high'])}")

    if ibm:
        st.subheader("Does the 10-day check add value?")
        st.caption(f"{VALIDATION_LABEL}. Model A against Model B on the same IBM-set invoices only.")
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

    st.subheader("Calibration: do the probabilities mean what they say?")
    st.caption(VALIDATION_LABEL)
    for key in keys:
        m = metrics[key]
        _stage2_caption(key)
        st.markdown(f"**{STAGES[key]}** (fold: {m['fold']})")
        _table(calibration_table(m))
        st.write(calibration_line(m))

    st.subheader("Fairness (D-102)")
    fair = data.get("fairness") or {}
    st.caption(fairness_rule_line(fair))
    for key in keys:
        name = FAIRNESS_TABLES[key]
        f = fair.get(key)
        if not f:
            st.caption(f"{name}: fairness table not loaded yet")
            continue
        _stage2_caption(key)
        st.markdown(f"**{name}** (fold: {f.get('fold', '')}; flagged share {pct(f.get('flag_share'))})")
        _table(fairness_table(f))

    if not ibm and "stage1_xgboost" in metrics:
        st.subheader("XGBoost against logistic regression")
        st.caption(f"{VALIDATION_LABEL}. Fold: {metrics['stage1_xgboost']['fold']}")
        _table(xgb_table(metrics))
        st.write(choice_line(metrics))

    st.subheader("Can I trust the evaluation?")
    st.write("Test-set status: " + TEST_WAITING)
    _integrity_groups(metrics, keys + (("stage1_xgboost",) if not ibm else ()))

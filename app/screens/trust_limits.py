"""Trust and limits (specs/app.md 11.7; D-145, D-146).

Every figure is read from the Evaluator's ``reports/evaluation/metrics.json`` or the app data
files, formatted only; the page computes no metric.
"""
from __future__ import annotations

import streamlit as st

from app.screens import common as C
from app.screens import invoice_detail as D
from app.screens import model_evidence as ME

CANNOT_YET = [
    "Read real customer notes: the notes here are synthetic, read by a rules-based stand-in.",
    "Fix the fairness gaps: groups that fail the check are routed to a person, not corrected "
    "(next step: separate cut-offs per group, or retraining with fairness limits).",
    "Retrain at a client: the models were built once on public data; a client would retrain and "
    "re-test on its own recent invoices.",
    "Put a money figure on business impact: there are no cost figures yet for chasing, "
    "missing or delaying a payment.",
    "Send anything: reminders are drafts only.",
]
KEY = {"invoice_set": "stage1", "ibm_set": "model_b"}
TEST_MISSING = f"Test-set results: {ME.TEST_WAITING}."


def tested_lines(evaluation: dict | None, ds: str) -> list[str]:
    """Headline test figures for the locked dataset, read from the Evaluator's file."""
    if not ME.test_ready(evaluation):
        return [TEST_MISSING]
    t = evaluation[KEY[ds]]
    lines = [ME.test_worked_capture(t), *ME.test_cutoff_worked(t),
             f"Ranking score (AUC, 0.5 is a coin toss and 1.0 is perfect): {ME.f3(t.get('auc'))}."]
    if ds == "ibm_set":
        bva = evaluation.get("b_vs_a") or {}
        line = ME.test_practical_line(bva, t.get("invoices"), t.get("late"))
        if line:
            lines.append(line)
        lines.append(ME.d145_note(evaluation, ME.load_metrics()))
    return lines


def fairness_line(evaluation: dict | None, data: dict, ds: str) -> str:
    if ds == "invoice_set":
        if ME.test_ready(evaluation):
            return ME.d146_line(evaluation)
        n = ME.review_count((data.get("fairness") or {}).get("stage1") or {})
        return (f"{ME.VALIDATION_LABEL}: {ME.NUMBER_WORDS.get(n, n)} groups fail the fairness "
                "check; the app always routes them to review, never chase.")
    fair = ((evaluation or {}).get("fairness") or {}).get("model_b") if ME.test_ready(evaluation) \
        else (data.get("fairness") or {}).get("model_b")
    n = ME.review_count(fair or {})
    if n == 0:
        return ("Fairness checked: no group fails the check, so no group is routed to "
                "review by our fairness rule.")
    return (f"Fairness checked: {ME.NUMBER_WORDS.get(n, n)} groups fail the check; the "
            "app always routes them to review, never chase.")


def render(data: dict, ds: str) -> None:
    st.header("Trust and limits")
    st.write(C.MASKED_LINE)
    evaluation = ME.load_json(ME.evaluation_path())

    st.subheader("Tested once on unseen invoices")
    st.caption(f"{ME.TEST_LABEL}. The cut-offs were saved before the test and never moved.")
    if ds == "ibm_set":
        st.caption(C.STAGE2_SYNTHETIC)
    st.markdown("\n".join(f"- {x}" for x in tested_lines(evaluation, ds)))

    st.subheader("Fairness checked")
    st.write(fairness_line(evaluation, data, ds))
    st.caption("A group fails when its false alarms are more than 1.25 times the overall rate and "
               "it is flagged more than 1.25 times as often as it really pays late (our fairness rule).")

    st.subheader("A person approves every message")
    st.write(D.NOTICE)

    if ds == "ibm_set":
        st.subheader("Notes and the 10-day check")
        st.write(C.STAGE2_SYNTHETIC)
    else:
        C.na_box(C.NA_REASONS["no_notes"], "Notes and the 10-day check")

    st.subheader("What this cannot do yet")
    st.markdown("\n".join(f"- {x}" for x in CANNOT_YET))

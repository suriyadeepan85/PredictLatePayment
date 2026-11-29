"""D-102 fairness rule (T-004). No raw data needed."""
import json
import pandas as pd
import pytest

from src.model.train import fairness_check, fairness_report


def _rates():
    # false_alarm_ratio vs overall; flag_vs_own_late = flag_rate / late_rate
    return pd.DataFrame({
        "invoices":          [100, 100, 100, 100, 400],
        "late_rate":         [0.30, 0.50, 0.20, 0.40, 0.35],
        "flag_rate":         [0.60, 0.40, 0.60, 0.50, 0.20],
        "false_alarm_rate":  [0.20, 0.20, 0.10, 0.10, 0.10],
        "miss_rate":         [0.10, 0.60, 0.10, 0.20, 0.50],
        "false_alarm_ratio": [2.00, 2.00, 1.00, 1.25, 1.00],
    }, index=["both_fail", "only_false_alarm", "only_flag_vs_late", "at_limit", "ALL"])


def test_review_only_when_both_conditions_fail():
    out = fairness_check(_rates())
    assert out.loc["both_fail", "flag_vs_own_late"] == 2.0
    assert out.loc["both_fail", "check"] == "REVIEW"
    assert out.loc["only_false_alarm", "check"] == "ok"      # flag 0.4 < own late 0.5
    assert out.loc["only_flag_vs_late", "check"] == "ok"     # false alarms at the overall rate
    assert out.loc["at_limit", "check"] == "ok"              # 1.25 exactly is not above 1.25
    assert out.loc["ALL", "check"] == "ok"


def test_report_records_rule_fold_and_groups():
    t = fairness_check(_rates())
    rep = fairness_report({"business_code": t}, model="stage1_xgboost", fold="5")
    json.dumps(rep)                                           # must be JSON-serialisable
    assert rep["rule"] == "D-102" and rep["fold"] == "5"
    row = rep["groups"]["business_code"]["both_fail"]
    assert row["check"] == "REVIEW" and row["false_alarm_ratio"] == 2.0 and row["flag_vs_own_late"] == 2.0
    assert set(row) >= {"invoices", "late_rate", "flag_rate", "false_alarm_rate", "miss_rate"}


def test_a13_zero_late_rate_groups():
    """A13 (m1): a never-late group with all invoices flagged is REVIEW when its false-alarm ratio is
    above 1.25; a never-late, never-flagged group is ok; their flag-vs-own-late ratios are null."""
    rates = pd.DataFrame({
        "invoices":          [10, 10, 80, 100],
        "late_rate":         [0.0, 0.0, 0.25, 0.20],
        "flag_rate":         [1.0, 0.0, 0.125, 0.20],
        "false_alarm_rate":  [1.0, 0.0, 0.05, 0.125],
        "miss_rate":         [0.0, 0.0, 0.5, 0.5],
        "false_alarm_ratio": [8.0, 0.0, 0.4, 1.0],
    }, index=["never_late_all_flagged", "never_late_never_flagged", "other", "ALL"])
    out = fairness_check(rates)
    assert out.loc["never_late_all_flagged", "check"] == "REVIEW"
    assert out.loc["never_late_never_flagged", "check"] == "ok"
    rep = fairness_report({"business_code": out}, model="stage1_logistic", fold="5")
    json.dumps(rep, allow_nan=False)                         # no NaN or inf in the file
    g = rep["groups"]["business_code"]
    assert g["never_late_all_flagged"]["flag_vs_own_late"] is None
    assert g["never_late_never_flagged"]["flag_vs_own_late"] is None
    assert g["never_late_all_flagged"]["false_alarm_ratio"] == 8.0


def test_a14_invoice_level_rates():
    """A14 (m2): 10 invoices, exactly 2 flagged by group_rates; hand-computed rates and checks."""
    from src.model.train import fairness_table, group_rates
    df = pd.DataFrame({
        "score": [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05],
        "late":  [0,   0,   1,   1,   0,   0,   1,   0,   0,   0],
        "unit":  ["A", "A", "B", "A", "A", "B", "B", "A", "B", "B"],
    })
    r = group_rates(df, "score", "unit")
    assert r.loc["ALL", "flag_rate"] * len(df) == 2              # exactly the top 20%
    t = fairness_table(df, "score", "unit")
    # A: rows 0,1,3,4,7; late 1 of 5; flagged rows 0,1 (both on time); 4 on time
    assert t.loc["A", "invoices"] == 5
    assert t.loc["A", "late_rate"] == pytest.approx(0.2)
    assert t.loc["A", "flag_rate"] == pytest.approx(0.4)
    assert t.loc["A", "false_alarm_rate"] == pytest.approx(0.5)
    assert t.loc["A", "miss_rate"] == pytest.approx(1.0)
    # ALL: 3 late of 10; 2 false alarms among 7 on time
    assert t.loc["ALL", "late_rate"] == pytest.approx(0.3)
    assert t.loc["ALL", "false_alarm_rate"] == pytest.approx(2 / 7)
    assert t.loc["A", "false_alarm_ratio"] == pytest.approx(0.5 / (2 / 7))   # 1.75
    assert t.loc["A", "flag_vs_own_late"] == pytest.approx(2.0)
    assert t.loc["A", "check"] == "REVIEW"
    # B: rows 2,5,6,8,9; late 2 of 5; none flagged
    assert t.loc["B", "late_rate"] == pytest.approx(0.4)
    assert t.loc["B", "flag_rate"] == 0 and t.loc["B", "false_alarm_rate"] == 0 and t.loc["B", "miss_rate"] == 1.0
    assert t.loc["B", "false_alarm_ratio"] == 0 and t.loc["B", "check"] == "ok"
    assert t.loc["ALL", "false_alarm_ratio"] == pytest.approx(1.0) and t.loc["ALL", "check"] == "ok"

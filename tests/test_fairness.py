"""D-102 fairness rule (T-004). No raw data needed."""
import json
import pandas as pd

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

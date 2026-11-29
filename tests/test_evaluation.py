"""Pure helpers of the one-time test-set evaluation (T-027, src/model/evaluate.py). Hand-made data."""
import numpy as np
import pandas as pd
import pytest

from src.model import evaluate as E
from src.model import train as T


def test_split_metrics_uses_the_given_cutoff_not_the_scores():
    y = [1, 0, 1, 0, 0, 1, 0, 0, 0, 0]
    s = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05]
    m = E.split_metrics(y, s, 0.65, "test", {"model": "x", "bundle_sha256": "abc"})
    # flagged at 0.65 (saved cut-off): 0.9, 0.8, 0.7 -> 3 flagged, 2 late; recall 2 of 3
    assert m["high_counts"] == {"flagged": 3, "late_flagged": 2}
    assert m["precision_high"] == pytest.approx(0.6667) and m["recall_high"] == pytest.approx(0.6667)
    assert m["high_cutoff"] == 0.65 and m["split"] == "test" and m["invoices"] == 10 and m["late"] == 3
    # top 20% = 2 invoices (0.9, 0.8), 1 late of 3
    assert m["top20"] == {"flagged": 2, "late_in_top20": 1, "late_total": 3, "capture": pytest.approx(0.3333)}
    assert m["model_version"] == {"model": "x", "bundle_sha256": "abc"}
    keys_val = {"fold", "invoices", "late", "auc", "pr_auc", "high_cutoff", "precision_high", "recall_high",
                "high_counts", "top20", "mean_predicted", "actual_late_rate", "calibration"}
    assert keys_val <= set(m)


def test_split_metrics_without_cutoff_has_no_precision():
    m = E.split_metrics([1, 0, 0, 1], [0.9, 0.1, 0.2, 0.8], None, "test", {})
    assert m["high_cutoff"] is None and m["precision_high"] is None and m["recall_high"] is None
    assert m["auc"] == 1.0


def test_rates_at_cutoff_flags_by_fixed_line():
    df = pd.DataFrame({"g": ["a", "a", "a", "b", "b", "b"],
                       "late": [1, 0, 0, 0, 0, 1],
                       "score": [0.9, 0.8, 0.1, 0.7, 0.2, 0.1]})
    r = E.rates_at_cutoff(df, "score", "g", 0.5)
    # flagged: rows 0, 1, 3. Overall: 4 on time, 2 false alarms -> 0.5. Group a: 2 on time, 1 false alarm -> 0.5
    assert r.loc["ALL", "false_alarm_rate"] == pytest.approx(0.5)
    assert r.loc["a", "false_alarm_rate"] == pytest.approx(0.5) and r.loc["a", "miss_rate"] == 0
    assert r.loc["b", "flag_rate"] == pytest.approx(1 / 3) and r.loc["b", "miss_rate"] == 1
    assert r.loc["a", "false_alarm_ratio"] == pytest.approx(1.0)
    # the line is fixed: raising every score above it flags everything, whatever the share
    r2 = E.rates_at_cutoff(df.assign(score=df["score"] + 1), "score", "g", 0.5)
    assert r2.loc["ALL", "flag_rate"] == 1.0


def test_rates_at_cutoff_feeds_d102_check():
    df = pd.DataFrame({"g": ["a"] * 4 + ["b"] * 4, "late": [0, 0, 0, 1, 0, 0, 0, 1],
                       "score": [0.9, 0.9, 0.1, 0.9, 0.1, 0.1, 0.1, 0.9]})
    t = T.fairness_check(E.rates_at_cutoff(df, "score", "g", 0.5))
    # a: false alarms 2 of 3 (overall 2 of 6 -> ratio 2.0), flag rate 0.75 vs own late 0.25 -> REVIEW
    assert t.loc["a", "check"] == "REVIEW" and t.loc["b", "check"] == "ok"
    assert E.any_review({"g": t}) == ["g a"]


def test_ceiling_recovery():
    assert E.ceiling_recovery(0.70, 0.75, 0.80) == pytest.approx(0.5)
    assert E.ceiling_recovery(0.70, 0.68, 0.80) == pytest.approx(-0.2)
    assert E.ceiling_recovery(0.70, 0.75, 0.70) is None


def test_m2_status():
    assert E.m2_status(0.03, 0.01, 0.05) == "pass"
    assert E.m2_status(0.03, -0.01, 0.05) == "not shown"
    assert E.m2_status(-0.01, -0.03, 0.01) == "fail"


def test_leakage_alarm():
    assert not E.leakage_alarm(0.80, 0.85)
    assert E.leakage_alarm(0.96, 0.99)
    assert E.leakage_alarm(0.86, 0.85)


def test_strip_versions():
    m = {"a": {"auc": 0.8, "model_version": {"bundle_sha256": "x"}}, "l": [{"model_version": 1, "k": 2}]}
    assert E.strip_versions(m) == {"a": {"auc": 0.8}, "l": [{"k": 2}]}

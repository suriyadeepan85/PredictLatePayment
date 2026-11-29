"""Evidence metric helpers (specs/app.md 2.2, T-016). Hand-made data; expected values worked out by hand."""
import json

import numpy as np
import pytest

from src.model import train as T


def test_high_cutoff_matches_precompute_rule():
    # 0.8 quantile of 0.1..0.5 with linear interpolation: 0.4 + 0.2 * 0.1 = 0.42 (same literal as precompute)
    assert T.high_cutoff([0.1, 0.2, 0.3, 0.4, 0.5]) == pytest.approx(0.42)


def test_precision_recall_at_cutoff():
    y = [1, 0, 1, 0, 0, 1]
    s = [0.9, 0.8, 0.7, 0.3, 0.2, 0.1]
    r = T.precision_recall_at(y, s, 0.7)            # cut-off is inclusive: 0.9, 0.8, 0.7 flagged, 2 late
    assert r["flagged"] == 3 and r["late_flagged"] == 2
    assert r["precision"] == pytest.approx(2 / 3) and r["recall"] == pytest.approx(2 / 3)
    r = T.precision_recall_at(y, s, 0.75)           # 0.9, 0.8 flagged, 1 late of 3
    assert r["precision"] == pytest.approx(0.5) and r["recall"] == pytest.approx(1 / 3)
    r = T.precision_recall_at(y, s, 0.95)           # nothing flagged: precision undefined
    assert r["flagged"] == 0 and r["precision"] is None and r["recall"] == 0


def test_top_share_counts_worked_calculation():
    y = [1, 0, 1, 1, 0, 0, 0, 0, 1, 0]
    s = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]             # top 20% = the first 2 invoices, 1 of them late
    assert T.top_share_counts(y, s) == {"flagged": 2, "late_in_top20": 1, "late_total": 4, "capture": 0.25}


def test_top_share_counts_ties_shared():
    # top 40% of 5 = 2 slots: the 3 takes one, the two tied 2s share the other half each; one of them is late
    c = T.top_share_counts([0, 1, 0, 0, 1], [3, 2, 2, 1, 1], share=0.4)
    assert c == {"flagged": 2, "late_in_top20": 0.5, "late_total": 2, "capture": 0.25}


def test_calibration_groups():
    y = [0, 1, 0, 1, 1, 0]
    s = [0.05, 0.15, 0.12, 0.95, 1.0, 0.5]
    g = T.calibration_groups(y, s)
    assert [x["group"] for x in g] == ["0.0-0.1", "0.1-0.2", "0.5-0.6", "0.9-1.0"]   # empty groups left out
    assert [x["invoices"] for x in g] == [1, 2, 1, 2]
    assert g[1]["mean_predicted"] == pytest.approx(0.135) and g[1]["actual_rate"] == pytest.approx(0.5)
    assert g[3]["mean_predicted"] == pytest.approx(0.975) and g[3]["actual_rate"] == 1.0   # 1.0 is in the last group


def test_paired_bootstrap_perfect_vs_reversed():
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    b = np.arange(10, 0, -1).astype(float)          # late invoices ranked first: AUC 1
    a = -b                                          # late invoices ranked last: AUC 0
    r = T.paired_bootstrap(y, a, b, metrics={"auc": T.roc_auc_score}, resamples=200)
    assert r["auc"]["a"] == 0 and r["auc"]["b"] == 1 and r["auc"]["diff_pp"] == 100
    assert r["auc"]["ci_low"] == 1 and r["auc"]["ci_high"] == 1 and r["auc"]["resamples"] == 200


def test_paired_bootstrap_same_model_is_zero_and_seeded():
    rng = np.random.default_rng(0)
    y = (rng.random(200) < 0.3).astype(int)
    s = rng.random(200)
    r = T.paired_bootstrap(y, s, s, resamples=100)
    assert all(r[k]["diff"] == 0 and r[k]["ci_low"] == 0 and r[k]["ci_high"] == 0 for k in r)
    s2 = s + 0.5 * y * rng.random(200)
    assert T.paired_bootstrap(y, s, s2, resamples=100) == T.paired_bootstrap(y, s, s2, resamples=100)
    assert T.paired_bootstrap(y, s, s2, resamples=100, seed=1) != T.paired_bootstrap(y, s, s2, resamples=100)


def test_b_vs_a_block():
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    b = np.arange(10, 0, -1).astype(float)
    out = T.b_vs_a(y, -b, b, resamples=50)
    assert out["late_caught"] == {"a": 0, "b": 2} and out["late_caught_diff"] == 2   # top 20% = 2 invoices
    assert out["auc"]["includes_zero"] is False
    same = T.b_vs_a(y, b, b, resamples=50)
    assert same["auc"]["includes_zero"] is True and same["late_caught_diff"] == 0
    assert set(out["top20_capture"]) >= {"a", "b", "diff", "diff_pp", "ci_low", "ci_high", "resamples"}
    json.dumps(out)


def test_evidence_metrics_entry():
    y = [1, 0, 1, 0, 0]
    s = [0.9, 0.8, 0.7, 0.3, 0.2]
    e = T.evidence_metrics(y, s, "5", {"auc": 0.8})
    assert set(e) >= {"fold", "invoices", "late", "auc", "pr_auc", "high_cutoff", "precision_high", "recall_high",
                      "top20", "mean_predicted", "actual_late_rate", "calibration", "card_validation"}
    assert e["invoices"] == 5 and e["late"] == 2
    assert e["auc"] == pytest.approx(5 / 6, abs=1e-4)          # 0.9 beats 3 on-time, 0.7 beats 2 of 3
    assert e["high_cutoff"] == pytest.approx(0.82)             # 0.8 + 0.2 * (0.9 - 0.8)
    assert e["precision_high"] == 1.0 and e["recall_high"] == 0.5
    assert e["top20"] == {"flagged": 1, "late_in_top20": 1, "late_total": 2, "capture": 0.5}
    assert e["mean_predicted"] == pytest.approx(0.58) and e["actual_late_rate"] == 0.4
    assert e["card_validation"] == {"auc": 0.8}
    json.dumps(e)


def test_merge_json_keeps_other_parts(tmp_path):
    p = tmp_path / "m.json"
    T.merge_json(p, {"stage1": {"x": 1}, "integrity": {"stage1": {"a": 1}}})
    out = T.merge_json(p, {"model_a": {"x": 2}, "integrity": {"model_a": {"a": 2}}})
    assert out == {"stage1": {"x": 1}, "model_a": {"x": 2}, "integrity": {"stage1": {"a": 1}, "model_a": {"a": 2}}}
    assert json.loads(p.read_text()) == out

"""Precompute Stage 1 (specs/app.md 2, 4.10; tests A2 and A7 build part). No raw data."""
import copy
import datetime as dt
import json

import pandas as pd
import pytest

from app import precompute as PC
from fixtures.stage1 import (FIXTURE_SCORES, build_fixture, fixture_fairness, fixture_metrics, make_a,
                             make_stage1_bundle, write_app_fixture)
from src.model import predict as P


@pytest.fixture(scope="module")
def a():
    return make_a()


@pytest.fixture(scope="module")
def bundle(a):
    return make_stage1_bundle(a)


def _metrics_with_cutoff(high=0.792, stage="stage1"):
    """Fixture metrics whose `high_cutoff` agrees with the recomputed cut-off (T-024, m-R1)."""
    m = fixture_metrics()
    m[stage] = dict(m[stage], high_cutoff=high)
    return m


def _build(a, bundle, fairness=None, metrics="default", **kw):
    fairness = {"stage1": fixture_fairness()} if fairness is None else fairness
    metrics = _metrics_with_cutoff() if metrics == "default" else metrics
    kw.setdefault("stage1_scores", FIXTURE_SCORES)
    return PC.build({"a": a}, {"stage1": bundle}, fairness, metrics, hashes={"stage1": "0" * 64},
                    run_date=dt.date(2026, 11, 28), **kw)


# ---------------- A7: build outputs

def test_build_files_and_shapes(a, bundle):
    files = _build(a, bundle)
    assert set(files) == {"stage1_rows.parquet", "thresholds.json", "fairness.json", "metrics.json",
                          "manifest.json", "_report"}
    rows = files["stage1_rows.parquet"]
    assert list(rows.columns) == PC.STAGE1_ALLOWED
    assert len(rows) == 6 and rows["invoice_id"].is_unique
    assert files["manifest.json"]["first_replay_posting_date"] == "2020-03-02"
    assert files["manifest.json"]["bundles_sha256"] == {"stage1_logistic": "0" * 64}


def test_masked_labels_keyed_on_customer_number(a, bundle):
    rows = _build(a, bundle)["stage1_rows.parquet"]
    # Sorted customer numbers C001..C009 -> Customer 0001..0009; replay customers C001, C002, C004, C005, C006, C009
    assert rows["customer_label"].tolist() == ["Customer 0001", "Customer 0002", "Customer 0004",
                                               "Customer 0005", "Customer 0006", "Customer 0009"]
    labels = PC.make_labels(["20", "10"], ["10", "5"])
    assert labels == {("invoice_set", "10"): "Customer 0001", ("invoice_set", "20"): "Customer 0002",
                      ("ibm_set", "10"): "Customer 0003", ("ibm_set", "5"): "Customer 0004"}


def test_cutoffs_literals(a, bundle):
    t = _build(a, bundle)["thresholds.json"]
    assert t["stage1"]["high"] == 0.792 and t["stage1"]["medium"] == 0.495
    assert t["stage1"]["fold"] == "5 (fixture)"
    assert t["cad_to_usd"] == 0.75
    assert PC.cutoffs([0.1, 0.2, 0.3, 0.4, 0.5], "f") == {
        "high": 0.42, "medium": 0.3, "fold": "f", "invoices": 5, "rule": "D-105: high = riskiest 20%, medium = next 30%"}


def test_cutoffs_from_rolling_validation_last_fold(a, bundle):
    t = _build(a, bundle, stage1_scores=None, metrics=None)
    assert t["_report"]["last_fold_invoices"] == 40 and t["_report"]["last_fold_late"] == 10
    assert t["thresholds.json"]["stage1"]["high"] == pytest.approx(0.672351, abs=1e-4)
    assert t["thresholds.json"]["stage1"]["medium"] == pytest.approx(0.057805, abs=1e-4)


def test_fairness_and_metrics_copied_unchanged(a, bundle):
    fair = fixture_fairness()
    files = _build(a, bundle, fairness={"stage1": fair, "model_a": None, "model_b": None})
    assert files["fairness.json"] == {"stage1": fair, "model_a": None, "model_b": None}
    assert files["metrics.json"] == _metrics_with_cutoff()
    full = {"stage1": fair, "model_a": fixture_fairness("model_a_logistic", ("country_code", "hist_group")),
            "model_b": fixture_fairness("model_b_logistic", ("country_code", "hist_group"))}
    assert _build(a, bundle, fairness=copy.deepcopy(full))["fairness.json"] == full
    assert "metrics.json" not in _build(a, bundle, metrics=None)    # before step 2a


@pytest.mark.parametrize("key,value", [("rule", "D-022"), ("flag_share", 0.25), ("model", "stage1_xgboost")])
def test_bad_fairness_file_stops_build(a, bundle, key, value):
    bad = fixture_fairness()
    bad[key] = value
    with pytest.raises(PC.PrecomputeError):
        _build(a, bundle, fairness={"stage1": bad})


def test_missing_or_wrong_stage_fairness_stops_build(a, bundle):
    with pytest.raises(PC.PrecomputeError):
        _build(a, bundle, fairness={"stage1": None})
    with pytest.raises(PC.PrecomputeError):           # Model A file holding Model B
        _build(a, bundle, fairness={"stage1": fixture_fairness(), "model_a": fixture_fairness("model_b_logistic")})


@pytest.mark.parametrize("drop", ["b_vs_a", "integrity", "model_b", "stage1.top20", "stage1_xgboost.calibration"])
def test_metrics_missing_key_stops_build(a, bundle, drop):
    m = fixture_metrics()
    if "." in drop:
        s, k = drop.split(".")
        del m[s][k]
    else:
        del m[drop]
    with pytest.raises(PC.PrecomputeError, match="metrics"):
        _build(a, bundle, metrics=m)


# ---------------- A2: no names, no outcomes, allow-list

@pytest.mark.parametrize("col", ["late", "clear_date", "days_late", "set", "disputed", "settled_date",
                                 "payment_date", "name_customer", "customer_id"])
def test_forbidden_column_reaching_app_file_stops_build(a, bundle, col, monkeypatch):
    a2 = a.copy()
    if col not in a2.columns:
        a2[col] = "x"
    if col == "name_customer":
        # precompute drops names from its input; a name column that reaches an output still stops it
        rows = _build(a2, bundle)["stage1_rows.parquet"]
        assert col not in rows.columns
        with pytest.raises(PC.PrecomputeError, match="forbidden"):
            PC.check_frame("stage1_rows.parquet", rows.assign(name_customer="Some Name"), PC.STAGE1_ALLOWED + [col])
        return
    monkeypatch.setattr(PC, "STAGE1_ALLOWED", PC.STAGE1_ALLOWED + [col])
    with pytest.raises(PC.PrecomputeError, match="forbidden"):
        _build(a2, bundle)


def test_column_outside_allow_list_stops(a, bundle):
    rows = _build(a, bundle)["stage1_rows.parquet"]
    with pytest.raises(PC.PrecomputeError, match="allow-list"):
        PC.check_frame("stage1_rows.parquet", rows.assign(baseline_date=rows["posting_date"]), PC.STAGE1_ALLOWED)


def test_non_masked_label_stops_build(a, bundle, monkeypatch):
    monkeypatch.setattr(PC, "make_labels", lambda ids, b=(): {("invoice_set", c): c for c in map(str, ids)})
    with pytest.raises(PC.PrecomputeError, match="masked"):
        _build(a, bundle)


def test_forbidden_key_in_json_file_stops_build(a, bundle):
    fair = fixture_fairness()
    fair["groups"]["business_code"]["U001"]["name_customer"] = "x"
    with pytest.raises(PC.PrecomputeError, match="forbidden key"):
        _build(a, bundle, fairness={"stage1": fair})


def test_no_outcome_or_name_anywhere_in_written_files(tmp_path):
    app_dir, model_dir = write_app_fixture(tmp_path / "data", tmp_path / "models")
    written = sorted(p.name for p in app_dir.iterdir())
    assert written == ["fairness.json", "manifest.json", "metrics.json", "stage1_rows.parquet", "thresholds.json"]
    rows = pd.read_parquet(app_dir / "stage1_rows.parquet")
    assert not [c for c in rows.columns if PC._bad_key(c)]
    assert rows["customer_label"].str.match(PC.LABEL_RE).all()
    for f in ["fairness.json", "manifest.json", "metrics.json", "thresholds.json"]:
        PC.check_json_keys(f, json.loads((app_dir / f).read_text()))
    # the written folders are enough to score (AppTest uses them)
    b = P.load_bundle(model_dir / "stage1_logistic.joblib")
    assert P.score("stage1", rows, bundle=b)["probability"].between(0, 1).all()


def test_currency_required(a, bundle):
    with pytest.raises(PC.PrecomputeError, match="currency"):
        _build(a.drop(columns=["currency"]), bundle)


def test_build_fixture_helper_runs():
    files, _ = build_fixture(with_metrics=False)
    assert files["_report"]["replay_rows"] == 6


# ---------------- step 2a: metrics key checks (spec 2.2) and the Model A fairness table

@pytest.mark.parametrize("path", ["stage1.top20.late_in_top20", "model_a.calibration.0.actual_rate",
                                  "b_vs_a.auc.ci_low", "b_vs_a.late_caught_diff", "b_vs_a.pr_auc",
                                  "integrity.stage1.outcome_definition", "integrity.stage1"])
def test_metrics_missing_nested_key_stops_build(a, bundle, path):
    m = fixture_metrics()
    m = json.loads(json.dumps(m))          # stages share dicts in the fixture; copy deeply
    node, keys = m, path.split(".")
    for k in keys[:-1]:
        node = node[int(k)] if k.isdigit() else node[k]
    del node[keys[-1]]
    with pytest.raises(PC.PrecomputeError, match="metrics: missing"):
        _build(a, bundle, metrics=m)


def test_metrics_integrity_bundle_hash_must_match(a, bundle):
    m = _metrics_with_cutoff()
    m["integrity"]["stage1"]["model_version"] = {"model": "stage1_logistic", "bundle_sha256": "1" * 64,
                                                 "data_sha256": "x"}
    with pytest.raises(PC.PrecomputeError, match="re-run the notebooks"):
        _build(a, bundle, metrics=m)                       # fixture bundle hash is "0" * 64
    m["integrity"]["stage1"]["model_version"]["bundle_sha256"] = "0" * 64
    assert _build(a, bundle, metrics=m)["metrics.json"] == m


def test_model_a_fairness_copied_and_reported(a, bundle):
    fa = fixture_fairness("model_a_logistic", ("country_code", "hist_group"))
    files = _build(a, bundle, fairness={"stage1": fixture_fairness(), "model_a": fa, "model_b": None})
    assert files["fairness.json"]["model_a"] == fa
    assert files["_report"]["fairness_tables"] == ["stage1", "model_a"]
    assert files["_report"]["metrics_stages"] == ["stage1", "stage1_xgboost", "model_a", "model_b"]


# ---------------- T-024 (m-R1): a cut-off that differs from metrics.json stops the build

def test_stage1_cutoff_differs_from_metrics_stops_build(a, bundle):
    with pytest.raises(PC.PrecomputeError, match="cut-off: stage1"):
        _build(a, bundle, metrics=_metrics_with_cutoff(0.792 + 1e-4))


def test_cutoff_within_tolerance_passes(a, bundle):
    _build(a, bundle, metrics=_metrics_with_cutoff(0.792 + 5e-7))          # inside 1e-6
    with pytest.raises(PC.PrecomputeError, match="cut-off"):
        _build(a, bundle, metrics=_metrics_with_cutoff(0.792 + 2e-6))      # outside 1e-6


def test_check_cutoffs_match_unit():
    PC.check_cutoffs_match("model_a", 0.5, None)                           # no metrics: nothing to compare
    PC.check_cutoffs_match("model_a", 0.5, {"model_b": {"high_cutoff": 0.9}})   # no entry for the key
    PC.check_cutoffs_match("model_a", 0.5, {"model_a": {"high_cutoff": 0.5 + 1e-7}})
    for stage in ("model_a", "model_b"):
        with pytest.raises(PC.PrecomputeError, match=f"cut-off: {stage}"):
            PC.check_cutoffs_match(stage, 0.5, {stage: {"high_cutoff": 0.6}})


def test_customer_key_described_as_join_key_not_secret():
    doc = " ".join(P.customer_key.__doc__.split())
    assert "not secret" in doc.lower() and "never shown on screen" in doc and "one-way" not in doc
    assert len(P.customer_key("123")) == 16 and P.customer_key("123") == P.customer_key(123)

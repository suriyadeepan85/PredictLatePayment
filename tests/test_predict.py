"""Scoring and reasons (specs/app.md 3.4, 5; test A7 scoring part, A6 load_notes part). No raw data."""
import hashlib

import numpy as np
import pandas as pd
import pytest

from fixtures.stage1 import INTERCEPT, build_fixture, make_a, make_stage1_bundle
from src.model import predict as P
from src.model import train as T


@pytest.fixture(scope="module")
def setup():
    a = make_a()
    b = make_stage1_bundle(a)
    files, _ = build_fixture()
    return b, files["stage1_rows.parquet"]


def _hand_transform(b, rows):
    """Transformed design matrix computed by hand from the fitted imputer, scaler and encoder."""
    pre = b["model"].named_steps["pre"]
    imp = pre.named_transformers_["num"].named_steps["impute"]
    sc = pre.named_transformers_["num"].named_steps["scale"]
    num = rows[b["numeric"]].to_numpy(float)
    miss = np.isnan(num)
    filled = np.where(miss, imp.statistics_, num)
    xn = (np.hstack([filled, miss[:, imp.indicator_.features_].astype(float)]) - sc.mean_) / sc.scale_
    enc = pre.named_transformers_["cat"]
    cat_names = [n for n in pre.get_feature_names_out() if n.startswith("cat__")]
    xc = np.zeros((len(rows), len(cat_names)))
    for j, n in enumerate(cat_names):
        rest = n[len("cat__"):]
        col = max([c for c in b["categorical"] if rest.startswith(c + "_")], key=len)
        val = rest[len(col) + 1:]
        i = b["categorical"].index(col)
        if val == "infrequent_sklearn":
            inf = enc.infrequent_categories_[i]
            xc[:, j] = rows[col].astype(str).isin([] if inf is None else list(inf)).to_numpy()
        else:
            xc[:, j] = (rows[col].astype(str) == val).to_numpy()
    names = list(pre.get_feature_names_out())
    return np.hstack([xn, xc]), names


def test_score_equals_logistic_formula(setup):
    b, rows = setup
    assert len(rows) == 6
    X, _ = _hand_transform(b, rows)
    w = b["model"].named_steps["model"].coef_[0]
    expected = 1 / (1 + np.exp(-(INTERCEPT + X @ w)))
    out = P.score("stage1", rows, bundle=b)
    assert list(out.columns) == ["invoice_id", "probability", "reasons"]
    assert out["invoice_id"].tolist() == rows["invoice_id"].tolist()
    np.testing.assert_allclose(out["probability"].to_numpy(), expected, rtol=0, atol=1e-12)


def test_reasons_are_positive_terms_largest_first_in_groups(setup):
    b, rows = setup
    X, names = _hand_transform(b, rows)
    w = b["model"].named_steps["model"].coef_[0]
    src = [P._source_of(n, b["numeric"], b["categorical"]) for n in names]
    out = P.score("stage1", rows, bundle=b)
    hist = set(T.NUMERIC_STAGE1[2:]) | {"hist_group"}
    for r in range(len(rows)):
        per = pd.Series(X[r] * w).groupby(np.array(src)).sum()
        pos = per[per > 0].sort_values(ascending=False)
        got = out["reasons"].iloc[r]
        assert [g["feature"] for g in got] == list(pos.index[:5])
        assert len(got) == min(5, len(pos))
        np.testing.assert_allclose([g["contribution"] for g in got], pos.values[:5], atol=1e-6)
        for g in got:
            assert g["group"] == ("Payment history" if g["feature"] in hist else "This invoice")
            assert g["text"] and "{" not in g["text"] and "nan" not in g["text"].lower()
    # First fixture invoice: a late-prone customer; 3 to 5 reasons, history first
    first = out["reasons"].iloc[0]
    assert 3 <= len(first) <= 5
    assert first[0]["text"].startswith("Paid late on ") and "of the last 30 invoices" in first[0]["text"]


def test_no_history_invoice_uses_missing_wording(setup):
    b, rows = setup
    out = P.score("stage1", rows, bundle=b)
    new = out["reasons"].iloc[rows.index[rows["hist_n_paid"] == 0][0]]
    texts = [g["text"] for g in new]
    assert "No late payment on record for this customer" in texts or "No previous payment to compare with" in texts


def test_reason_words_cover_every_model_input():
    words = P.load_words()["features"]
    inputs = set(T.NUMERIC_STAGE1 + T.CATEGORICAL_STAGE1)
    for num, cat in T.ibm_inputs().values():
        inputs |= set(num + cat)
    inputs.discard("disputed")                       # ceiling only, never in the app (D-073)
    assert inputs <= set(words), sorted(inputs - set(words))
    assert {e["group"] for e in words.values()} <= set(P.GROUPS)


def test_score_reads_bundle_from_model_dir(setup, tmp_path, monkeypatch):
    import joblib
    b, rows = setup
    joblib.dump(b, tmp_path / "stage1_logistic.joblib")
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    P.clear_cache()
    try:
        a = P.score("stage1", rows)["probability"].to_numpy()
    finally:
        P.clear_cache()
    np.testing.assert_allclose(a, P.score("stage1", rows, bundle=b)["probability"].to_numpy())


def test_score_rejects_unknown_model_and_model_b_needs_notes(setup):
    b, rows = setup
    with pytest.raises(ValueError):
        P.score("xgboost", rows, bundle=b)
    with pytest.raises(ValueError, match="notes"):
        P.score("model_b", rows, bundle=b)
    with pytest.raises(ValueError):
        P.score("stage1", rows.drop(columns=["hist_late_share"]), bundle=b)


def test_score_empty_rows(setup):
    b, rows = setup
    out = P.score("stage1", rows.iloc[:0], bundle=b)
    assert len(out) == 0 and list(out.columns) == ["invoice_id", "probability", "reasons"]


def test_load_notes_guards(tmp_path):
    good = tmp_path / "notes_masked.csv"
    good.write_text("note_id,text\n1,Customer 0001 asked for a copy\n")
    sha = hashlib.sha256(good.read_bytes()).hexdigest()
    assert len(P.load_notes(good, sha)) == 1
    raw_dir = tmp_path / "notes_raw"
    raw_dir.mkdir()
    (raw_dir / "notes_masked.csv").write_text(good.read_text())
    with pytest.raises(ValueError, match="raw notes"):
        P.load_notes(raw_dir / "notes_masked.csv", sha)
    other = tmp_path / "notes.csv"
    other.write_text(good.read_text())
    with pytest.raises(ValueError, match="notes_masked.csv"):
        P.load_notes(other, sha)
    with pytest.raises(ValueError, match="SHA-256"):
        P.load_notes(good, "0" * 64)
    assert P.load_notes(good, sha).attrs["sha256"] == sha


def test_customer_key_is_one_way_and_stable():
    k = P.customer_key("6708-DPYTF")
    assert k == P.customer_key("6708-DPYTF") and len(k) == 16 and "6708" not in k
    assert k != P.customer_key("6708-DPYTG")

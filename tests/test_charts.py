"""Business charts (T-029): charts.json shape, three texts per chart, files exist, title numbers match
reports/evaluation/metrics.json, and the precompute copy step."""
import json
import re
from pathlib import Path

import pytest

from app import precompute as PC

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "img" / "business"
CHARTS = json.loads((SRC / "charts.json").read_text())
MET = json.loads((ROOT / "reports" / "evaluation" / "metrics.json").read_text())
APP_MODEL = {"invoice_set": "stage1", "ibm_set": "model_b"}
EXPECTED = {"invoice_set": ["drivers", "gains", "confusion", "calibration", "fairness"],
            "ibm_set": ["drivers", "gains", "confusion", "calibration", "fairness", "before_after"]}
RAW_FIELDS = ["hist_", "log_amount", "terms_days", "payment_terms", "business_code", "country_code", "s1_", "s3_", "s5_",
              "has_invoice_note", "paperless", "_sklearn", "customer_id", "doc_id"]


def _stem(ds, kind):
    return "ibm_before_after.png" if kind == "before_after" else f"{ds}_{kind}.png"


def test_shape_and_chart_list():
    assert set(CHARTS) == {"invoice_set", "ibm_set"}
    for ds, kinds in EXPECTED.items():
        assert [c["file"] for c in CHARTS[ds]] == [_stem(ds, k) for k in kinds]


@pytest.mark.parametrize("ds", EXPECTED)
def test_three_texts_and_files(ds):
    for c in CHARTS[ds]:
        assert set(c) == {"file", "title", "how_to_read", "business_meaning"}
        for k in ("title", "how_to_read", "business_meaning"):
            assert len(c[k].strip()) > 40, (c["file"], k)
        assert (SRC / c["file"]).stat().st_size > 5000
        text = " ".join(c[k] for k in ("title", "how_to_read", "business_meaning"))
        assert not [r for r in RAW_FIELDS if r in text], (c["file"], [r for r in RAW_FIELDS if r in text])


def _nums(text):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", text.replace("0.5 =", ""))]


def _title(ds, kind):
    return next(c["title"] for c in CHARTS[ds] if c["file"] == _stem(ds, kind))


@pytest.mark.parametrize("ds", EXPECTED)
def test_title_numbers_match_metrics(ds):
    m = MET[APP_MODEL[ds]]
    top, hc = m["top20"], m["high_counts"]
    t = _title(ds, "gains")
    assert f"{top['late_in_top20']:,} of the {top['late_total']:,}" in t and f"({round(top['capture'] * 100)}%)" in t
    assert "20%" in t
    t = _title(ds, "confusion")
    assert f"flags {hc['flagged']:,} invoices and {hc['late_flagged']:,} of them" in t
    assert f"({round(m['precision_high'] * 100)}%)" in t and f"catches {round(m['recall_high'] * 100)}%" in t
    t = _title(ds, "calibration")
    assert f"{m['mean_predicted'] * 100:.1f}% estimated" in t and f"{m['actual_late_rate'] * 100:.1f}% actual" in t
    t = _title(ds, "fairness")
    groups = [g for tab in MET["fairness"][APP_MODEL[ds]]["groups"].values() for k, g in tab.items() if k != "ALL"]
    review = sum(g["check"] == "REVIEW" for g in groups)
    tabs = MET["fairness"][APP_MODEL[ds]]["groups"]
    hist = [k for k in tabs.get("hist_group", {}) if k != "ALL"]
    if review:
        assert f"{review} of {len(groups)} customer groups" in t
    elif len(hist) == 1:   # a single history group cannot be compared, so only countries are counted as passing
        assert f"All {len(groups) - len(hist)} countries pass" in t
    else:
        assert f"all {len(groups)} groups pass" in t


def test_before_after_title_and_statement_match_metrics():
    b = MET["b_vs_a"]
    t = _title("ibm_set", "before_after")
    assert f"{b['auc']['a']:.2f} to {b['auc']['b']:.2f}" in t
    assert f"{b['late_caught']['a']} to {b['late_caught']['b']} of {MET['model_a']['late']}" in t
    c = next(c for c in CHARTS["ibm_set"] if c["file"] == "ibm_before_after.png")
    assert f"{b['auc']['diff_pp']:.1f} points" in c["business_meaning"]
    assert b["auc"]["includes_zero"] is False and b["top20_capture"]["includes_zero"] is True
    assert "includes zero" in c["business_meaning"]


def test_ibm_charts_carry_synthetic_upper_bound_note():
    # T-037 (M-2): every IBM-set chart text says the notes are synthetic and the gain is an upper bound
    assert len(CHARTS["ibm_set"]) == 6
    for c in CHARTS["ibm_set"]:
        text = " ".join(c[k] for k in ("title", "how_to_read", "business_meaning")).lower()
        assert "synthetic" in text and "upper bound" in text, c["file"]
        assert "fair preview" not in text, c["file"]


def test_invoice_set_fairness_text_only_routes_likely_late_to_review():
    # T-037 (m-3, D-102)
    for c in CHARTS["invoice_set"]:
        assert "always routes them" not in c["business_meaning"]


def test_gains_and_drivers_use_the_app_model():
    # the invoice-set and IBM-set gains charts are Stage 1 (logistic) and Model B, the app models
    assert MET["stage1"]["model_version"]["model"] == "stage1_logistic"
    assert MET["model_b"]["model_version"]["model"] == "model_b_logistic"


def test_precompute_copies_charts(tmp_path):
    written = PC.copy_charts(SRC, tmp_path)
    dest = tmp_path / "charts"
    assert (dest / "charts.json").read_bytes() == (SRC / "charts.json").read_bytes()
    n = sum(len(v) for v in CHARTS.values())
    assert len(written) == n + 1
    for ds in CHARTS:
        for c in CHARTS[ds]:
            assert (dest / c["file"]).read_bytes() == (SRC / c["file"]).read_bytes()


def test_precompute_key_check_stops(tmp_path):
    for f in SRC.iterdir():
        (tmp_path / f.name).write_bytes(f.read_bytes())
    bad = json.loads((tmp_path / "charts.json").read_text())
    bad["ibm_set"][0]["how_to_read"] = " "
    (tmp_path / "charts.json").write_text(json.dumps(bad))
    with pytest.raises(PC.PrecomputeError, match="how_to_read"):
        PC.check_charts(tmp_path)
    bad["ibm_set"][0]["how_to_read"] = "ok"
    (tmp_path / bad["ibm_set"][1]["file"]).unlink()
    (tmp_path / "charts.json").write_text(json.dumps(bad))
    with pytest.raises(PC.PrecomputeError, match="not found"):
        PC.check_charts(tmp_path)

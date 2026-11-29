"""Screen tests for the app (specs/app.md section 7: A1, A3, A10 to A12, A15, A16, A18,
and the Draft button part of A9). Run on the fixture folder in tests/app_fixtures/
with a marked test double for src.model.predict; no raw data, models or browser.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent / "app_fixtures"))

import build_fixtures as FX  # noqa: E402
import fake_predict  # noqa: E402  (TEST DOUBLE)

from app import state as S  # noqa: E402
from app.screens import common as C  # noqa: E402
from app.screens import stage2_recheck as R  # noqa: E402

APP = str(ROOT / "app" / "streamlit_app.py")
PW = "fixture-password"


@pytest.fixture(scope="session")
def data_dir(tmp_path_factory):
    return FX.write_fixture_dir(tmp_path_factory.mktemp("app_data"))


@pytest.fixture(autouse=True)
def env(monkeypatch, data_dir, tmp_path):
    monkeypatch.setenv("APP_PASSWORD", PW)
    monkeypatch.setenv("APP_DATA_DIR", str(data_dir))
    monkeypatch.setenv("MODEL_DIR", str(tmp_path / "models"))
    monkeypatch.setenv("OUTREACH_LOG_PATH", str(tmp_path / "logs" / "outreach_drafts.jsonl"))
    # No Evaluator file unless a test writes one (keeps A16 independent of the repo state).
    monkeypatch.setenv("EVALUATION_METRICS_PATH", str(tmp_path / "evaluation" / "metrics.json"))
    monkeypatch.setitem(sys.modules, "src.model.predict", fake_predict)
    fake_predict.CALLS.clear()
    return tmp_path


def new_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def login(at: AppTest) -> AppTest:
    at.text_input(key="pw_input").set_value(PW)
    at.button(key="pw_enter").click()
    at.run()
    assert not at.exception, at.exception
    return at


def go(at: AppTest, page: str) -> AppTest:
    at.radio(key="page").set_value(page)
    at.run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts = []
    for kind in ("markdown", "caption", "info", "warning", "error", "subheader", "header", "title"):
        parts += [str(e.value) for e in getattr(at, kind)]
    parts += [str(e.value) for e in at.sidebar.caption]
    return "\n".join(parts)


def data():
    return C.load_app_data(str(Path(S.app_data_dir())))


def table(state_overrides=None, demo="2020-03-31", medium=0.059, high=0.141):
    d = data()
    scores, _ = C.score_stage1(d["stage1_rows"])
    return C.stage1_table(d["stage1_view"], scores, dt.date.fromisoformat(demo), medium, high,
                          d["cad_to_usd"], d["fairness"]["stage1"]["groups"])


# ---------------------------------------------------------------- A1 bands and exposure

def test_a1_cad_amount_and_exposure():
    df = table()
    r = df[df["invoice_id"] == "1001"].iloc[0]
    assert r["amount_usd"] == pytest.approx(750.00)
    assert r["probability"] == pytest.approx(0.2)
    assert r["exposure"] == pytest.approx(150.00)
    shown = C.display_table(df)
    s = shown[shown["Invoice ID"] == "1001"].iloc[0]
    assert s["Amount (USD)"] == "750.00 (CAD converted)"
    assert s[C.EXPOSURE_COL] == pytest.approx(150.00)
    assert list(shown.columns) == ["Customer", "Invoice ID", "Posting date", "Due date",
                                   "Days until due / overdue", "Amount (USD)", "Probability",
                                   "Exposure (amount × probability)", "Label", "Action",
                                   "Dispute status"]
    assert set(shown["Dispute status"]) == {"not available"}


def test_a1_totals_labels_sort_and_line():
    df = table()
    s = C.summary(df)
    # hand sums from the fixture (amount in USD x probability)
    high = {"1001": (750, .2), "1002": (5000, .5), "1003": (2000, .3), "1004": (800, .15)}
    medium = {"1005": (3000, .1), "1006": (400, .06)}
    low = {"1007": (10000, .02), "1008": (450, .05)}
    assert s["high"] == {"count": 4, "value": pytest.approx(8550)}
    assert s["medium"] == {"count": 2, "value": pytest.approx(3400)}
    assert s["low"] == {"count": 2, "value": pytest.approx(10450)}
    assert s["total_value"] == pytest.approx(8550 + 3400 + 10450)
    total_exp = sum(a * p for g in (high, medium, low) for a, p in g.values())
    assert s["total_exposure"] == pytest.approx(total_exp)
    assert s["follow_up"] == 4
    high_exp = sum(a * p for a, p in high.values())
    assert C.high_band_line(s) == f"Likely late: 4 invoices, {high_exp / total_exp:.0%} of total exposure"
    assert dict(zip(df["invoice_id"], df["label"]))["1001"] == "Likely late"
    assert dict(zip(df["invoice_id"], df["label"]))["1005"] == "Watch"
    assert dict(zip(df["invoice_id"], df["label"]))["1007"] == "Likely on time"
    # sort: band, then exposure within band
    assert df["invoice_id"].tolist() == ["1002", "1003", "1001", "1004", "1005", "1006", "1007", "1008"]


def test_a1_cutoffs_change_bands_not_probabilities():
    base = table()
    moved = table(medium=0.1, high=0.4)
    assert base.set_index("invoice_id")["probability"].equals(
        moved.set_index("invoice_id").loc[base["invoice_id"], "probability"])
    assert dict(zip(moved["invoice_id"], moved["band"]))["1003"] == "medium"
    assert dict(zip(moved["invoice_id"], moved["band"]))["1002"] == "high"


def test_a1_defaults_crossing_and_caption_on_screen():
    at = login(new_app())
    at = go(at, "Dashboard")
    assert at.slider(key="sl_medium").value == pytest.approx(0.059)
    assert at.slider(key="sl_high").value == pytest.approx(0.141)
    assert C.FAIRNESS_CAPTION not in texts(at)
    assert "Likely late: 2 invoices" in texts(at)          # demo date = first replay date
    assert C.EXPOSURE_LINE in texts(at)
    assert "0.75 USD per CAD" in texts(at)
    calls = len(fake_predict.CALLS)
    # crossing move is blocked
    at.slider(key="sl_high").set_value(0.03).run()
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.141)
    assert "blocked" in texts(at)
    # a valid move changes bands, shows the m4 caption, never rescores
    at.slider(key="sl_high").set_value(0.3).run()
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.3)
    assert C.FAIRNESS_CAPTION in texts(at)
    assert "Likely late: 1 invoices" in texts(at)
    assert len(fake_predict.CALLS) == calls
    at.button(key="cut_reset").click().run()
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.141)
    assert C.FAIRNESS_CAPTION not in texts(at)


def test_a1_set_cutoffs_blocks_crossing():
    st = {}
    S.init_cutoffs(st, 0.059, 0.141)
    assert not S.set_cutoffs(st, 0.2, 0.141)
    assert st["cutoffs"] == {"medium": 0.059, "high": 0.141}
    assert not S.set_cutoffs(st, 0.141, 0.141)
    assert S.set_cutoffs(st, 0.05, 0.2) and not S.cutoffs_at_default(st)


# ---------------------------------------------------------------- A3 action label

def test_a3_action_labels():
    t = FX.FAIRNESS["stage1"]["groups"]
    ok = C.action_for("high", {"business_code": "U001", "hist_group": "enough"}, t)
    assert ok["action"] == "chase" and ok["meaning"] == C.MEANINGS["chase"]
    rv = C.action_for("high", {"business_code": "U013", "hist_group": "enough"}, t)
    assert rv["action"] == "review: check before acting"
    assert rv["reason"] == "this business unit is flagged far more often than it pays late"
    assert rv["meaning"] == "Investigate the invoice before deciding on a collection action"
    miss = C.action_for("high", {"business_code": "XX99", "hist_group": "enough"}, t)
    assert miss["action"].startswith("review") and miss["reason"] == C.REVIEW_UNCHECKED
    allv = C.action_for("high", {"business_code": "ALL", "hist_group": "enough"}, t)
    assert allv["action"].startswith("review")          # ALL is never a group match
    for band in ("medium", "low"):
        m = C.action_for(band, {"business_code": "U013", "hist_group": "none"}, t)
        assert m["action"] == "monitor" and m["meaning"] == "No immediate intervention is required"


def test_a3_integer_key_and_stage2_table():
    a = FX.FAIRNESS["model_a"]["groups"]
    b = FX.FAIRNESS["model_b"]["groups"]
    # integer 406 found by string key "406"; each model uses its own table
    assert C.action_for("high", {"country_code": 406, "hist_group": "enough"}, a)["action"].startswith("review")
    assert C.action_for("high", {"country_code": 406, "hist_group": "enough"}, b)["action"] == "chase"
    assert (C.action_for("high", {"country_code": 406, "hist_group": "enough"}, a)["reason"]
            == "this country is flagged far more often than it pays late")


# ---------------------------------------------------------------- A10 password

def test_a10_wrong_password_shows_nothing_and_locks():
    at = new_app()
    for i in range(5):
        at.text_input(key="pw_input").set_value("wrong")
        at.button(key="pw_enter").click()
        at.run()
        assert not at.exception
        assert len(at.radio) == 0 and len(at.dataframe) == 0 and len(at.sidebar.caption) == 0
    assert "locked" in texts(at)
    assert len(at.text_input) == 0                      # no more tries in this session
    assert at.session_state["authenticated"] is False


def test_a10_no_password_set(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD")
    at = new_app()
    assert "APP_PASSWORD is not set" in texts(at) and len(at.text_input) == 0


# ---------------------------------------------------------------- A11 smoke

def test_a11_smoke_every_screen_and_go_button():
    at = login(new_app())
    assert "Scoring: live, in-app model" in [c.value for c in at.sidebar.caption]
    assert "Drafts: template" in [c.value for c in at.sidebar.caption]
    assert at.radio(key="page").options == S.PAGES
    for page in S.PAGES:
        at = go(at, page)
    at = go(at, "Start here")
    assert C.MASKED_LINE in texts(at)
    go_buttons = [b.key for b in at.button if str(b.key).startswith("go_")]
    assert go_buttons == ["go_1", "go_2", "go_3", "go_4", "go_5"]
    for key in go_buttons:
        at = go(at, "Start here")
        at.button(key=key).click().run()
        assert not at.exception
        assert at.session_state["page"] in ("Dashboard", "Invoice detail", "Stage 2 re-check",
                                            "Model evidence")
    assert at.session_state["page"] == "Model evidence"
    assert "Coming next" not in texts(at)
    at = go(at, "Stage 2 re-check")
    assert "Coming next" not in texts(at)


def test_a11_dashboard_and_detail_content():
    at = login(new_app())
    at = go(at, "Dashboard")
    at.button(key="clock_p7").click().run()                # up to 2020-03-08
    shown = at.dataframe[0].value
    shown = shown.data if hasattr(shown, "data") else shown
    assert shown["Invoice ID"].tolist() == ["1002", "1003", "1001", "1004", "1005", "1006", "1007"]
    assert all(str(c).startswith("Customer ") for c in shown["Customer"])
    assert "the invoice set" in texts(at)
    at.selectbox(key="dash_pick").set_value("1002")
    at.button(key="dash_open").click().run()
    assert at.session_state["page"] == "Invoice detail"
    t = texts(at)
    for s in ["Status: Open; outcome not yet known", "Model: Stage 1, logistic regression",
              "Paid late on 4 of the last 5 invoices", "Payment history", "This invoice",
              "No notes or dispute data for the invoice set", "chase", C.MEANINGS["chase"]]:
        assert s in t, s
    at.selectbox(key="detail_pick").set_value("1001").run()
    t = texts(at)
    assert "750.00 (CAD converted) USD" in t and C.NO_OTHER_FACTOR in t


# ---------------------------------------------------------------- A12 clock

def test_a12_defaults_and_lower_limit():
    at = login(new_app())
    assert at.session_state["stage1_date"] == dt.date(2020, 3, 1)
    assert at.session_state["stage2_date"] == dt.date(2020, 2, 10)
    assert at.date_input(key="stage1_picker").proto.min == "2020-03-01"
    st = {}
    S.init_dates(st, dt.date(2020, 3, 1), None)
    assert not S.set_stage1_date(st, dt.date(2020, 2, 28))
    assert st["stage1_date"] == dt.date(2020, 3, 1)
    assert not S.shift_stage1_date(st, -1) and st["stage1_date"] == dt.date(2020, 3, 1)
    assert S.shift_stage1_date(st, 7) and st["stage1_date"] == dt.date(2020, 3, 8)
    S.reset_stage1_date(st)
    assert st["stage1_date"] == dt.date(2020, 3, 1)


def test_a12_two_sessions_are_separate():
    a, b = login(new_app()), login(new_app())
    a.button(key="clock_p7").click().run()
    a.button(key="clock_p1").click().run()
    a.session_state["drafts_used"] = 3
    a.run()
    b.run()
    assert a.session_state["stage1_date"] == dt.date(2020, 3, 9)
    assert b.session_state["stage1_date"] == dt.date(2020, 3, 1)
    assert b.session_state["drafts_used"] == 0
    assert "Drafts left this session: 2" in [c.value for c in a.sidebar.caption]
    assert "Drafts left this session: 5" in [c.value for c in b.sidebar.caption]
    a.button(key="clock_reset").click().run()
    assert a.session_state["stage1_date"] == dt.date(2020, 3, 1)


# ---------------------------------------------------------------- A18 capacity

def test_a18_capacity_highlights_first_n():
    assert C.capacity_mask(8, 3) == [True, True, True] + [False] * 5
    assert C.capacity_mask(2, 3) == [True, True]
    at = login(new_app())
    at = go(at, "Dashboard")
    assert at.number_input(key="capacity").value == 10
    at.button(key="clock_p7").click().run()
    at.number_input(key="capacity").set_value(3).run()
    assert not at.exception
    assert "the first 3 invoices in priority order" in texts(at)


# ---------------------------------------------------------------- A9 (button part): Draft panel

def _open_detail(at, invoice_id):
    at = go(at, "Dashboard")
    at.button(key="clock_p7").click().run()
    at.selectbox(key="dash_pick").set_value(invoice_id)
    at.button(key="dash_open").click().run()
    assert not at.exception
    return at


def test_a9_draft_panel_approve_logs_and_counts(env):
    at = _open_detail(login(new_app()), "1002")
    assert "Dispute status not available for the invoice set; check before approving" in texts(at)
    at.button(key="draft_btn").click().run()
    assert not at.exception
    t = texts(at)
    assert "Template draft" in t
    assert "Draft only. Nothing is sent. A person approves every message." in t
    assert "1002" in at.text_area(key="draft_text").value
    assert at.session_state["drafts_used"] == 1
    at.button(key="draft_approve").click().run()
    log = env / "logs" / "outreach_drafts.jsonl"
    lines = [json.loads(x) for x in log.read_text().splitlines()]
    assert len(lines) == 1 and lines[0]["action"] == "approve" and lines[0]["invoice_id"] == "1002"
    assert lines[0]["customer"] == "Customer 0002"
    at.button(key="draft_btn").click().run()
    at.button(key="draft_discard").click().run()
    assert len(log.read_text().splitlines()) == 2
    assert at.session_state["drafts_used"] == 2


def test_a9_no_draft_unless_high_chase_and_cap():
    at = _open_detail(login(new_app()), "1003")            # high, review
    assert len([b for b in at.button if b.key == "draft_btn"]) == 0
    at.selectbox(key="detail_pick").set_value("1005").run()  # medium, monitor
    assert len([b for b in at.button if b.key == "draft_btn"]) == 0
    at.selectbox(key="detail_pick").set_value("1002").run()
    at.session_state["drafts_used"] = 5
    at.run()
    assert at.button(key="draft_btn").disabled
    assert "Draft limit reached" in texts(at)


# ---------------------------------------------------------------- A16 evidence from files

from app.screens import model_evidence as ME  # noqa: E402

M = FX.METRICS


def page_text(at: AppTest) -> str:
    """Every text element plus every cell of every table on the page."""
    parts = [texts(at)] + [str(e.value) for e in at.text]
    for d in at.dataframe:
        v = d.value
        v = v.data if hasattr(v, "data") else v
        parts.append(v.to_csv(index=False))
    return "\n".join(parts)


def evidence_page() -> AppTest:
    return go(login(new_app()), "Model evidence")


def cells(df, measure, col):
    return df.loc[df["Measure"] == measure, col].iloc[0]


def test_a16_side_by_side_equals_file():
    s1 = ME.side_by_side(M, "stage1")
    card = ME.CARD_LABEL["stage1"]
    # figures as stored in the fixture file, rounded for display only
    assert cells(s1, "AUC", "Last fold") == "0.812" and cells(s1, "AUC", card) == "0.790"
    assert cells(s1, "PR-AUC", "Last fold") == "0.543" and cells(s1, "PR-AUC", card) == "0.501"
    assert cells(s1, "Top-20% capture", "Last fold") == "65.0%"
    assert cells(s1, "Top-20% capture", card) == "61.2%"
    assert cells(s1, "Precision at the high cut-off", "Last fold") == "52.0%"
    assert cells(s1, "Recall at the high cut-off", "Last fold") == "65.0%"
    assert cells(s1, "High cut-off", "Last fold") == "0.203"
    assert cells(s1, "Predicted vs actual late rate", "Last fold") == "14.1% vs 16.0%"
    assert cells(s1, "Invoices evaluated", "Last fold") == "500 (80 late)"
    b = ME.side_by_side(M, "model_b")
    assert cells(b, "AUC", "Last fold") == "0.790" and cells(b, "AUC", ME.CARD_LABEL["model_b"]) == "0.781"
    assert cells(b, "Top-20% capture", "Last fold") == "34.4%"
    a = ME.side_by_side(M, "model_a")
    assert cells(a, "PR-AUC", "Last fold") == "0.660" and cells(a, "Invoices evaluated", "Last fold") == "121 (50 late)"
    # a plain line beside every measure; capture and precision say what they measure
    assert s1["What it means"].str.len().gt(0).all()
    assert cells(s1, "Top-20% capture", "What it means") == "Share of all late invoices found by checking the riskiest 20%."
    assert cells(s1, "Precision at the high cut-off", "What it means") == \
        "Of the invoices labelled Likely late, the share actually late."


def test_a16_worked_capture_uses_file_counts():
    assert ME.worked_capture(M["stage1"]) == (
        "Of the 80 invoices that turned out late on the last fold, 52 were in the riskiest 20% "
        "(100 invoices): 52 ÷ 80 = 65.0%.")
    # Stage 2: fractional 20% counts are never shown; the whole high-cut-off counts are
    wb = ME.worked_capture(M["model_b"])
    assert "20 were labelled Likely late (25 invoices at or above the high cut-off): 20 ÷ 50 = 40.0%" in wb
    assert "17.2" not in wb and "24.2" not in wb
    assert ME.precision_worked(M["model_a"]) == "18 of the 25 invoices labelled Likely late were late: 72.0%."


def test_a16_not_reliable_exactly_when_interval_includes_zero():
    t = ME.b_vs_a_table(M["b_vs_a"]).set_index("Measure")
    assert t.loc["AUC", "Reading"] == ME.NOT_RELIABLE                   # stored flag true
    assert t.loc["PR-AUC", "Reading"] == ME.INTERVAL_EXCLUDES_ZERO      # stored flag false
    assert t.loc["Top-20% capture", "Reading"] == ME.NOT_RELIABLE       # no flag: -0.02 to 0.08
    assert t.loc["AUC", "Model A (history only)"] == "0.770"
    assert t.loc["AUC", "Model B (history plus notes)"] == "0.790"
    assert t.loc["AUC", "Difference (B minus A)"] == "+0.020"
    assert t.loc["AUC", "Difference (percentage points)"] == "+2.0 pp"
    assert t.loc["AUC", "95% interval"] == "-0.012 to +0.051 (-1.2 pp to +5.1 pp)"
    assert t.loc["Top-20% capture", "Model A (history only)"] == "31.2%"
    for lo, hi, expected in [(-0.1, 0.1, True), (0.0, 0.1, True), (-0.1, 0.0, True),
                             (0.01, 0.1, False), (-0.1, -0.01, False)]:
        assert ME.interval_includes_zero({"ci_low": lo, "ci_high": hi}) is expected
    assert ME.practical_line(M["b_vs_a"], 121) == (
        "In practice: Model B finds 2 more late invoices than Model A in its riskiest 20% "
        "on the same 121 invoices.")
    assert "1 fewer late invoice " in ME.practical_line({"late_caught_diff": -1}, 269)


def test_a16_small_sample_exactly_under_30():
    f = ME.fairness_table(FX.FAIRNESS["stage1"])
    row = f[f["Group"] == "U013"].iloc[0]
    assert row["Invoices"] == "20" and row["Sample"] == ME.SMALL_SAMPLE
    assert row["Status"] == "REVIEW"
    assert row["Why"] == ("Both conditions hold: false alarms 2.50 times the overall rate (limit 1.25); "
                          "flagged at 1.80 times its own late rate (limit 1.25).")
    assert f[f["Group"] == "CA02"].iloc[0]["Sample"] == ""             # 40 invoices
    assert set(f["Status"]) == {"OK", "REVIEW"}
    fb = ME.fairness_table(FX.FAIRNESS["model_b"])
    r407 = fb[fb["Group"] == "407"].iloc[0]
    assert r407["Sample"] == ME.SMALL_SAMPLE                           # 29 invoices
    assert r407["Flag rate ÷ own late rate"] == ME.NOT_DEFINED          # null in the file
    edge = {"limits": {"false_alarm_ratio": 1.25, "flag_vs_own_late": 1.25},
            "groups": {"g": {"x": {"invoices": 30, "check": "ok"}, "y": {"invoices": 29, "check": "ok"}}}}
    e = ME.fairness_table(edge).set_index("Group")
    assert e.loc["x", "Sample"] == "" and e.loc["y", "Sample"] == ME.SMALL_SAMPLE
    cal = ME.calibration_table(M["stage1"]).set_index("Probability group")
    assert cal.loc["0.0-0.1", "Note"] == "" and cal.loc["0.7-0.8", "Note"] == ME.SMALL_SAMPLE
    assert cal.loc["0.7-0.8", "Average estimate"] == "74.1%" and cal.loc["0.7-0.8", "Actual late rate"] == "72.0%"
    assert ME.calibration_line(M["stage1"]) == (
        "Does a 70% estimate mean about 70% late? In the 0.7-0.8 group (25 invoices, small sample), "
        "the average estimate is 74.1% and 72.0% turned out late.")


def test_a16_page_shows_file_figures_and_labels():
    at = evidence_page()
    t = page_text(at)
    assert not at.exception
    for s in [ME.VALIDATION_LABEL, ME.TEST_WAITING, ME.OPEN_FORECAST, ME.DISCLOSURE,
              ME.worked_capture(M["stage1"]), ME.worked_capture(M["model_b"]),
              ME.worked_capture(M["model_a"]), ME.practical_line(M["b_vs_a"], 121),
              ME.calibration_line(M["stage1"]), ME.choice_line(M),
              "0.812", "0.790", "0.543", "0.501", "65.0%", "61.2%", "52.0%", "14.1% vs 16.0%",
              "500 (80 late)", "121 (50 late)", "0.770", "-0.012 to +0.051", "1,000 resamples",
              "5 (fixture fold, training period)", "4 (fixture fold B)", "fixture fold",
              "fixture period stage1_logistic", "fixture limitation model_b_logistic",
              "bundle_sha256: ffffffff", "Stage 1 logistic regression", "Stage 2 Model A (history only)",
              "Stage 2 Model B (history plus notes)", "0.141"]:
        assert s in t, s
    # "not statistically reliable" appears exactly on the two lines whose interval includes zero
    bva = next(d for d in at.dataframe if "Reading" in getattr(d.value, "data", d.value).columns)
    readings = getattr(bva.value, "data", bva.value)["Reading"].tolist()
    assert readings == [ME.NOT_RELIABLE, ME.INTERVAL_EXCLUDES_ZERO, ME.NOT_RELIABLE]
    assert ME.choice_line(M) == ("Why the app uses logistic regression (D-119): averaged over the "
                                 "validation folds it catches 61.2% of late invoices in the riskiest "
                                 "20%, against 60.1% for XGBoost, and it gives one probability per invoice.")
    assert "of chased invoices will be late" not in t
    assert "Test-set status: waiting for the Evaluator" in t


def test_a16_test_step_uses_evaluator_file_when_present(env):
    """T-028: a test-set file without the three stage blocks is not used; validation only, with
    a warning (the full file is covered by the T-028 tests below)."""
    path = env / "evaluation" / "metrics.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"stage1": {"auc": 0.7777}}), encoding="utf-8")
    at = evidence_page()
    t = page_text(at)
    assert not at.exception
    assert ME.TEST_INCOMPLETE in t and ME.TEST_WAITING in t
    assert "0.7777" not in t and not at.json
    assert ME.worked_capture(M["stage1"]) in t


def test_a16_page_without_metrics_file(tmp_path, monkeypatch):
    d = FX.write_fixture_dir(tmp_path / "nometrics")
    (d / "metrics.json").unlink()
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    at = evidence_page()
    assert "Validation figures are not loaded yet" in page_text(at)


def test_screens_do_not_import_metrics():
    for f in (ROOT / "app" / "screens").glob("*.py"):
        src = f.read_text()
        assert "sklearn" not in src, f
    assert "sklearn" not in (ROOT / "app" / "streamlit_app.py").read_text()


# ---------------------------------------------------------------- A15 Stage 2 side by side (T-019)

def stage2_page(date=None) -> AppTest:
    at = login(new_app())
    if date is not None:
        at.session_state["stage2_date"] = date
        at.session_state["stage2_picker"] = date
    return go(at, "Stage 2 re-check")


def frames(at: AppTest) -> list[pd.DataFrame]:
    out = []
    for d in at.dataframe:
        v = d.value
        out.append(v.data if hasattr(v, "data") else v)
    return out


def test_a15_queue_test_period_only_with_history_only_probability():
    at = stage2_page()
    q = frames(at)[0]
    # default Stage 2 date: earliest test-period Stage 2 date (2020-02-10); the training-period
    # invoice 2000 (Stage 2 date 2013-03-21, earlier) is never shown (D-137)
    assert at.session_state["stage2_date"] == dt.date(2020, 2, 10)
    assert q["Invoice ID"].tolist() == ["2001"]
    assert list(q.columns) == ["Customer", "Invoice ID", "Due date", "Stage 2 date",
                               "History only probability", "Status"]
    assert q["History only probability"].tolist() == [0.45]
    assert set(q["Status"]) == {"Re-check due; unpaid on its Stage 2 date"}
    at = stage2_page(dt.date(2020, 3, 1))
    q = frames(at)[0]
    assert q["Invoice ID"].tolist() == ["2001", "2003", "2002"]
    assert q["History only probability"].tolist() == [0.45, 0.35, 0.55]
    assert all(str(c).startswith("Customer ") for c in q["Customer"])


def test_a15_side_by_side_same_invoice_dates_lines_and_label():
    at = stage2_page()
    sbs = frames(at)[1].set_index("")
    assert list(sbs.columns) == ["History only", "History plus notes"]
    assert sbs.loc["Invoice ID"].tolist() == ["2001", "2001"]
    assert sbs.loc["Assessed", "History only"] == "as of the invoice date (2020-01-20)"
    assert sbs.loc["Assessed", "History plus notes"] == "on the Stage 2 date (2020-02-10)"
    assert sbs.loc["Probability"].tolist() == ["0.450", "0.620"]
    assert sbs.loc["Label"].tolist() == ["Watch", "Likely late"]
    # D-102 with each model's own table: country 406 is OK for Model B -> chase
    assert sbs.loc["Action"].tolist() == ["monitor", "chase"]
    assert sbs.loc["Exposure (amount × probability)"].tolist() == [
        "540.00 (currency not stated)", "744.00 (currency not stated)"]
    t = page_text(at)
    assert "Both scores are for the same IBM-set invoice, never the invoice set." in t
    assert R.WRONG_WAY == ("Notes can move a single invoice's score the wrong way; on the evidence "
                           "page, the gain from notes is not statistically reliable.")
    assert R.WRONG_WAY_SHORT == "Notes can move a single invoice's score the wrong way."
    shown = [str(w.value) for w in at.warning]
    assert (R.WRONG_WAY in shown) == R.gain_not_reliable(ME.load_metrics())
    assert sum("the wrong way" in x for x in shown + [str(c.value) for c in at.caption]) == 1
    assert "What changed" in t and R.YES_HEADING in t and R.MOVED_HEADING in t
    assert R.MOVED_CAPTION in [str(c.value) for c in at.caption]
    assert "Only the note signals that read yes" not in t
    assert R.UPPER_BOUND == ("Upper bound: the value of knowing early that a dispute was logged, "
                             "read by a near-perfect rules-based reader. Validation on the "
                             "training period.")
    assert R.UPPER_BOUND in t
    assert "What-if (hypothetical)" in t
    assert "USD" not in "\n".join(f.to_csv() for f in frames(at)[:2])
    for banned in ("customer_key", "aaaaaaaaaaaaaaaa", "disputed", "Disputed"):
        assert banned not in t
    assert ("model_b", 1) in fake_predict.CALLS


def test_a15_notes_labelled_and_this_invoice_first():
    at = stage2_page()
    md = [str(e.value) for e in at.markdown]
    caps = [str(e.value) for e in at.caption]
    note_bodies = [m for m in md if "Customer asked for the PO number." in m or "Account review call held." in m]
    assert len(note_bodies) == 2
    assert "this invoice" in note_bodies[0] and "customer account" in note_bodies[1]
    assert caps.count("Synthetic note, anchored to a real dispute event") == 2
    assert "Missing PO or contact: yes" in page_text(at)
    assert "A missing PO or contact detail was noted" in page_text(at)
    sig = frames(at)[2]
    assert dict(zip(sig["Signal"], sig["Read from the notes"])) == {
        "Open dispute": "no", "Missing PO or contact": "yes", "Promise to pay": "no", "Escalation": "no"}


def test_a15_signals_not_available_without_notes():
    at = stage2_page(dt.date(2020, 3, 1))
    at.selectbox(key="s2_pick").set_value("2002").run()
    assert not at.exception
    sig = frames(at)[2]
    assert set(sig["Read from the notes"]) == {"not available"}
    assert "No notes for this invoice or its account" in page_text(at)
    # wrong way for this invoice: notes lower the score
    sbs = frames(at)[1].set_index("")
    assert sbs.loc["Probability"].tolist() == ["0.550", "0.400"]


def test_a15_model_b_scored_once_per_invoice_per_session():
    at = stage2_page(dt.date(2020, 3, 1))
    at.selectbox(key="s2_pick").set_value("2001").run()
    at.selectbox(key="s2_pick").set_value("2002").run()
    at.selectbox(key="s2_pick").set_value("2001").run()
    b_calls = [c for c in fake_predict.CALLS if c[0] == "model_b"]
    assert len(b_calls) == len(set(at.session_state["stage2_b"].keys())) == 2
    assert [c for c in fake_predict.CALLS if c[0] == "model_a"] == [("model_a", 3)]


def test_a15_draft_follows_notes_action_and_open_dispute_refusal():
    at = stage2_page(dt.date(2020, 3, 1))
    at.selectbox(key="s2_pick").set_value("2001").run()
    assert at.button(key="s2_draft_btn")
    at.button(key="s2_draft_btn").click().run()
    assert not at.exception
    assert at.session_state["drafts_used"] == 1
    assert "1200.00 (currency not stated)" in at.session_state["draft_text"].replace(",", "")
    at.selectbox(key="s2_pick").set_value("2003").run()
    assert "Open dispute: no reminder" in texts(at)
    assert not [b for b in at.button if b.key == "s2_draft_btn"]
    at.selectbox(key="s2_pick").set_value("2002").run()     # Watch under History plus notes
    assert not [b for b in at.button if b.key == "s2_draft_btn"]


def test_stage2_pure_helpers():
    assert R.yes_signals({"open_dispute": "no", "escalation": "yes", "promise_to_pay": "not available",
                          "tone": "yes"}) == ["Escalation"]
    assert R.yes_signals({"open_dispute": "no"}) == [] and R.yes_signals(None) == []
    assert R.moved_score([{"group": "Notes", "text": "x"}, {"group": "This invoice", "text": "y"}]) == ["x"]
    assert R.wrong_way_sentence(True) == R.WRONG_WAY
    assert R.wrong_way_sentence(False) == "Notes can move a single invoice's score the wrong way."
    mine, acc = R.ordered_notes([{"scope": "customer account"}, {"scope": "this invoice"},
                                 {"scope": "another invoice"}])
    assert [n["scope"] for n in mine] == ["this invoice"]
    assert [n["scope"] for n in acc] == ["customer account", "another invoice"]
    inc = {"includes_zero": True}
    exc = {"includes_zero": False}
    assert R.gain_not_reliable({"b_vs_a": {"auc": inc, "pr_auc": inc, "top20_capture": inc}})
    assert not R.gain_not_reliable({"b_vs_a": {"auc": inc, "pr_auc": exc, "top20_capture": inc}})
    assert not R.gain_not_reliable({})
    rows = FX.stage2_rows()
    assert C.stage2_test_rows(rows, {})["invoice_id"].tolist() == ["2001", "2003", "2002"]
    assert C.stage2_test_rows(rows, {"stage2_test_start": "2020-01-21"})["invoice_id"].tolist() == ["2003", "2002"]
    assert C.load_app_data(str(S.app_data_dir()))["stage2_default"] == dt.date(2020, 2, 10)


# ---------------------------------------------------------------- D-140 calibration sentence

def test_d140_calibration_sentence_limits():
    def cal(n, est, act):
        return {"calibration": [{"group": "0.7-0.8", "invoices": n, "mean_predicted": est,
                                 "actual_rate": act}]}
    assert ME.CALIBRATION_LOW_TEXT == "Estimates in this range run a little low"
    assert ME.CALIBRATION_LOW_GAP == 0.05 and ME.CALIBRATION_LOW_MIN_INVOICES == 30
    real = cal(74, 0.739, 0.824)          # Stage 1, 0.7-0.8 (D-140 example)
    assert ME.calibration_table(real)["Note"].tolist() == ["Estimates in this range run a little low"]
    assert ME.calibration_line(real).endswith("turned out late. Estimates in this range run a little low.")
    assert ME.calibration_table(cal(29, 0.739, 0.824))["Note"].tolist() == ["small sample"]
    assert ME.calibration_table(cal(30, 0.739, 0.824))["Note"].tolist() == [ME.CALIBRATION_LOW_TEXT]
    assert ME.calibration_table(cal(100, 0.75, 0.80))["Note"].tolist() == [""]     # exactly 5 points
    assert ME.calibration_table(cal(100, 0.80, 0.70))["Note"].tolist() == [""]     # runs high
    assert "run a little low" not in ME.calibration_line(cal(100, 0.75, 0.80))
    # fixture file: no group qualifies (Model B 0.7-0.8 has 12 invoices)
    assert "run a little low" not in page_text(evidence_page())


# ---------------------------------------------------------------- T-023: review T-022 and QA T-021 fixes

def _visible(at: AppTest) -> list[tuple[str, str]]:
    """(element type, text) of every element on the main page that is not inside an expander,
    in page order."""
    out: list[tuple[str, str]] = []

    def walk(node, in_expander: bool):
        kids = getattr(node, "children", None)
        if isinstance(kids, dict):
            inside = in_expander or getattr(node, "type", "") == "expander"
            for k in sorted(kids):
                walk(kids[k], inside)
            return
        if not in_expander:
            out.append((str(getattr(node, "type", "")), str(getattr(node, "value", ""))))

    walk(at.main, False)
    return out


def test_t023_m1_synthetic_caption_in_view_above_every_stage2_result():
    """Review T-022 M1 (contract 6 rule 8): on the evidence page the caption is rendered outside
    any expander, directly above the Model B block, the A vs B table and the Model B and Model A
    calibration tables."""
    assert C.STAGE2_SYNTHETIC == ("Stage 2 figures use synthetic notes anchored to real dispute "
                                  "events; the gain is an upper bound.")
    vis = _visible(evidence_page())
    caps = [i for i, (_, v) in enumerate(vis) if C.STAGE2_SYNTHETIC in v]

    def first(pred):
        return next(i for i, (t, v) in enumerate(vis) if pred(t, v))

    b_block = first(lambda t, v: v == f"**{ME.STAGES['model_b']}**")
    a_block = first(lambda t, v: v == f"**{ME.STAGES['model_a']}**")
    bva_head = first(lambda t, v: v == "Does Stage 2 add value?")
    cal_head = first(lambda t, v: v.startswith("Calibration"))
    cal_b = first(lambda t, v: v.startswith(f"**{ME.STAGES['model_b']}** (fold:"))
    cal_a = first(lambda t, v: v.startswith(f"**{ME.STAGES['model_a']}** (fold:"))
    for block in (b_block, cal_b):
        assert block - 1 in caps, vis[block]                 # the element right above it
    # T-028 (review T-025 n2): Model A uses no notes, so its blocks carry the history-only caption
    for block in (a_block, cal_a):
        assert vis[block - 1][1] == ME.MODEL_A_CAPTION, vis[block - 1]
        assert block - 1 not in caps
    assert any(bva_head < c < cal_head for c in caps)        # above the A vs B table
    assert C.TAG_ACTUAL in [v for _, v in vis]               # Stage 1 tagged as actual data


def test_t023_m1_whatif_label_says_synthetic_notes_and_names_folds():
    """Review T-022 M1 and m-R4 on the Stage 2 screen, outside any expander."""
    at = stage2_page(dt.date(2020, 3, 1))
    vis = [v for _, v in _visible(at)]
    label = next(v for v in vis if R.UPPER_BOUND in v)
    assert "synthetic notes" in label.lower()
    assert any("folds 2 to 4, average of 5 note generations" in v for v in vis)


def test_t023_qa_m1_stage1_cad_draft_on_screen_states_cad_amount():
    at = login(new_app())
    at.session_state["stage1_date"] = dt.date(2020, 3, 31)
    at.session_state["stage1_picker"] = dt.date(2020, 3, 31)
    at.session_state["selected_invoice"] = "1001"
    at = go(at, "Invoice detail")
    at.button(key="draft_btn").click().run()
    assert not at.exception
    text = at.session_state["draft_text"]
    assert "CAD 1,000.00" in text and "750.00" not in text and "currency not stated" not in text
    from app.screens import invoice_detail as D
    d = {"text": "Amount: 980.00 (currency not stated)"}
    assert D.state_currency(d, {"amount": 980.0, "currency": C.CURRENCY_NOT_STATED}) == d
    assert D.state_currency({"text": "USD 5.00"}, {"amount": 5.0, "currency": "USD"})["text"] == "USD 5.00"


def test_t023_qa_m2_notes_checked_at_startup(monkeypatch, tmp_path):
    """Spec 4.7: the notes file is checked when the data loads, before any Stage 2 page."""
    monkeypatch.setenv("NOTES_PATH", str(tmp_path / "ok" / "notes_masked.csv"))
    fake_predict.NOTES_LOADED.clear()
    at = login(new_app())                                     # lands on "Start here"
    assert at.session_state["page"] == "Start here"
    assert fake_predict.NOTES_LOADED == [(str(tmp_path / "ok" / "notes_masked.csv"), "fixture-notes-sha")]

    def refuse(path, sha):
        raise ValueError("notes_masked.csv SHA-256 differs from manifest.json")
    monkeypatch.setenv("NOTES_PATH", str(tmp_path / "bad" / "notes_masked.csv"))
    monkeypatch.setattr(fake_predict, "load_notes", refuse)
    at = login(new_app())
    assert not at.exception
    assert any("Notes file refused at start-up (ValueError)" in str(w.value) for w in at.sidebar.warning)
    at.session_state["stage2_date"] = dt.date(2020, 3, 1)
    at.session_state["stage2_picker"] = dt.date(2020, 3, 1)
    at = go(at, "Stage 2 re-check")
    assert "History plus notes cannot be scored: ValueError." in texts(at)
    assert not [c for c in fake_predict.CALLS if c[0] == "model_b"]


def test_t023_qa_m5_one_source_for_the_test_period_start():
    assert C.stage2_test_start({}) == dt.date(2013, 7, 1)
    assert C.stage2_test_start({"stage2_test_start": "2013-08-01"}) == dt.date(2013, 8, 1)
    assert C.stage2_test_start({"test_start": "2013-08-01"}) == dt.date(2013, 7, 1)   # one key only
    from src.data.load import CUT_B
    assert pd.Timestamp(C.STAGE2_TEST_START) == CUT_B
    hits = [p for p in (ROOT / "app").rglob("*.py") if p.name != "precompute.py"
            and ("2013-07-01" in p.read_text(encoding="utf-8") or "2013, 7, 1" in p.read_text(encoding="utf-8"))]
    assert hits == [ROOT / "app" / "screens" / "common.py"]


def test_t023_m_r3_fallback_is_d141_first_clause():
    d141 = ("Notes can move a single invoice's score the wrong way; on the evidence page, the gain "
            "from notes is not statistically reliable.")
    assert R.WRONG_WAY == d141
    assert R.WRONG_WAY_SHORT == d141.split(";")[0] + "."
    assert d141.startswith(R.WRONG_WAY_SHORT[:-1])
    exc = {"includes_zero": False}
    assert R.wrong_way_sentence(R.gain_not_reliable({"b_vs_a": {"auc": exc}})) == R.WRONG_WAY_SHORT


def test_t023_m_r6_missing_currency_or_rate_warns(tmp_path):
    import shutil
    d = tmp_path / "data"
    shutil.copytree(S.app_data_dir(), d)
    rows = pd.read_parquet(d / "stage1_rows.parquet")
    cur = next(c for c in ("currency", "invoice_currency") if c in rows.columns)
    rows.drop(columns=cur).to_parquet(d / "stage1_rows.parquet")
    t = json.loads((d / "thresholds.json").read_text())
    t.pop("cad_to_usd")
    (d / "thresholds.json").write_text(json.dumps(t))
    out = C.load_app_data(str(d))
    assert C.WARN_NO_CURRENCY_COLUMN in out["warnings"] and C.WARN_NO_RATE in out["warnings"]
    assert out["cad_to_usd"] == C.CAD_TO_USD_FALLBACK
    # blank currency values: counted and warned
    rows2 = pd.read_parquet(S.app_data_dir() / "stage1_rows.parquet")
    rows2.loc[rows2.index[:2], cur] = None
    w: list = []
    view = C.canonical_stage1(rows2, w)
    assert w == [C.warn_missing_currency(2)] and set(view["currency"].iloc[:2]) == {"USD"}
    assert C.load_app_data(str(S.app_data_dir()))["warnings"] == []


def test_t023_m_r6_warning_is_visible_on_screen(monkeypatch, tmp_path):
    import shutil
    d = tmp_path / "data"
    shutil.copytree(S.app_data_dir(), d)
    t = json.loads((d / "thresholds.json").read_text())
    t.pop("cad_to_usd")
    (d / "thresholds.json").write_text(json.dumps(t))
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    at = go(login(new_app()), "Dashboard")
    assert C.WARN_NO_RATE in [str(w.value) for w in at.warning]


def test_t023_m_r7_stage1_scores_shared_across_sessions(monkeypatch, tmp_path):
    """A second session reuses the Stage 1 scores (keyed on the data and model hashes)."""
    import shutil
    d = tmp_path / "data"
    shutil.copytree(S.app_data_dir(), d)
    rows = pd.read_parquet(d / "stage1_rows.parquet")
    rows.attrs["t023"] = str(tmp_path)                  # a data file no other test has scored
    rows.to_parquet(d / "stage1_rows.parquet")
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    fake_predict.CALLS.clear()
    a = go(login(new_app()), "Dashboard")
    assert [c for c in fake_predict.CALLS if c[0] == "stage1"] == [("stage1", len(rows))]
    b = go(login(new_app()), "Dashboard")                    # a new session
    assert [c for c in fake_predict.CALLS if c[0] == "stage1"] == [("stage1", len(rows))]
    assert a.session_state["stage1_scores"]["scored_at"] == b.session_state["stage1_scores"]["scored_at"]


# ---------------------------------------------------------------- T-028 evidence page leads with the test set

E = FX.EVALUATION


@pytest.fixture
def test_file(env):
    return FX.write_evaluation(env / "evaluation" / "metrics.json")


def test_t028_progression_and_readiness():
    assert ME.test_ready(E) and not ME.test_ready(None) and not ME.test_ready({"stage1": {}})
    assert ME.progression(E) == [("Training", "done"),
                                 ("Validation", "done: Validation on the training period"),
                                 ("Test set", "done: real outcomes, scored once (Nov 29)"),
                                 ("Open invoices", "forecast only, no accuracy claim")]
    assert ME.progression(None)[2] == ("Test set", "waiting for the Evaluator")


def test_t028_stage_blocks_lead_with_test_figures():
    s1 = ME.test_side_by_side(E, M, "stage1")
    test, val, base = ME.TEST_LABEL, ME.VAL_LAST, ME.BASELINE_COL
    assert list(s1.columns)[:3] == ["Measure", "Test set (unseen invoices, real outcomes)",
                                    "Validation on the training period (last fold)"]
    expected = {  # measure: (test, validation last fold, baseline), written from the fixtures
        "AUC": ("0.835", "0.812", "0.679"),
        "PR-AUC": ("0.601", "0.543", "0.301"),
        "Top-20% capture": ("64.0% (96 of 150)", "65.0% (52 of 80)", "46.8%"),
        "Precision at the high cut-off": ("40.0% (90 of 225)", "52.0% (52 of 100)", "no cut-off"),
        "Recall at the high cut-off": ("60.0% (90 of 150)", "65.0% (52 of 80)", "no cut-off"),
        "High cut-off": ("0.203", "0.203", "no cut-off"),
        "Predicted vs actual late rate": ("14.1% vs 15.0%", "14.1% vs 16.0%", "11.0% vs 15.0%"),
        "Invoices evaluated": ("1,002 (150 late)", "500 (80 late)", "1,002 (150 late)"),
    }
    for measure, (t, v, b) in expected.items():
        assert (cells(s1, measure, test), cells(s1, measure, val), cells(s1, measure, base)) == \
            (t, v, b), measure
    assert "70.2" not in s1.to_csv() and "200.4" not in s1.to_csv()   # expected/fractional counts
    mb = ME.test_side_by_side(E, M, "model_b")
    assert cells(mb, "AUC", test) == "0.776" and cells(mb, "AUC", base) == "0.630"
    assert cells(mb, "Top-20% capture", test) == "33.8% (27 of 80)"
    assert cells(mb, "Top-20% capture", val) == "34.4%"                # 17.2 of 50: not whole
    assert cells(mb, "Precision at the high cut-off", test) == "75.0% (12 of 16)"
    ma = ME.test_side_by_side(E, M, "model_a")
    assert cells(ma, "Recall at the high cut-off", test) == "26.3% (21 of 80)"   # 0.2625 half up
    assert ME.test_worked_capture(E["stage1"]) == (
        "Test set: of the 150 invoices that turned out late, 96 were in the riskiest 20% of the "
        "1,002 invoices: 96 ÷ 150 = 64.0%.")
    assert ME.test_cutoff_worked(E["stage1"]) == [
        "Test set, precision at the saved high cut-off (0.203): 90 of the 225 invoices labelled "
        "Likely late were late: 90 ÷ 225 = 40.0%.",
        "Test set, recall at the same cut-off: 90 of the 150 late invoices were labelled Likely "
        "late: 90 ÷ 150 = 60.0%."]
    assert ME.test_cutoff_worked(E["stage1_baseline"]) == []
    # no validation file: test figures still show
    assert cells(ME.test_side_by_side(E, None, "stage1"), "AUC", val) == ME.NOT_LOADED


def test_t028_b_vs_a_reliability_ceiling_and_notes():
    t = ME.b_vs_a_table(E["b_vs_a"], ME.RELIABLE).set_index("Measure")
    assert t["Reading"].tolist() == ["statistically reliable", "not statistically reliable",
                                     "not statistically reliable"]
    assert t.loc["AUC", "Difference (percentage points)"] == "+3.4 pp"
    assert t.loc["AUC", "95% interval"] == "+0.005 to +0.066 (+0.5 pp to +6.6 pp)"
    assert ME.test_practical_line(E["b_vs_a"], 200, 80) == (
        "In practice: Model B finds 3 more late invoices than Model A in its riskiest 20% on the "
        "same 200 invoices (27 against 24 of 80 late). This difference is not statistically "
        "reliable.")
    assert ME.ceiling_line(E) == (
        "Share of the ceiling's gain that Model B recovers, (B minus A) ÷ (ceiling minus A); the "
        "ceiling model is given the real Disputed flag and is for evaluation only (test AUC "
        "0.812): AUC 48.2%, PR-AUC 22.6%, top-20% capture 42.9%.")
    assert ME.d145_note(E, M) == (
        "Model B's 'Likely late' line was set on validation data where 41% of invoices were late, "
        "so on the test set it flags only 8.0%. It was not moved after seeing test results.")
    assert ME.d146_line(E) == (
        "G3 accepted with a condition (D-146): two Stage 1 groups fail the fairness check; the app "
        "always routes them to review, never chase.")
    # the validation reading keeps its pre-T-028 wording
    assert ME.b_vs_a_table(M["b_vs_a"])["Reading"].tolist()[1] == ME.INTERVAL_EXCLUDES_ZERO


def test_t028_real_file_wording_from_its_values():
    """The real file's B vs A flags give: AUC reliable, PR-AUC and top-20% not (D-143)."""
    real = {"auc": {"a": 0.749862, "b": 0.786723, "diff": 0.036861, "diff_pp": 3.686108,
                    "ci_low": 0.003724, "ci_high": 0.073405, "includes_zero": False},
            "pr_auc": {"a": 0.643501, "b": 0.663025, "diff": 0.019524, "diff_pp": 1.952444,
                       "ci_low": -0.039382, "ci_high": 0.072083, "includes_zero": True},
            "top20_capture": {"a": 0.347826, "b": 0.373913, "diff": 0.026087, "diff_pp": 2.608696,
                              "ci_low": -0.028585, "ci_high": 0.087304, "includes_zero": True},
            "late_caught_diff": 3, "late_caught": {"a": 40, "b": 43}}
    assert ME.b_vs_a_table(real, ME.RELIABLE)["Reading"].tolist() == [
        ME.RELIABLE, ME.NOT_RELIABLE, ME.NOT_RELIABLE]
    assert ME.test_practical_line(real, 320, 115) == (
        "In practice: Model B finds 3 more late invoices than Model A in its riskiest 20% on the "
        "same 320 invoices (43 against 40 of 115 late). This difference is not statistically "
        "reliable.")
    s1 = {"invoices": 12526, "top20": {"flagged": 2505.2, "late_in_top20": 1078,
                                       "late_total": 1690, "capture": 0.6379}}
    assert ME.test_worked_capture(s1) == (
        "Test set: of the 1,690 invoices that turned out late, 1,078 were in the riskiest 20% of "
        "the 12,526 invoices: 1,078 ÷ 1,690 = 63.8%.")
    assert ME.d145_note({"fairness": {"model_b": {"groups": {"c": {"ALL": {"flag_rate": 0.0844}}}}}},
                        {"model_b": {"actual_late_rate": 0.4498}}) == (
        "Model B's 'Likely late' line was set on validation data where 45% of invoices were late, "
        "so on the test set it flags only 8.4%. It was not moved after seeing test results.")
    assert ME.d146_line({"fairness": {"stage1": {"review": ["a", "b", "c", "d", "e"]}}}) == (
        "G3 accepted with a condition (D-146): five Stage 1 groups fail the fairness check; the "
        "app always routes them to review, never chase.")


def test_t028_display_rounding_is_half_up():
    """One stored value shows one way: real Model A PR-AUC is 0.6435 in its block and 0.643501
    in the A vs B table; both show 0.644, as in the Evaluator's report."""
    assert ME.f3(0.6435) == "0.644" == ME.f3(0.643501)
    assert ME.f3(0.6845) == "0.685" and ME.pct(0.2625) == "26.3%" and ME.pct(0.0844) == "8.4%"
    assert ME.f2(8.6879) == "8.69" and ME.f3(None) == ME.NOT_DEFINED


def test_t028_test_calibration_uses_d140_rule():
    cal = ME.calibration_table(E["stage1"]).set_index("Probability group")
    assert cal.loc["0.1-0.2", "Note"] == ME.CALIBRATION_LOW_TEXT        # 13.0% vs 19.0%, 200
    assert cal.loc["0.0-0.1", "Note"] == "" and cal.loc["0.7-0.8", "Note"] == ""
    assert ME.calibration_line(E["stage1"]) == (
        "Does a 70% estimate mean about 70% late? In the 0.7-0.8 group (40 invoices), the "
        "average estimate is 75.0% and 70.0% turned out late.")
    assert ME.calibration_table(E["model_b"])["Note"].tolist() == [ME.CALIBRATION_LOW_TEXT]


def test_t028_test_fairness_tables():
    f = ME.fairness_table(E["fairness"]["stage1"]).set_index("Group")
    assert f.loc["CA02", "Status"] == "REVIEW" and f.loc["none", "Status"] == "REVIEW"
    assert f.loc["none", "Sample"] == ME.SMALL_SAMPLE                 # 12 invoices
    assert f.loc["CA02", "Why"] == ("Both conditions hold: false alarms 6.50 times the overall "
                                    "rate (limit 1.25); flagged at 1.90 times its own late rate "
                                    "(limit 1.25).")
    fb = ME.fairness_table(E["fairness"]["model_b"]).set_index("Group")
    assert fb.loc["406", "Status"] == "OK" and fb.loc["406", "Why"].startswith("Only one condition")
    assert ME.fairness_heading("Stage 1 logistic regression", E["fairness"]["stage1"],
                               ME.TEST_LABEL) == (
        "**Stage 1 logistic regression** (Test set (unseen invoices, real outcomes); flag rule: "
        "score >= saved validation high cut-off 0.2034)")


def test_t028_page_with_test_file(test_file):
    at = evidence_page()
    assert not at.exception
    t = page_text(at)
    for s in ["done: real outcomes, scored once (Nov 29)", ME.OPEN_FORECAST, ME.TEST_LABEL,
              ME.VALIDATION_LABEL, ME.TEST_BANNER, ME.DISCLOSURE,
              ME.test_worked_capture(E["stage1"]), *ME.test_cutoff_worked(E["model_b"]),
              ME.test_practical_line(E["b_vs_a"], 200, 80), ME.ceiling_line(E),
              ME.d145_note(E, M), ME.d146_line(E), ME.calibration_line(E["stage1"]),
              ME.CALIBRATION_LOW_TEXT, ME.xgb_test_line(E), ME.choice_line(M), ME.TEST_STATUS,
              "64.0% (96 of 150)", "1,002 (150 late)", "0.835", "0.812", "no cut-off",
              "statistically reliable", "not statistically reliable", "1,000 resamples",
              "stage1_logistic; bundle_sha256: stag-sha", "fixture IBM test invoices (200; 80 late)",
              "fixture limitation model_b_logistic", "0.141"]:
        assert s in t, s
    assert ME.TEST_WAITING not in t and not at.json
    # the first results table on the page is the Stage 1 test table
    first = at.dataframe[0].value
    first = getattr(first, "data", first)
    assert list(first.columns)[1] == ME.TEST_LABEL and first.iloc[0, 1] == "0.835"


def test_t028_captions_in_view_with_test_file(test_file):
    vis = _visible(evidence_page())
    caps = [i for i, (_, v) in enumerate(vis) if C.STAGE2_SYNTHETIC in v]

    def first(pred):
        return next(i for i, (t, v) in enumerate(vis) if pred(t, v))

    b_block = first(lambda t, v: v == f"**{ME.STAGES['model_b']}**")
    a_block = first(lambda t, v: v == f"**{ME.STAGES['model_a']}**")
    bva_head = first(lambda t, v: v == "Does Stage 2 add value?")
    cal_head = first(lambda t, v: v.startswith("Calibration"))
    cal_b = first(lambda t, v: v.startswith(f"**{ME.STAGES['model_b']}** (Test set"))
    cal_a = first(lambda t, v: v.startswith(f"**{ME.STAGES['model_a']}** (Test set"))
    fair_b = first(lambda t, v: v.startswith(f"**{ME.FAIRNESS_TABLES['model_b']}** (Test set"))
    fair_a = first(lambda t, v: v.startswith(f"**{ME.FAIRNESS_TABLES['model_a']}** (Test set"))
    for block in (b_block, cal_b, fair_b):
        assert block - 1 in caps, vis[block]
    for block in (a_block, cal_a, fair_a):
        assert vis[block - 1][1] == ME.MODEL_A_CAPTION, vis[block - 1]
    assert any(bva_head < c < cal_head for c in caps)
    texts_vis = [v for _, v in vis]
    assert ME.d146_line(E) in texts_vis and ME.d145_note(E, M) in texts_vis


def test_t028_page_test_file_without_validation_file(test_file, tmp_path, monkeypatch):
    d = FX.write_fixture_dir(tmp_path / "nometrics")
    (d / "metrics.json").unlink()
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    at = evidence_page()
    assert not at.exception
    t = page_text(at)
    assert "only test-set figures are shown" in t and ME.test_worked_capture(E["stage1"]) in t

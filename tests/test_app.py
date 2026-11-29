"""Screen tests for the app (specs/app.md section 7: A1, A3, A10 to A12, A16, A18,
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
    assert go_buttons == ["go_1", "go_2", "go_3", "go_5"]   # step 4 hidden until built
    for key in go_buttons:
        at = go(at, "Start here")
        at.button(key=key).click().run()
        assert not at.exception
        assert at.session_state["page"] in ("Dashboard", "Invoice detail", "Model evidence")
    assert at.session_state["page"] == "Model evidence"
    assert "Coming next" not in texts(at)
    at = go(at, "Stage 2 re-check")
    assert "Coming next" in texts(at)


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
    path = env / "evaluation" / "metrics.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"stage1": {"auc": 0.7777}}), encoding="utf-8")
    at = evidence_page()
    t = page_text(at)
    assert ME.TEST_WAITING not in t
    assert "Test set (Evaluator, real outcomes)" in t
    assert "0.7777" in str([j.value for j in at.json])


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

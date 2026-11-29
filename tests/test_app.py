"""Screen tests for the Stage 1 app (specs/app.md section 7: A1, A3, A10 to A12, A18,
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
    assert go_buttons == ["go_1", "go_2", "go_3"]        # steps 4 and 5 hidden until built
    for key in go_buttons:
        at = go(at, "Start here")
        at.button(key=key).click().run()
        assert not at.exception
        assert at.session_state["page"] in ("Dashboard", "Invoice detail")
    for page, word in [("Stage 2 re-check", "Coming next"), ("Model evidence", "Coming next")]:
        at = go(at, page)
        assert word in texts(at)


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


def test_screens_do_not_import_metrics():
    for f in (ROOT / "app" / "screens").glob("*.py"):
        src = f.read_text()
        assert "sklearn" not in src, f
    assert "sklearn" not in (ROOT / "app" / "streamlit_app.py").read_text()

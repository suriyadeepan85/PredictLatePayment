"""Screen tests for the app (specs/app.md section 7: A1, A3, A9 button, A10 to A12, A15, A16,
A18, and section 11.9 for the first UX cut, T-030). Run on the fixture folder in
tests/app_fixtures/ with a marked test double for src.model.predict; no raw data, models or
browser.
"""
from __future__ import annotations

import datetime as dt
import json
import re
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
from app.screens import invoices as INV  # noqa: E402
from app.screens import invoice_detail as D  # noqa: E402
from app.screens import stage2_recheck as R  # noqa: E402
from app.screens import today_run  # noqa: E402
from app.screens import model_evidence as ME  # noqa: E402

APP = str(ROOT / "app" / "streamlit_app.py")
PW = "fixture-password"
IBM_IDS = ["2001", "2002", "2003"]
SET1_IDS = [r[0] for r in FX.STAGE1]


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
    # T-043: no test reaches the AI service. No key, and no client unless a test injects one.
    from app import ai_assist
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("AI_MODEL", raising=False)
    monkeypatch.setattr(ai_assist, "CLIENT_FACTORY", None)
    monkeypatch.setattr(ai_assist, "get_api_key", lambda: None)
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


def lock(at: AppTest, ds: str = "invoice_set") -> AppTest:
    at.radio(key="ds_choice").set_value(ds)
    at.button(key="ds_lock").click().run()
    assert not at.exception, at.exception
    assert at.session_state["dataset"] == ds
    return at


def go(at: AppTest, page: str) -> AppTest:
    at.radio(key="page").set_value(page)
    at.run()
    assert not at.exception, at.exception
    return at


def run_batch(at: AppTest) -> AppTest:
    at = go(at, "Today's run")
    at.button(key="run_btn").click().run()
    assert not at.exception, at.exception
    return at


def app_for(ds: str = "invoice_set", run: bool = False, page: str | None = None) -> AppTest:
    at = lock(login(new_app()), ds)
    if run:
        at = run_batch(at)
    if page:
        at = go(at, page)
    return at


def pick(at: AppTest, invoice_id: str) -> AppTest:
    at.selectbox(key="inv_pick").set_value(invoice_id).run()
    assert not at.exception, at.exception
    return at


def detail(ds: str, invoice_id: str) -> AppTest:
    return pick(app_for(ds, run=True, page="Invoices"), invoice_id)


def strip_text(at: AppTest) -> str:
    """The status strip (12.4) markdown, or "" when absent."""
    return "\n".join(str(m.value) for m in at.markdown if C.STRIP_MARK in str(m.value))


def texts(at: AppTest) -> str:
    parts = []
    for kind in ("markdown", "caption", "info", "warning", "error", "subheader", "header", "title"):
        parts += [str(e.value) for e in getattr(at, kind)]
    parts += [str(e.value) for e in at.sidebar.caption]
    return "\n".join(parts)


def page_text(at: AppTest) -> str:
    """Every text element plus every metric and every cell of every table on the page."""
    parts = [texts(at)] + [str(e.value) for e in at.text]
    parts += [f"{m.label} {m.value}" for m in at.metric]
    for d in at.dataframe:
        v = d.value
        v = v.data if hasattr(v, "data") else v
        parts.append(v.to_csv(index=False))
    return "\n".join(parts)


def frames(at: AppTest) -> list[pd.DataFrame]:
    out = []
    for d in at.dataframe:
        v = d.value
        out.append(v.data if hasattr(v, "data") else v)
    return out


def data():
    return C.load_app_data(str(Path(S.app_data_dir())))


def table(state_overrides=None, demo="2020-03-31", medium=0.059, high=0.141):
    d = data()
    scores, _ = C.score_stage1(d["stage1_rows"])
    return C.stage1_table(d["stage1_view"], scores, dt.date.fromisoformat(demo), medium, high,
                          d["cad_to_usd"], d["fairness"]["stage1"]["groups"])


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


def _in_expander(at: AppTest, label: str) -> list[tuple[str, str]]:
    """(element type, text) of every element inside the expander ``label``, in page order."""
    out: list = []

    def walk(node, inside):
        kids = getattr(node, "children", None)
        if isinstance(kids, dict):
            here = inside or (getattr(node, "type", "") == "expander"
                              and getattr(node, "label", None) == label)
            for k in sorted(kids):
                walk(kids[k], here)
            return
        if inside:
            out.append((str(getattr(node, "type", "")), str(getattr(node, "value", ""))))
    walk(at.main, False)
    return out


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
    assert s["Chance of late payment"] == "20%, about 2 in 10"
    # 12.4 (T-039): core columns only; dates, days until due and dispute status in the detail
    assert list(shown.columns) == ["Invoice ID", "Customer", "Label", "Action",
                                   "Chance of late payment", "Amount (USD)", "Due date",
                                   "Exposure (amount × probability)"]
    assert set(df["dispute"]) == {"not available"}


def test_a1_totals_labels_sort_and_line():
    df = table()
    s = C.summary(df)
    # hand sums from the fixture (amount in USD x probability)
    high = {"1001": (750, .2), "1002": (5000, .5), "1003": (2000, .3), "1004": (800, .15),
            "1009": (1000, .4)}
    medium = {"1005": (3000, .1), "1006": (400, .06)}
    low = {"1007": (10000, .02), "1008": (450, .05)}
    assert s["high"] == {"count": 5, "value": pytest.approx(9550)}
    assert s["medium"] == {"count": 2, "value": pytest.approx(3400)}
    assert s["low"] == {"count": 2, "value": pytest.approx(10450)}
    assert s["total_value"] == pytest.approx(9550 + 3400 + 10450)
    total_exp = sum(a * p for g in (high, medium, low) for a, p in g.values())
    assert s["total_exposure"] == pytest.approx(total_exp)
    assert s["follow_up"] == 5
    high_exp = sum(a * p for a, p in high.values())
    assert C.high_band_line(s) == f"High risk: 5 invoices, {high_exp / total_exp:.0%} of total exposure"
    assert dict(zip(df["invoice_id"], df["label"]))["1001"] == "High risk"
    assert dict(zip(df["invoice_id"], df["label"]))["1005"] == "Medium risk"
    assert dict(zip(df["invoice_id"], df["label"]))["1007"] == "Low risk"
    # sort: band, then exposure within band
    assert df["invoice_id"].tolist() == ["1002", "1003", "1009", "1001", "1004", "1005", "1006",
                                         "1007", "1008"]


def test_a1_cutoffs_change_bands_not_probabilities():
    base = table()
    moved = table(medium=0.1, high=0.4)
    assert base.set_index("invoice_id")["probability"].equals(
        moved.set_index("invoice_id").loc[base["invoice_id"], "probability"])
    assert dict(zip(moved["invoice_id"], moved["band"]))["1003"] == "medium"
    assert dict(zip(moved["invoice_id"], moved["band"]))["1002"] == "high"

def test_a1_set_cutoffs_blocks_crossing():
    st = {}
    S.init_cutoffs(st, 0.059, 0.141)
    assert not S.set_cutoffs(st, 0.2, 0.141)
    assert st["cutoffs"] == {"medium": 0.059, "high": 0.141}
    assert not S.set_cutoffs(st, 0.141, 0.141)
    assert S.set_cutoffs(st, 0.05, 0.2) and not S.cutoffs_at_default(st)


def test_a1_defaults_crossing_and_caption_on_screen():
    at = app_for("invoice_set", run=True)                    # stays on Today's run
    assert at.slider(key="sl_medium").value == pytest.approx(0.059)
    assert at.slider(key="sl_high").value == pytest.approx(0.141)
    assert C.FAIRNESS_CAPTION not in texts(at)
    assert "High risk: 5 invoices" in texts(at)
    assert C.EXPOSURE_LINE in texts(at)
    assert "0.75 USD per CAD" in texts(at)
    calls = len(fake_predict.CALLS)
    at.slider(key="sl_high").set_value(0.03).run()          # crossing move is blocked
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.141)
    assert "blocked" in texts(at)
    at.slider(key="sl_high").set_value(0.3).run()           # bands change, never rescored
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.3)
    assert C.FAIRNESS_CAPTION in texts(at)
    assert "High risk: 3 invoices" in texts(at)
    assert len(fake_predict.CALLS) == calls
    at.button(key="cut_reset").click().run()
    assert at.session_state["cutoffs"]["high"] == pytest.approx(0.141)
    assert C.FAIRNESS_CAPTION not in texts(at)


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

def test_a11_smoke_every_page_both_datasets_and_go_buttons():
    at = login(new_app())
    assert "Scoring: live, in-app model" in [c.value for c in at.sidebar.caption]
    assert "Drafts: template or AI" in [c.value for c in at.sidebar.caption]
    # no pages before the lock; the view toggle (12.1) is the only other radio
    assert [r.key for r in at.radio] == ["ds_choice", "view_choice"]
    assert at.radio(key="ds_choice").options == [C.DATASET_NAMES[k] for k in S.DATASET_KEYS]
    assert "press Lock" in texts(at)
    at = lock(at, "invoice_set")
    assert at.radio(key="page").options == S.PAGES == [
        "Start here", "Today's run", "Invoices", "Actions", "Evidence and charts",
        "Trust and limits"]
    for ds in S.DATASET_KEYS:
        if ds == "ibm_set":
            at.button(key="ds_switch").click().run()
            assert at.session_state["dataset"] == "ibm_set"
        for page in S.PAGES:
            at = go(at, page)
            assert C.SHOWING[ds] in strip_text(at)          # 12.4: in the status strip
        at = run_batch(at)
        for page in S.PAGES:
            at = go(at, page)
        at = go(at, "Start here")
        assert C.MASKED_LINE in texts(at)
        keys = [b.key for b in at.button if str(b.key).startswith("go_")]
        assert keys == ["go_1", "go_2", "go_3", "go_4", "go_5"]
        for key in keys:
            at = go(at, "Start here")
            at.button(key=key).click().run()
            assert not at.exception
        assert at.session_state["page"] == "Trust and limits"


def test_a11_invoices_table_and_detail_content():
    at = app_for("invoice_set", run=True, page="Invoices")
    shown = frames(at)[0]
    assert shown["Invoice ID"].tolist() == ["1002", "1003", "1009", "1001", "1004", "1005",
                                            "1006", "1007", "1008"]
    assert all(str(c).startswith("Customer ") for c in shown["Customer"])
    assert "Chance of late payment" in shown.columns and "Probability" not in shown.columns
    at = pick(at, "1002")
    t = texts(at)
    for s in ["Status: Open; outcome not yet known",
              "Model: Invoice-day check (logistic regression)",
              "Estimated chance of late payment: **50%, about 5 in 10**",
              "Paid late on 4 of the last 5 invoices", "Payment history", "This invoice",
              "No notes or dispute data for the invoice set", "chase", C.MEANINGS["chase"],
              INV.WHY_HEADING, "enough payment history"]:
        assert s in t, s
    assert C.NA_TITLE in t and C.NA_REASONS["no_notes"] in t
    at = pick(at, "1001")
    t = texts(at)
    assert "750.00 (CAD converted) USD" in t and C.NO_OTHER_FACTOR in t


def test_11_why_this_invoice_chart_from_reasons():
    frame = C.reasons_frame(fake_predict.REASONS_1002 + [{"group": "x", "text": "no weight"}])
    assert frame["Reason"].tolist() == [r["text"] for r in fake_predict.REASONS_1002]
    assert frame["Push"].tolist() == [0.9, 0.5, 0.3, 0.1]
    at = detail("invoice_set", "1002")
    charts = at.get("vega_lite_chart")
    assert len(charts) == 1
    assert INV.WHY_CAPTION in [str(c.value) for c in at.caption]


# ---------------------------------------------------------------- 11.1 dataset lock

def test_11_lock_hides_the_other_dataset_on_every_page():
    for ds, other in (("invoice_set", "ibm_set"), ("ibm_set", "invoice_set")):
        at = app_for(ds, run=True)
        other_ids = IBM_IDS if ds == "invoice_set" else SET1_IDS
        other_titles = [c["title"] for c in FX.CHARTS[other]]
        for page in S.PAGES:
            at = go(at, page)
            t = page_text(at)
            assert C.SHOWING[ds] in t and C.SHOWING[other] not in t, (ds, page)
            assert C.DATASET_NAMES[other] not in t, (ds, page)
            for i in other_ids:
                assert not re.search(rf"\b{i}\b", t), (ds, page, i)
            for title in other_titles:
                assert title not in t, (ds, page, title)
        if ds == "invoice_set":
            for page in ("Today's run", "Evidence and charts", "Trust and limits", "Start here"):
                t = page_text(go(at, page))
                assert C.NA_TITLE in t and C.NA_REASONS["no_notes"] in t, page


def test_11_switch_resets_the_run_and_activates_the_other_dataset():
    at = app_for("invoice_set", run=True, page="Invoices")
    at = pick(at, "1003")
    assert S.has_run(at.session_state) and "stage1_scores" in at.session_state
    at.button(key="ds_switch").click().run()
    assert not at.exception
    assert at.session_state["dataset"] == "ibm_set"
    assert not S.has_run(at.session_state)
    assert "stage1_scores" not in at.session_state and at.session_state["selected_invoice"] is None
    at = go(at, "Invoices")
    assert C.NOT_SCORED in page_text(at)
    at = run_batch(at)
    at.button(key="ds_switch").click().run()
    assert at.session_state["dataset"] == "invoice_set" and not S.has_run(at.session_state)
    assert "ibm_scores" not in at.session_state


def test_11_state_lock_and_switch_helpers():
    st = {}
    S.init(st)
    assert st["dataset"] is None and st["today"] == dt.date.today()
    S.lock_dataset(st, "ibm_set")
    st["run_log"] = [{"x": 1}]
    st["ibm_scores"] = {}
    assert S.switch_dataset(st) == "invoice_set"
    assert st["run_log"] == [] and "ibm_scores" not in st and st["page"] == "Start here"
    with pytest.raises(ValueError):
        S.lock_dataset(st, "both")


# ---------------------------------------------------------------- 11.2 replay

def test_11_replay_invoice_set_dates_shift_scores_do_not():
    d = data()
    today = dt.date(2026, 11, 29)
    scores, _ = C.score_stage1(d["stage1_rows"])
    g = d["fairness"]["stage1"]["groups"]
    df = C.invoice_set_table(d["stage1_view"], scores, today, 0.059, 0.141, d["cad_to_usd"], g)
    plain = C.stage1_table(d["stage1_view"], scores, dt.date.max, 0.059, 0.141, d["cad_to_usd"], g)
    assert set(df["shown_posting"]) == {today}
    for _, r in df.iterrows():
        assert (r["shown_due"] - r["shown_posting"]).days == (r["due_date"] - r["posting_date"]).days
        assert r["shift_days"] == (today - r["posting_date"]).days
    assert df.set_index("invoice_id")["probability"].equals(
        plain.set_index("invoice_id").loc[df["invoice_id"], "probability"])
    assert dict(zip(df["invoice_id"], df["due_text"]))["1002"] == "14 days until due"
    # the model's inputs are the untouched rows: the scorer saw the real posting dates
    assert pd.to_datetime(d["stage1_rows"]["invoice_date"]).dt.year.eq(2020).all()


def test_11_replay_ibm_set_check_is_today_and_invoice_day_score_is_earlier():
    d = data()
    today = dt.date(2026, 11, 29)
    rows = C.ibm_rows(d)
    df = C.ibm_table(rows, fake_predict.PROBS_A, fake_predict.PROBS_B, today, 0.3, 0.5,
                     d["thresholds"], d["fairness"])
    assert set(df["shown_check"]) == {today}
    assert df["invoice_id"].tolist() == ["2001", "2003", "2002"]
    for _, r in df.iterrows():
        assert (r["shown_due"] - today).days == (r["due_date"] - r["stage2_date"]).days == 10
        assert (r["shown_due"] - r["shown_invoice"]).days == (r["due_date"] - r["invoice_date"]).days
        assert r["days_ago"] == (r["stage2_date"] - r["invoice_date"]).days
    assert dict(zip(df["invoice_id"], df["move"])) == {"2001": "Moved up a band",
                                                       "2003": "Moved up a band",
                                                       "2002": "Moved down a band"}
    assert df.set_index("invoice_id").loc["2001", "probability"] == pytest.approx(0.62)
    # dates inside a note's text move with the invoice
    assert C.shift_iso_dates("will pay on 2013-07-30.", 10) == "will pay on 2013-08-09."
    n = C.shift_notes([{"note_date": "2013-07-20", "note_text": "on 2013-07-30"}], 3)
    assert n == [{"note_date": "2013-07-23", "note_text": "on 2013-08-02"}]


def test_11_replay_banner_verbatim_on_run_invoices_and_detail():
    assert C.REPLAY_BANNER["invoice_set"] == (
        "Demo replay: each open invoice is shown as if it was created today. Its due date moves "
        "by the same number of days, so its payment terms don't change. The model's inputs come "
        "from the invoice's real dates, so the scores are exactly what they were on the real date.")
    assert C.REPLAY_BANNER["ibm_set"] == (
        "Demo replay: each invoice is shown as if its 10-day check is today. Its invoice date, due "
        "date and notes move by the same number of days. The scores are exactly what they were on "
        "the real dates.")
    for ds in S.DATASET_KEYS:
        at = app_for(ds, page="Today's run")
        assert C.REPLAY_BANNER[ds] in [str(i.value) for i in at.info]
        at = run_batch(at)
        at = go(at, "Invoices")                              # the table and the detail
        assert C.REPLAY_BANNER[ds] in [str(i.value) for i in at.info]
        assert any(INV.WHY_HEADING in str(m.value) for m in at.markdown)


def _real_dates(r: dict) -> list[str]:
    out = []
    for v in r.values():
        d = pd.Timestamp(v).date()
        out += [d.isoformat(), f"{d:%b %d, %Y}"]
    return out


def test_11_original_dates_only_inside_the_collapsed_section():
    cases = {"invoice_set": ("1002", {"posting": "2020-03-01", "due": "2020-03-15"}),
             "ibm_set": ("2001", {"invoice": "2020-01-20", "check": "2020-02-10", "due": "2020-02-20"})}
    for ds, (inv, real) in cases.items():
        at = detail(ds, inv)
        reals = _real_dates(real)
        vis = "\n".join(v for _, v in _visible(at))
        tables = "\n".join(f.to_csv() for f in frames(at))
        for x in reals:
            assert x not in vis and x not in tables, (ds, x)
        inside = "\n".join(v for _, v in _in_expander(at, C.ORIGINAL_DATES))
        assert all(f"{pd.Timestamp(v):%b %d, %Y}" in inside for v in real.values()), (ds, inside)
        exp = [e for e in at.expander if e.label == C.ORIGINAL_DATES]
        assert len(exp) == 1 and not exp[0].proto.expanded
        today = at.session_state["today"]
        assert f"{today:%b %d, %Y}" in vis


def test_11_not_scored_before_the_run_and_run_log_after():
    for ds, n, late in (("invoice_set", 9, 5), ("ibm_set", 3, 2)):
        at = app_for(ds, page="Invoices")
        t = page_text(at)
        assert C.NOT_SCORED in t
        assert set(frames(at)[0]["Status"]) == {C.NOT_SCORED}
        assert not [c for c in fake_predict.CALLS if c[0] in ("stage1", "model_a", "model_b")] \
            or ds == "ibm_set"
        at = go(at, "Today's run")
        assert C.NOT_SCORED in page_text(at) and at.button(key="run_btn").disabled is False
        at.button(key="run_btn").click().run()
        log = at.session_state["run_log"]
        assert len(log) == 1 and log[0]["scored"] == n and log[0]["likely_late"] == late
        line = f"{n} invoices scored · {late} High risk"
        assert any(line in str(m.value) for m in at.markdown), line
        assert at.button(key="run_btn").disabled
        assert C.NOT_SCORED not in page_text(go(at, "Invoices"))


def test_11_due_on_receipt_never_chase_never_a_draft():
    df = C.current_table({"dataset": "invoice_set", "cutoffs": {"medium": 0.059, "high": 0.141},
                          "today": dt.date(2026, 11, 29)}, data())
    r = df[df["invoice_id"] == "1009"].iloc[0]
    assert r["band"] == "high" and bool(r["due_on_receipt"])     # kept in the counts
    assert r["label"] == "Due on receipt: no time for early action" and r["action"] == "monitor"
    assert df[df["due_on_receipt"]]["invoice_id"].tolist() == ["1009"]
    assert C.summary(df)["high"]["count"] == 5
    at = detail("invoice_set", "1009")
    assert not [b for b in at.button if b.key == "draft_btn"]
    assert f"{C.DUE_ON_RECEIPT}: no reminder is offered." in texts(at)
    shown = frames(at)[0].set_index("Invoice ID")
    assert shown.loc["1009", "Label"] == C.DUE_ON_RECEIPT and shown.loc["1009", "Action"] == "monitor"


# ---------------------------------------------------------------- 11.8 plain words

def test_11_no_raw_column_name_on_any_screen(env):
    assert {"hist_group", "business_code", "country_code", "customer_key", "invoice_id",
            "posting_date", "stage2_date"} <= set(C.RAW_COLUMNS)
    assert C.plain("Groups: business_code CA02, hist_group none") == \
        "Groups: business unit CA02, payment history: none"
    assert C.about_in_10(0.72) == "about 7 in 10" and C.chance_text(0.72) == "72%, about 7 in 10"
    for with_test_file in (False, True):
        if with_test_file:
            FX.write_evaluation(env / "evaluation" / "metrics.json")
        for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
            at = app_for(ds, run=True)
            for page in S.PAGES:
                at = go(at, page)
                if page == "Invoices":
                    at = pick(at, inv)
                t = page_text(at)
                found = [c for c in C.RAW_COLUMNS if c in t]
                assert found == [], (ds, page, with_test_file, found)


# ---------------------------------------------------------------- A18 capacity

def test_a18_capacity_highlights_first_n():
    assert C.capacity_mask(8, 3) == [True, True, True] + [False] * 5
    assert C.capacity_mask(2, 3) == [True, True]
    at = app_for("invoice_set", run=True, page="Invoices")
    assert at.number_input(key="capacity").value == 10
    at.number_input(key="capacity").set_value(3).run()
    assert not at.exception
    assert "the first 3 invoices in priority order" in texts(at)


# ---------------------------------------------------------------- A9 (button part): Draft panel

def test_a9_draft_panel_approve_logs_and_counts(env):
    at = detail("invoice_set", "1002")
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
    at = detail("invoice_set", "1003")                        # high, review
    assert len([b for b in at.button if b.key == "draft_btn"]) == 0
    at = pick(at, "1005")                                     # medium, monitor
    assert len([b for b in at.button if b.key == "draft_btn"]) == 0
    at = pick(at, "1002")
    at.session_state["drafts_used"] = 5
    at.run()
    assert at.button(key="draft_btn").disabled
    assert "Draft limit reached" in texts(at)


def test_a9_draft_uses_the_due_date_shown_on_screen():
    at = detail("invoice_set", "1002")
    at.button(key="draft_btn").click().run()
    shown_due = at.session_state["today"] + dt.timedelta(days=14)
    text = at.session_state["draft_text"]
    assert "2020-03-15" not in text and "Mar 15, 2020" not in text
    assert str(shown_due.year) in text


# ---------------------------------------------------------------- A16 evidence from files

M = FX.METRICS


def evidence_page(ds: str = "invoice_set") -> AppTest:
    return app_for(ds, page="Evidence and charts")


def evidence_text(*datasets) -> str:
    return "\n".join(page_text(evidence_page(ds)) for ds in (datasets or S.DATASET_KEYS))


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
        "Of the invoices labelled High risk, the share actually late."


def test_a16_worked_capture_uses_file_counts():
    assert ME.worked_capture(M["stage1"]) == (
        "Of the 80 invoices that turned out late on the last fold, 52 were in the riskiest 20% "
        "(100 invoices): 52 ÷ 80 = 65.0%.")
    # Stage 2: fractional 20% counts are never shown; the whole high-cut-off counts are
    wb = ME.worked_capture(M["model_b"])
    assert "20 were labelled High risk (25 invoices at or above the high cut-off): 20 ÷ 50 = 40.0%" in wb
    assert "17.2" not in wb and "24.2" not in wb
    assert ME.precision_worked(M["model_a"]) == "18 of the 25 invoices labelled High risk were late: 72.0%."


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
        "In practice: history plus notes finds 2 more late invoices than history only in its riskiest 20% "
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
    s1, ibm = page_text(evidence_page("invoice_set")), page_text(evidence_page("ibm_set"))
    for t in (s1, ibm):
        for s in [ME.VALIDATION_LABEL, ME.TEST_WAITING, ME.OPEN_FORECAST, ME.NAMES_LINE,
                  "Test-set status: waiting for the Evaluator"]:
            assert s in t, s
        assert ME.DISCLOSURE not in t                     # one dataset at a time (11.1)
        assert "of chased invoices will be late" not in t
    for s in [ME.worked_capture(M["stage1"]), ME.calibration_line(M["stage1"]), ME.choice_line(M),
              "0.812", "0.790", "0.543", "0.501", "65.0%", "61.2%", "52.0%", "14.1% vs 16.0%",
              "500 (80 late)", "5 (fixture fold, training period)", "fixture period stage1_logistic",
              "bundle_sha256: ffffffff", "Stage 1 logistic regression", "0.141"]:
        assert s in s1, s
    for s in [ME.worked_capture(M["model_b"]), ME.worked_capture(M["model_a"]),
              ME.practical_line(M["b_vs_a"], 121), "121 (50 late)", "0.770", "-0.012 to +0.051",
              "1,000 resamples", "4 (fixture fold B)", "fixture limitation model_b_logistic",
              "Stage 2 Model A (history only)", "Stage 2 Model B (history plus notes)", R.UPPER_BOUND]:
        assert s in ibm, s
    # nothing of the other dataset's evidence
    assert "121 (50 late)" not in s1 and ME.choice_line(M) not in ibm and "500 (80 late)" not in ibm
    # "not statistically reliable" appears exactly on the two lines whose interval includes zero
    at = evidence_page("ibm_set")
    bva = next(d for d in frames(at) if "Reading" in d.columns)
    assert bva["Reading"].tolist() == [ME.NOT_RELIABLE, ME.INTERVAL_EXCLUDES_ZERO, ME.NOT_RELIABLE]
    assert ME.choice_line(M) == ("Why the app uses logistic regression (D-119): averaged over the "
                                 "validation folds it catches 61.2% of late invoices in the riskiest "
                                 "20%, against 60.1% for XGBoost, and it gives one probability per invoice.")
    # the evidence tables sit under the collapsed "Technical details for reviewers" expander
    exp = [e for e in at.expander if e.label == C.TECH_DETAILS]
    assert len(exp) == 1 and not exp[0].proto.expanded
    inside = "\n".join(v for _, v in _in_expander(at, C.TECH_DETAILS))
    assert ME.practical_line(M["b_vs_a"], 121) in inside


def test_a16_test_step_uses_evaluator_file_when_present(env):
    """T-028: a test-set file without the three stage blocks is not used; validation only, with
    a warning (the full file is covered by the T-028 tests below)."""
    path = env / "evaluation" / "metrics.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"stage1": {"auc": 0.7777}}), encoding="utf-8")
    at = evidence_page("invoice_set")
    t = page_text(at)
    assert not at.exception
    assert ME.TEST_INCOMPLETE in t and ME.TEST_WAITING in t
    assert "0.7777" not in t and not at.json
    assert ME.worked_capture(M["stage1"]) in t


def test_a16_page_without_metrics_file(tmp_path, monkeypatch):
    d = FX.write_fixture_dir(tmp_path / "nometrics")
    (d / "metrics.json").unlink()
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    for ds in S.DATASET_KEYS:
        assert "Validation figures are not loaded yet" in page_text(evidence_page(ds))


# ---------------------------------------------------------------- 11.6 charts

def test_11_charts_page_shows_every_chart_with_its_three_texts():
    for ds in S.DATASET_KEYS:
        at = evidence_page(ds)
        t = page_text(at)
        subheads = [str(s.value) for s in at.subheader]
        for c in FX.CHARTS[ds]:
            assert c["title"] in subheads, c["title"]
            assert c["how_to_read"] in t and c["business_meaning"] in t
        assert t.count("**How to read it**") == len(FX.CHARTS[ds])
        assert t.count("**What it means for the business**") == len(FX.CHARTS[ds])
        assert len(at.get("image")) == len(FX.CHARTS[ds])
        vis = [v for _, v in _visible(at)]
        assert all(c["title"] in vis for c in FX.CHARTS[ds])        # outside the expander
    assert C.STAGE2_SYNTHETIC in "\n".join(v for _, v in _visible(evidence_page("ibm_set")))
    t = page_text(evidence_page("invoice_set"))
    assert C.NA_TITLE in t                                          # chart (6) does not apply


def test_11_charts_missing_file_warns(tmp_path, monkeypatch):
    d = FX.write_fixture_dir(tmp_path / "nocharts")
    (d / "charts" / "charts.json").unlink()
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    assert "charts are not available" in page_text(evidence_page("invoice_set"))


REAL_EVAL = ROOT / "reports" / "evaluation" / "metrics.json"
REAL_CHARTS = ROOT / "app" / "data" / "charts" / "charts.json"


@pytest.mark.skipif(not (REAL_EVAL.exists() and REAL_CHARTS.exists()),
                    reason="real charts.json or Evaluator file not present")
def test_11_real_chart_titles_equal_the_evaluator_file():
    """Spec 11.9: the test figures in the chart titles equal reports/evaluation/metrics.json."""
    ev = json.loads(REAL_EVAL.read_text())
    charts = json.loads(REAL_CHARTS.read_text())
    for ds, key in (("invoice_set", "stage1"), ("ibm_set", "model_b")):
        m = ev[key]
        titles = {Path(c["file"]).stem.replace(f"{ds}_", ""): c["title"] for c in charts[ds]}
        for c in charts[ds]:
            assert c["title"] and c["how_to_read"] and c["business_meaning"], c["file"]
        top = m["top20"]
        assert f"{int(top['late_in_top20']):,} of the {int(top['late_total']):,} late" in titles["gains"]
        hc = m["high_counts"]
        assert f"flags {int(hc['flagged']):,} invoices and {int(hc['late_flagged']):,} of them" in \
            titles["confusion"]
        assert f"{m['precision_high']:.0%}" in titles["confusion"]
        assert f"{m['mean_predicted']:.1%} estimated, {m['actual_late_rate']:.1%} actual" in \
            titles["calibration"]
    ba = next(c["title"] for c in charts["ibm_set"] if c["file"] == "ibm_before_after.png")
    lc = ev["b_vs_a"]["late_caught"]
    assert f"from {ev['model_a']['auc']:.2f} to {ev['model_b']['auc']:.2f}" in ba
    assert f"from {lc['a']} to {lc['b']} of {ev['model_b']['late']}" in ba
    n = len(ev["fairness"]["stage1"]["review"])
    fair = next(c["title"] for c in charts["invoice_set"] if c["file"] == "invoice_set_fairness.png")
    assert fair.startswith(f"{n} of ")


# ---------------------------------------------------------------- A15 IBM-set detail (10-day check)

def test_a15_table_test_period_only_with_both_scores():
    at = app_for("ibm_set", run=True, page="Invoices")
    q = frames(at)[0]
    # only test-period invoices (D-137): the training-period invoice 2000 is never shown
    assert q["Invoice ID"].tolist() == ["2001", "2003", "2002"]
    # 12.3 / 12.4 (T-039): default "10-day check" view, core columns; the invoice-day chance
    # stays as the earlier result; dates and the band move are in the detail / side by side
    assert list(q.columns) == ["Invoice ID", "Customer", "Label", "Action", "Today's chance",
                               "Invoice-day chance", "Amount (currency not stated)", "Due date",
                               "Exposure (amount × probability)"]
    assert q["Invoice-day chance"].tolist() == ["45%, about 5 in 10", "35%, about 4 in 10",
                                                "55%, about 6 in 10"]
    assert q["Today's chance"].tolist() == ["62%, about 6 in 10", "80%, about 8 in 10",
                                            "40%, about 4 in 10"]
    df = C.current_table(at.session_state, C.load_app_data(str(S.app_data_dir())))
    assert set(df["shown_check"]) == {at.session_state["today"]}
    assert set(df["due_text"]) == {"10 days until due"}
    assert all(str(c).startswith("Customer ") for c in q["Customer"])
    assert "USD" not in q.to_csv()


def test_a15_today_run_moves_and_before_after_counts():
    at = app_for("ibm_set", run=True)
    metrics = {m.label: str(m.value) for m in at.metric}
    assert metrics["Moved up a band"] == "2" and metrics["Moved down a band"] == "1"
    assert metrics["Same band"] == "0"
    ba = next(f for f in frames(at) if "Label" in f.columns).set_index("Label")
    assert ba.loc["High risk"].tolist() == [1, 2] and ba.loc["Medium risk"].tolist() == [2, 1]
    assert "Estimated late-payment exposure (currency not stated)" in metrics
    assert C.STAGE2_SYNTHETIC in texts(at)


def test_a15_detail_same_invoice_lines_and_labels():
    at = detail("ibm_set", "2001")
    sbs = next(f for f in frames(at) if INV.COL_A in f.columns).set_index("")
    assert list(sbs.columns) == [INV.COL_A, INV.COL_B]
    assert sbs.loc["Chance of late payment"].tolist() == ["45%, about 5 in 10", "62%, about 6 in 10"]
    assert sbs.loc["Label"].tolist() == ["Medium risk", "High risk"]
    # D-102 with each model's own table: country 406 is OK for Model B -> chase
    assert sbs.loc["Action"].tolist() == ["monitor", "chase"]
    assert sbs.loc["Exposure (amount × probability)"].tolist() == [
        "540.00 (currency not stated)", "744.00 (currency not stated)"]
    assert sbs.loc["Assessed", INV.COL_A] == "scored on its invoice day, 21 days ago"
    t = page_text(at)
    assert "Both scores are for the same IBM-set invoice, never the invoice set." in t
    assert R.WRONG_WAY == ("Notes can move a single invoice's score the wrong way; on the evidence "
                           "page, the gain from notes is not statistically reliable.")
    shown = [str(w.value) for w in at.warning]
    assert (R.WRONG_WAY in shown) == R.wrong_way_not_reliable(
        ME.load_json(ME.evaluation_path()), ME.load_metrics())
    assert sum("the wrong way" in x for x in shown + [str(c.value) for c in at.caption]) == 1
    assert "What changed" in t and R.YES_HEADING in t and R.MOVED_HEADING in t
    assert R.MOVED_CAPTION in [str(c.value) for c in at.caption]
    assert C.STAGE2_SYNTHETIC in [str(c.value) for c in at.caption]
    for banned in ("customer_key", "aaaaaaaaaaaaaaaa", "disputed", "Disputed"):
        assert banned not in t
    assert ("model_b", 3) in fake_predict.CALLS


def test_a15_notes_labelled_shifted_and_this_invoice_first():
    at = detail("ibm_set", "2001")
    md = [str(e.value) for e in at.markdown]
    caps = [str(e.value) for e in at.caption]
    bodies = [m for m in md if "Customer asked for the PO number." in m or "Account review call held." in m]
    assert len(bodies) == 2
    assert "this invoice" in bodies[0] and "customer account" in bodies[1]
    assert caps.count("Synthetic note, anchored to a real dispute event") == 2
    # note 2020-02-01 on an invoice whose real 10-day date is 2020-02-10: 9 days before today
    shown = at.session_state["today"] - dt.timedelta(days=9)
    assert bodies[0].startswith(f"**{shown.isoformat()}**")
    assert "2020-02-01" not in "\n".join(md)
    assert "Missing PO or contact: yes" in page_text(at)
    assert "A missing PO or contact detail was noted" in page_text(at)
    sig = next(f for f in frames(at) if "Signal" in f.columns)
    assert dict(zip(sig["Signal"], sig["Read from the notes"])) == {
        "Open dispute": "no", "Missing PO or contact": "yes", "Promise to pay": "no", "Escalation": "no"}


def test_a15_signals_not_available_without_notes():
    at = detail("ibm_set", "2002")
    sig = next(f for f in frames(at) if "Signal" in f.columns)
    assert set(sig["Read from the notes"]) == {"not available"}
    assert "No notes for this invoice or its account" in page_text(at)
    sbs = next(f for f in frames(at) if INV.COL_A in f.columns).set_index("")
    assert sbs.loc["Chance of late payment"].tolist() == ["55%, about 6 in 10", "40%, about 4 in 10"]


def test_a15_scored_once_per_session():
    at = detail("ibm_set", "2001")
    at = pick(at, "2002")
    at = pick(at, "2001")
    assert [c for c in fake_predict.CALLS if c[0] == "model_b"] == [("model_b", 3)]
    assert [c for c in fake_predict.CALLS if c[0] == "model_a"] == [("model_a", 3)]


def test_a15_draft_follows_notes_action_and_open_dispute_refusal():
    at = detail("ibm_set", "2001")
    assert at.button(key="s2_draft_btn")
    at.button(key="s2_draft_btn").click().run()
    assert not at.exception
    assert at.session_state["drafts_used"] == 1
    assert "1200.00 (currency not stated)" in at.session_state["draft_text"].replace(",", "")
    at = pick(at, "2003")
    assert "Open dispute: no reminder" in texts(at)
    assert not [b for b in at.button if b.key == "s2_draft_btn"]
    at = pick(at, "2002")                                     # Watch under History plus notes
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


# ---------------------------------------------------------------- 11.7 trust and limits

def test_11_trust_and_limits_page(test_file):
    s1 = page_text(app_for("invoice_set", page="Trust and limits"))
    for s in [ME.test_worked_capture(E["stage1"]), *ME.test_cutoff_worked(E["stage1"]),
              ME.d146_line(E), "Draft only. Nothing is sent. A person approves every message.",
              "What this cannot do yet", C.NA_REASONS["no_notes"]]:
        assert s in s1, s
    ibm = page_text(app_for("ibm_set", page="Trust and limits"))
    for s in [ME.test_worked_capture(E["model_b"]), ME.test_practical_line(E["b_vs_a"], 200, 80),
              ME.d145_note(E, M), C.STAGE2_SYNTHETIC, "no group fails the check"]:
        assert s in ibm, s
    assert ME.d146_line(E) not in ibm


def test_11_trust_page_without_test_file():
    assert "Test-set results: waiting for the Evaluator." in page_text(
        app_for("invoice_set", page="Trust and limits"))


def test_screens_do_not_import_metrics():
    for f in (ROOT / "app" / "screens").glob("*.py"):
        src = f.read_text()
        assert "sklearn" not in src, f
    assert "sklearn" not in (ROOT / "app" / "streamlit_app.py").read_text()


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
    assert "run a little low" not in evidence_text()



# ---------------------------------------------------------------- T-023: review T-022 and QA T-021 fixes

def test_t023_m1_synthetic_caption_directly_above_every_stage2_result():
    """Review T-022 M1 (contract 6 rule 8). Since T-030 the tables sit inside "Technical details
    for reviewers" (spec 11.6); the caption is still the element directly above the Model B
    block, the A vs B table and Model B's calibration table, and it is also shown outside the
    expander at the top of the IBM-set evidence page."""
    assert C.STAGE2_SYNTHETIC == ("10-day check figures use synthetic notes anchored to real "
                                  "dispute events; the gain is an upper bound.")
    at = evidence_page("ibm_set")
    assert any(C.STAGE2_SYNTHETIC in v for _, v in _visible(at))
    vis = _in_expander(at, C.TECH_DETAILS)
    caps = [i for i, (_, v) in enumerate(vis) if C.STAGE2_SYNTHETIC in v]

    def first(pred):
        return next(i for i, (t, v) in enumerate(vis) if pred(t, v))

    b_block = first(lambda t, v: v == f"**{ME.STAGES['model_b']}**")
    a_block = first(lambda t, v: v == f"**{ME.STAGES['model_a']}**")
    bva_head = first(lambda t, v: v == "Does the 10-day check add value?")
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
    s1 = _in_expander(evidence_page("invoice_set"), C.TECH_DETAILS)
    assert C.TAG_ACTUAL in [v for _, v in s1]                # invoice set tagged as actual data
    assert not [v for _, v in s1 if C.STAGE2_SYNTHETIC in v]


def test_t023_m1_whatif_label_says_synthetic_notes_and_names_folds():
    """Review T-022 M1 and m-R4: the what-if panel (IBM set, technical details)."""
    vis = [v for _, v in _in_expander(evidence_page("ibm_set"), C.TECH_DETAILS)]
    label = next(v for v in vis if R.UPPER_BOUND in v)
    assert "synthetic notes" in label.lower()
    assert any("folds 2 to 4, average of 5 note generations" in v for v in vis)
    assert C.TAG_WHATIF in vis


def test_t023_qa_m1_stage1_cad_draft_on_screen_states_cad_amount():
    at = detail("invoice_set", "1001")
    at.button(key="draft_btn").click().run()
    assert not at.exception
    text = at.session_state["draft_text"]
    assert "CAD 1,000.00" in text and "750.00" not in text and "currency not stated" not in text
    from app.screens import invoice_detail as D
    d = {"text": "Amount: 980.00 (currency not stated)"}
    assert D.state_currency(d, {"amount": 980.0, "currency": C.CURRENCY_NOT_STATED}) == d
    assert D.state_currency({"text": "USD 5.00"}, {"amount": 5.0, "currency": "USD"})["text"] == "USD 5.00"


def test_t023_qa_m2_notes_checked_at_startup(monkeypatch, tmp_path):
    """Spec 4.7: the notes file is checked when the data loads, before any IBM-set page."""
    monkeypatch.setenv("NOTES_PATH", str(tmp_path / "ok" / "notes_masked.csv"))
    fake_predict.NOTES_LOADED.clear()
    at = login(new_app())                                     # before any dataset is locked
    assert at.session_state["dataset"] is None
    assert fake_predict.NOTES_LOADED == [(str(tmp_path / "ok" / "notes_masked.csv"), "fixture-notes-sha")]

    def refuse(path, sha):
        raise ValueError("notes_masked.csv SHA-256 differs from manifest.json")
    monkeypatch.setenv("NOTES_PATH", str(tmp_path / "bad" / "notes_masked.csv"))
    monkeypatch.setattr(fake_predict, "load_notes", refuse)
    at = login(new_app())
    assert not at.exception
    assert any("Notes file refused at start-up (ValueError)" in str(w.value) for w in at.sidebar.warning)
    at = run_batch(lock(at, "ibm_set"))
    assert "History plus notes cannot be scored: ValueError." in texts(at)
    at = go(at, "Invoices")
    assert "History plus notes cannot be scored: ValueError." in texts(at)
    assert not [c for c in fake_predict.CALLS if c[0] == "model_b"]
    assert at.session_state["run_log"][0]["model"] == C.MODEL_NAMES["model_a"]


def test_t023_m_r6_warning_is_visible_on_screen(monkeypatch, tmp_path):
    import shutil
    d = tmp_path / "data"
    shutil.copytree(S.app_data_dir(), d)
    t = json.loads((d / "thresholds.json").read_text())
    t.pop("cad_to_usd")
    (d / "thresholds.json").write_text(json.dumps(t))
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    at = app_for("invoice_set", run=True)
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
    a = app_for("invoice_set", run=True)
    assert [c for c in fake_predict.CALLS if c[0] == "stage1"] == [("stage1", len(rows))]
    b = app_for("invoice_set", run=True)                     # a new session
    assert [c for c in fake_predict.CALLS if c[0] == "stage1"] == [("stage1", len(rows))]
    assert a.session_state["stage1_scores"]["scored_at"] == b.session_state["stage1_scores"]["scored_at"]
    assert len(b.session_state["run_log"]) == 1               # each session logs its own run


def test_t030_two_sessions_are_separate():
    a = app_for("invoice_set", run=True)
    b = app_for("ibm_set")
    a.session_state["drafts_used"] = 3
    a.run()
    b.run()
    assert a.session_state["dataset"] == "invoice_set" and b.session_state["dataset"] == "ibm_set"
    assert S.has_run(a.session_state) and not S.has_run(b.session_state)
    assert "Drafts left this session: 2" in [c.value for c in a.sidebar.caption]
    assert "Drafts left this session: 5" in [c.value for c in b.sidebar.caption]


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
        "High risk were late: 90 ÷ 225 = 40.0%.",
        "Test set, recall at the same cut-off: 90 of the 150 late invoices were labelled High "
        "risk: 90 ÷ 150 = 60.0%."]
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
        "In practice: history plus notes finds 3 more late invoices than history only in its "
        "riskiest 20% on the same 200 invoices (27 against 24 of 80 late). This difference is not statistically "
        "reliable.")
    assert ME.ceiling_line(E) == (
        "Share of the evaluation-only reference model's gain that Model B recovers, (B minus A) ÷ "
        "(reference minus A); the evaluation-only reference model is given information the app "
        "never sees and is for evaluation only (test AUC "
        "0.812): AUC 48.2%, PR-AUC 22.6%, top-20% capture 42.9%.")
    assert ME.d145_note(E, M) == (
        "The 'High risk' line for history plus notes (today's score) was set on validation data "
        "where 41% of invoices were late, so on the test set it flags only 8.0%. It was not moved after seeing test results.")
    assert ME.d146_line(E) == (
        "Accepted with a condition: two invoice-day check groups fail our fairness rule; the app "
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
        "In practice: history plus notes finds 3 more late invoices than history only in its "
        "riskiest 20% on the same 320 invoices (43 against 40 of 115 late). This difference is not statistically "
        "reliable.")
    s1 = {"invoices": 12526, "top20": {"flagged": 2505.2, "late_in_top20": 1078,
                                       "late_total": 1690, "capture": 0.6379}}
    assert ME.test_worked_capture(s1) == (
        "Test set: of the 1,690 invoices that turned out late, 1,078 were in the riskiest 20% of "
        "the 12,526 invoices: 1,078 ÷ 1,690 = 63.8%.")
    assert ME.d145_note({"fairness": {"model_b": {"groups": {"c": {"ALL": {"flag_rate": 0.0844}}}}}},
                        {"model_b": {"actual_late_rate": 0.4498}}) == (
        "The 'High risk' line for history plus notes (today's score) was set on validation data "
        "where 45% of invoices were late, so on the test set it flags only 8.4%. It was not moved after seeing test results.")
    assert ME.d146_line({"fairness": {"stage1": {"review": ["a", "b", "c", "d", "e"]}}}) == (
        "Accepted with a condition: five invoice-day check groups fail our fairness rule; the "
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
    s1_at, ibm_at = evidence_page("invoice_set"), evidence_page("ibm_set")
    assert not s1_at.exception and not ibm_at.exception
    s1, ibm = page_text(s1_at), page_text(ibm_at)
    for t in (s1, ibm):
        for s in ["done: real outcomes, scored once (Nov 29)", ME.OPEN_FORECAST, ME.TEST_LABEL,
                  ME.VALIDATION_LABEL, ME.TEST_BANNER, ME.CALIBRATION_LOW_TEXT, ME.TEST_STATUS]:
            assert s in t, s
        assert ME.TEST_WAITING not in t and ME.DISCLOSURE not in t
    for s in [ME.test_worked_capture(E["stage1"]), ME.d146_line(E), ME.calibration_line(E["stage1"]),
              ME.xgb_test_line(E), ME.choice_line(M), "64.0% (96 of 150)", "1,002 (150 late)",
              "0.835", "0.812", "no cut-off", "stage1_logistic; bundle_sha256: stag-sha", "0.141",
              "fixture test invoices (1,002; 150 late)"]:
        assert s in s1, s
    for s in [*ME.test_cutoff_worked(E["model_b"]), ME.test_practical_line(E["b_vs_a"], 200, 80),
              ME.ceiling_line(E), ME.d145_note(E, M), "statistically reliable",
              "not statistically reliable", "1,000 resamples",
              "fixture IBM test invoices (200; 80 late)", "fixture limitation model_b_logistic"]:
        assert s in ibm, s
    assert ME.d146_line(E) not in ibm and ME.d145_note(E, M) not in s1
    assert "fixture IBM test invoices" not in s1 and "fixture test invoices (1,002" not in ibm
    assert not s1_at.json
    # the first results table in the technical details is the Stage 1 test table
    first = next(f for f in frames(s1_at) if ME.TEST_LABEL in f.columns)
    assert list(first.columns)[1] == ME.TEST_LABEL and first.iloc[0, 1] == "0.835"


def test_t028_captions_in_view_with_test_file(test_file):
    at = evidence_page("ibm_set")
    vis = _in_expander(at, C.TECH_DETAILS)
    caps = [i for i, (_, v) in enumerate(vis) if C.STAGE2_SYNTHETIC in v]

    def first(pred):
        return next(i for i, (t, v) in enumerate(vis) if pred(t, v))

    b_block = first(lambda t, v: v == f"**{ME.STAGES['model_b']}**")
    a_block = first(lambda t, v: v == f"**{ME.STAGES['model_a']}**")
    bva_head = first(lambda t, v: v == "Does the 10-day check add value?")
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
    assert ME.d145_note(E, M) in [v for _, v in vis]
    assert ME.d146_line(E) in [v for _, v in _in_expander(evidence_page("invoice_set"), C.TECH_DETAILS)]


def test_t028_page_test_file_without_validation_file(test_file, tmp_path, monkeypatch):
    d = FX.write_fixture_dir(tmp_path / "nometrics")
    (d / "metrics.json").unlink()
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    at = evidence_page("invoice_set")
    assert not at.exception
    t = page_text(at)
    assert "only test-set figures are shown" in t and ME.test_worked_capture(E["stage1"]) in t
    assert not evidence_page("ibm_set").exception


def test_t036_m1_wrong_way_second_clause_follows_test_file():
    inc, exc = {"includes_zero": True}, {"includes_zero": False}
    val_all_zero = {"b_vs_a": {"auc": inc, "pr_auc": inc, "top20_capture": inc}}
    test_excl = {"b_vs_a": {"auc": exc, "pr_auc": inc, "top20_capture": inc}}
    test_incl = {"b_vs_a": {"auc": inc, "pr_auc": inc, "top20_capture": inc}}
    # test file present, AUC interval excludes zero: first clause alone, even if validation says "not reliable"
    assert not R.wrong_way_not_reliable(test_excl, val_all_zero)
    assert R.wrong_way_sentence(R.wrong_way_not_reliable(test_excl, val_all_zero)) == R.WRONG_WAY_SHORT
    # test file present and its AUC interval includes zero: long form
    assert R.wrong_way_not_reliable(test_incl, {"b_vs_a": {"auc": exc}})
    # no test file: validation decides
    assert R.wrong_way_not_reliable(None, val_all_zero)
    assert not R.wrong_way_not_reliable(None, {"b_vs_a": {"auc": exc}})


def test_t036_m1_detail_with_test_file_shows_first_clause_only(monkeypatch, tmp_path):
    import json
    f = tmp_path / "metrics.json"
    f.write_text(json.dumps({"b_vs_a": {"auc": {"includes_zero": False}}}), encoding="utf-8")
    monkeypatch.setenv("EVALUATION_METRICS_PATH", str(f))
    at = detail("ibm_set", "2001")
    shown = [str(w.value) for w in at.warning]
    assert R.WRONG_WAY_SHORT in shown and R.WRONG_WAY not in shown


def test_t036_m5_run_line_shows_score_time_and_due_on_receipt():
    line = today_run.run_line("2026-11-29 15:01:02", "Model", 9654, 1189, 70, "2026-11-29 14:05")
    assert line.endswith("1,189 High risk (incl. 70 due on receipt, shown as monitor) "
                         "· scores computed at 14:05")
    assert today_run.run_line("t", "m", 320, 27) == "t · m · 320 invoices scored · 27 High risk"


def test_t036_m2_synthetic_caption_above_test_figures_on_trust_page(test_file):
    at = app_for("ibm_set", page="Trust and limits")
    vis = [v for _, v in _visible(at)]
    cap = next(i for i, v in enumerate(vis) if C.STAGE2_SYNTHETIC in v)
    fig = next(i for i, v in enumerate(vis) if v.startswith("- ") and "Ranking score" in v or "Ranking score" in v)
    assert cap < fig
    assert not [v for v in page_text(app_for("invoice_set", page="Trust and limits")).split("\n")
                if C.STAGE2_SYNTHETIC in v]


# ================================================================ T-039 dual-lens polish (spec 12)

def _set_view(at: AppTest, view: str) -> AppTest:
    at.radio(key="view_choice").set_value(view).run()
    assert not at.exception, at.exception
    assert at.session_state["view_mode"] == view
    return at


def _metrics(at: AppTest) -> dict:
    return {m.label: str(m.value) for m in at.metric}


def _notice_blocks(at: AppTest) -> list[str]:
    return [str(m.value) for m in at.markdown if str(m.value).startswith(C.NOTICE_HEADING)]


def _snapshot(at: AppTest) -> dict:
    """Everything a view switch must leave alone (12.1)."""
    ss = at.session_state
    keep = {}
    for k in ("dataset", "today", "cutoffs", "cutoff_defaults", "drafts_used", "current_draft",
              "run_log", "selected_invoice", "page", "score_view", "authenticated"):
        keep[k] = ss[k] if k in ss else None
    keep["stage1_scores"] = id(ss["stage1_scores"]) if "stage1_scores" in ss else None
    keep["ibm_scores"] = id(ss["ibm_scores"]) if "ibm_scores" in ss else None
    if S.has_run(ss):
        df = C.current_table(ss, C.load_app_data(str(S.app_data_dir())))
        keep["frame"] = df[["invoice_id", "probability", "band", "label", "action", "exposure"]
                           ].to_dict("list")
    return keep


def test_t039_default_view_is_it_and_state_helpers():
    st_ = {}
    S.init(st_)
    assert st_["view_mode"] == "IT View" and st_["score_view"] == S.SCORE_VIEWS[0]
    assert S.VIEW_MODES == ("IT View", "Business View")
    before = dict(st_)
    S.set_view_mode(st_, "Business View")
    assert {k: v for k, v in st_.items() if k != "view_mode"} == \
        {k: v for k, v in before.items() if k != "view_mode"}
    with pytest.raises(ValueError):
        S.set_view_mode(st_, "Other")
    assert "view_mode" not in S.RUN_KEYS and "score_view" not in S.RUN_KEYS
    st_["dataset"] = "invoice_set"
    S.switch_dataset(st_)
    assert st_["view_mode"] == "Business View"           # switching dataset keeps the lens


def test_t039_12_1_toggle_on_every_page_never_rescores_or_changes_state():
    for ds in S.DATASET_KEYS:
        at = app_for(ds, run=True)
        at.session_state["drafts_used"] = 2
        at.session_state["cutoffs"] = dict(at.session_state["cutoffs"])
        at.run()
        for page in S.PAGES:
            at = go(at, page)
            if page == "Invoices":
                ids = frames(at)[0]["Invoice ID"].tolist()
                at = pick(at, ids[-1])
            before, m_before, calls = _snapshot(at), _metrics(at), list(fake_predict.CALLS)
            at = _set_view(at, "Business View")
            assert _snapshot(at) == before, (ds, page)
            assert fake_predict.CALLS == calls, (ds, page)
            at = _set_view(at, "IT View")
            assert _snapshot(at) == before, (ds, page)
            assert _metrics(at) == m_before, (ds, page)
            assert fake_predict.CALLS == calls, (ds, page)


def test_t039_12_1_kpi_values_identical_in_both_views():
    for ds in S.DATASET_KEYS:
        at = app_for(ds, run=True)
        it = _metrics(at)
        at = _set_view(at, "Business View")
        bv = _metrics(at)
        assert bv == it, ds                         # same labels, same values
        # Business View hides the sliders but keeps the cut-offs; back in IT they are unchanged
        assert not [s for s in at.slider if s.key == "sl_high"]
        cut = dict(at.session_state["cutoffs"])
        at = _set_view(at, "IT View")
        assert at.session_state["cutoffs"] == cut
        assert at.slider(key="sl_high").value == pytest.approx(cut["high"])


def test_t039_12_1_view_lock_before_dataset_and_toggle_before_run():
    at = login(new_app())
    at = _set_view(at, "Business View")
    at = lock(at, "invoice_set")
    assert at.session_state["view_mode"] == "Business View"
    at = go(at, "Today's run")
    assert not S.has_run(at.session_state)
    at = _set_view(at, "IT View")
    assert not S.has_run(at.session_state) and "stage1_scores" not in at.session_state


def test_t039_12_6_goal_line_changes_with_the_view_numbers_do_not():
    # T-040: the IT View line is worded per dataset (12.6 v0.6.1, D-161)
    all_lines = [C.GOAL_LINE["Business View"], *C.GOAL_LINE_IT.values()]
    for ds in S.DATASET_KEYS:
        at = app_for(ds, run=True)
        it_line = C.GOAL_LINE_IT[ds]
        for page in S.PAGES:
            at = go(at, page)
            caps = [str(c.value) for c in at.caption]
            assert [x for x in all_lines if x in caps] == [it_line], (ds, page)
            m = _metrics(at)
            at = _set_view(at, "Business View")
            caps = [str(c.value) for c in at.caption]
            assert [x for x in all_lines if x in caps] == [C.GOAL_LINE["Business View"]], (ds, page)
            assert _metrics(at) == m, page
            at = _set_view(at, "IT View")
        at = go(at, "Start here")
        assert C.DOMAIN_LINE in texts(at)
    assert C.GOAL_LINE["Business View"] == (
        "Spot invoices likely to be paid late, early enough to act, see why, and decide what to do. "
        "A person approves every action.")
    assert C.GOAL_LINE_IT["invoice_set"] == (
        "A logistic regression model scores every open invoice on its invoice day, with per-invoice "
        "reasons, cut-offs set on validation data, results from a single test, and a person "
        "approving every action.")
    assert C.GOAL_LINE_IT["ibm_set"] == C.GOAL_LINE["IT View"] == (
        "Two logistic regression models (history only, and history plus notes) score every open "
        "invoice, on invoice day and 10 days before the due date, with per-invoice reasons, cut-offs "
        "set on validation data, results from a single test, and a person approving every action.")
    assert C.DOMAIN_LINE == (
        "Built for commercial insurance billing; this demo uses public business-to-business invoice "
        "data and synthetic collector notes. The approach carries over, and the models are "
        "retrained on client data.")
    # no goal line before the lock
    at = login(new_app())
    caps = [str(c.value) for c in at.caption]
    assert not [x for x in all_lines if x in caps]


def test_t040_fix1_table_headers_short_widths_fixed_full_names_kept():
    """Fix 1: shown headers are short with fixed pixel widths; the frame keeps the full column
    names and the full name is in the hover help, so nothing is lost."""
    import streamlit as st
    for ds, sv in (("invoice_set", S.SCORE_VIEWS[0]), ("ibm_set", S.SCORE_VIEWS[0]),
                   ("ibm_set", S.SCORE_VIEWS[1]), ("ibm_set", S.SCORE_VIEWS[2])):
        df = (table() if ds == "invoice_set" else
              C.current_table(app_for("ibm_set", run=True).session_state, data()))
        if ds == "invoice_set":
            shown = C.display_table(df.assign(shown_due=df["due_date"]))
        else:
            shown = C.ibm_display_table(df, "IT View", sv)
        cfg = INV.column_config(shown)
        assert set(cfg) == set(shown.columns), (ds, sv)          # every column has a layout
        for col, c in cfg.items():
            label, width, help_ = INV.COLUMN_LAYOUT[col]
            assert c["label"] == label and c["width"] == width and isinstance(width, int)
            assert len(label) <= 18, col
        widths = [INV.COLUMN_LAYOUT[c][1] for c in shown.columns]
        core = [INV.COLUMN_LAYOUT[c][1] for c in shown.columns if c != C.EXPOSURE_COL]
        if sv != S.SCORE_VIEWS[2]:
            assert sum(core) <= 810, (ds, sv, sum(core))          # core fits at 1280 px
            assert sum(widths) <= 920, (ds, sv, sum(widths))      # all fit at 1440 px
            assert list(shown.columns)[-1] == C.EXPOSURE_COL
    assert INV.COLUMN_LAYOUT[C.EXPOSURE_COL][0] == "Exposure"
    assert C.EXPOSURE_COL in INV.COLUMN_LAYOUT[C.EXPOSURE_COL][2]
    assert C.CURRENCY_NOT_STATED in INV.COLUMN_LAYOUT[C.AMOUNT_NS_COL][2]
    # on screen the frame still carries the full names
    at = app_for("invoice_set", run=True, page="Invoices")
    assert C.EXPOSURE_COL in frames(at)[0].columns and C.CHANCE_COL in frames(at)[0].columns


def test_t039_12_2_labels_single_source_and_action_separate():
    assert C.LABELS == {"high": "High risk", "medium": "Medium risk", "low": "Low risk"}
    assert C.GLOSS == {"high": "High risk (likely late)", "medium": "Medium risk (watch)",
                       "low": "Low risk (likely on time)"}
    assert [C.action_word(a, "IT View") for a in (C.ACTION_CHASE, C.ACTION_REVIEW, C.ACTION_MONITOR)] \
        == ["chase", "review", "monitor"]
    assert [C.action_word(a, "Business View") for a in (C.ACTION_CHASE, C.ACTION_REVIEW,
                                                         C.ACTION_MONITOR)] \
        == ["Contact early", "Check first", "Keep an eye on"]
    assert C.chip_text("High risk", C.ACTION_REVIEW, "IT View") == "High risk · review"
    assert C.chip_text("High risk", C.ACTION_REVIEW, "Business View") == "High risk · Check first"
    # the stored action never changes with the view
    assert C.ACTION_REVIEW == "review: check before acting"
    # colour per band kept, for the label and its gloss
    for b, colour in C.BAND_COLOURS.items():
        assert C.COLOURS[C.LABELS[b]] == colour and C.COLOURS[C.GLOSS[b]] == colour
    from app import outreach
    assert outreach.REASON_NOT_HIGH == "Reminders are offered only for high-band (High risk) invoices"


def test_t039_12_2_table_filters_cards_and_detail_by_view():
    at = app_for("invoice_set", run=True, page="Invoices")
    df = C.current_table(at.session_state, C.load_app_data(str(S.app_data_dir())))
    rv = df[(df["band"] == "high") & (df["action"] == C.ACTION_REVIEW)]
    assert len(rv), "fixture needs a high-band review invoice"
    inv = str(rv.iloc[0]["invoice_id"])
    shown = frames(at)[0]
    assert set(shown["Label"]) <= set(C.LABELS.values()) | {C.DUE_ON_RECEIPT}
    assert "Label" in shown.columns and "Action" in shown.columns
    assert set(shown["Action"]) <= {"chase", "review", "monitor"}
    assert at.multiselect(key="flt_label").options == list(C.LABELS.values()) + (
        [C.DUE_ON_RECEIPT] if df["due_on_receipt"].any() else [])
    at = pick(at, inv)
    md = "\n".join(str(m.value) for m in at.markdown)
    assert "High risk</span> · <span" in md and ">review</span>" in md
    assert "Label: **High risk**" in md and "Action: **review**" in md
    at = _set_view(at, "Business View")
    shown_b = frames(at)[0]
    assert shown_b["Label"].tolist() == shown["Label"].tolist()          # labels same in both views
    assert set(shown_b["Action"]) <= {"Contact early", "Check first", "Keep an eye on"}
    assert at.multiselect(key="flt_label").options == at.multiselect(key="flt_label").options
    md = "\n".join(str(m.value) for m in at.markdown)
    assert ">Check first</span>" in md and "Label: **High risk (likely late)**" in md
    assert "Action: **Check first**" in md
    # filter by action keeps its stored value across the view switch
    at.multiselect(key="flt_action").set_value([C.ACTION_REVIEW]).run()
    assert set(frames(at)[0]["Action"]) == {"Check first"}
    at = _set_view(at, "IT View")
    assert at.session_state["flt_action"] == [C.ACTION_REVIEW]
    assert set(frames(at)[0]["Action"]) == {"review"}
    # KPI cards say High risk / Medium risk / Low risk
    at = go(at, "Today's run")
    labels = [m.label for m in at.metric]
    for lab in C.LABELS.values():
        assert f"{lab}: invoices" in labels
    assert "Invoices needing follow-up (High risk)" in labels


def test_t039_12_3_ibm_run_log_names_both_models_with_counts():
    at = app_for("ibm_set", run=True)
    line = at.session_state["run_log"][0]
    assert [m["name"] for m in line["models"]] == ["Model A (history only, no notes)",
                                                   "Model B (history plus notes)"]
    df = C.current_table(at.session_state, C.load_app_data(str(S.app_data_dir())))
    assert line["models"][0] == {"name": "Model A (history only, no notes)", "scored": 3,
                                 "high": int((df["band_a"] == "high").sum())}
    assert line["models"][1] == {"name": "Model B (history plus notes)", "scored": 3,
                                 "high": int((df["band"] == "high").sum())}
    tech = "\n".join(str(m.value) for m in at.markdown)
    assert today_run.models_line(line) in tech
    assert "Model A (history only, no notes): 3 invoices scored" in tech
    # IT View only; Business View shows a plain batch line
    at = _set_view(at, "Business View")
    assert today_run.models_line(line) not in "\n".join(str(m.value) for m in at.markdown)
    # the invoice set has no per-model line, and its IT View carries the XGBoost note
    at = app_for("invoice_set", run=True)
    assert "models" not in at.session_state["run_log"][0]
    assert C.XGBOOST_NOTE in [str(c.value) for c in at.caption]
    assert C.XGBOOST_NOTE == ("Stage 1 XGBoost figures come from the offline test evaluation "
                              "(`reports/evaluation/metrics.json`), not live in-app scoring.")


def test_t039_12_3_three_way_switch_shows_stored_scores_only():
    at = app_for("ibm_set", run=True, page="Invoices")
    sw = at.radio(key="score_choice_inv")
    assert sw.options == list(S.SCORE_VIEWS) and sw.value == "10-day check (history plus notes)"
    calls = list(fake_predict.CALLS)
    df = C.current_table(at.session_state, C.load_app_data(str(S.app_data_dir()))).set_index("invoice_id")
    ten = frames(at)[0].set_index("Invoice ID")
    assert ten["Today's chance"].to_dict() == df["chance"].to_dict()
    at.radio(key="score_choice_inv").set_value("Invoice-day (history only)").run()
    assert not at.exception and at.session_state["score_view"] == "Invoice-day (history only)"
    a = frames(at)[0].set_index("Invoice ID")
    assert "Today's chance" not in a.columns and "Change" not in a.columns
    assert a["Invoice-day chance"].to_dict() == df["chance_a"].to_dict()
    assert a["Label"].to_dict() == df["label_a"].to_dict()
    assert a["Action"].to_dict() == {k: C.action_word(v) for k, v in df["action_a"].items()}
    at.radio(key="score_choice_inv").set_value("Side by side").run()
    sbs = frames(at)[0].set_index("Invoice ID")
    for col in ("Invoice-day chance", "Invoice-day label", "Invoice-day action", "Today's chance",
                "Label", "Action", "Change"):
        assert col in sbs.columns, col
    assert sbs["Change"].to_dict() == df["move"].to_dict()
    assert fake_predict.CALLS == calls                       # never re-scores
    # the same switch on Today's run (shared state), cards follow the chosen score
    at = go(at, "Today's run")
    assert at.radio(key="score_choice_run").value == "Side by side"
    at.radio(key="score_choice_run").set_value("Invoice-day (history only)").run()
    m = _metrics(at)
    for b in ("high", "medium", "low"):
        assert m[f"{C.LABELS[b]}: invoices"] == str(int((df["band_a"] == b).sum()))
    at.radio(key="score_choice_run").set_value("10-day check (history plus notes)").run()
    m = _metrics(at)
    for b in ("high", "medium", "low"):
        assert m[f"{C.LABELS[b]}: invoices"] == str(int((df["band"] == b).sum()))
    assert fake_predict.CALLS == calls
    # a view switch keeps the score choice
    at.radio(key="score_choice_run").set_value("Side by side").run()
    at = _set_view(at, "Business View")
    assert at.session_state["score_view"] == "Side by side"
    # the invoice set has no switch
    at = app_for("invoice_set", run=True, page="Invoices")
    assert not [r for r in at.radio if str(r.key).startswith("score_choice")]


def test_t039_12_4_status_strip_on_every_page_after_the_lock():
    at = login(new_app())
    assert strip_text(at) == ""                                # not before the lock
    for ds in S.DATASET_KEYS:
        at = app_for(ds)
        cur = "USD, CAD at 0.75" if ds == "invoice_set" else "currency not stated"
        for page in S.PAGES:
            at = go(at, page)
            t = strip_text(at)
            for part in (C.SHOWING[ds], "View: IT View", "Batch: not run", f"Currency: {cur}"):
                assert part in t, (ds, page, part)
        at = run_batch(at)
        for page in S.PAGES:
            at = go(at, page)
            t = strip_text(at)
            n = at.session_state["run_log"][-1]["scored"]
            assert re.search(rf"Batch: run at \d\d:\d\d, {n:,} scored", t), (ds, page, t)
        at = _set_view(at, "Business View")
        assert "View: Business View" in strip_text(at)


def test_t039_12_4_one_notice_block_per_page():
    for ds in S.DATASET_KEYS:
        at = app_for(ds)
        for run in (False, True):
            if run:
                at = run_batch(at)
            for page in S.PAGES:
                at = go(at, page)
                if page == "Invoices" and run:
                    at = pick(at, frames(at)[0]["Invoice ID"].tolist()[-1])
                blocks = _notice_blocks(at)
                assert len(blocks) <= 1, (ds, page, blocks)
                others = [str(e.value) for kind in ("markdown", "caption", "info", "warning", "write")
                          for e in getattr(at, kind, []) if not str(e.value).startswith(C.NOTICE_HEADING)]
                for guard in (C.NOT_SCORED, C.NA_TITLE, D.CAP_MSG):
                    assert not any(guard in o for o in others), (ds, page, guard)
                if not run and page in ("Today's run", "Invoices"):
                    assert blocks and C.NOT_SCORED in blocks[0], (ds, page)
                if ds == "invoice_set" and page in ("Start here", "Trust and limits",
                                                    "Evidence and charts"):
                    assert blocks and C.NA_TITLE in blocks[0] and C.NA_REASONS["no_notes"] in blocks[0]
    # a blocked draft and the drafts left go to the block, not beside the panel
    at = app_for("invoice_set", run=True, page="Invoices")
    df = C.current_table(at.session_state, C.load_app_data(str(S.app_data_dir())))
    low = str(df[df["band"] == "low"].iloc[0]["invoice_id"])
    at = pick(at, low)
    b = _notice_blocks(at)
    assert len(b) == 1 and D.not_high_chase_text("IT View") in b[0] and "Drafts left this session: 5" in b[0]
    assert D.BLOCKED_POINTER in [str(c.value) for c in at.caption]


# ---------------------------------------------------------------- T-040: section 13 Actions page

from app.screens import actions as ACT  # noqa: E402


def _draft_and_approve(at: AppTest, ds: str = "invoice_set") -> AppTest:
    key = "draft" if ds == "invoice_set" else "s2_draft"
    at.button(key=f"{key}_btn").click().run()
    assert not at.exception, at.exception
    at.button(key=f"{key}_approve").click().run()
    assert not at.exception, at.exception
    return at


def _ssd(at: AppTest) -> dict:
    """The session's actions as a plain mapping for the app.state helpers (AppTest's session
    state has no setdefault)."""
    return {S.ACTIONS_KEY: at.session_state[S.ACTIONS_KEY] if S.ACTIONS_KEY in at.session_state else {}}


def _acts(at: AppTest, ds: str) -> dict:
    return S.actions_for(_ssd(at), ds)


def _log_codes(at: AppTest, ds: str) -> list[str]:
    return [r["event_code"] for r in S.log_newest_first(_ssd(at), ds)]


def test_t040_13_state_send_only_after_approval_and_never_after_rejection():
    st_ = {}
    d = {"invoice_id": "1002", "customer": "Customer 0002",
         "text": "Subject: Friendly reminder: invoice 1002\n\nHello Customer 0002 team"}
    a = S.draft_created(st_, "invoice_set", d)
    with pytest.raises(S.ActionError):
        S.send_simulated(st_, "invoice_set", a)                   # not approved yet
    S.approve_draft(st_, "invoice_set", a, d["text"])
    item = S.send_simulated(st_, "invoice_set", a)
    assert item["subject"] == "Friendly reminder: invoice 1002" and item["customer"] == "Customer 0002"
    with pytest.raises(S.ActionError):
        S.send_simulated(st_, "invoice_set", a)                   # sent once only
    b = S.draft_created(st_, "invoice_set", d)
    S.reject_draft(st_, "invoice_set", b)
    with pytest.raises(S.ActionError):
        S.send_simulated(st_, "invoice_set", b)                   # rejected: never
    with pytest.raises(S.ActionError):
        S.approve_draft(st_, "invoice_set", b, d["text"])         # no approval after rejection
    acts = S.actions_for(st_, "invoice_set")
    assert len(acts["outbox"]) == 1
    assert [r["event_code"] for r in S.log_newest_first(st_, "invoice_set")] == [
        "draft_rejected", "draft_created", "sent_simulated", "draft_approved", "draft_created"]
    with pytest.raises(S.ActionError):
        S.draft_created(st_, "invoice_set", {**d, "customer": "Acme"})   # masked labels only


def test_t040_13_send_in_the_detail_moves_the_approved_draft_to_the_outbox():
    for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
        at = detail(ds, inv)
        assert not [b for b in at.button if b.key == "draft_send"]      # nothing approved yet
        key = "draft" if ds == "invoice_set" else "s2_draft"
        at.button(key=f"{key}_btn").click().run()
        assert not [b for b in at.button if b.key == "draft_send"]      # created, not approved
        at.button(key=f"{key}_approve").click().run()
        assert D.APPROVED_MSG in texts(at)
        assert _acts(at, ds)["outbox"] == []
        assert at.button(key="draft_send").label == "Send (simulated)"
        at.button(key="draft_send").click().run()
        assert not at.exception
        box = _acts(at, ds)["outbox"]
        assert len(box) == 1 and box[0]["invoice_id"] == inv
        assert box[0]["subject"] == f"Friendly reminder: invoice {inv}"
        assert re.match(r"^Customer \d{4}$", box[0]["customer"])
        assert D.SENT_MSG in texts(at)
        assert not [b for b in at.button if b.key == "draft_send"]      # sent once
        assert _log_codes(at, ds) == ["sent_simulated", "draft_approved", "draft_created"]
        at = go(at, "Actions")
        out = [f for f in frames(at) if "Subject" in f.columns][0]
        assert out["Invoice ID"].tolist() == [inv] and list(out.columns) == [
            "Invoice ID", "Customer", "Time", "Subject"]
        assert ACT.OUTBOX_BANNER in [str(w.value) for w in at.warning]
        assert ACT.SESSION_BANNER in [str(i.value) for i in at.info]


def test_t040_13_rejected_draft_cannot_be_sent():
    at = detail("invoice_set", "1002")
    at.button(key="draft_btn").click().run()
    at.button(key="draft_discard").click().run()
    assert not [b for b in at.button if b.key == "draft_send"]
    rejected = [d for d in _acts(at, "invoice_set")["drafts"].values() if d["state"] == "rejected"]
    assert len(rejected) == 1 and rejected[0]["text"] == ""
    with pytest.raises(S.ActionError):
        S.send_simulated(_ssd(at), "invoice_set", rejected[0]["draft_id"])
    assert _acts(at, "invoice_set")["outbox"] == []
    assert _log_codes(at, "invoice_set") == ["draft_rejected", "draft_created"]


def test_t040_13_status_changes_appear_in_the_log_and_leave_the_worklist():
    at = app_for("invoice_set", run=True, page="Actions")
    wl = frames(at)[0]
    assert list(wl.columns) == ["Invoice ID", "Customer", "Label", "Action", "Due date",
                                "Amount (USD)"]
    assert set(wl["Label"]) == {"High risk"}
    assert wl["Due date"].tolist() == sorted(wl["Due date"].tolist())   # oldest due first
    assert "1002" in wl["Invoice ID"].tolist()
    # open it from the worklist, set a status in the detail
    at.selectbox(key="act_pick").set_value("1002").run()
    at.button(key="act_open").click().run()
    assert at.session_state["page"] == "Invoices" and at.session_state["selected_invoice"] == "1002"
    assert at.date_input(key="fu_date").value == at.session_state["today"]      # default today
    assert at.selectbox(key="fu_status").options == list(S.STATUS_OPTIONS) == [
        "Contacted", "Promised to pay", "Disputed", "Resolved"]
    at.selectbox(key="fu_status").set_value("Promised to pay")
    at.text_input(key="fu_note").set_value("Customer 0002 said next week")
    at.button(key="fu_set").click().run()
    assert not at.exception
    rec = S.status_of(_ssd(at), "invoice_set", "1002")
    assert rec["status"] == "Promised to pay" and rec["date"] == at.session_state["today"].isoformat()
    assert rec["note"] == "Customer 0002 said next week"
    assert "Current status: Promised to pay" in texts(at)
    at.selectbox(key="fu_status").set_value("Disputed")
    at.button(key="fu_set").click().run()
    assert _log_codes(at, "invoice_set") == ["status_set", "status_set"]
    log = S.log_newest_first(_ssd(at), "invoice_set")
    assert log[0]["detail"].startswith("Disputed on ") and log[1]["detail"].startswith("Promised to pay")
    at = go(at, "Actions")
    wl2 = frames(at)[0]
    assert "1002" not in wl2["Invoice ID"].tolist() and len(wl2) == len(wl) - 1
    shown_log = [f for f in frames(at) if "Event" in f.columns][0]
    assert shown_log["Event"].tolist() == ["status_set", "status_set"]       # IT View: codes
    assert shown_log["Detail"].iloc[0].startswith("Disputed")


def test_t040_13_note_or_edited_draft_with_a_customer_name_is_refused():
    assert S.name_in_text("Spoke to Acme Holdings Ltd") and S.name_in_text("zeta works", ["Zeta Works"])
    assert not S.name_in_text("Customer 0002 promised to pay on Friday")
    with pytest.raises(S.ActionError):
        S.set_status({}, "invoice_set", "1002", "Customer 0002", "Contacted",
                     dt.date(2026, 1, 1), "called ZETA WORKS today", names=("Zeta Works",))
    with pytest.raises(S.ActionError):
        S.set_status({}, "invoice_set", "1002", "Customer 0002", "Called", dt.date(2026, 1, 1))
    with pytest.raises(S.ActionError):
        S.set_status({}, "invoice_set", "1002", "Customer 0002", "Contacted",
                     dt.date(2026, 1, 1), "x" * (S.NOTE_MAX + 1))
    at = detail("invoice_set", "1002")
    at.session_state[D.NAMES_KEY] = ("Zeta Works",)       # as if the app data held a name
    at.text_input(key="fu_note").set_value("Left a message for Zeta Works")
    at.button(key="fu_set").click().run()
    assert D.NAME_IN_NOTE in [str(e.value) for e in at.error]
    assert S.status_of(_ssd(at), "invoice_set", "1002") is None
    assert _log_codes(at, "invoice_set") == []
    # an edited draft that names a customer is not approved and stays open
    at.button(key="draft_btn").click().run()
    at.text_area(key="draft_text").set_value(at.text_area(key="draft_text").value
                                             + "\nCc: Acme Trading Ltd")
    at.button(key="draft_approve").click().run()
    assert D.NAME_IN_DRAFT in texts(at)
    assert at.session_state["current_draft"] is not None
    assert not [b for b in at.button if b.key == "draft_send"]
    assert _log_codes(at, "invoice_set") == ["draft_created"]


def test_t040_13_name_terms_come_from_the_app_data_and_are_never_shown():
    terms = C.name_terms(data())
    rows = data()["stage2_rows"]
    if rows is not None and "customer_key" in rows:
        assert set(rows["customer_key"].astype(str)) <= set(terms)
    assert not [t for t in terms if t.startswith("Customer ")]
    frame = pd.DataFrame({"customer_label": ["Customer 0001"], "name_customer": ["Zeta Works"]})
    assert C.name_terms({"stage1_rows": frame}) == ("Zeta Works",)
    at = app_for("ibm_set", run=True, page="Actions")
    t = page_text(at)
    assert not [x for x in at.session_state[D.NAMES_KEY] if x in t]


def test_t040_13_csv_holds_only_masked_labels():
    import csv as _csv
    import io as _io
    at = detail("invoice_set", "1002")
    at = _draft_and_approve(at)
    at.button(key="draft_send").click().run()
    at.text_input(key="fu_note").set_value("Customer 0002 asked for a copy")
    at.button(key="fu_set").click().run()
    text = S.log_csv(_ssd(at), "invoice_set")
    rows = list(_csv.DictReader(_io.StringIO(text)))
    assert list(rows[0].keys()) == list(S.LOG_COLUMNS)
    assert [r["event_code"] for r in rows] == ["status_set", "sent_simulated", "draft_approved",
                                               "draft_created"]
    for r in rows:
        assert re.match(r"^Customer \d{4}$", r["customer"]), r
        assert not re.search(r"Customer(?! \d{4})", r["note"] + r["detail"]), r
    for raw in ("name_customer", "cust_number", "customer_key", "clear_date", "days_late"):
        assert raw not in text
    assert "Hello" not in text                     # no draft body in the log
    # the page offers it as a download, and the download is the same CSV
    at = go(at, "Actions")
    btn = [e for e in at.get("download_button")]
    assert btn, "download button missing"
    assert ACT.DOWNLOAD_LABEL in str(btn[0].proto)
    # a non-masked label cannot get into the log at all
    with pytest.raises(S.ActionError):
        S.log_event({}, "invoice_set", "status_set", "1", "Zeta Works")


def test_t040_13_nothing_calls_a_network_mail_or_file_function(monkeypatch, env):
    import builtins
    import socket
    import smtplib
    import urllib.request
    src = (ROOT / "app" / "screens" / "actions.py").read_text() + (ROOT / "app" / "state.py").read_text()
    for bad in ("smtplib", "socket", "urllib", "requests", "boto3", "httpx", "write_text",
                "write_bytes", "to_csv(", "mkdir"):
        assert bad not in src, bad
    assert not re.search(r"(?<![\w.])open\(|\.open\(", src)
    at = detail("invoice_set", "1002")
    at = _draft_and_approve(at)                    # approve keeps the approved draft log (4.8)
    calls = []

    def refuse(*a, **k):
        calls.append(a)
        raise AssertionError("network or mail call")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(smtplib, "SMTP", refuse)
    monkeypatch.setattr(smtplib, "SMTP_SSL", refuse)
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    real_open = builtins.open
    writes = []

    def watch_open(file, mode="r", *a, **k):
        if any(m in str(mode) for m in "wax+"):
            writes.append(str(file))
        return real_open(file, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", watch_open)
    log_file = env / "logs" / "outreach_drafts.jsonl"
    before = log_file.read_text()
    at.button(key="draft_send").click().run()
    at.button(key="fu_set").click().run()
    at = go(at, "Actions")
    at = _set_view(at, "Business View")
    assert not at.exception
    assert calls == []
    assert [w for w in writes if "logs" in w or w.endswith(".csv")] == []
    assert log_file.read_text() == before          # send and status write nothing
    assert len(_acts(at, "invoice_set")["outbox"]) == 1


def test_t040_13_switching_view_keeps_outbox_and_log_and_never_rescores():
    for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
        at = detail(ds, inv)
        at = _draft_and_approve(at, ds)
        at.button(key="draft_send").click().run()
        at.button(key="fu_set").click().run()
        for page in ("Invoices", "Actions", "Today's run", "Start here"):
            at = go(at, page)
            snap = json.dumps(at.session_state["actions"], sort_keys=True, default=str)
            before, calls = _snapshot(at), list(fake_predict.CALLS)
            at = _set_view(at, "Business View")
            assert json.dumps(at.session_state["actions"], sort_keys=True, default=str) == snap
            assert _snapshot(at) == before and fake_predict.CALLS == calls, (ds, page)
            if page == "Actions":
                lg = [f for f in frames(at) if "Event" in f.columns][0]
                assert lg["Event"].tolist() == ["Status set", "Sent (simulated)", "Draft approved",
                                                "Draft created"]
                wl = frames(at)[0]
                assert set(wl["Action"]) <= {"Contact early", "Check first", "Keep an eye on"}
            at = _set_view(at, "IT View")
            assert json.dumps(at.session_state["actions"], sort_keys=True, default=str) == snap
            if page == "Actions":
                lg = [f for f in frames(at) if "Event" in f.columns][0]
                assert lg["Event"].tolist() == ["status_set", "sent_simulated", "draft_approved",
                                                "draft_created"]
                wl = frames(at)[0]
                assert set(wl["Action"]) <= {"chase", "review", "monitor"}


def test_t040_13_switch_dataset_keeps_each_log_and_shows_only_the_locked_one():
    at = detail("invoice_set", "1002")
    at = _draft_and_approve(at)
    at.button(key="draft_send").click().run()
    at.button(key="ds_switch").click().run()
    assert at.session_state["dataset"] == "ibm_set"
    at = go(at, "Actions")
    t = page_text(at)
    assert "1002" not in t and ACT.EMPTY_OUTBOX in t and ACT.EMPTY_LOG in t
    assert len(_acts(at, "invoice_set")["outbox"]) == 1          # kept, not shown
    assert S.log_csv(_ssd(at), "ibm_set").strip() == ",".join(S.LOG_COLUMNS)


def test_t040_13_actions_page_before_the_run_and_one_notice_block():
    for ds in S.DATASET_KEYS:
        at = app_for(ds, page="Actions")
        b = _notice_blocks(at)
        assert len(b) == 1 and C.NOT_SCORED in b[0]
        assert at.button(key="act_go_run")
        assert ACT.SESSION_BANNER in [str(i.value) for i in at.info]
        at = run_batch(at)
        at = go(at, "Actions")
        assert len(_notice_blocks(at)) <= 1
        wl = frames(at)[0]
        assert all(str(c).startswith("Customer ") for c in wl["Customer"])
        amount = "Amount (USD)" if ds == "invoice_set" else C.AMOUNT_NS_COL
        assert list(wl.columns)[-1] == amount


def test_t041_m4_csv_neutralises_formulas():
    import app.state as S
    assert S._csv_safe("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert S._csv_safe("+1") == "'+1" and S._csv_safe("@x") == "'@x"
    assert S._csv_safe("Customer 0001") == "Customer 0001"
    assert S._csv_safe(42) == 42


# ================================================================ T-043: AI drafts and call brief (14)

import types  # noqa: E402

from app import ai_assist as A  # noqa: E402


class FakeClient:
    """TEST DOUBLE for the Anthropic client: records each request and answers from the payload it
    was sent, so no test touches the network. ``mode``: good, bad_amount, threat, error, timeout."""

    def __init__(self, mode: str = "good"):
        self.mode = mode
        self.requests: list[dict] = []
        self.messages = self

    def create(self, **kw):
        self.requests.append(kw)
        if self.mode == "error":
            raise RuntimeError("service error")
        if self.mode == "timeout":
            raise TimeoutError("timed out")
        p = json.loads(kw["messages"][0]["content"])
        amount = p["amount_text"]
        if self.mode == "bad_amount":
            amount = "USD 99,999.00"
        if "brief" in p["task"]:
            text = (f"Why it is High risk\n- {p['risk_band']}, {p['probability']} chance of late "
                    f"payment.\nHistory\n- Paid late recently.\nOpen issues\n- None known.\n"
                    f"Talking points\n- Confirm {amount} due {p['due_date_text']}.\n"
                    f"What to ask for\n- A payment date.")
        else:
            text = (f"Subject: Invoice {p['invoice_id']} reminder\n\nHello {p['customer']} team,\n\n"
                    f"A quick note that invoice {p['invoice_id']} for {amount} is due on "
                    f"{p['due_date_text']}. If anything needs a second look, just reply.\n\n"
                    f"Kind regards,\nAccounts Receivable team")
            if self.mode == "threat":
                text += "\nOtherwise we will take legal action."
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=text)])


def _with_client(monkeypatch, mode="good") -> FakeClient:
    fake = FakeClient(mode)
    monkeypatch.setattr(A, "CLIENT_FACTORY", lambda: fake)
    return fake


def _payload(**kw) -> dict:
    base = dict(kind="draft", customer="Customer 0002", invoice_id="1002", amount=5000.0,
                currency="USD", due_date="2020-03-15", today="2020-03-01",
                band_label="High risk", probability=0.82,
                reasons=["Paid late recently", "Large amount"], signals=None)
    base.update(kw)
    return A.build_payload(**base)


GOOD_DRAFT = ("Subject: Invoice 1002 reminder\n\nHello Customer 0002 team,\n\nA quick note that "
              "invoice 1002 for USD 5,000.00 is due on March 15, 2020. If anything needs a second "
              "look, just reply.\n\nKind regards,\nAccounts Receivable team")


def _ai_draft(at: AppTest, ds: str) -> AppTest:
    key = "draft" if ds == "invoice_set" else "s2_draft"
    at.button(key=f"{key}_ai_btn").click().run()
    assert not at.exception, at.exception
    return at


def _codes(at, ds):
    return [r["event_code"] for r in S.log_newest_first(_ssd(at), ds)]


def test_t043_payload_holds_only_14_3_fields():
    p = _payload(signals=fake_predict.SIGNALS["2001"], kind="brief", tone="Firm", recipient="Broker")
    assert set(p) <= set(A.PAYLOAD_FIELDS)
    assert set(p) == {"task", "customer", "invoice_id", "amount", "currency", "amount_text",
                      "due_date", "due_date_text", "days_to_due", "risk_band", "probability",
                      "reasons", "note_signals", "tone", "recipient"}
    assert p["customer"] == "Customer 0002" and p["days_to_due"] == 14
    assert p["probability"] == "82%" and p["amount_text"] == "USD 5,000.00"
    assert A.percent_text(0.725) == "73%" == C.chance_text(0.725).split(",")[0]   # as on screen
    # S1 to S7 only: "has_invoice_note" is not sent
    assert len(p["note_signals"]) == 9 and not any("note on this invoice" in k.lower()
                                                   for k in p["note_signals"])
    assert p["tone"] == "Firm" and p["recipient"] == "Broker"
    # unmasked labels, names in reasons and unknown options are refused before any call
    with pytest.raises(A.PayloadError):
        _payload(customer="Acme Trading Ltd")
    with pytest.raises(A.PayloadError):
        _payload(reasons=["Account of Acme Trading Ltd"])
    with pytest.raises(A.PayloadError):
        _payload(reasons=["key " + "k" * 16], names=("k" * 16,))
    with pytest.raises(A.PayloadError):
        _payload(tone="Angry")
    with pytest.raises(A.PayloadError):
        _payload(reasons=["Also Customer 0003"])


def test_t043_payload_sent_is_what_the_ai_saw_and_has_no_key_name_or_note(monkeypatch):
    fake = _with_client(monkeypatch)
    at = _ai_draft(detail("ibm_set", "2001"), "ibm_set")
    assert len(fake.requests) == 1
    req = fake.requests[0]
    sent = req["messages"][0]["content"]
    assert req["model"] == A.DEFAULT_MODEL and req["timeout"] == A.TIMEOUT_S
    payload = json.loads(sent)
    assert set(payload) <= set(A.PAYLOAD_FIELDS)
    row = C.current_table(at.session_state, data()).set_index("invoice_id").loc["2001"]
    assert payload["customer"] == row["customer"] and re.match(r"^Customer \d{4}$", payload["customer"])
    assert payload["currency"] == "not stated" and payload["invoice_id"] == "2001"
    shown = [str(c.value) for c in at.code]
    assert sent in shown                                     # "What the AI saw" = exactly sent
    assert A.SAW_HEADING in [e.label for e in at.expander]
    everything = sent + req["system"]
    for n in sum(fake_predict.NOTES.values(), []):
        assert n["note_text"] not in everything              # never raw note text
    for k in ("k" * 16, "a" * 16, "c" * 16, "b" * 16):
        assert k not in everything                           # never a customer key
    assert "customer_key" not in everything and "note_text" not in everything


def test_t043_each_check_blocks_a_bad_output():
    p = _payload()
    passed, failed = A.check_output(GOOD_DRAFT, p, "draft")
    assert failed == [] and passed == list(A.CHECK_NAMES.values())
    bad = {
        "masked": [GOOD_DRAFT.replace("Customer 0002", "Acme Trading Ltd"),
                   GOOD_DRAFT.replace("Hello Customer 0002", "Hello Customer 0099"),
                   GOOD_DRAFT + "\nCopy to " + "k" * 16],
        "amount": [GOOD_DRAFT.replace("5,000.00", "5,500.00"),
                   GOOD_DRAFT.replace("USD 5,000.00", "CAD 5,000.00"),
                   GOOD_DRAFT.replace(" for USD 5,000.00", "")],
        "due_date": [GOOD_DRAFT.replace("March 15, 2020", "March 20, 2020"),
                     GOOD_DRAFT.replace("March 15, 2020", "2020-04-15"),
                     GOOD_DRAFT.replace(" is due on March 15, 2020", "")],
        "phrases": [GOOD_DRAFT + "\nWe may take legal action.",
                    GOOD_DRAFT + "\nYour policy may be cancelled.",
                    GOOD_DRAFT + "\nPlease confirm your bank account number.",
                    GOOD_DRAFT + "\nOur model rates you high risk."],
        "length": ["Subject: x\nHi", GOOD_DRAFT + " word" * 300,
                   GOOD_DRAFT.replace("Subject: Invoice 1002 reminder\n\n", "")],
        "plain": [GOOD_DRAFT.replace("A quick note", "**A quick note**"),
                  GOOD_DRAFT + "\nSee https://example.com",
                  GOOD_DRAFT + "\n# Heading", GOOD_DRAFT + "\nWrite to ar@example.com"],
    }
    for check, texts_ in bad.items():
        for t in texts_:
            passed, failed = A.check_output(t, p, "draft", names=("k" * 16,))
            assert A.CHECK_NAMES[check] in failed, (check, t, failed)
    # currency not stated: naming a currency is refused
    q = _payload(currency="not stated")
    t = GOOD_DRAFT.replace("USD 5,000.00", "5,000.00 (currency not stated)")
    assert A.check_output(t, q, "draft")[1] == []
    assert A.CHECK_NAMES["amount"] in A.check_output(t.replace("5,000.00 (currency not stated)",
                                                               "$5,000.00"), q, "draft")[1]


def test_t045_amount_and_date_checks_read_every_number_and_date():
    """QA T-044 M1: any number the facts do not allow fails the amount check; every date in any
    common form must be the due date."""
    p = _payload()                              # invoice 1002, USD 5,000.00, due March 15, 2020
    amount, due = A.CHECK_NAMES["amount"], A.CHECK_NAMES["due_date"]
    for extra in ("A charge of 250 will be added.", "Please also send 99 for the prior period.",
                  "Please pay within 30 days.", "Call 555 0100.", "USD 5,500"):
        assert amount in A.check_output(GOOD_DRAFT + "\n" + extra, p, "draft")[1], extra
    for extra in ("Please pay by 3/20.", "Please pay by the 23rd.", "Please pay by 3/20/2020.",
                  "Please pay by 2020-03-16.", "Please pay by March 16.", "Due 16th March."):
        assert due in A.check_output(GOOD_DRAFT + "\n" + extra, p, "draft")[1], extra
    # the facts allowed: amount in any format, days to due, due date parts, invoice ID, label
    for ok in ("USD 5000 is the amount.", "That is $5,000 in total.", "It is due in 14 days.",
               "Due 3/15/2020, that is 2020-03-15, the 15th.", "Please pay by 3/15.",
               "Due 15 March 2020."):
        assert A.check_output(GOOD_DRAFT + "\n" + ok, p, "draft")[1] == [], ok
    # a call brief may repeat the probability and figures of the reasons it was given
    b = _payload(kind="brief", reasons=["Paid late on 3 of the last 5 invoices"])
    brief = ("Why it is High risk\n- High risk, 82% chance of late payment.\n- Paid late on 3 of "
             "the last 5 invoices.\nHistory\n- Paid late recently.\nOpen issues\n- None known.\n"
             "Talking points\n- Confirm USD 5,000.00 due March 15, 2020.\nWhat to ask for\n- A "
             "payment date.")
    assert A.check_output(brief, b, "brief")[1] == []
    assert amount in A.check_output(brief + "\n- Offer 7 days.", b, "brief")[1]


def test_t045_blocked_phrases_cover_fees_interest_recovery_and_the_estimate():
    """QA T-044 m1."""
    p = _payload()
    for extra in ("An administration fee will be added.", "Late fees apply.",
                  "Charges may apply.", "A surcharge applies.", "A penalty applies.",
                  "Interest will accrue on the balance.", "Our debt recovery team will call.",
                  "The account goes to a collection agency.",
                  "There is a 82% chance this is paid late.", "Customers like you often pay late.",
                  "The chance of a delay is high.", "82 % of invoices like this one."):
        assert A.CHECK_NAMES["phrases"] in A.check_output(GOOD_DRAFT + "\n" + extra, p, "draft")[1], extra


def test_t045_business_view_log_detail_has_no_model_name():
    """QA T-044 m2: the model name is shown in IT View only; the stored detail keeps it."""
    rec = {"time": "2026-12-10T09:00:00", "event_code": "ai_draft_created",
           "event": "AI draft created", "invoice_id": "1002", "customer": "Customer 0002",
           "detail": f"draft d1: {A.DEFAULT_MODEL}; tone Friendly; to Insured", "note": ""}
    it = ACT.log_table([rec], C.IT_VIEW)["Detail"].iloc[0]
    biz = ACT.log_table([rec], C.BUSINESS_VIEW)["Detail"].iloc[0]
    assert it == rec["detail"] and A.DEFAULT_MODEL in it
    assert biz == "draft d1: AI model; tone Friendly; to Insured" and "claude" not in biz
    assert A.DEFAULT_MODEL in rec["detail"]


def test_t043_generate_falls_back_on_no_key_error_timeout_and_blocked(monkeypatch):
    p = _payload()
    r = A.generate("draft", p)                                # no key (env fixture)
    assert (r["source"], r["status"], r["called"], r["message"]) == (
        "template", "unavailable", False, A.MSG_UNAVAILABLE) and r["text"] is None
    for mode in ("error", "timeout"):
        r = A.generate("draft", p, client=FakeClient(mode))
        assert (r["source"], r["status"], r["called"]) == ("template", "unavailable", True), mode
    import anthropic

    class Timeouts(FakeClient):
        def create(self, **kw):           # the SDK's own timeout error, built without a request
            raise anthropic.APITimeoutError.__new__(anthropic.APITimeoutError)
    r = A.generate("draft", p, client=Timeouts())
    assert r["source"] == "template" and r["error"] == "APITimeoutError"
    r = A.generate("draft", p, client=FakeClient("threat"))
    assert (r["status"], r["message"]) == ("blocked", A.MSG_BLOCKED)
    assert A.CHECK_NAMES["phrases"] in r["checks_failed"] and r["text"] is None
    r = A.generate("draft", p, client=FakeClient("good"))
    assert r["source"] == "ai" and r["checks_failed"] == [] and r["text"].startswith("Subject:")
    # a broken client factory is still a template, never an exception
    monkeypatch.setattr(A, "CLIENT_FACTORY", lambda: 1 / 0)
    assert A.generate("draft", p)["source"] == "template"


def test_t043_real_client_is_built_with_timeout_and_no_retries(monkeypatch):
    """No call is made: only the client object is built from a dummy key."""
    monkeypatch.setattr(A, "get_api_key", lambda: "dummy-not-a-key")
    c = A.make_client()
    assert c is not None and c.timeout == A.TIMEOUT_S and c.max_retries == 0
    monkeypatch.setenv("AI_MODEL", "some-other-model")
    assert A.model_name() == "some-other-model"


def test_t043_no_key_shows_template_with_notice_and_logs_event():
    for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
        at = _ai_draft(detail(ds, inv), ds)
        cur = at.session_state["current_draft"]
        assert cur["source"] == "template" and at.session_state["draft_text"].startswith(
            f"Subject: Friendly reminder: invoice {inv}")
        assert A.MSG_UNAVAILABLE in [str(w.value) for w in at.warning]
        assert "**Template draft**" in [str(m.value) for m in at.markdown]
        assert _codes(at, ds) == ["ai_unavailable", "draft_created"]
        assert at.session_state["ai_calls_used"] == 0           # no call was made
        assert at.session_state["drafts_used"] == 1             # the 5-draft rule still counts
        at.button(key=("draft" if ds == "invoice_set" else "s2_draft") + "_approve").click().run()
        assert not at.exception and _acts(at, ds)["drafts"]["d1"]["state"] == "approved"


def test_t043_ai_draft_badge_panels_regenerate_and_events(monkeypatch):
    fake = _with_client(monkeypatch)
    for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
        fake.requests.clear()
        at = _ai_draft(detail(ds, inv), ds)
        cur = at.session_state["current_draft"]
        assert cur["source"] == "ai" and at.session_state["draft_text"].startswith(
            f"Subject: Invoice {inv} reminder")
        t = texts(at)
        assert A.BADGE in t and A.GENERATED_BY in t
        labels = [e.label for e in at.expander]
        assert A.SAW_HEADING in labels and A.CHECKS_HEADING in labels
        assert all(f"{c}: passed" in t for c in A.CHECK_NAMES.values())
        assert f"Model: {A.DEFAULT_MODEL} · {A.MASKED_ONLY}" in t       # IT View
        assert [s.label for s in at.selectbox if s.key in ("ai_tone", "ai_recipient")] == [
            "Tone", "Send to"]
        at.selectbox(key="ai_tone").set_value("Firm").run()
        at.selectbox(key="ai_recipient").set_value("Broker").run()
        prefix = "draft" if ds == "invoice_set" else "s2_draft"
        at.button(key=f"{prefix}_regen").click().run()
        assert not at.exception
        sent = json.loads(fake.requests[-1]["messages"][0]["content"])
        assert (sent["tone"], sent["recipient"]) == ("Firm", "Broker")
        assert _codes(at, ds) == ["ai_draft_regenerated", "ai_draft_created", "draft_created"]
        log = S.log_newest_first(_ssd(at), ds)
        assert A.DEFAULT_MODEL in log[1]["detail"] and A.DEFAULT_MODEL in log[0]["detail"]
        assert at.session_state["ai_calls_used"] == 2 and at.session_state["drafts_used"] == 1
        assert f"AI drafts left this session: 18 of {S.AI_CALL_CAP}" in [
            c.value for c in at.sidebar.caption]
        # approval, send (simulated) and the Outbox flow are unchanged; the AI subject is used
        at.button(key=f"{prefix}_approve").click().run()
        at.button(key="draft_send").click().run()
        assert _acts(at, ds)["outbox"][0]["subject"] == f"Invoice {inv} reminder"
        # the AI text never goes into the action log or its CSV
        csv_text = S.log_csv(_ssd(at), ds)
        assert "A quick note" not in csv_text and A.DEFAULT_MODEL in csv_text


def test_t043_blocked_ai_draft_shows_template_and_logs(monkeypatch):
    _with_client(monkeypatch, "bad_amount")
    at = _ai_draft(detail("invoice_set", "1002"), "invoice_set")
    assert at.session_state["current_draft"]["source"] == "template"
    assert "99,999" not in at.session_state["draft_text"]
    w = [str(x.value) for x in at.warning]
    assert any(x.startswith(A.MSG_BLOCKED) and A.CHECK_NAMES["amount"] in x for x in w)
    assert _codes(at, "invoice_set") == ["ai_draft_blocked", "draft_created"]
    assert at.session_state["ai_calls_used"] == 1
    t = texts(at)
    assert f"{A.CHECK_NAMES['amount']}: failed, so the AI text was not shown" in t
    # a failed regenerate after a good draft goes back to the template text
    fake = _with_client(monkeypatch, "good")
    at.button(key="draft_regen").click().run()
    assert at.session_state["current_draft"]["source"] == "ai"
    fake.mode = "error"
    at.button(key="draft_regen").click().run()
    assert at.session_state["current_draft"]["source"] == "template"
    assert at.session_state["draft_text"].startswith("Subject: Friendly reminder")
    assert A.MSG_UNAVAILABLE in [str(x.value) for x in at.warning]
    assert _codes(at, "invoice_set")[0] == "ai_unavailable"


def test_t043_session_cap_of_20_ai_calls(monkeypatch):
    fake = _with_client(monkeypatch)
    assert A.generate("draft", _payload(), calls_left=0, client=fake)["status"] == "cap"
    assert fake.requests == []                                 # no call at the cap
    at = detail("invoice_set", "1002")
    at.session_state["ai_calls_used"] = S.AI_CALL_CAP - 1
    at.run()
    at = _ai_draft(at, "invoice_set")
    assert at.session_state["ai_calls_used"] == S.AI_CALL_CAP and len(fake.requests) == 1
    assert at.button(key="draft_regen").disabled
    assert D.AI_CAP_MSG in texts(at)
    assert f"AI drafts left this session: 0 of {S.AI_CALL_CAP}" in [c.value for c in at.sidebar.caption]
    # a call brief at the cap is a template brief and makes no call
    at.button(key="brief_btn_1002").click().run()
    assert not at.exception and len(fake.requests) == 1
    assert S.brief_of(_ssd(at), "invoice_set", "1002")["source"] == "template"
    # the next draft: the AI button is disabled, the template draft is still offered
    at.button(key="draft_approve").click().run()
    assert at.button(key="draft_ai_btn").disabled and not at.button(key="draft_btn").disabled


def test_t043_call_brief_in_detail_and_from_actions_worklist(monkeypatch):
    fake = _with_client(monkeypatch)
    at = detail("invoice_set", "1002")
    labels = [e.label for e in at.expander]
    assert f"{D.BRIEF_HEADING}: invoice 1002" in labels
    at.button(key="brief_btn_1002").click().run()
    assert not at.exception
    b = S.brief_of(_ssd(at), "invoice_set", "1002")
    assert b["source"] == "ai" and b["text"].startswith("Why it is High risk")
    assert b["text"] in [str(c.value) for c in at.code]       # read-only box with copy icon
    assert D.BRIEF_CAPTION in texts(at)
    assert json.loads(fake.requests[-1]["messages"][0]["content"])["task"] == "call brief for a collector"
    assert _codes(at, "invoice_set")[0] == "call_brief_created"
    # not offered for an invoice that is not High risk
    low = [i for i in at.selectbox(key="inv_pick").options
           if str(C.current_table(at.session_state, data())
                  .set_index("invoice_id").loc[i, "label"]) != C.LABELS["high"]]
    if low:
        at = pick(at, low[0])
        assert not [e for e in at.expander if str(e.label).startswith(D.BRIEF_HEADING)]
    # from the Actions worklist (IBM set, no key: template brief)
    monkeypatch.setattr(A, "CLIENT_FACTORY", None)
    at = app_for("ibm_set", run=True, page="Actions")
    pick_id = at.selectbox(key="act_pick").value
    at.button(key=f"act_brief_btn_{pick_id}").click().run()
    assert not at.exception
    b = S.brief_of(_ssd(at), "ibm_set", pick_id)
    assert b["source"] == "template" and "What to ask for" in b["text"]
    assert _codes(at, "ibm_set") == ["call_brief_created", "ai_unavailable"]
    assert A.MSG_UNAVAILABLE in [str(w.value) for w in at.warning]


def test_t043_actions_banner_and_ai_note():
    at = app_for("invoice_set", run=True, page="Actions")
    assert ACT.OUTBOX_BANNER == "Simulated: nothing is sent to customers"
    assert ACT.OUTBOX_BANNER in [str(w.value) for w in at.warning]
    assert ACT.AI_NOTE == "AI drafts are written by an AI service from masked invoice details."
    assert ACT.AI_NOTE in [str(c.value) for c in at.caption]


def test_t043_view_switch_keeps_drafts_briefs_and_log_and_business_wording(monkeypatch):
    _with_client(monkeypatch)
    at = _ai_draft(detail("invoice_set", "1002"), "invoice_set")
    at.button(key="brief_btn_1002").click().run()
    keep = (json.dumps(at.session_state["actions"], default=str, sort_keys=True),
            at.session_state["draft_text"], at.session_state["ai_calls_used"])
    at = _set_view(at, "Business View")
    t = texts(at)
    assert D.SAW_BUSINESS in t and A.MASKED_ONLY not in t and A.DEFAULT_MODEL not in t
    at = _set_view(at, "IT View")
    assert (json.dumps(at.session_state["actions"], default=str, sort_keys=True),
            at.session_state["draft_text"], at.session_state["ai_calls_used"]) == keep


def test_t043_ai_never_changes_a_score_band_action_or_kpi(monkeypatch):
    _with_client(monkeypatch)
    def scores(at):
        snap = _snapshot(at)
        return {k: v for k, v in snap.items() if k not in ("drafts_used", "current_draft", "page")}
    for ds, inv in (("invoice_set", "1002"), ("ibm_set", "2001")):
        at = go(app_for(ds, run=True), "Today's run")
        k0 = _metrics(at)
        at = pick(go(at, "Invoices"), inv)
        before = scores(at)
        at = _ai_draft(at, ds)
        at.button(key=f"brief_btn_{inv}").click().run()
        at.button(key=("draft" if ds == "invoice_set" else "s2_draft") + "_regen").click().run()
        assert at.session_state["ai_calls_used"] == 3
        assert scores(at) == before, ds
        at = go(at, "Today's run")
        assert _metrics(at) == k0, ds
        at = _set_view(at, "Business View")
        at = _set_view(at, "IT View")
        assert _metrics(at) == k0 and scores(at) == before


def test_t043_only_ai_assist_holds_network_code():
    pat = re.compile(r"^\s*(import|from)\s+(anthropic|httpx|requests|socket|urllib|http)\b", re.M)
    for p in [ROOT / "app" / "state.py", ROOT / "app" / "streamlit_app.py",
              *sorted((ROOT / "app" / "screens").glob("*.py"))]:
        assert not pat.search(p.read_text(encoding="utf-8")), p.name
    src = (ROOT / "app" / "ai_assist.py").read_text(encoding="utf-8")
    assert "import anthropic" in src and "max_retries=0" in src
    assert "anthropic" in (ROOT / "requirements.txt").read_text()


def test_t047_brief_may_repeat_a_sent_dispute_reason_but_not_add_threats():
    import app.ai_assist as A
    payload = {"note_signals": {"Dispute reason": "duplicate charge"}, "reasons": ["Paid late on 3 of last 4 invoices"]}
    ok = "Open issue: the customer disputes a duplicate charge on this invoice. Ask for details."
    assert A._check_phrases(A._strip_given_facts(ok, payload, "brief"), "brief")
    bad = ok + " A late charge will be added."
    assert not A._check_phrases(A._strip_given_facts(bad, payload, "brief"), "brief")


def test_t047_api_key_read_from_streamlit_secrets(monkeypatch):
    import app.ai_assist as A, streamlit as st
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    class Sec(dict):
        pass
    monkeypatch.setattr(st, "secrets", Sec(ANTHROPIC_API_KEY=" sk-test "), raising=False)
    import importlib.util
    spec = importlib.util.spec_from_file_location("ai_assist_fresh", str(ROOT / "app" / "ai_assist.py"))
    fresh = importlib.util.module_from_spec(spec); spec.loader.exec_module(fresh)
    assert fresh.get_api_key() == "sk-test"      # the real loader, not the autouse stub

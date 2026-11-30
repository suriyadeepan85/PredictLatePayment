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
    assert "Drafts: template" in [c.value for c in at.sidebar.caption]
    # no pages before the lock; the view toggle (12.1) is the only other radio
    assert [r.key for r in at.radio] == ["ds_choice", "view_choice"]
    assert at.radio(key="ds_choice").options == [C.DATASET_NAMES[k] for k in S.DATASET_KEYS]
    assert "press Lock" in texts(at)
    at = lock(at, "invoice_set")
    assert at.radio(key="page").options == S.PAGES == [
        "Start here", "Today's run", "Invoices", "Evidence and charts", "Trust and limits"]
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

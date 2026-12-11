"""QA T-041: independent checks of specs/app.md sections 12 (v0.6.1) and 13 on the real app/data.

Written by the QA Engineer (tasks/T-041.md). Every check drives the real app through Streamlit
AppTest on the committed app/data/, models/ and masked notes, or reads git, so it does not rely
on the builder's fake scorer or handoff claims. Findings are reported in reports/T-041_qa.md.
"""
from __future__ import annotations

import builtins
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import smtplib
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import state as S  # noqa: E402
from app.screens import actions as ACT  # noqa: E402
from app.screens import common as C  # noqa: E402

APP = str(ROOT / "app" / "streamlit_app.py")
REAL_DATA = ROOT / "app" / "data"
REAL_MODELS = ROOT / "models"
EVAL = ROOT / "reports" / "evaluation" / "metrics.json"
NOTES = ROOT / "data" / "synthetic" / "notes_masked.csv"
SPEC = (ROOT / "specs" / "app.md").read_text(encoding="utf-8")
BASE = "fecaac7"          # T-041 brief: git diff fecaac7..HEAD

HAVE_REAL = all(p.exists() for p in (
    REAL_DATA / "stage1_rows.parquet", REAL_DATA / "stage2_rows.parquet", EVAL, NOTES,
    REAL_MODELS / "stage1_logistic.joblib", REAL_MODELS / "model_a_logistic.joblib",
    REAL_MODELS / "model_b_logistic.joblib"))
real = pytest.mark.skipif(not HAVE_REAL, reason="real app/data, models or notes not present")

LABEL_WORDS = {"High risk", "Medium risk", "Low risk"}
IT_ACTIONS = {"chase", "review", "monitor"}
BIZ_ACTIONS = {"Contact early", "Check first", "Keep an eye on"}
OLD_LABEL_RE = re.compile(r"\bLikely late\b|\bLikely on time\b|(?<![a-z] )\bWatch\b")
MASKED = re.compile(r"^Customer \d{4}$")

PAGE_KINDS = ("markdown", "caption", "info", "warning", "error", "subheader", "header", "title",
              "text", "success")


# ---------------------------------------------------------------- spec text (source of truth)

def _spec_quote(after: str) -> str:
    """The first double-quoted sentence on the spec line that starts with ``after``."""
    for line in SPEC.splitlines():
        if line.strip().startswith(after):
            m = re.search(r'"([^"]+)"', line)
            if m:
                return m.group(1)
    raise AssertionError(f"spec line not found: {after}")


GOAL_BUSINESS = _spec_quote("- Business View:")
GOAL_IT_INVOICE = _spec_quote("- IT View, invoice set:")
GOAL_IT_IBM = _spec_quote("- IT View, IBM set:")
DOMAIN = _spec_quote("- Start here adds:")
XGB_NOTE_SPEC = re.search(r'"(Stage 1 XGBoost figures come from[^"]+)"', SPEC).group(1)


# ---------------------------------------------------------------- AppTest helpers

def _texts(at) -> str:
    parts: list[str] = []
    for kind in PAGE_KINDS:
        parts += [str(e.value) for e in getattr(at, kind)]
    parts += [f"{m.label} {m.value}" for m in at.metric]
    parts += [str(e.label) for e in at.expander]
    parts += [str(e.label) for e in at.button]
    parts += [str(e.label) for e in at.selectbox]
    parts += [str(e.value) for e in at.text_area]
    for d in at.dataframe:
        v = _frame(d)
        parts.append(" ".join(map(str, v.columns)))
        parts.append(v.to_csv(index=False))
    return "\n".join(parts)


def _frame(d) -> pd.DataFrame:
    v = d.value
    return v.data if hasattr(v, "data") else v


def _inside_expander(at, label: str) -> str:
    out: list[str] = []

    def walk(node, inside):
        kids = getattr(node, "children", None)
        here = inside or (getattr(node, "type", "") == "expander"
                          and getattr(node, "label", None) == label)
        if isinstance(kids, dict):
            for k in sorted(kids):
                walk(kids[k], here)
            return
        if here:
            out.append(str(getattr(node, "value", "")))
    walk(at.main, False)
    return "\n".join(out)


def _metrics(at) -> list[tuple[str, str]]:
    return [(str(m.value), str(m.label)) for m in at.metric]


def _frame_hash(df: pd.DataFrame | None) -> str:
    if df is None:
        return "none"
    cols = [c for c in ("invoice_id", "probability", "band", "action", "exposure", "label",
                        "probability_a", "band_a", "label_a", "action_a", "exposure_a")
            if c in df.columns]
    h = pd.util.hash_pandas_object(df[cols].astype(str), index=False).values
    return hashlib.sha256(h.tobytes()).hexdigest()


def _scores_hash(ss) -> str:
    """Hash of every stored score object (the run's scores; never the view's wording)."""
    def norm(x):
        if isinstance(x, pd.DataFrame):
            return _frame_hash(x) + str(x.shape) + hashlib.sha256(
                pd.util.hash_pandas_object(x.astype(str), index=False).values.tobytes()).hexdigest()
        if isinstance(x, dict):
            return {str(k): norm(v) for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))}
        if isinstance(x, (list, tuple)):
            return [norm(v) for v in x]
        return repr(x)
    keys = [k for k in ("stage1_scores", "ibm_scores") if k in ss]
    return hashlib.sha256(json.dumps({k: norm(ss[k]) for k in keys}, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _state_snapshot(at) -> dict:
    ss = at.session_state
    g = lambda k, d=None: ss[k] if k in ss else d  # noqa: E731
    return {
        "scores": _scores_hash(ss),
        "run_log": json.dumps(g("run_log", []), default=str, sort_keys=True),
        "dataset": g("dataset"), "today": str(g("today")),
        "cutoffs": json.dumps(g("cutoffs"), sort_keys=True),
        "cutoff_defaults": json.dumps(g("cutoff_defaults"), sort_keys=True),
        "drafts_used": g("drafts_used"),
        "current_draft": json.dumps(g("current_draft"), default=str, sort_keys=True),
        "draft_text": g("draft_text"),
        "selected_invoice": g("selected_invoice"),
        "score_view": g("score_view"),
        "actions": json.dumps(g("actions", {}), default=str, sort_keys=True),
        "page": g("page"),
    }


def _numbers_on_page(at) -> dict:
    """Numbers a reviewer sees: KPI values, and in every table every column whose values do not
    depend on wording (label and action words are compared separately)."""
    out = {"metrics": [str(m.value) for m in at.metric]}
    for i, d in enumerate(at.dataframe):
        f = _frame(d)
        keep = [c for c in f.columns if c not in ("Label", "Action", "Event", C.LABEL_A_COL,
                                                  C.ACTION_A_COL)
                and not str(c).startswith(("Label", "Action"))]
        out[f"table{i}"] = _unword(f[keep].astype(str).to_csv(index=False))
    return out


def _unword(text: str) -> str:
    """Map the view's words back to one form, so only numbers and data are compared."""
    for b in C.LABELS:
        text = text.replace(C.GLOSS[b], C.LABELS[b])
    for a, w in C.ACTION_WORDS[C.BUSINESS_VIEW].items():
        text = text.replace(w, C.ACTION_WORDS[C.IT_VIEW][a])
    return text


def frame_with(at, *cols) -> pd.DataFrame:
    """The one table on the page whose columns include ``cols`` (AppTest has no dataframe key)."""
    hits = [_frame(d) for d in at.dataframe if set(cols) <= set(map(str, _frame(d).columns))]
    assert len(hits) == 1, (cols, [list(_frame(d).columns) for d in at.dataframe])
    return hits[0]


WL_COLS = ("Invoice ID", "Customer", "Label", "Action", "Due date")
LOG_COLS = ("Time", "Event", "Detail", "Note")
OUT_COLS = ("Invoice ID", "Customer", "Time", "Subject")


@pytest.fixture(scope="module")
def env():
    if not HAVE_REAL:
        pytest.skip("real files not present")
    tmp = Path(tempfile.mkdtemp())
    e = {"APP_PASSWORD": "qa-t041", "APP_DATA_DIR": str(REAL_DATA), "MODEL_DIR": str(REAL_MODELS),
         "OUTREACH_LOG_PATH": str(tmp / "drafts.jsonl"), "EVALUATION_METRICS_PATH": str(EVAL)}
    old = {k: os.environ.get(k) for k in list(e) + ["NOTES_PATH"]}
    os.environ.update(e)
    os.environ.pop("NOTES_PATH", None)
    sys.modules.pop("src.model.predict", None)
    yield {"tmp": tmp, "log": tmp / "drafts.jsonl"}
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def fresh(ds: str | None, run: bool = True):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.text_input(key="pw_input").set_value("qa-t041")
    at.button(key="pw_enter").click().run()
    if ds is None:
        return at
    at.radio(key="ds_choice").set_value(ds)
    at.button(key="ds_lock").click().run()
    if run:
        at.radio(key="page").set_value("Today's run").run()
        at.button(key="run_btn").click().run()
        assert not at.exception, at.exception
    return at


def goto(at, page):
    at.radio(key="page").set_value(page).run()
    assert not at.exception, (page, at.exception)
    return at


def set_view(at, view):
    at.radio(key="view_choice").set_value(view).run()
    assert not at.exception, (view, at.exception)
    return at


def open_invoice(at, inv: str):
    goto(at, "Invoices")
    at.session_state["selected_invoice"] = str(inv)
    at.run()
    assert not at.exception
    return at


class SS:
    """A dict-like adapter over AppTest's session state for the app.state helpers."""
    def __init__(self, at):
        self.s = at.session_state

    def __contains__(self, k):
        return k in self.s

    def __getitem__(self, k):
        return self.s[k]

    def __setitem__(self, k, v):
        self.s[k] = v

    def get(self, k, d=None):
        return self.s[k] if k in self.s else d

    def setdefault(self, k, d):
        if k not in self.s:
            self.s[k] = d
        return self.s[k]


def table(at, ds):
    return C.current_table(at.session_state, _data())


_DATA = {}


def _data():
    if "d" not in _DATA:
        _DATA["d"] = C.load_app_data(str(REAL_DATA))
    return _DATA["d"]


def first_draftable(at, ds) -> list[str]:
    """High risk chase invoices that are not due on receipt (the draft panel offers a draft)."""
    df = table(at, ds)
    m = (df["band"] == "high") & (df["action"] == C.ACTION_CHASE)
    if "due_on_receipt" in df:
        m &= ~df["due_on_receipt"].astype(bool)
    return df.loc[m, "invoice_id"].astype(str).tolist()


def K(ds, name):
    """Draft panel keys: the IBM set's panel uses the s2_ prefix."""
    return ("s2_" if ds == "ibm_set" else "") + name


def draft_on(at, ds) -> str:
    """Open the first invoice that offers a draft button and press it; returns the invoice id."""
    for inv in first_draftable(at, ds)[:15]:
        open_invoice(at, inv)
        if [b for b in at.button if b.key == K(ds, "draft_btn") and not b.disabled]:
            at.button(key=K(ds, "draft_btn")).click().run()
            assert not at.exception
            return inv
    raise AssertionError("no draftable invoice found")


# ================================================================ 12.1 view toggle

@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_12_1_toggle_every_page_keeps_state_and_numbers(env, ds):
    """Each page, IT -> Business -> IT: stored scores, run log, cut-offs, date, drafts, Outbox,
    log, KPI values and every non-wording table cell stay identical."""
    at = fresh(ds)
    # put something in every bucket the toggle must not touch: a draft approved and sent,
    # a status, a second draft left open
    inv = draft_on(at, ds)
    at.button(key=K(ds, "draft_approve")).click().run()
    at.button(key="draft_send").click().run()
    at.button(key="fu_set").click().run()
    assert not at.exception
    inv2 = [i for i in first_draftable(at, ds) if i != inv]
    for cand in inv2:
        open_invoice(at, cand)
        if [b for b in at.button if b.key == K(ds, "draft_btn") and not b.disabled]:
            at.button(key=K(ds, "draft_btn")).click().run()
            inv2 = [cand]
            break
    base = None
    for page in S.PAGES:
        goto(at, page)
        if page == "Invoices":
            at.session_state["selected_invoice"] = inv2[0]
            at.run()
        snap_it, nums_it = _state_snapshot(at), _numbers_on_page(at)
        base = base or {k: v for k, v in snap_it.items() if k not in ("page", "draft_text")}
        set_view(at, C.BUSINESS_VIEW)
        snap_b, nums_b = _state_snapshot(at), _numbers_on_page(at)
        set_view(at, C.IT_VIEW)
        snap_back = _state_snapshot(at)
        for k in snap_it:
            assert snap_it[k] == snap_b[k] == snap_back[k], (ds, page, k)
        assert {k: v for k, v in snap_it.items() if k not in ("page", "draft_text")} == base, (ds, page)
        assert nums_it == nums_b, (ds, page)


@real
def test_12_1_ibm_score_switch_and_view_cross_product_keeps_numbers(env):
    at = fresh("ibm_set")
    for page in ("Today's run", "Invoices"):
        goto(at, page)
        key = "score_choice_run" if page == "Today's run" else "score_choice_inv"
        for choice in S.SCORE_VIEWS:
            at.radio(key=key).set_value(choice).run()
            snap, nums = _state_snapshot(at), _numbers_on_page(at)
            set_view(at, C.BUSINESS_VIEW)
            assert _numbers_on_page(at) == nums, (page, choice)
            snap_b = _state_snapshot(at)
            set_view(at, C.IT_VIEW)
            assert snap == snap_b, (page, choice)


@real
def test_12_1_it_view_shows_model_bundle_sha_and_cutoffs(env):
    man = json.loads((REAL_DATA / "manifest.json").read_text())
    for ds, keys in (("invoice_set", ["stage1_logistic"]),
                     ("ibm_set", ["model_a_logistic", "model_b_logistic"])):
        at = fresh(ds)
        inside = _inside_expander(at, C.TECH_DETAILS)
        for k in keys:
            assert man["bundles_sha256"][k][:12] in inside, (ds, k)
        cut = at.session_state["cutoffs"]
        assert f"medium {cut['medium']:.3f}, high {cut['high']:.3f}" in inside
        assert [s for s in at.slider if s.key in ("sl_medium", "sl_high")], ds
        set_view(at, C.BUSINESS_VIEW)
        assert not [s for s in at.slider if s.key in ("sl_medium", "sl_high")], ds
        assert not [e for e in at.expander if e.label == C.TECH_DETAILS], ds


@real
def test_12_1_bundle_sha_in_manifest_matches_the_model_files(env):
    man = json.loads((REAL_DATA / "manifest.json").read_text())
    for k, v in (man.get("bundles_sha256") or {}).items():
        p = REAL_MODELS / f"{k}.joblib"
        if p.exists():
            assert hashlib.sha256(p.read_bytes()).hexdigest() == v, k


# ================================================================ 12.2 labels

@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_12_2_labels_and_actions_in_tables_both_views(env, ds):
    at = fresh(ds)
    goto(at, "Invoices")
    for view, acts in ((C.IT_VIEW, IT_ACTIONS), (C.BUSINESS_VIEW, BIZ_ACTIONS)):
        set_view(at, view)
        f = frame_with(at, "Invoice ID", "Label", "Action")
        assert set(f["Label"]) <= LABEL_WORDS | {C.DUE_ON_RECEIPT}, (ds, view, set(f["Label"]))
        assert set(f["Action"]) <= acts, (ds, view, set(f["Action"]))
        assert "Action" in f.columns and "Label" in f.columns
        ms = at.multiselect(key="flt_label")
        assert set(ms.options) <= LABEL_WORDS | {C.DUE_ON_RECEIPT}
        assert set(at.multiselect(key="flt_action").options) == acts, (ds, view)


@real
def test_12_2_gloss_only_in_business_view_detail(env):
    at = fresh("invoice_set")
    df = table(at, "invoice_set")
    high = df[(df["band"] == "high") & (df["action"] == C.ACTION_REVIEW)
              & ~df["due_on_receipt"].astype(bool)]
    inv = str(high["invoice_id"].iloc[0])
    open_invoice(at, inv)
    t_it = _texts(at)
    assert "High risk · review" in re.sub(r"<[^>]+>", "", t_it)
    assert "(likely late)" not in t_it
    set_view(at, C.BUSINESS_VIEW)
    t_b = re.sub(r"<[^>]+>", "", _texts(at))
    assert "High risk (likely late)" in t_b
    assert "Check first" in t_b
    # table label stays the short label in Business View (gloss not merged into the band cell)
    assert set(frame_with(at, "Invoice ID", "Label", "Action")["Label"]) <= LABEL_WORDS | {C.DUE_ON_RECEIPT}


@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_12_2_old_label_words_gone_from_screens(env, ds):
    """No "Likely late", "Likely on time" or "Watch" as a label on any page, either view.
    Since the m1 fix (owner, Nov 30), chart text is checked too."""
    at = fresh(ds)
    hits = {}
    charts = json.loads((REAL_DATA / "charts" / "charts.json").read_text())
    chart_text = json.dumps(charts)
    for view in C.VIEWS:
        set_view(at, view)
        for page in S.PAGES:
            goto(at, page)
            t = _texts(at)
            for m in OLD_LABEL_RE.finditer(t):
                ctx = t[max(0, m.start() - 60): m.end() + 20]
                hits.setdefault(f"{view}:{page}", []).append(ctx)   # no exemption since the m1 fix
    assert hits == {}, hits


@real
def test_12_2_old_label_left_only_in_guarded_charts_json(env):
    """Finding m1 (reports/T-041_qa.md) fixed with owner approval (Nov 30, 9:11 pm): the
    invoice-set fairness chart text now says "flagged High risk"; no old label is left."""
    charts = json.loads((REAL_DATA / "charts" / "charts.json").read_text())
    texts = [c.get("business_meaning", "") for ds in charts.values() if isinstance(ds, list) for c in ds]
    assert not any("Likely late" in t for t in texts)
    hits = [c["file"] for c in charts["invoice_set"]
            if "flagged High risk" in c.get("business_meaning", "")]
    assert hits == ["invoice_set_fairness.png"], hits
    at = fresh("invoice_set", run=False)
    for view in C.VIEWS:
        set_view(at, view)
        goto(at, "Evidence and charts")
        assert "flagged Likely late" not in _texts(at), view
        assert "flagged High risk" in _texts(at), view


@real
def test_12_2_outreach_refusal_string_changed_only(env):
    diff = subprocess.run(["git", "diff", "-U0", f"{BASE}..HEAD", "--", "app/outreach.py"],
                          cwd=ROOT, capture_output=True, text=True, check=True).stdout
    changed = [ln for ln in diff.splitlines()
               if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    assert changed == [
        '-REASON_NOT_HIGH = "Reminders are offered only for high-band (Likely late) invoices"',
        '+REASON_NOT_HIGH = "Reminders are offered only for high-band (High risk) invoices"'], changed


# ================================================================ 12.3 IBM switch, run log

@real
def test_12_3_run_log_names_both_models_with_real_counts(env):
    at = fresh("ibm_set")
    log = at.session_state["run_log"]
    assert len(log) == 1
    models = log[-1]["models"]
    names = " ".join(m["name"] for m in models)
    assert "Model A" in names and "Model B" in names
    df = table(at, "ibm_set")
    by = {m["name"].split(" (")[0]: m for m in models}
    assert by["Model A"]["scored"] == len(df) == by["Model B"]["scored"]
    assert by["Model A"]["high"] == int((df["band_a"] == "high").sum())
    assert by["Model B"]["high"] == int((df["band"] == "high").sum())
    inside = _inside_expander(at, C.TECH_DETAILS)
    assert "Model A" in inside and "Model B" in inside
    assert f"{len(df):,} invoices scored" in inside


@real
def test_12_3_xgboost_note_invoice_set_it_view_inside_details_only(env):
    assert C.XGBOOST_NOTE.replace("`", "") == XGB_NOTE_SPEC.replace("`", "")
    at = fresh("invoice_set")
    assert XGB_NOTE_SPEC.replace("`", "") in _inside_expander(at, C.TECH_DETAILS).replace("`", "")
    for view in C.VIEWS:
        set_view(at, view)
        for page in S.PAGES:
            goto(at, page)
            t = _texts(at).replace("`", "")
            inside = _inside_expander(at, C.TECH_DETAILS)
            if view == C.BUSINESS_VIEW:
                assert "XGBoost figures come from" not in t, (view, page)
            elif "XGBoost figures come from" in t:
                assert "XGBoost figures come from" in inside, (view, page)
    at = fresh("ibm_set")
    for view in C.VIEWS:
        set_view(at, view)
        for page in S.PAGES:
            goto(at, page)
            assert "XGBoost figures come from" not in _texts(at), (view, page)


@real
def test_12_3_switch_shows_stored_scores_only(env):
    at = fresh("ibm_set")
    before = _scores_hash(at.session_state)
    goto(at, "Invoices")
    df = table(at, "ibm_set").copy()
    df.index = df["invoice_id"].astype(str)
    opts = at.radio(key="score_choice_inv").options
    assert list(opts) == list(S.SCORE_VIEWS)
    assert at.radio(key="score_choice_inv").value == S.SCORE_VIEWS[0]
    # default: today's label (Model B)
    f = frame_with(at, "Invoice ID", "Label", "Action")
    for _, r in f.head(40).iterrows():
        assert r["Label"] == df.loc[str(r["Invoice ID"]), "label"]
    # invoice-day: Model A's label and action
    at.radio(key="score_choice_inv").set_value(S.SCORE_VIEWS[1]).run()
    f = frame_with(at, "Invoice ID", "Label", "Action")
    for _, r in f.iterrows():
        row = df.loc[str(r["Invoice ID"])]
        assert r["Label"] == row["label_a"], r["Invoice ID"]
        assert r["Action"] == C.action_word(row["action_a"], C.IT_VIEW)
    assert at.session_state["score_view"] == S.SCORE_VIEWS[1]
    # Today's run shares the switch
    goto(at, "Today's run")
    assert at.radio(key="score_choice_run").value == S.SCORE_VIEWS[1]
    at.radio(key="score_choice_run").set_value(S.SCORE_VIEWS[2]).run()
    goto(at, "Invoices")
    f = frame_with(at, "Invoice ID", "Label", "Action")
    assert len(f.columns) > 8                       # both scores shown
    assert _scores_hash(at.session_state) == before
    assert len(at.session_state["run_log"]) == 1


@real
def test_12_3_invoice_set_has_no_score_switch(env):
    at = fresh("invoice_set")
    for page in ("Today's run", "Invoices"):
        goto(at, page)
        assert not [r for r in at.radio if r.key in ("score_choice_run", "score_choice_inv")]


# ================================================================ 12.4, 12.6 layout

@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_12_4_status_strip_notice_block_and_12_6_goal_line(env, ds):
    at = fresh(ds, run=False)
    for phase in ("before", "after"):
        if phase == "after":
            goto(at, "Today's run")
            at.button(key="run_btn").click().run()
        for view in C.VIEWS:
            set_view(at, view)
            for page in S.PAGES:
                goto(at, page)
                md = [str(m.value) for m in at.markdown]
                strips = [m for m in md if C.STRIP_MARK in m]
                assert len(strips) == 1, (ds, view, page)
                s = strips[0]
                assert C.SHOWING[ds] in s and f"View: {view}" in s
                assert ("Batch: not run" in s) == (phase == "before"), (ds, page, s)
                if phase == "after":
                    n = at.session_state["run_log"][-1]["scored"]
                    assert re.search(rf"Batch: run at \d\d:\d\d, {n:,} scored", s), s
                cur = "USD, CAD at 0.75" if ds == "invoice_set" else "currency not stated"
                assert f"Currency: {cur}" in s, s
                notices = [m for m in md if m.startswith(C.NOTICE_HEADING)]
                assert len(notices) <= 1, (ds, view, page, notices)
                goal = (GOAL_BUSINESS if view == C.BUSINESS_VIEW
                        else GOAL_IT_INVOICE if ds == "invoice_set" else GOAL_IT_IBM)
                caps = [str(c.value) for c in at.caption]
                assert goal in caps, (ds, view, page)
                others = {GOAL_BUSINESS, GOAL_IT_INVOICE, GOAL_IT_IBM} - {goal}
                assert not others & set(caps), (ds, view, page)
                if page == "Start here":
                    assert DOMAIN in _texts(at), (ds, view)
                if phase == "before" and page in ("Today's run", "Invoices", "Actions"):
                    assert notices and C.NOT_SCORED in notices[0], (ds, view, page)


@real
def test_12_4_status_strip_absent_before_lock(env):
    at = fresh(None)
    assert not [m for m in at.markdown if C.STRIP_MARK in str(m.value)]


# ================================================================ 13 Actions

def _no_network(monkeypatch, opened: list):
    def boom(*a, **k):
        raise AssertionError(f"network or mail call: {a[:1]}")
    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(smtplib.SMTP, "__init__", boom)
    monkeypatch.setattr(smtplib.SMTP_SSL, "__init__", boom)
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    real_open = builtins.open

    def spy(file, mode="r", *a, **k):
        if any(c in str(mode) for c in "wax+"):
            opened.append(str(file))
        return real_open(file, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", spy)


@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_13_send_only_after_approval_rejected_never_sent_status_logged(env, ds, monkeypatch):
    at = fresh(ds)
    opened: list[str] = []
    _no_network(monkeypatch, opened)
    inv = draft_on(at, ds)
    # created, not approved: no Send button, the state helper refuses
    assert not [b for b in at.button if b.key == "draft_send"], ds
    did = at.session_state["current_draft"]["draft_id"]
    with pytest.raises(S.ActionError):
        S.send_simulated(SS(at), ds, did)
    at.button(key=K(ds, "draft_approve")).click().run()
    assert not at.exception
    assert [b for b in at.button if b.key == "draft_send"], ds
    goto(at, "Actions")
    assert ACT.EMPTY_OUTBOX in _texts(at)
    open_invoice(at, inv)
    at.button(key="draft_send").click().run()
    assert not [b for b in at.button if b.key == "draft_send"]      # sent once only
    acts = at.session_state["actions"][ds]
    assert len(acts["outbox"]) == 1 and acts["outbox"][0]["invoice_id"] == inv
    # reject a second draft: never sendable
    inv2 = None
    for i in first_draftable(at, ds):
        if i == inv:
            continue
        open_invoice(at, i)
        if [b for b in at.button if b.key == K(ds, "draft_btn") and not b.disabled]:
            inv2 = i
            break
    assert inv2 is not None
    at.button(key=K(ds, "draft_btn")).click().run()
    did2 = at.session_state["current_draft"]["draft_id"]
    at.button(key=K(ds, "draft_discard")).click().run()
    assert not [b for b in at.button if b.key == "draft_send"]
    with pytest.raises(S.ActionError):
        S.send_simulated(SS(at), ds, did2)
    with pytest.raises(S.ActionError):
        S.approve_draft(SS(at), ds, did2, "Subject: x\nhello", ())
    assert at.session_state["actions"][ds]["drafts"][did2]["text"] == ""
    # status
    at.selectbox(key="fu_status").set_value("Promised to pay")
    at.text_input(key="fu_note").set_value("Customer 0001 promised Friday")
    at.button(key="fu_set").click().run()
    assert not at.exception
    goto(at, "Actions")
    log = frame_with(at, *LOG_COLS)
    assert list(log["Event"]) == ["status_set", "draft_rejected", "draft_created",
                                  "sent_simulated", "draft_approved", "draft_created"], list(log["Event"])
    assert "Promised to pay" in log["Detail"].iloc[0]
    out = frame_with(at, *OUT_COLS)
    assert list(out["Invoice ID"]) == [inv]
    assert ACT.OUTBOX_BANNER in [str(w.value) for w in at.warning]
    # nothing written except the approved draft log file (spec 3.7, D-162)
    assert set(opened) <= {str(env["log"])}, opened
    assert inv2 != inv


@real
@pytest.mark.parametrize("ds", S.DATASET_KEYS)
def test_13_worklist_rules_on_real_data(env, ds):
    at = fresh(ds)
    goto(at, "Actions")
    wl = frame_with(at, *WL_COLS)
    df = table(at, ds)
    expected = df[df["label"] == C.LABELS["high"]]
    assert len(wl) == len(expected), (len(wl), len(expected))
    assert set(wl["Label"]) == {"High risk"}
    assert set(wl["Customer"].map(lambda c: bool(MASKED.match(str(c))))) == {True}
    due = pd.to_datetime(wl["Due date"])
    assert due.is_monotonic_increasing
    # due-on-receipt invoices stay off (D-162)
    if "due_on_receipt" in df:
        dor = set(df.loc[df["due_on_receipt"].astype(bool), "invoice_id"].astype(str))
        assert not dor & set(wl["Invoice ID"])
    assert list(wl.columns)[:5] == ["Invoice ID", "Customer", "Label", "Action", "Due date"]
    # a status removes the invoice from the worklist
    first = wl["Invoice ID"].iloc[0]
    S.set_status(SS(at), ds, first, wl["Customer"].iloc[0], "Contacted",
                 at.session_state["today"])
    at.run()
    wl2 = frame_with(at, *WL_COLS)
    assert first not in set(wl2["Invoice ID"]) and len(wl2) == len(wl) - 1


@real
def test_13_csv_masked_only_and_no_draft_body(env):
    ds = "invoice_set"
    at = fresh(ds)
    inv = draft_on(at, ds)
    body = at.session_state["draft_text"]
    at.button(key=K(ds, "draft_approve")).click().run()
    at.button(key="draft_send").click().run()
    at.button(key="fu_set").click().run()
    goto(at, "Actions")
    data = S.log_csv(SS(at), "invoice_set")
    rows = list(csv.DictReader(io.StringIO(data)))
    assert rows and all(MASKED.match(r["customer"]) for r in rows)
    assert list(rows[0].keys()) == list(S.LOG_COLUMNS)
    body_lines = [ln for ln in body.splitlines() if len(ln) > 40]
    assert body_lines and not any(ln in data for ln in body_lines)
    keys = set(pd.read_parquet(REAL_DATA / "stage1_rows.parquet").get("customer_key", pd.Series(dtype=str)).astype(str))
    assert not any(k in data for k in list(keys)[:2000] if len(k) >= 6)
    assert inv in data


@real
def test_13_names_refused_in_note_and_edited_draft(env):
    ds = "ibm_set"
    at = fresh(ds)
    terms = at.session_state["_name_terms"]
    assert terms, "no name terms loaded from the app data"
    inv = draft_on(at, "ibm_set")
    cust = at.session_state["current_draft"]["customer"]
    at.text_area(key="draft_text").set_value(at.session_state["draft_text"] + "\nAcme Trading Ltd")
    at.button(key=K(ds, "draft_approve")).click().run()
    assert at.session_state["current_draft"] is not None          # still open, not approved
    assert not [b for b in at.button if b.key == "draft_send"]
    n_log = len(at.session_state["actions"]["ibm_set"]["log"])
    at.text_input(key="fu_note").set_value(f"called {terms[0]}")
    at.button(key="fu_set").click().run()
    assert S.status_of(SS(at), "ibm_set", inv) is None
    assert len(at.session_state["actions"]["ibm_set"]["log"]) == n_log
    assert terms[0] not in _texts(at)
    with pytest.raises(S.ActionError):
        S.log_event(SS(at), "ibm_set", "status_set", inv, "Real Name Inc")
    assert MASKED.match(cust)


@real
def test_13_switch_dataset_and_view_keep_outbox_and_log(env):
    ds = "invoice_set"
    at = fresh(ds)
    draft_on(at, ds)
    at.button(key=K(ds, "draft_approve")).click().run()
    at.button(key="draft_send").click().run()
    goto(at, "Actions")
    before = json.dumps(at.session_state["actions"], default=str, sort_keys=True)
    set_view(at, C.BUSINESS_VIEW)
    words = list(frame_with(at, *LOG_COLS)["Event"])
    assert words == ["Sent (simulated)", "Draft approved", "Draft created"], words
    set_view(at, C.IT_VIEW)
    assert json.dumps(at.session_state["actions"], default=str, sort_keys=True) == before
    at.button(key="ds_switch").click().run()
    goto(at, "Actions")
    assert ACT.EMPTY_OUTBOX in _texts(at)      # the other dataset's actions are not shown (11.1)


@real
def test_13_actions_page_order_and_banners(env):
    assert S.PAGES == ["Start here", "Today's run", "Invoices", "Actions", "Evidence and charts",
                       "Trust and limits"]
    at = fresh("invoice_set")
    goto(at, "Actions")
    t = _texts(at)
    assert "Simulated: nothing is sent to customers" in t
    assert ACT.DOWNLOAD_LABEL == "Download action log (CSV)"
    assert [e for e in at.get("download_button")]


def test_13_source_has_no_network_or_mail_calls():
    pat = re.compile(r"\b(import\s+(socket|smtplib|requests|urllib|http|boto3|httpx)|"
                     r"from\s+(socket|smtplib|requests|urllib|http|boto3|httpx)\b|urlopen|"
                     r"sendmail|send_message|webbrowser)")
    bad = {}
    for p in [ROOT / "app" / "state.py", ROOT / "app" / "streamlit_app.py",
              *sorted((ROOT / "app" / "screens").glob("*.py"))]:
        hits = pat.findall(p.read_text(encoding="utf-8"))
        if hits:
            bad[p.name] = hits
    assert bad == {}, bad


# ================================================================ guarded files

GUARDED = ["src/model/predict.py", "app/precompute.py", "app/data", "models"]


def test_guarded_files_unchanged_since_base():
    out = subprocess.run(["git", "diff", "--name-only", f"{BASE}..HEAD", "--", *GUARDED],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert out == [], out
    # and the working tree matches HEAD for them (nothing uncommitted either)
    wt = subprocess.run(["git", "status", "--porcelain", "--", *GUARDED, "app/outreach.py"],
                        cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert wt == "", wt


# ================================================================ numbers against the base commit

_PROBE = r'''
import hashlib, json, os, sys
root = sys.argv[1]
sys.path.insert(0, root)
from streamlit.testing.v1 import AppTest
import pandas as pd
out = {}
for ds in ("invoice_set", "ibm_set"):
    at = AppTest.from_file(os.path.join(root, "app", "streamlit_app.py"), default_timeout=300)
    at.run()
    at.text_input(key="pw_input").set_value(os.environ["APP_PASSWORD"])
    at.button(key="pw_enter").click().run()
    at.radio(key="ds_choice").set_value(ds)
    at.button(key="ds_lock").click().run()
    at.radio(key="page").set_value("Today's run").run()
    at.button(key="run_btn").click().run()
    from app.screens import common as C
    df = C.current_table(at.session_state, C.load_app_data(os.environ["APP_DATA_DIR"]))
    cols = [c for c in ("invoice_id", "probability", "band", "action", "exposure",
                        "probability_a", "band_a") if c in df.columns]
    h = hashlib.sha256(df[cols].astype(str).to_csv(index=False).encode()).hexdigest()
    log = at.session_state["run_log"][-1]
    out[ds] = {"frame": h, "cols": cols, "n": len(df),
               "metrics": [str(m.value) for m in at.metric],
               "scored": log["scored"], "high": log["likely_late"],
               "cutoffs": dict(at.session_state["cutoffs"])}
print("QAJSON" + json.dumps(out, sort_keys=True))
'''


def _probe(root: Path, tmp: Path) -> dict:
    script = tmp / "probe.py"
    script.write_text(_PROBE)
    r = subprocess.run([sys.executable, str(script), str(root)], capture_output=True, text=True,
                       env={**os.environ}, cwd=str(tmp), timeout=900)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("QAJSON")]
    assert line, r.stderr[-3000:]
    return json.loads(line[0][6:])


@real
def test_scored_numbers_identical_to_base_commit(env):
    """Run the base commit (before T-039) and HEAD on the same real data in separate processes:
    every probability, band, action, exposure, KPI value, run-log count and cut-off is equal."""
    tmp = Path(tempfile.mkdtemp())
    wt = tmp / "base"
    subprocess.run(["git", "worktree", "add", "--detach", str(wt), BASE], cwd=ROOT, check=True,
                   capture_output=True)
    try:
        (wt / "data" / "synthetic").mkdir(parents=True, exist_ok=True)
        if not (wt / "data" / "synthetic" / "notes_masked.csv").exists():
            (wt / "data" / "synthetic" / "notes_masked.csv").write_bytes(NOTES.read_bytes())
        base = _probe(wt, tmp)
        head = _probe(ROOT, tmp)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT,
                       capture_output=True)
    assert base == head, (base, head)

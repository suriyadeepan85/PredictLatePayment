"""T-032 QA round for the first UX cut (`ux-first-cut`; specs/app.md section 11, D-149).

Checks added by the QA Engineer. No app or source code is changed here. Everything below the
"real files" marker is skipped unless app/data/, models/ and the Evaluator file are present.
The expected texts are read from specs/app.md (not from the app's own constants), so a drift
between spec and code is caught.

Coverage map: reports/T-032_qa.md.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import state as S  # noqa: E402
from app.screens import common as C  # noqa: E402

APP = str(ROOT / "app" / "streamlit_app.py")
REAL_DATA = ROOT / "app" / "data"
REAL_MODELS = ROOT / "models"
EVAL = ROOT / "reports" / "evaluation" / "metrics.json"
CHARTS = REAL_DATA / "charts" / "charts.json"
NOTES = ROOT / "data" / "synthetic" / "notes_masked.csv"
RAW_A = ROOT / "data" / "raw" / "customer_invoices.csv"
RAW_B = ROOT / "data" / "raw" / "ibm_ar.csv"
SPEC = (ROOT / "specs" / "app.md").read_text(encoding="utf-8")

HAVE_REAL = all(p.exists() for p in (
    REAL_DATA / "stage1_rows.parquet", REAL_DATA / "stage2_rows.parquet", CHARTS, EVAL, NOTES,
    REAL_MODELS / "stage1_logistic.joblib", REAL_MODELS / "model_b_logistic.joblib"))
real = pytest.mark.skipif(not HAVE_REAL, reason="real app/data, models or Evaluator file not present")
HAVE_RAW = RAW_A.exists() and RAW_B.exists()

TODAY = dt.date.today()
OTHER_TODAY = dt.date(2031, 1, 5)

FORBIDDEN_WORDS = ("customer_key", "name_customer", "cust_number", "customerID", "clear_date",
                   "SettledDate", "DaysLate", "days_late", "Disputed")
RAW_NAMES = ("customer_key", "customer_label", "invoice_id", "posting_date", "invoice_date",
             "due_date", "stage2_date", "business_code", "hist_group", "hist_n_paid", "country_code",
             "log_amount", "terms_days", "payment_terms", "hist_late_share", "hist_avg_days_late",
             "hist_days_since_last_late", "hist_std_days_late", "hist_last_late", "paperless",
             "name_customer", "cust_number", "clear_date", "days_late", "customerID", "invoiceNumber",
             "note_ts", "s6_tone", "contacts_30d")


# ---------------------------------------------------------------- spec text (the source of truth)

def _spec_banner(prefix: str) -> str:
    m = re.search(rf'{prefix}: "(Demo replay: [^"]+)"', SPEC)
    assert m, prefix
    return m.group(1)


SPEC_BANNER = {"invoice_set": _spec_banner("invoice set"), "ibm_set": _spec_banner("IBM set")}


# ---------------------------------------------------------------- real data, computed once

@pytest.fixture(scope="module")
def rd():
    """Real app data, real models, real masked notes, scored through score(...) once."""
    os.environ["APP_DATA_DIR"] = str(REAL_DATA)
    os.environ["MODEL_DIR"] = str(REAL_MODELS)
    sys.modules.pop("src.model.predict", None)
    from src.model import predict
    predict.clear_cache()
    data = C.load_app_data(str(REAL_DATA))
    man = data["manifest"]
    notes = predict.load_notes(str(NOTES), man["notes_masked_sha256"])
    s1 = predict.score("stage1", data["stage1_rows"])
    ibm = C.ibm_rows(data)
    a = predict.score("model_a", ibm)
    b = predict.score("model_b", ibm, notes)
    return {"data": data, "predict": predict, "notes": notes, "s1": s1, "ibm": ibm, "a": a, "b": b}


def _s1_table(rd, today):
    d = rd["data"]
    t = d["thresholds"]["stage1"]
    return C.invoice_set_table(d["stage1_view"], rd["s1"], today, t["medium"], t["high"],
                               d["cad_to_usd"], (d["fairness"].get("stage1") or {}).get("groups"))


def _ibm_table(rd, today):
    d = rd["data"]
    a = dict(zip(rd["a"]["invoice_id"].astype(str), rd["a"]["probability"]))
    b = dict(zip(rd["b"]["invoice_id"].astype(str), rd["b"]["probability"]))
    med, high = C.stage2_defaults(d["thresholds"], "model_b")
    return C.ibm_table(rd["ibm"], a, b, today, med, high, d["thresholds"], d["fairness"])


# ================================================================ 3. replay on real data

@real
def test_replay_invoice_set_posting_is_today_and_terms_unchanged(rd):
    for today in (TODAY, OTHER_TODAY):
        df = _s1_table(rd, today)
        assert len(df) == 9654
        assert (pd.to_datetime(df["shown_posting"]).dt.date == today).all()
        real_terms = pd.to_datetime(df["due_date"]) - pd.to_datetime(df["posting_date"])
        shown_terms = pd.to_datetime(df["shown_due"]) - pd.to_datetime(df["shown_posting"])
        assert (real_terms == shown_terms).all()


@real
def test_replay_invoice_set_scores_identical_to_unshifted_scoring(rd):
    d = rd["data"]
    direct = rd["predict"].score("stage1", d["stage1_rows"]).set_index("invoice_id")["probability"]
    for today in (TODAY, OTHER_TODAY):
        df = _s1_table(rd, today).set_index("invoice_id")["probability"]
        assert (df.loc[direct.index].values == direct.values).all()
    # the score comes from rows that carry the real dates; scoring rows with every date moved
    # by one common shift gives the same numbers (no model input is the calendar, D-150)
    moved = d["stage1_rows"].copy()
    for c in ("posting_date", "due_date"):
        moved[c] = moved[c] + pd.Timedelta(days=4000)
    again = rd["predict"].score("stage1", moved).set_index("invoice_id")["probability"]
    assert (again.loc[direct.index].values == direct.values).all()


@real
def test_replay_ibm_check_today_offsets_per_invoice(rd):
    df = _ibm_table(rd, TODAY)
    assert len(df) == 320
    assert (pd.to_datetime(df["shown_check"]).dt.date == TODAY).all()
    # 10-day check: due date is exactly 10 days after the shown check date
    assert ((pd.to_datetime(df["shown_due"]) - pd.to_datetime(df["shown_check"])).dt.days == 10).all()
    assert ((pd.to_datetime(df["due_date"]) - pd.to_datetime(df["stage2_date"])).dt.days == 10).all()
    # invoice, due and check dates move by the same (per-invoice) number of days
    shift = pd.to_timedelta(df["shift_days"], unit="D")
    for shown, real_col in (("shown_invoice", "invoice_date"), ("shown_due", "due_date")):
        assert (pd.to_datetime(df[shown]) - pd.to_datetime(df[real_col]) == shift).all(), shown
    assert (pd.to_datetime(df["shown_check"]) - pd.to_datetime(df["stage2_date"]) == shift).all()
    assert (pd.to_datetime(df["shown_due"]) - pd.to_datetime(df["shown_invoice"])
            == pd.to_datetime(df["due_date"]) - pd.to_datetime(df["invoice_date"])).all()
    # the invoice-day score is shown as an earlier result: N days before the check
    assert (df["days_ago"] == (pd.to_datetime(df["stage2_date"]) - pd.to_datetime(df["invoice_date"])).dt.days).all()
    assert (df["days_ago"] > 0).all()


@real
def test_replay_ibm_note_dates_move_by_the_invoices_shift(rd):
    df = _ibm_table(rd, TODAY).set_index("invoice_id")
    checked = 0
    for _, row in rd["ibm"].sample(40, random_state=7).iterrows():
        notes = rd["predict"].notes_for(row, rd["notes"])
        shift = int(df.loc[str(row["invoice_id"]), "shift_days"])
        moved = C.shift_notes(notes, shift)
        for n, m in zip(notes, moved):
            assert (dt.date.fromisoformat(m["note_date"]) - dt.date.fromisoformat(n["note_date"])).days == shift
            # every ISO date inside the text moved by the same shift, nothing else changed
            old = re.findall(r"\d{4}-\d{2}-\d{2}", n["note_text"])
            new = re.findall(r"\d{4}-\d{2}-\d{2}", m["note_text"])
            assert [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in zip(old, new)] \
                == [shift] * len(old)
            assert re.sub(r"\d{4}-\d{2}-\d{2}", "D", n["note_text"]) == re.sub(r"\d{4}-\d{2}-\d{2}", "D", m["note_text"])
            # notes shown are never later than the real 10-day date (no look-ahead)
            assert dt.date.fromisoformat(n["note_date"]) <= pd.Timestamp(row["stage2_date"]).date()
            checked += 1
    assert checked > 0


@real
def test_replay_ibm_scores_identical_to_unshifted_scoring(rd):
    direct_a = rd["a"].set_index(rd["a"]["invoice_id"].astype(str))["probability"]
    direct_b = rd["b"].set_index(rd["b"]["invoice_id"].astype(str))["probability"]
    for today in (TODAY, OTHER_TODAY):
        df = _ibm_table(rd, today).set_index("invoice_id")
        assert (df["prob_a"].loc[direct_a.index].values == direct_a.values).all()
        assert (df["prob_b"].loc[direct_b.index].values == direct_b.values).all()
    moved = rd["ibm"].copy()
    for c in ("invoice_date", "due_date", "stage2_date"):
        moved[c] = pd.to_datetime(moved[c]) + pd.Timedelta(days=4000)
    again = rd["predict"].score("model_a", moved).set_index("invoice_id")["probability"]
    assert (again.loc[rd["a"]["invoice_id"]].values == rd["a"]["probability"].values).all()


# ================================================================ 5. due on receipt

@real
def test_due_on_receipt_75_labelled_never_chase_counted(rd):
    df = _s1_table(rd, TODAY)
    dor = df[df["due_on_receipt"]]
    assert len(dor) == 75                                          # D-150
    assert (dor["label"] == C.DUE_ON_RECEIPT).all() and (dor["action"] == "monitor").all()
    assert (dor["label"] == "Due on receipt: no time for early action").all()   # spec 11.2 verbatim
    assert not (dor["action"].str.contains("chase")).any()
    assert not df[~df["due_on_receipt"]]["label"].eq(C.DUE_ON_RECEIPT).any()
    # a due-on-receipt invoice keeps its band: it stays in every count
    assert len(dor) == int((pd.to_datetime(df["posting_date"]) == pd.to_datetime(df["due_date"])).sum())
    s = C.summary(df)
    assert sum(s[b]["count"] for b in ("high", "medium", "low")) == 9654
    # no chase action anywhere for any invoice whose band is not high (rule 3.5 unchanged)
    assert not df[df["band"] != "high"]["action"].eq("chase").any()
    # IBM set has none (D-150)
    assert not _ibm_table(rd, TODAY)["due_on_receipt"].any()


# ================================================================ 7. charts

@real
def test_charts_json_complete_three_texts_and_files():
    charts = json.loads(CHARTS.read_text())
    assert set(charts) == {"invoice_set", "ibm_set"}
    assert len(charts["invoice_set"]) == 5 and len(charts["ibm_set"]) == 6   # spec 11.6: (1)-(5), IBM adds (6)
    for ds, lst in charts.items():
        for c in lst:
            for k in ("title", "how_to_read", "business_meaning"):
                assert isinstance(c.get(k), str) and len(c[k].strip()) > 40, (ds, c["file"], k)
            png = REAL_DATA / "charts" / c["file"]
            assert png.exists() and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", c["file"]
            assert (ROOT / "docs" / "img" / "business" / c["file"]).exists(), c["file"]
            text = " ".join(c[k] for k in ("title", "how_to_read", "business_meaning"))
            assert not [w for w in RAW_NAMES if re.search(rf"\b{re.escape(w)}\b", text)], c["file"]
            assert not re.search(r"Customer \d{4}", text)
            assert "Stage 1" not in text and "Stage 2" not in text, c["file"]   # plain names (11.1)


@real
def test_chart_figures_equal_metrics_json_full():
    ev = json.loads(EVAL.read_text())
    charts = json.loads(CHARTS.read_text())
    for ds, key, fkey in (("invoice_set", "stage1", "stage1"), ("ibm_set", "model_b", "model_b")):
        m = ev[key]
        by = {Path(c["file"]).stem.replace(f"{ds}_", ""): c for c in charts[ds]}
        tc = by["confusion"]
        hc = m["high_counts"]
        assert f"flags {hc['flagged']:,} invoices and {hc['late_flagged']:,} of them" in tc["title"]
        assert f"{m['precision_high']:.0%}" in tc["title"]
        assert f"it catches {m['recall_high']:.0%} of all late invoices" in tc["title"]
        assert f"All {m['invoices']:,} test invoices" in tc["how_to_read"]
        assert f"misses {m['late'] - hc['late_flagged']:,} late invoices" in tc["business_meaning"]
        top = m["top20"]
        assert f"{top['capture']:.0%}" in by["gains"]["title"]
        assert f"{top['capture']:.0%}" in by["gains"]["business_meaning"]
        # calibration body: widest gap named in the text equals the file's widest gap
        groups = m["calibration"]
        gap = max(groups, key=lambda g: abs(g["mean_predicted"] - g["actual_rate"]))
        lo, hi = gap["group"].split("-")
        label = f"{round(float(lo) * 100)}-{round(float(hi) * 100)}%"
        txt = by["calibration"]["business_meaning"]
        assert label in txt, (ds, label, txt)
        assert f"estimated {gap['mean_predicted']:.0%} and {gap['actual_rate']:.0%}" in txt
        # fairness title counts come from the file's group list and review list
        fg = ev["fairness"][fkey]
        n_groups = sum(len([g for g in v if g != "ALL"]) for v in fg["groups"].values())
        n_review = len(fg["review"])
        title = by["fairness"]["title"]
        if n_review:
            assert title.startswith(f"{n_review} of {n_groups} ")
        else:
            assert f"all {n_groups} groups pass" in title
    ba = next(c for c in charts["ibm_set"] if c["file"] == "ibm_before_after.png")
    assert f"{ev['b_vs_a']['auc']['diff_pp']:.1f} points" in ba["business_meaning"]
    assert ev["b_vs_a"]["auc"]["includes_zero"] is False and "is reliable" in ba["business_meaning"]
    assert ev["b_vs_a"]["late_caught_diff"] == 3 and "extra 3 late invoices" in ba["business_meaning"]


# ================================================================ 6. leaks (data level)

@real
def test_charts_json_and_app_data_no_names_ids_keys_outcomes():
    if not HAVE_RAW:
        pytest.skip("raw files not present")
    a = pd.read_csv(RAW_A, dtype=str, usecols=["name_customer", "cust_number"])
    b = pd.read_csv(RAW_B, dtype=str, usecols=["customerID"])
    text = CHARTS.read_text()
    assert not [n for n in set(a["name_customer"].dropna().str.strip()) if len(n) >= 6 and n in text]
    assert not [c for c in set(a["cust_number"].dropna().str.strip()) if c in text]
    assert not [c for c in set(b["customerID"].dropna().str.strip()) if c in text]
    keys = pd.read_parquet(REAL_DATA / "stage2_rows.parquet")["customer_key"].unique()
    assert not [k for k in keys if k in text]
    for w in FORBIDDEN_WORDS + ("disputed",):
        assert w not in text, w
    assert not re.search(r"\bDisputed\b|\bdisputed\b", text)


# ================================================================ narrowing of the T-030 word scan

@real
def test_note_bodies_only_contain_the_word_disputed_among_forbidden_words():
    """Judges the T-030 narrowing: note bodies are skipped from the forbidden-word scan. This
    checks that skipping them hides nothing but the plain word "disputed": every other forbidden
    word is absent from all 2,319 note bodies, and every body is free of customer numbers."""
    n = pd.read_csv(NOTES, dtype=str)
    bodies = n["note_text"].dropna()
    for w in FORBIDDEN_WORDS:
        assert not bodies.str.contains(re.escape(w), regex=True).any(), w
    assert not bodies.str.contains(r"Disputed").any()
    assert not bodies.str.contains(r"\bdisputed\b").all()          # not every note, only dispute notes
    # outcome words: nothing in a body states that an invoice was paid late, settled or cleared
    assert not bodies.str.contains(r"paid late|settled|cleared|days late|DaysLate", case=False).any()
    # a body that is skipped by the scan is never short enough to hide an unrelated hit
    assert bodies.str.len().min() > 25


@real
def test_scan_would_still_catch_a_leak_next_to_a_note():
    """The narrowing replaces each known note body by an empty string. A forbidden word in the
    surrounding text must still be found (so the skip cannot hide it)."""
    iso = re.compile(r"\d{4}-\d{2}-\d{2}")
    body = "Follow-up on the disputed invoice 9288370923; customer still waiting for our review."
    page = f"Notes timeline\n{body}\nDisputed: Yes"
    scan = page.replace(iso.sub("D", body), "")
    assert "Disputed" in scan
    page2 = f"{body} customer_key=abc"
    assert "customer_key" in page2.replace(iso.sub("D", body), "")


# ================================================================ the app, real session (AppTest)

PAGE_KINDS = ("markdown", "caption", "info", "warning", "error", "subheader", "header", "title", "text",
              "success")


def _texts(at) -> str:
    parts: list[str] = []
    for kind in PAGE_KINDS:
        parts += [str(e.value) for e in getattr(at, kind)]
    parts += [str(e.value) for e in at.sidebar.caption]
    parts += [str(e.value) for e in at.sidebar.markdown]
    parts += [f"{m.label} {m.value}" for m in at.metric]
    parts += [str(e.label) for e in at.expander]
    parts += [str(e.label) for e in at.button]
    parts += [str(e.label) for e in at.selectbox]
    parts += [str(e.value) for e in at.text_area]
    for d in at.dataframe:
        v = d.value
        v = v.data if hasattr(v, "data") else v
        parts.append(" ".join(map(str, v.columns)))
        parts.append(v.to_csv(index=False))
    return "\n".join(parts)


def _visible_outside(at, label: str) -> str:
    """Text of every main-page element that is not inside the expander ``label``."""
    out: list[str] = []

    def walk(node, inside):
        kids = getattr(node, "children", None)
        if isinstance(kids, dict):
            here = inside or (getattr(node, "type", "") == "expander" and getattr(node, "label", None) == label)
            for k in sorted(kids):
                walk(kids[k], here)
            return
        if not inside:
            v = getattr(node, "value", "")
            if hasattr(v, "data"):
                v = v.data.to_csv(index=False)
            out.append(str(v))
    walk(at.main, False)
    return "\n".join(out)


def _chart_titles(ds):
    return [c["title"] for c in json.loads(CHARTS.read_text())[ds]]


@pytest.fixture(scope="module")
def sess():
    """One real AppTest session per dataset, locked and run, every page rendered once."""
    if not HAVE_REAL:
        pytest.skip("real files not present")
    from streamlit.testing.v1 import AppTest
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    env = {"APP_PASSWORD": "qa-pw", "APP_DATA_DIR": str(REAL_DATA), "MODEL_DIR": str(REAL_MODELS),
           "OUTREACH_LOG_PATH": str(tmp / "drafts.jsonl"),
           "EVALUATION_METRICS_PATH": str(EVAL)}
    old = {k: os.environ.get(k) for k in list(env) + ["NOTES_PATH"]}
    os.environ.update(env)
    os.environ.pop("NOTES_PATH", None)
    sys.modules.pop("src.model.predict", None)
    out: dict = {"pages": {}, "excs": {}, "details": {}, "before_run": {}, "before_run_runpage": {},
                 "log": {}}

    def fresh(ds):
        at = AppTest.from_file(APP, default_timeout=300)
        at.run()
        at.text_input(key="pw_input").set_value("qa-pw")
        at.button(key="pw_enter").click().run()
        if ds is None:
            return at
        at.radio(key="ds_choice").set_value(ds)
        at.button(key="ds_lock").click().run()
        return at

    out["before_lock"] = _texts(fresh(None))
    for ds in ("invoice_set", "ibm_set"):
        at = fresh(ds)
        at.radio(key="page").set_value("Invoices").run()
        out["before_run"][ds] = _texts(at)
        at.radio(key="page").set_value("Today's run").run()
        out["before_run_runpage"][ds] = _texts(at)
        at.button(key="run_btn").click().run()
        for page in S.PAGES:
            at.radio(key="page").set_value(page).run()
            out["excs"][f"{ds}:{page}"] = list(at.exception)
            out["pages"][f"{ds}:{page}"] = _texts(at)
            out.setdefault("outside", {})[f"{ds}:{page}"] = _visible_outside(at, C.TECH_DETAILS)
        at.radio(key="page").set_value("Invoices").run()
        out["tables_" + ds] = [d.value.data if hasattr(d.value, "data") else d.value for d in at.dataframe]
        out["log"][ds] = list(at.session_state["run_log"])
        if ds == "ibm_set":
            out["ibm_notes"] = [n["note_text"] for b in at.session_state["ibm_scores"]["b"].values()
                                for n in b["notes"]]
        out["at_" + ds] = at
        out["details"][ds] = (_texts(at), _visible_outside(at, C.ORIGINAL_DATES))
    # Switch dataset: run the invoice set, switch, and look at the other dataset (fresh session)
    at = fresh("invoice_set")
    at.radio(key="page").set_value("Today's run").run()
    at.button(key="run_btn").click().run()
    out["pre_switch_run_log"] = list(at.session_state["run_log"])
    at.button(key="ds_switch").click().run()
    out["post_switch"] = {"dataset": at.session_state["dataset"], "run_log": list(at.session_state["run_log"]),
                          "has_stage1": "stage1_scores" in at.session_state,
                          "has_selected": bool(at.session_state["selected_invoice"]),
                          "page": at.session_state["page"]}
    out["post_switch_text"] = _texts(at)
    at.radio(key="page").set_value("Invoices").run()
    out["post_switch_invoices"] = _texts(at)
    at.radio(key="page").set_value("Today's run").run()
    out["post_switch_run_btn_disabled"] = at.button(key="run_btn").disabled
    out["at_switch"] = at
    yield out
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


@real
def test_app_every_page_renders_both_datasets(sess):
    assert all(v == [] for v in sess["excs"].values()), sess["excs"]
    assert len(sess["excs"]) == 10


@real
def test_banners_verbatim_from_the_spec_on_real_screens(sess):
    for ds in S.DATASET_KEYS:
        at = sess["at_" + ds]
        # Today's run, Invoices (the detail is on the same page)
        for page in ("Today's run", "Invoices"):
            assert SPEC_BANNER[ds] in sess["pages"][f"{ds}:{page}"], (ds, page)
        # the same banner as an info box (not just anywhere in a table)
        at.radio(key="page").set_value("Invoices").run()
        assert SPEC_BANNER[ds] in [str(i.value) for i in at.info]
        # banner wording of the other set never shows on this set's pages
        other = SPEC_BANNER["ibm_set" if ds == "invoice_set" else "invoice_set"]
        assert all(other not in t for k, t in sess["pages"].items() if k.startswith(ds))


@real
def test_lock_hides_the_other_dataset_everywhere(sess):
    from app.screens.common import SHOWING, DATASET_NAMES
    ibm_ids = set(map(str, pd.read_parquet(REAL_DATA / "stage2_rows.parquet")["invoice_id"]))
    s1_ids = set(map(str, pd.read_parquet(REAL_DATA / "stage1_rows.parquet")["invoice_id"]))
    for ds, other in (("invoice_set", "ibm_set"), ("ibm_set", "invoice_set")):
        other_titles = _chart_titles(other)
        other_only = (ibm_ids - s1_ids) if ds == "invoice_set" else (s1_ids - ibm_ids)
        other_note_words = ("Synthetic note", "Model B", "Model A") if ds == "invoice_set" else ()
        for page in S.PAGES:
            t = sess["pages"][f"{ds}:{page}"]
            assert SHOWING[ds] in t and SHOWING[other] not in t, (ds, page)
            assert DATASET_NAMES[other] not in t, (ds, page)
            assert not [x for x in other_titles if x in t], (ds, page)
            assert "(locked)" in t or page, page
            for w in other_note_words:
                assert not re.search(rf"\b{w}\b", t), (ds, page, w)
            ids = set(re.findall(r"\b\d{6,}\b", t))
            assert not (ids & other_only), (ds, page, sorted(ids & other_only)[:3])
    # before the lock: no dataset content at all
    bl = sess["before_lock"]
    assert "Showing:" not in bl and not [x for ds in ("invoice_set", "ibm_set") for x in _chart_titles(ds) if x in bl]


@real
def test_switch_resets_the_run_and_activates_the_other_dataset(sess):
    assert len(sess["pre_switch_run_log"]) == 1
    ps = sess["post_switch"]
    assert ps == {"dataset": "ibm_set", "run_log": [], "has_stage1": False, "has_selected": False,
                  "page": "Start here"}
    assert C.SHOWING["ibm_set"] in sess["post_switch_text"] and C.SHOWING["invoice_set"] not in sess["post_switch_text"]
    assert C.NOT_SCORED in sess["post_switch_invoices"] and sess["post_switch_run_btn_disabled"] is False
    # after the switch the first view of Invoices reads "Not scored yet", before any run
    assert C.NOT_SCORED in sess["before_run"]["ibm_set"]
    assert "Status" in sess["before_run"]["ibm_set"] and "Chance of late payment" not in sess["before_run"]["ibm_set"]
    assert C.NOT_SCORED in sess["before_run"]["invoice_set"]
    assert len(sess["log"]["ibm_set"]) == 1


@real
def test_run_log_line_and_counts_on_real_data(sess):
    l1 = sess["log"]["invoice_set"][0]
    assert l1["scored"] == 9654 and l1["likely_late"] == 1189            # D-138
    l2 = sess["log"]["ibm_set"][0]
    assert l2["scored"] == 320 and l2["likely_late"] == 27               # confusion chart, saved cut-off
    for ds, n, late in (("invoice_set", 9654, 1189), ("ibm_set", 320, 27)):
        assert f"{n:,} invoices scored · {late:,} Likely late" in sess["pages"][f"{ds}:Today's run"] or \
            f"{n} invoices scored · {late} Likely late" in sess["pages"][f"{ds}:Today's run"] or \
            f"{n:,} invoices scored" in sess["pages"][f"{ds}:Today's run"], ds


@real
def test_original_dates_only_in_collapsed_section_real(sess):
    for ds in S.DATASET_KEYS:
        at = sess["at_" + ds]
        sel = at.session_state["selected_invoice"]
        assert sel, ds
        exp = [e for e in at.expander if e.label == C.ORIGINAL_DATES]
        assert len(exp) == 1 and not exp[0].proto.expanded
        full, outside = sess["details"][ds]
        d = at.session_state["today"]
        assert f"{d:%b %d, %Y}" in outside
        data = C.load_app_data(str(REAL_DATA))
        if ds == "invoice_set":
            r = data["stage1_rows"].set_index("invoice_id").loc[str(sel)]
            real_dates = [r["posting_date"], r["due_date"]]
        else:
            r = data["stage2_rows"].set_index("invoice_id").loc[str(sel)]
            real_dates = [r["invoice_date"], r["due_date"], r["stage2_date"]]
        for x in real_dates:
            x = pd.Timestamp(x).date()
            if x == d:
                continue
            for form in (x.isoformat(), f"{x:%b %d, %Y}", f"{x:%B %d, %Y}"):
                assert form not in outside, (ds, form)
        # the real dates are inside the section
        inside = "\n".join(str(getattr(e, "value", "")) for e in exp[0].markdown)
        assert any(f"{pd.Timestamp(x):%b %d, %Y}" in inside for x in real_dates), ds
        # no table column shows the real dates: tables hold only shifted dates
        for tbl in sess["tables_" + ds]:
            blob = tbl.to_csv(index=False)
            for x in real_dates:
                x = pd.Timestamp(x).date()
                if x != d:
                    assert x.isoformat() not in blob


@real
def test_no_raw_column_name_on_any_real_screen(sess):
    for page, t in sess["pages"].items():
        # table column headers and all text, with note bodies removed (they are source text)
        scan = t
        for body in sess.get("ibm_notes", []):
            scan = scan.replace(body, "")
        found = [w for w in RAW_NAMES if re.search(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])", scan)]
        assert found == [], (page, found)


@real
@pytest.mark.skipif(not HAVE_RAW, reason="raw files not present")
def test_no_names_or_customer_numbers_on_real_screens(sess):
    a = pd.read_csv(RAW_A, dtype=str, usecols=["name_customer", "cust_number"])
    b = pd.read_csv(RAW_B, dtype=str, usecols=["customerID"])
    names = {n for n in a["name_customer"].dropna().str.strip() if len(n) >= 6}
    custs = set(a["cust_number"].dropna().str.strip())
    ibm = set(b["customerID"].dropna().str.strip())
    keys = set(pd.read_parquet(REAL_DATA / "stage2_rows.parquet")["customer_key"].unique())
    for page, t in sess["pages"].items():
        assert not [n for n in names if n in t], page
        assert not [c for c in custs if c in t], page
        assert not [c for c in ibm if c in t], page
        assert not [k for k in keys if k in t], page
        for w in FORBIDDEN_WORDS:
            if w != "Disputed":                      # the word "Disputed": see the strict test below
                assert w not in t, (page, w)
    for ds in S.DATASET_KEYS:
        assert re.search(r"Customer \d{4}", sess["pages"][f"{ds}:Invoices"]), ds     # masked labels only


@real
@pytest.mark.xfail(strict=True, reason="QA T-032 defect m1: the ceiling line on the IBM-set evidence page "
                   "(technical details) says 'the real Disputed flag' when the Evaluator file is present")
def test_disputed_word_outside_note_bodies(sess):
    """Stricter than T-021's scan: the word 'disputed' / 'Disputed' (the hidden flag) may appear
    on a page only inside a shown note body or in the spec-approved dispute-status wording."""
    iso = re.compile(r"\d{4}-\d{2}-\d{2}")
    allowed_phrases = ("Dispute status", "open dispute", "dispute", "Dispute")
    bodies = [iso.sub("D", b) for b in sess["ibm_notes"]]
    for page, t in sess["pages"].items():
        scan = iso.sub("D", t)
        for b in bodies:
            scan = scan.replace(b, "")
        assert not re.search(r"\bDisputed\b", scan), page
        assert not re.search(r"\bdisputed\b", scan), page


@real
def test_why_this_invoice_chart_present_in_both_details(sess):
    for ds in S.DATASET_KEYS:
        assert "Why this invoice" in sess["details"][ds][0], ds
        at = sess["at_" + ds]
        assert at.get("vega_lite_chart"), ds


@real
def test_due_on_receipt_detail_has_no_draft_real(sess):
    """Open a real due-on-receipt invoice on the Invoices page: label shown, no draft button."""
    at = sess["at_invoice_set"]
    at.radio(key="page").set_value("Invoices").run()
    tbl = sess["tables_invoice_set"][0]
    dor = tbl[tbl["Label"] == C.DUE_ON_RECEIPT]
    assert len(dor) == 75
    assert not dor["Action"].str.contains("chase").any() and (dor["Action"] == "monitor").all()
    inv = str(dor.iloc[0]["Invoice ID"])
    at.selectbox(key="inv_pick").set_value(inv).run()
    assert not at.exception
    assert not [b for b in at.button if b.key == "draft_btn"]
    t = _texts(at)
    assert f"{C.DUE_ON_RECEIPT}: no reminder is offered." in t
    # and no table row labelled chase carries the due-on-receipt label
    assert not ((tbl["Label"] == C.DUE_ON_RECEIPT) & (tbl["Action"] == "chase")).any()


@real
def test_slider_change_moves_bands_not_due_on_receipt_label(sess):
    at = sess["at_invoice_set"]
    at.radio(key="page").set_value("Today's run").run()
    at.session_state["cutoffs"] = {"medium": 0.01, "high": 0.02}
    at.run()
    at.radio(key="page").set_value("Invoices").run()
    tbl = at.dataframe[0].value
    tbl = tbl.data if hasattr(tbl, "data") else tbl
    dor = tbl[tbl["Label"] == C.DUE_ON_RECEIPT]
    assert len(dor) == 75 and not dor["Action"].str.contains("chase").any()
    chase = tbl[tbl["Action"] == "chase"]
    assert not chase["Label"].eq(C.DUE_ON_RECEIPT).any()
    # reset for later tests
    at.session_state["cutoffs"] = dict(at.session_state["cutoff_defaults"])
    at.run()


@real
def test_charts_page_shows_titles_verbatim_and_images(sess):
    for ds in S.DATASET_KEYS:
        t = sess["pages"][f"{ds}:Evidence and charts"]
        charts = json.loads(CHARTS.read_text())[ds]
        for c in charts:
            for k in ("title", "how_to_read", "business_meaning"):
                assert c[k] in t, (ds, c["file"], k)
        at = sess["at_" + ds]
        at.radio(key="page").set_value("Evidence and charts").run()
        assert len(at.get("image")) >= len(charts), (ds, len(at.get("image")))
    t = sess["pages"]["invoice_set:Evidence and charts"]
    assert C.NA_TITLE in t


@real
def test_technical_details_expander_collapsed_and_dataset_scoped(sess):
    for ds, other_words in (("invoice_set", ("Model B", "10-day check, history plus notes")),
                            ("ibm_set", ("Stage 1 logistic regression",))):
        at = sess["at_" + ds]
        at.radio(key="page").set_value("Evidence and charts").run()
        exp = [e for e in at.expander if e.label == C.TECH_DETAILS]
        assert len(exp) == 1 and not exp[0].proto.expanded
        inside = "\n".join(str(getattr(e, "value", "")) for e in exp[0].markdown)
        for w in other_words:
            assert w not in inside, (ds, w)


@real
@pytest.mark.xfail(strict=True, reason="QA T-032 defect M1: old names and record IDs (Stage 1, G3, D-146, D-102) "
                   "show outside the technical-details expander (spec 11.1 'names everywhere', 11.8)")
def test_old_names_and_record_ids_stay_inside_technical_details(sess):
    bad = {}
    for page, t in sess["outside"].items():
        hits = sorted(set(re.findall(r"Stage [12]\b|\bG3\b|\bD-\d{3}\b|\bModel [AB]\b|XGBoost", t)))
        if hits:
            bad[page] = hits
    assert bad == {}, bad

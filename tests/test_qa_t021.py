"""T-021 combined QA round (D-135): checks added by the QA Engineer.

Two parts:
1. Fixture tests (always run): gaps in the section 7 coverage map, and git hygiene.
2. Real-file tests (skipped unless app/data/, models/ and data/raw/ are present): precompute
   and every screen on the real files, leak checks, consistency, claim wording.

Known defects are recorded as ``xfail(strict=True)`` so the suite stays green while the
defect is open, and turns red (XPASS) once it is fixed, so the marker gets removed.
No app or source code is changed here.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent / "app_fixtures"))

import build_fixtures as FX  # noqa: E402

from app import state as S  # noqa: E402
from app.screens import common as C  # noqa: E402

APP = str(ROOT / "app" / "streamlit_app.py")
REAL_DATA = ROOT / "app" / "data"
REAL_MODELS = ROOT / "models"
RAW_A = ROOT / "data" / "raw" / "customer_invoices.csv"
RAW_B = ROOT / "data" / "raw" / "ibm_ar.csv"
HAVE_REAL = all(p.exists() for p in (REAL_DATA / "stage1_rows.parquet", REAL_DATA / "stage2_rows.parquet",
                                     REAL_MODELS / "stage1_logistic.joblib", RAW_A, RAW_B))
real = pytest.mark.skipif(not HAVE_REAL, reason="real app/data, models or raw files not present")

FORBIDDEN_COLUMNS = {"name_customer", "cust_number", "customer_id", "customerid", "clear_date",
                     "days_late", "dayslate", "late", "disputed", "settleddate", "settled_date",
                     "set", "daystosettle", "payment_date"}

# ---------------------------------------------------------------- audit hook (records opened paths)

_OPENED: list[str] = []
_RECORD = {"on": False}


def _hook(event, args):
    if _RECORD["on"] and event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _OPENED.append(os.fsdecode(args[0]))


sys.addaudithook(_hook)


# ================================================================ part 1: fixture tests

def _fixture_env(monkeypatch, tmp_path):
    import fake_predict  # TEST DOUBLE (tests/app_fixtures)
    d = FX.write_fixture_dir(tmp_path / "app_data")
    monkeypatch.setenv("APP_PASSWORD", "pw")
    monkeypatch.setenv("APP_DATA_DIR", str(d))
    monkeypatch.setenv("MODEL_DIR", str(tmp_path / "models"))
    monkeypatch.setenv("OUTREACH_LOG_PATH", str(tmp_path / "logs" / "outreach_drafts.jsonl"))
    monkeypatch.setenv("EVALUATION_METRICS_PATH", str(tmp_path / "evaluation" / "metrics.json"))
    monkeypatch.setitem(sys.modules, "src.model.predict", fake_predict)
    return d


def _fixture_session(ds: str):
    """Log in, lock ``ds`` and run today's batch (spec 11.1, 11.2; T-030)."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    at.text_input(key="pw_input").set_value("pw")
    at.button(key="pw_enter").click().run()
    at.radio(key="ds_choice").set_value(ds)
    at.button(key="ds_lock").click().run()
    at.radio(key="page").set_value("Today's run").run()
    at.button(key="run_btn").click().run()
    return at


def test_qa_a18_first_three_sorted_rows_highlighted_on_screen(monkeypatch, tmp_path):
    """A18 on screen: N = 3 highlights exactly the first 3 rows of the sorted table
    (test_app.py checks only the mask helper and a caption). T-030: the table is on the
    Invoices page; the label and action cells also carry colour, so only the highlight rule's
    cells are counted."""
    _fixture_env(monkeypatch, tmp_path)
    at = _fixture_session("invoice_set")
    at.radio(key="page").set_value("Invoices").run()
    at.number_input(key="capacity").set_value(3).run()
    assert not at.exception
    css = at.dataframe[0].proto.arrow_data.styler.styles
    lit_rules = [sel for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css) if "#fff3cd" in body]
    lit = sorted({int(m) for sel in lit_rules for m in re.findall(r"_row(\d+)_col\d+", sel)})
    assert "#fff3cd" in css and lit == [0, 1, 2]
    v = at.dataframe[0].value
    v = v.data if hasattr(v, "data") else v
    # T-030 fixture adds 1009 (due on receipt, high band, exposure 400) third in priority order
    assert v["Invoice ID"].tolist()[:3] == ["1002", "1003", "1009"]


def test_qa_a8_stage1_cad_draft_names_the_invoice_amount(monkeypatch, tmp_path):
    """Was DEFECT T-021-m1 (strict xfail); fixed in T-023: the draft states the invoice's own CAD amount."""
    from app.screens import invoice_detail as D
    from app import outreach
    _fixture_env(monkeypatch, tmp_path)
    d = C.load_app_data(str(S.app_data_dir()))
    scores, _ = C.score_stage1(d["stage1_rows"])
    df = C.stage1_table(d["stage1_view"], scores, dt.date(2020, 3, 31), 0.059, 0.141,
                        d["cad_to_usd"], d["fairness"]["stage1"]["groups"])
    row = df[df["invoice_id"] == "1001"].iloc[0]          # CAD 1,000.00, high, chase
    assert row["action"] == C.ACTION_CHASE and row["band"] == "high"
    out = D.draft_for(outreach, D._invoice_for_draft(row), 0)
    assert "USD 750.00" not in out["text"]
    assert "CAD 1,000.00" in out["text"]
    assert "currency not stated" not in out["text"]


def test_qa_stage2_draft_shows_nothing_is_sent(monkeypatch, tmp_path):
    """3.7 on the IBM-set invoice detail (T-030: was the Stage 2 screen): the draft carries
    "Nothing is sent" (A15 checks the button only)."""
    _fixture_env(monkeypatch, tmp_path)
    at = _fixture_session("ibm_set")
    at.radio(key="page").set_value("Invoices").run()
    at.selectbox(key="inv_pick").set_value("2001").run()
    notice = "Draft only. Nothing is sent. A person approves every message."
    assert notice in [str(c.value) for c in at.caption]            # beside the button
    at.button(key="s2_draft_btn").click().run()
    assert not at.exception
    assert notice in [str(c.value) for c in at.caption]            # beside the draft
    assert at.button(key="s2_draft_approve") and at.button(key="s2_draft_discard")


def test_qa_notes_guard_refuses_raw_notes_path(tmp_path):
    """4.7 / A6 at the app's own entry point: NOTES_PATH pointing at a notes_raw file is
    refused by the scoring module the app calls."""
    from src.model import predict
    p = tmp_path / "notes_raw.csv"
    p.write_text("note_id\n")
    with pytest.raises(Exception):
        predict.load_notes(str(p), "0" * 64)


# ---------------------------------------------------------------- git hygiene

def _tracked() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
    except Exception:
        pytest.skip("git not available")
    return out.stdout.splitlines()


def test_qa_git_no_models_data_env_or_logs_tracked():
    bad = []
    for f in _tracked():
        low = f.lower()
        if f == "data/synthetic/notes_masked.csv":          # committed on purpose (D-125)
            continue
        if (low.startswith(("models/", "app/data/", "logs/", "data/raw/", "data/generated/", "mlruns/"))
                or re.search(r"\.(joblib|pkl|parquet|csv|jsonl|log|db|sqlite|pem|key|tfstate)$", low)
                or re.search(r"(^|/)\.env($|\.)", low) or "notes_raw" in low):
            bad.append(f)
    assert bad == []


def test_qa_git_images_only_aggregate_charts():
    """D-144 (owner, Nov 29): aggregate evidence charts may be tracked, only under docs/img/."""
    imgs = [f for f in _tracked() if re.search(r"\.(png|jpe?g|gif|svg|webp)$", f.lower())]
    assert all(f.startswith("docs/img/") for f in imgs), imgs


# ================================================================ part 2: real files

def _raw_identifiers():
    a = pd.read_csv(RAW_A, dtype=str, usecols=["name_customer", "cust_number"])
    b = pd.read_csv(RAW_B, dtype=str, usecols=["customerID"])
    names = set(a["name_customer"].dropna().str.strip())
    custs = set(a["cust_number"].dropna().str.strip())
    ibm = set(b["customerID"].dropna().str.strip())
    return names, custs, ibm


def _leaks(cells: set[str], text: str, names, custs, ibm, extra=()) -> dict:
    hits = {
        # exact cell matches; "OK" is a fairness status that is also a raw customer name
        "name_cell": sorted((cells & names) - {"OK"})[:5],
        "cust_number_cell": sorted(cells & custs)[:5],
        "ibm_customer_cell": sorted(cells & ibm)[:5],
        # substrings for long enough values, so short words do not match by chance
        "name_text": [n for n in names if len(n) >= 6 and n in text][:5],
        "cust_number_text": [c for c in custs if c in text][:5],
        "ibm_customer_text": [c for c in ibm if c in text][:5],
        "extra": [x for x in extra if x and x in text][:5],
    }
    return {k: v for k, v in hits.items() if v}


@real
def test_qa_real_app_files_hold_no_names_ids_or_outcomes():
    names, custs, ibm = _raw_identifiers()
    # charts/ (T-029) holds charts.json and PNGs: the JSON is scanned like the other files, PNGs are skipped
    for f in sorted(p for p in REAL_DATA.rglob("*") if p.is_file() and p.suffix in (".parquet", ".json")):
        if f.suffix == ".parquet":
            df = pd.read_parquet(f)
            assert not ({c.lower() for c in df.columns} & FORBIDDEN_COLUMNS), f.name
            assert not [c for c in df.columns if re.search(r"settle|clear|paid_date|payment_date|disput", c, re.I)]
            cells = set(map(str, df.astype(str).values.ravel()))
            text = "\n".join(cells)
        else:
            text = f.read_text(encoding="utf-8")
            cells = set(re.findall(r'"([^"]*)"', text))
            keys = set(re.findall(r'"([^"]+)"\s*:', text))
            # "late" is a count key in metrics.json (spec 2.2), not an outcome column
            assert not ({k.lower() for k in keys} & (FORBIDDEN_COLUMNS - {"late"})), f.name
        assert _leaks(cells, text, names, custs, ibm) == {}, f.name
    s1 = pd.read_parquet(REAL_DATA / "stage1_rows.parquet")
    s2 = pd.read_parquet(REAL_DATA / "stage2_rows.parquet")
    for df in (s1, s2):
        assert df["customer_label"].str.fullmatch(r"Customer \d{4}").all()
    assert s2["customer_key"].str.fullmatch(r"[0-9a-f]{16}").all()


@real
def test_qa_real_precompute_never_opens_raw_notes_and_reproduces_app_data(tmp_path):
    """Run precompute on the real files into a temp folder with an audit hook: no path
    containing notes_raw is opened, and the output equals app/data/ (content)."""
    out = tmp_path / "out"
    log = tmp_path / "opened.txt"
    code = (
        "import sys, os\n"
        f"LOG = open({str(log)!r}, 'w')\n"
        "def h(e, a):\n"
        "    if e == 'open' and a and isinstance(a[0], (str, bytes, os.PathLike)):\n"
        "        LOG.write(os.fsdecode(a[0]) + '\\n')\n"
        "sys.addaudithook(h)\n"
        "from app import precompute\n"
        f"precompute.main(['--out', {str(out)!r}])\n"
        "LOG.flush()\n"
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    opened = log.read_text().splitlines()
    assert not [p for p in opened if "notes_raw" in p]
    assert any(p.endswith("notes_masked.csv") for p in opened)
    for name in ("stage1_rows.parquet", "stage2_rows.parquet"):
        assert pd.read_parquet(out / name).equals(pd.read_parquet(REAL_DATA / name)), name
    for name in ("thresholds.json", "fairness.json", "metrics.json", "whatif.json"):
        assert json.loads((out / name).read_text()) == json.loads((REAL_DATA / name).read_text()), name


# ---------------------------------------------------------------- real app session (shared)

def _page_text(at) -> tuple[str, set[str]]:
    parts = []
    for kind in ("markdown", "caption", "info", "warning", "error", "subheader", "header", "title",
                 "text", "success"):
        parts += [str(e.value) for e in getattr(at, kind)]
    parts += [str(e.value) for e in at.sidebar.caption]
    parts += [str(m.label) + " " + str(m.value) for m in at.metric]
    cells: set[str] = set()
    for d in at.dataframe:
        v = d.value
        v = v.data if hasattr(v, "data") else v
        parts.append(v.to_csv(index=False))
        cells |= set(map(str, v.astype(str).values.ravel()))
    for ta in at.text_area:
        parts.append(str(ta.value))
    text = "\n".join(parts)
    cells |= set(re.split(r"[\n,*]", text))
    return text, {c.strip() for c in cells}


@pytest.fixture(scope="module")
def real_session(tmp_path_factory):
    if not HAVE_REAL:
        pytest.skip("real files not present")
    from streamlit.testing.v1 import AppTest
    from src.model import predict
    logs = tmp_path_factory.mktemp("logs")
    env = {"APP_PASSWORD": "qa-pw", "APP_DATA_DIR": str(REAL_DATA), "MODEL_DIR": str(REAL_MODELS),
           "OUTREACH_LOG_PATH": str(logs / "outreach_drafts.jsonl"),
           "EVALUATION_METRICS_PATH": str(logs / "no_evaluator" / "metrics.json")}
    old = {k: os.environ.get(k) for k in list(env) + ["NOTES_PATH"]}
    os.environ.update(env)
    os.environ.pop("NOTES_PATH", None)
    sys.modules.pop("src.model.predict", None)            # never the test double
    predict.clear_cache()
    _OPENED.clear()
    _RECORD["on"] = True
    # T-030: pages are keyed "<dataset>:<page>"; both datasets are locked in turn and today's
    # batch is run for each; the session ends locked to the invoice set, run done.
    pages: dict[str, tuple[str, set[str]]] = {}
    notes_text: list[str] = []
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.text_input(key="pw_input").set_value("qa-pw")
    at.button(key="pw_enter").click().run()
    excs = {}
    at.radio(key="ds_choice").set_value("ibm_set")
    at.button(key="ds_lock").click().run()
    for ds in ("ibm_set", "invoice_set"):
        if ds == "invoice_set":
            at.button(key="ds_switch").click().run()
        at.radio(key="page").set_value("Today's run").run()
        at.button(key="run_btn").click().run()
        for page in S.PAGES:
            at.radio(key="page").set_value(page).run()
            excs[f"{ds}:{page}"] = list(at.exception)
            pages[f"{ds}:{page}"] = _page_text(at)
        if ds == "ibm_set":
            notes_text = [n["note_text"] for b in at.session_state["ibm_scores"]["b"].values()
                          for n in b["notes"]]
    _RECORD["on"] = False                                  # opened paths: this app session only
    yield {"at": at, "pages": pages, "excs": excs, "logs": logs, "notes_text": notes_text}
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


@real
def test_qa_real_smoke_every_page_and_go_button(real_session):
    at = real_session["at"]
    assert all(v == [] for v in real_session["excs"].values()), real_session["excs"]
    assert len(real_session["excs"]) == 2 * len(S.PAGES)
    assert "Scoring: live, in-app model" in real_session["pages"]["invoice_set:Start here"][0]
    at.radio(key="page").set_value("Start here").run()
    keys = [b.key for b in at.button if str(b.key).startswith("go_")]
    assert keys == ["go_1", "go_2", "go_3", "go_4", "go_5"]
    for k in keys:
        at.radio(key="page").set_value("Start here").run()
        at.button(key=k).click().run()
        assert not at.exception, (k, at.exception)


@real
def test_qa_real_screens_show_no_names_ids_keys_or_outcomes(real_session):
    names, custs, ibm = _raw_identifiers()
    keys = tuple(pd.read_parquet(REAL_DATA / "stage2_rows.parquet")["customer_key"].unique())
    for page, (text, cells) in real_session["pages"].items():
        assert _leaks(cells, text, names, custs, ibm, extra=keys) == {}, page
        # T-030: the IBM-set detail now opens the riskiest invoice, whose synthetic notes can
        # contain the plain word "disputed". Only the word scan skips the note bodies (each shown
        # with the synthetic-note label); the name, ID and key scan above covers them in full.
        iso = re.compile(r"\d{4}-\d{2}-\d{2}")        # note dates are shown moved (replay)
        scan = iso.sub("D", text)
        for body in real_session["notes_text"]:
            scan = scan.replace(iso.sub("D", body), "")
        for word in ("customer_key", "name_customer", "cust_number", "customerID", "clear_date",
                     "SettledDate", "DaysLate", "days_late", "Disputed", "disputed"):
            assert word not in scan, (page, word)
        assert not re.search(r"(^|,)\s*[Dd]isputed\s*(,|$)", text, re.M), page   # no such column


@real
def test_qa_real_app_never_opens_raw_notes(real_session):
    assert _OPENED, "audit hook recorded nothing"
    assert not [p for p in _OPENED if "notes_raw" in p]
    assert not [p for p in _OPENED if p.endswith(".csv") and "notes_masked" not in p]
    # D-073 / D-119: the ceiling and XGBoost bundles are never loaded by the app
    assert not [p for p in _OPENED if p.endswith(".joblib") and ("ceiling" in p or "xgboost" in p)]
    assert [p for p in _OPENED if p.endswith("stage1_logistic.joblib")]


def _lock(at, ds):
    """T-030: lock ``ds`` (switching if needed) and make sure today's batch is run."""
    if at.session_state["dataset"] != ds:
        at.button(key="ds_switch").click().run()
    if not at.session_state["run_log"]:
        at.radio(key="page").set_value("Today's run").run()
        at.button(key="run_btn").click().run()
    return at


def _dashboard(at, ds="invoice_set"):
    """The invoice table (T-030: the Invoices page; was the Dashboard)."""
    _lock(at, ds)
    at.radio(key="page").set_value("Invoices").run()
    assert not at.exception
    v = at.dataframe[0].value
    return v.data if hasattr(v, "data") else v


def _detail_fields(at) -> dict:
    t = "\n".join(str(m.value) for m in at.markdown)
    return {
        "chance": re.search(r"Estimated chance of late payment: \*\*([^*]+)\*\*", t).group(1),
        "label": re.search(r"Label: \*\*([^*]+)\*\*", t).group(1),
        "action": re.search(r"Action: \*\*([^*]+)\*\*", t).group(1),
        "exposure": re.search(r"Exposure \(amount × probability\): ([0-9,.]+) USD", t).group(1),
    }


@real
def test_qa_real_dashboard_and_detail_agree_and_totals_equal_hand_sums(real_session):
    # T-030: every open invoice is in today's run (no demo date); summary cards on Today's run
    at = real_session["at"]
    at.session_state["capacity"] = 0
    shown = _dashboard(at)
    # hand sums from score() directly, not from the app's helpers
    from src.model import predict
    d = C.load_app_data(str(REAL_DATA))
    sc = predict.score("stage1", d["stage1_rows"])
    rows = d["stage1_rows"].assign(invoice_id=d["stage1_rows"]["invoice_id"].astype(str))
    rows = rows.merge(sc[["invoice_id", "probability"]].astype({"invoice_id": str}), on="invoice_id")
    t = d["thresholds"]["stage1"]
    usd = rows["amount"].where(rows["currency"].str.upper() != "CAD", rows["amount"] * d["cad_to_usd"])
    band = pd.cut(rows["probability"], [-1, t["medium"], t["high"], 2], right=False,
                  labels=["low", "medium", "high"]).astype(str)
    assert len(shown) == len(rows)
    at.radio(key="page").set_value("Today's run").run()
    metrics = {m.label: str(m.value) for m in at.metric}
    for b, lab in C.LABELS.items():
        assert metrics[f"{lab}: invoices"] == str(int((band == b).sum()))
    assert metrics["Total outstanding invoice value (USD)"] == f"{usd.sum():,.2f}"
    assert metrics["Estimated late-payment exposure (USD)"] == f"{(usd * rows['probability']).sum():,.2f}"
    assert metrics["Invoices needing follow-up (High risk)"] == str(int((band == "high").sum()))
    text = "\n".join(str(m.value) for m in at.markdown)
    share = (usd * rows["probability"])[band == "high"].sum() / (usd * rows["probability"]).sum()
    assert f"High risk: {int((band == 'high').sum())} invoices, {share:.0%} of total exposure" in text
    assert "at risk" not in real_session["pages"]["invoice_set:Today's run"][0].lower()
    assert "at risk" not in real_session["pages"]["invoice_set:Invoices"][0].lower()
    # same invoice -> same probability, label and action on dashboard and detail
    sample = pd.concat([shown.head(3), shown[shown["Label"] == "Medium risk"].head(1),
                        shown[shown["Action"] == "chase"].head(1), shown.tail(1)])
    for _, r in sample.iterrows():
        at.radio(key="page").set_value("Invoices").run()
        at.selectbox(key="inv_pick").set_value(r["Invoice ID"]).run()
        assert not at.exception
        f = _detail_fields(at)
        assert f["chance"] == r["Chance of late payment"], r["Invoice ID"]
        prob = float(sc.astype({"invoice_id": str}).set_index("invoice_id").loc[r["Invoice ID"], "probability"])
        assert f["chance"] == C.chance_text(prob), r["Invoice ID"]
        assert f["label"] == r["Label"] and f["action"] == r["Action"], r["Invoice ID"]
        assert f["exposure"] == f"{r[C.EXPOSURE_COL]:,.2f}", r["Invoice ID"]


@real
def test_qa_real_slider_never_changes_a_probability(real_session):
    # T-030: sliders on Today's run; the table shows the chance as text, so the stored session
    # probabilities are compared too
    at = real_session["at"]
    before = _dashboard(at).set_index("Invoice ID")["Chance of late payment"]
    probs = at.session_state["stage1_scores"]["scores"].copy()
    scored = at.session_state["stage1_scores"]["scored_at"]
    at.radio(key="page").set_value("Today's run").run()
    at.slider(key="sl_high").set_value(0.5).run()
    at.slider(key="sl_medium").set_value(0.2).run()
    assert C.FAIRNESS_CAPTION in "\n".join(str(c.value) for c in at.caption)
    after = _dashboard(at).set_index("Invoice ID")["Chance of late payment"]
    assert at.session_state["stage1_scores"]["scores"].equals(probs)
    assert at.session_state["cutoffs"] == {"medium": pytest.approx(0.2), "high": pytest.approx(0.5)}
    assert after.loc[before.index].equals(before)
    assert at.session_state["stage1_scores"]["scored_at"] == scored
    at.radio(key="page").set_value("Today's run").run()
    at.button(key="cut_reset").click().run()


@real
def test_qa_real_stage2_queue_is_the_320_test_period_invoices(real_session):
    at = real_session["at"]
    from src.data.load import load_b
    s2 = pd.read_parquet(REAL_DATA / "stage2_rows.parquet")
    b = load_b(str(RAW_B))
    test_ids = set(b.loc[b["set"] == "test", "invoice_id"].astype(str))
    expected = set(s2["invoice_id"].astype(str)) & test_ids
    assert len(expected) == 320
    # T-030: the IBM-set Invoices table (was the Stage 2 queue)
    q = _dashboard(at, "ibm_set")
    assert len(q) == 320 and set(q["Invoice ID"].astype(str)) == expected
    # the table's invoice-day chance equals the detail's invoice-day (history only) column
    from app.screens import invoices as INV
    inv = at.session_state["selected_invoice"]
    sbs = next(d.value for d in at.dataframe if INV.COL_A in getattr(d.value, "data", d.value).columns)
    sbs = getattr(sbs, "data", sbs).set_index("")
    assert q.set_index("Invoice ID").loc[inv, "Invoice-day chance"] == \
        sbs.loc["Chance of late payment", INV.COL_A]


@real
def test_qa_real_claim_wording_present(real_session):
    # T-030: evidence of both datasets; the 10-day check wording on the IBM-set Invoices detail
    # and (what-if) IBM-set evidence pages
    p = {k: v[0] for k, v in real_session["pages"].items()}
    ev = p["invoice_set:Evidence and charts"] + "\n" + p["ibm_set:Evidence and charts"]
    s2 = p["ibm_set:Invoices"] + "\n" + p["ibm_set:Evidence and charts"]
    assert "Validation on the training period" in ev
    assert "not statistically reliable" in ev
    assert "waiting for the Evaluator" in ev
    assert ("Upper bound: the value of knowing early that a dispute was logged, read by a near-perfect "
            "rules-based reader. Validation on the training period.") in s2
    assert ("Notes can move a single invoice's score the wrong way; on the evidence page, the gain "
            "from notes is not statistically reliable.") in s2
    assert "Both scores are for the same IBM-set invoice, never the invoice set." in s2
    assert "Missing PO or contact" in s2
    assert "Signals that read yes" in s2 and "What moved the score" in s2
    assert "Estimates in this range run a little low" in ev           # D-140
    assert "What-if (hypothetical)" in s2


@real
def test_qa_real_every_note_carries_the_synthetic_label(real_session):
    at = real_session["at"]
    _dashboard(at, "ibm_set")                              # T-030: IBM-set Invoices detail
    for inv in at.selectbox(key="inv_pick").options[:5]:
        at.selectbox(key="inv_pick").set_value(inv).run()
        assert not at.exception
        b = at.session_state["ibm_scores"]["b"][str(inv)]
        n_notes = len(b["notes"])
        caps = [str(c.value) for c in at.caption].count("Synthetic note, anchored to a real dispute event")
        assert caps == n_notes, inv
        assert all(n.get("source_label") == "Synthetic note, anchored to a real dispute event" for n in b["notes"])
        # spec 6 / A4: only notes dated on or before the invoice's Stage 2 date
        s2 = pd.read_parquet(REAL_DATA / "stage2_rows.parquet").astype({"invoice_id": str})
        s2_date = pd.Timestamp(s2.loc[s2["invoice_id"] == str(inv), "stage2_date"].iloc[0]).date()
        assert all(dt.date.fromisoformat(n["note_date"]) <= s2_date for n in b["notes"]), inv


@real
def test_qa_real_stage1_draft_nothing_is_sent_and_log_is_clean(real_session):
    at = real_session["at"]
    shown = _dashboard(at)
    chase = shown[(shown["Label"] == "High risk") & (shown["Action"] == "chase")]
    if chase.empty:
        pytest.skip("no high-band chase invoice at this demo date")
    inv = chase.iloc[0]["Invoice ID"]
    at.selectbox(key="inv_pick").set_value(inv).run()
    at.button(key="draft_btn").click().run()
    assert not at.exception
    caps = "\n".join(str(c.value) for c in at.caption)
    assert "Draft only. Nothing is sent. A person approves every message." in caps
    assert inv in at.text_area(key="draft_text").value
    at.button(key="draft_approve").click().run()
    log = real_session["logs"] / "outreach_drafts.jsonl"
    lines = [json.loads(x) for x in log.read_text().splitlines()]
    assert lines and set(lines[-1]) <= {"time", "session_id", "invoice_id", "customer", "source", "action"}
    assert re.fullmatch(r"Customer \d{4}", lines[-1]["customer"])
    names, custs, ibm = _raw_identifiers()
    text = log.read_text()
    assert _leaks(set(re.findall(r'"([^"]*)"', text)), text, names, custs, ibm) == {}

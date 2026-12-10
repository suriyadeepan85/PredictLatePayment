"""Late Payment Risk: judge-facing Streamlit app (specs/app.md; first UX cut, section 11).

Run: ``streamlit run app/streamlit_app.py``. Settings: ``APP_PASSWORD``
(required), ``APP_DATA_DIR`` (default app/data/), ``MODEL_DIR`` (default models/).

One dataset at a time (11.1): the reviewer locks "the invoice set" or "the IBM set" in the
sidebar; every page then shows only that dataset. Pages: Start here, Today's run, Invoices,
Actions, Evidence and charts, Trust and limits.
"""
from __future__ import annotations

import hmac
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app import state as S  # noqa: E402
from app.screens import common as C  # noqa: E402
from app.screens import actions, evidence_charts, invoices, start_here, today_run, trust_limits  # noqa: E402
from app.screens import invoice_detail as D  # noqa: E402

st.set_page_config(page_title=C.APP_NAME, layout="wide")
ss = st.session_state
S.init(ss)


@st.cache_resource(show_spinner=False)
def _load(data_dir: str) -> dict:
    return C.load_app_data(data_dir)


@st.cache_data(show_spinner="Scoring the invoice set...", max_entries=4)
def _stage1_scores(data_sha256: str, model_key: str, _rows):
    """Stage 1 scores for every open invoice, shared by all sessions of this process and keyed
    on the stage1_rows.parquet and Stage 1 bundle hashes (review T-022 m-R7). ``_rows`` is not
    hashed: the data hash stands for it."""
    return C.stage1_scores_now(_rows)


def stage1_scorer(data: dict):
    def scorer():
        return _stage1_scores(data.get("stage1_rows_sha256", ""),
                              C.stage1_model_key(data.get("manifest")), data["stage1_rows"])
    return scorer


@st.cache_data(show_spinner="Scoring the IBM set...", max_entries=4)
def _ibm_scores(data_sha256: str, bundles: str, notes_sha256: str, _rows, _notes):
    """Model A and Model B scores for the 320 test-period invoices, shared by all sessions and
    keyed on the data file, the bundle hashes in manifest.json and the notes hash."""
    return C.ibm_scores_now(_rows, _notes)


def ibm_scorer(data: dict):
    def scorer(rows, notes):
        man = data.get("manifest") or {}
        bundles = str(sorted((man.get("bundles_sha256") or {}).items())) + str(S.model_dir())
        sha = man.get("notes_masked_sha256", "") if notes is not None else "no-notes"
        return _ibm_scores(data.get("stage2_rows_sha256", ""), bundles, sha, rows, notes)
    return scorer


@st.cache_resource(show_spinner=False)
def _notes_at_startup(path: str, expected_sha256: str) -> dict:
    """Masked notes for live Model B scoring, read once per process when the data loads, through
    the scoring module (path guard and SHA-256 check against manifest.json, spec 4.7; QA T-021
    m2). A refused file is kept as the error, so it is refused for the life of the process."""
    try:
        return {"notes": C.predict_module().load_notes(path, expected_sha256), "error": None}
    except Exception as exc:       # the screen shows the error type only, no detail
        return {"notes": None, "error": exc}


def check_notes_at_startup(data: dict) -> dict | None:
    """Run the notes check at start-up when Stage 2 data is present; None when there is none."""
    rows = data.get("stage2_rows")
    if rows is None or not len(rows):
        return None
    sha = (data.get("manifest") or {}).get("notes_masked_sha256")
    if not sha:
        return {"notes": None, "error": C.AppDataError("manifest.json has no notes_masked_sha256")}
    return _notes_at_startup(str(S.notes_path()), sha)


def notes_loader(status: dict | None):
    """A callable the IBM-set run uses to get the notes checked at start-up."""
    def load():
        if status is None:
            raise C.AppDataError("Stage 2 data is not loaded")
        if status["error"] is not None:
            raise status["error"]
        return status["notes"]
    return load


# ---------------------------------------------------------------- password (4.4, I8)

def password_gate() -> bool:
    if ss["authenticated"]:
        return True
    st.title(C.APP_NAME)
    expected = os.environ.get("APP_PASSWORD", "")
    if not expected:
        st.error("APP_PASSWORD is not set, so the app will not open.")
        return False
    if S.locked(ss):
        st.error("Too many wrong tries. This session is locked.")
        return False
    pw = st.text_input("Password", type="password", key="pw_input")
    if st.button("Enter", key="pw_enter"):
        if hmac.compare_digest(pw.encode(), expected.encode()):
            ss["authenticated"] = True
            st.rerun()
        else:
            S.record_wrong_password(ss)
            if S.locked(ss):
                st.rerun()        # show the locked screen, without the password box
            st.error("Wrong password.")
    return False


# ---------------------------------------------------------------- sidebar (3, 11.1)

def _lock():
    S.lock_dataset(ss, ss.get("ds_choice") or S.DATASET_KEYS[0])


def _switch():
    S.switch_dataset(ss)


def _on_view():
    """12.1: change only the wording lens; scores, run, lock, date, cut-offs and drafts stay."""
    S.set_view_mode(ss, ss["view_choice"])


def sidebar(data: dict) -> str | None:
    sb = st.sidebar
    sb.title(C.APP_NAME)
    ds = ss.get("dataset")
    sb.subheader("Dataset")
    if ds is None:
        sb.radio("Choose one dataset", list(S.DATASET_KEYS), key="ds_choice",
                 format_func=lambda k: C.DATASET_NAMES[k])
        sb.button("Lock", key="ds_lock", on_click=_lock, type="primary")
        sb.caption("Lock one dataset to begin. Every page then shows only that dataset.")
    else:
        sb.markdown(f"**{C.DATASET_NAMES[ds]}** (locked)")
        sb.button("Switch dataset", key="ds_switch", on_click=_switch,
                  help="Unlocks, resets this session's run and shows the other dataset.")
    sb.caption(f"Today: {ss['today']:%b %d, %Y}")
    sb.subheader("View")
    sb.radio("View", list(S.VIEW_MODES), key="view_choice", horizontal=True,
             index=list(S.VIEW_MODES).index(C.view_of(ss)), on_change=_on_view,
             label_visibility="collapsed",
             help="IT View: run log, model and cut-off details. Business View: billing words. "
                  "Switching never re-scores or changes a number.")
    sb.divider()
    sb.caption(C.STATUS_SCORING)
    sb.caption(C.STATUS_DRAFTS)
    sb.caption(f"Drafts left this session: {S.drafts_left(ss)}")
    sb.caption(f"AI drafts left this session: {S.ai_calls_left(ss)} of {S.AI_CALL_CAP}")
    if ds is None:
        return None
    sb.divider()
    return sb.radio("Go to", S.PAGES, key="page")


# ---------------------------------------------------------------- main

SCREENS = {
    "Start here": start_here.render,
    "Today's run": today_run.render,
    "Invoices": invoices.render,
    "Actions": actions.render,
    "Evidence and charts": evidence_charts.render,
    "Trust and limits": trust_limits.render,
}


def main() -> None:
    ss.pop(C.NOTICES_KEY, None)       # a notice block belongs to one run of one page
    if not password_gate():
        return
    try:
        data = _load(str(S.app_data_dir()))
    except C.AppDataError as exc:
        st.error(f"The app data is not ready: {exc}")
        return
    notes = check_notes_at_startup(data)
    data = {**data, "load_notes": notes_loader(notes), "stage1_scorer": stage1_scorer(data),
            "ibm_scorer": ibm_scorer(data)}
    if D.NAMES_KEY not in ss:
        ss[D.NAMES_KEY] = C.name_terms(data)    # 13: refuse names in notes and drafts
    page = sidebar(data)
    if notes is not None and notes["error"] is not None:
        st.sidebar.warning(f"Notes file refused at start-up ({type(notes['error']).__name__}): "
                           "History plus notes is not available.")
    for w in data.get("warnings") or []:
        st.warning(w)
    ds = ss.get("dataset")
    if ds is None:
        start_here.render_unlocked(data)
        return
    if ds == "ibm_set" and not len(C.ibm_rows(data)):
        st.warning("The IBM set is not loaded. Switch dataset to continue.")
        return
    S.init_cutoffs(ss, *C.dataset_defaults(data["thresholds"], ds))
    # 12.6 goal line under the title, 12.4 status strip and the page's one notice block.
    st.title(C.APP_NAME)
    st.caption(C.goal_line(ss, ds))
    C.status_strip(ss, ds, data["cad_to_usd"])
    notice_box = st.container()
    C.notices_begin(ss)
    SCREENS[page](data, ds)
    C.notices_render(notice_box, ss)


main()

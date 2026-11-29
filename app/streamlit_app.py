"""Late Payment Risk: judge-facing Streamlit app (specs/app.md, step 1b).

Run: ``streamlit run app/streamlit_app.py``. Settings: ``APP_PASSWORD``
(required), ``APP_DATA_DIR`` (default app/data/), ``MODEL_DIR`` (default models/).
"""
from __future__ import annotations

import datetime as dt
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
from app.screens import dashboard, invoice_detail, model_evidence, stage2_recheck, start_here  # noqa: E402

st.set_page_config(page_title=C.APP_NAME, layout="wide")
ss = st.session_state
S.init(ss)


@st.cache_resource(show_spinner=False)
def _load(data_dir: str) -> dict:
    return C.load_app_data(data_dir)


@st.cache_resource(show_spinner=False)
def _load_notes(path: str, expected_sha256: str):
    """Masked notes for live Model B scoring, read once per process through the scoring
    module (path guard and SHA-256 check against manifest.json, spec 4.7)."""
    return C.predict_module().load_notes(path, expected_sha256)


def notes_loader(data: dict):
    """A callable the Stage 2 screen uses to get the notes (loaded on first use)."""
    def load():
        sha = (data.get("manifest") or {}).get("notes_masked_sha256")
        if not sha:
            raise C.AppDataError("manifest.json has no notes_masked_sha256")
        return _load_notes(str(S.notes_path()), sha)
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


# ---------------------------------------------------------------- sidebar (3, 3.2)

def _on_stage1_picker():
    if not S.set_stage1_date(ss, ss["stage1_picker"]):
        ss["clock_msg"] = "Dates before the first replay posting date cannot be set."
    ss["stage1_picker"] = ss["stage1_date"]


def _shift(days: int):
    S.shift_stage1_date(ss, days)
    ss["stage1_picker"] = ss["stage1_date"]


def _reset_clock():
    S.reset_stage1_date(ss)
    ss["stage1_picker"] = ss["stage1_date"]


def _on_stage2_picker():
    ss["stage2_date"] = ss["stage2_picker"]


def sidebar(data: dict) -> str:
    sb = st.sidebar
    sb.title(C.APP_NAME)
    sb.subheader("Demo clock")
    ss.setdefault("stage1_picker", ss["stage1_date"])
    sb.date_input("Stage 1 demo date", key="stage1_picker", min_value=ss["stage1_floor"],
                  on_change=_on_stage1_picker,
                  help="Stage 1 views show invoices posted on or before this date.")
    c1, c2, c3 = sb.columns(3)
    c1.button("+1 day", key="clock_p1", on_click=_shift, args=(1,))
    c2.button("+7 days", key="clock_p7", on_click=_shift, args=(7,))
    c3.button("Reset", key="clock_reset", on_click=_reset_clock)
    if ss.pop("clock_msg", None):
        sb.warning("Dates before the first replay posting date cannot be set.")
    sb.caption(f"Earliest demo date: {ss['stage1_floor']:%b %d, %Y} (first replay posting date)")
    if ss.get("stage2_date") is not None:
        ss.setdefault("stage2_picker", ss["stage2_date"])
        sb.date_input("Stage 2 assessment date", key="stage2_picker", on_change=_on_stage2_picker)
    else:
        sb.caption("Stage 2 assessment date: Stage 2 data not loaded yet")
    sb.divider()
    sb.caption(C.STATUS_SCORING)
    sb.caption(C.STATUS_DRAFTS)
    sb.caption(f"Drafts left this session: {S.drafts_left(ss)}")
    sb.divider()
    return sb.radio("Go to", S.PAGES, key="page")


# ---------------------------------------------------------------- main

def main() -> None:
    if not password_gate():
        return
    try:
        data = _load(str(S.app_data_dir()))
    except C.AppDataError as exc:
        st.error(f"The app data is not ready: {exc}")
        return
    S.init_dates(ss, data["first_replay"], data["stage2_default"])
    S.init_cutoffs(ss, *C.stage1_defaults(data["thresholds"]))
    data = {**data, "load_notes": notes_loader(data)}
    page = sidebar(data)
    screens = {
        "Start here": start_here.render,
        "Dashboard": dashboard.render,
        "Invoice detail": invoice_detail.render,
        "Stage 2 re-check": stage2_recheck.render,
        "Model evidence": model_evidence.render,
    }
    screens[page](data)


main()

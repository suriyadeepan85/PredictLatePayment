"""Per-session state for the Late Payment Risk app (specs/app.md 3.2, 4.2).

Everything a judge changes lives in ``st.session_state``, so two sessions never
affect each other (D-082): demo dates, cut-offs, capacity, draft count,
wrong-password count, selected invoice and page. A reload starts a new session
and resets the caps (R16, accepted).

The functions here take the state mapping as an argument, so tests can call
them with a plain dict.
"""
from __future__ import annotations

import datetime as dt
import os
import uuid
from pathlib import Path
from typing import MutableMapping

REPO_ROOT = Path(__file__).resolve().parent.parent

PAGES = ["Start here", "Dashboard", "Invoice detail", "Stage 2 re-check", "Model evidence"]
MAX_WRONG_PASSWORDS = 5     # I8: lockout after 5 wrong tries per session
DRAFT_CAP = 5               # I8: drafts per session
DEFAULT_CAPACITY = 10       # 3.3 capacity box default


def app_data_dir() -> Path:
    """APP_DATA_DIR setting (default app/data/)."""
    return Path(os.environ.get("APP_DATA_DIR") or REPO_ROOT / "app" / "data")


def model_dir() -> Path:
    """MODEL_DIR setting (default models/). The app only passes it on (via the
    environment) to the scoring function; it never loads a bundle itself."""
    return Path(os.environ.get("MODEL_DIR") or REPO_ROOT / "models")


def notes_path() -> Path:
    """NOTES_PATH setting (default data/synthetic/notes_masked.csv). Read only through
    the scoring module's load_notes, which refuses raw-notes paths and a hash that differs
    from manifest.json (spec 4.7)."""
    return Path(os.environ.get("NOTES_PATH") or REPO_ROOT / "data" / "synthetic" / "notes_masked.csv")


def init(state: MutableMapping) -> None:
    """Set session defaults once."""
    state.setdefault("session_id", uuid.uuid4().hex[:12])
    state.setdefault("authenticated", False)
    state.setdefault("wrong_passwords", 0)
    state.setdefault("page", PAGES[0])
    state.setdefault("drafts_used", 0)
    state.setdefault("capacity", DEFAULT_CAPACITY)
    state.setdefault("selected_invoice", None)
    state.setdefault("current_draft", None)


# ---------------------------------------------------------------- password

def locked(state: MutableMapping) -> bool:
    return state.get("wrong_passwords", 0) >= MAX_WRONG_PASSWORDS


def record_wrong_password(state: MutableMapping) -> None:
    state["wrong_passwords"] = state.get("wrong_passwords", 0) + 1


# ---------------------------------------------------------------- demo clock (3.2)

def init_dates(state: MutableMapping, first_replay: dt.date, stage2_default: dt.date | None) -> None:
    state.setdefault("stage1_floor", first_replay)
    state.setdefault("stage1_date", first_replay)
    state.setdefault("stage2_date", stage2_default)


def set_stage1_date(state: MutableMapping, value: dt.date) -> bool:
    """Set the Stage 1 demo date. A move below the first replay posting date is
    blocked (training-period dates are never selectable). Returns False if blocked."""
    floor = state["stage1_floor"]
    if value < floor:
        state["stage1_date"] = floor
        return False
    state["stage1_date"] = value
    return True


def shift_stage1_date(state: MutableMapping, days: int) -> bool:
    return set_stage1_date(state, state["stage1_date"] + dt.timedelta(days=days))


def reset_stage1_date(state: MutableMapping) -> None:
    state["stage1_date"] = state["stage1_floor"]


# ---------------------------------------------------------------- cut-offs (3.3)

def init_cutoffs(state: MutableMapping, medium: float, high: float) -> None:
    state.setdefault("cutoff_defaults", {"medium": float(medium), "high": float(high)})
    state.setdefault("cutoffs", {"medium": float(medium), "high": float(high)})


def set_cutoffs(state: MutableMapping, medium: float, high: float) -> bool:
    """Accept new cut-offs only if high stays above medium (a crossing move is
    blocked and the old values are kept). Returns False if blocked."""
    if not high > medium:
        return False
    state["cutoffs"] = {"medium": float(medium), "high": float(high)}
    return True


def reset_cutoffs(state: MutableMapping) -> None:
    state["cutoffs"] = dict(state["cutoff_defaults"])


def cutoffs_at_default(state: MutableMapping) -> bool:
    c, d = state["cutoffs"], state["cutoff_defaults"]
    return abs(c["medium"] - d["medium"]) < 1e-9 and abs(c["high"] - d["high"]) < 1e-9


# ---------------------------------------------------------------- drafts (3.7)

def drafts_left(state: MutableMapping) -> int:
    return max(DRAFT_CAP - state.get("drafts_used", 0), 0)


def count_draft(state: MutableMapping) -> None:
    state["drafts_used"] = state.get("drafts_used", 0) + 1

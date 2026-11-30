"""Per-session state for the Late Payment Risk app (specs/app.md 3, 4.2 and 11).

Everything a reviewer changes lives in ``st.session_state``, so two sessions never
affect each other (D-082): the locked dataset, today's run, cut-offs, capacity, draft
count, wrong-password count, selected invoice and page. A reload starts a new session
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

# Spec 11.1: the same pages, in this order, for both datasets.
PAGES = ["Start here", "Today's run", "Invoices", "Evidence and charts", "Trust and limits"]
DATASET_KEYS = ("invoice_set", "ibm_set")
MAX_WRONG_PASSWORDS = 5     # I8: lockout after 5 wrong tries per session
DRAFT_CAP = 5               # I8: drafts per session
DEFAULT_CAPACITY = 10       # 3.3 capacity box default

# Spec 12.1 (D-155): the view toggle. Not a run key: switching view or dataset keeps it, and
# switching view never touches the run, the lock, the date, cut-offs or drafts.
VIEW_MODES = ("IT View", "Business View")
DEFAULT_VIEW_MODE = VIEW_MODES[0]
# Spec 12.3 (D-157): which stored IBM-set score is shown; display only, never re-scores.
SCORE_VIEWS = ("10-day check (history plus notes)", "Invoice-day (history only)", "Side by side")
DEFAULT_SCORE_VIEW = SCORE_VIEWS[0]

# Keys that belong to one dataset's run; Switch dataset clears them (11.1).
RUN_KEYS = ("stage1_scores", "ibm_scores", "run_log", "selected_invoice", "current_draft",
            "draft_text", "draft_msg", "flt_label", "flt_action", "inv_pick", "sl_medium",
            "sl_high", "cutoffs", "cutoff_defaults")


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
    """Set session defaults once. ``today`` is read once per session (11.2): the replay
    date stays fixed for the session even past midnight."""
    state.setdefault("session_id", uuid.uuid4().hex[:12])
    state.setdefault("authenticated", False)
    state.setdefault("wrong_passwords", 0)
    state.setdefault("page", PAGES[0])
    state.setdefault("drafts_used", 0)
    state.setdefault("capacity", DEFAULT_CAPACITY)
    state.setdefault("selected_invoice", None)
    state.setdefault("current_draft", None)
    state.setdefault("today", dt.date.today())
    state.setdefault("dataset", None)
    state.setdefault("run_log", [])
    state.setdefault("view_mode", DEFAULT_VIEW_MODE)
    state.setdefault("score_view", DEFAULT_SCORE_VIEW)


# ---------------------------------------------------------------- view toggle (12.1, 12.3)

def set_view_mode(state: MutableMapping, mode: str) -> None:
    """Change only the wording lens. Nothing else in the state is read or written."""
    if mode not in VIEW_MODES:
        raise ValueError(mode)
    state["view_mode"] = mode


def set_score_view(state: MutableMapping, choice: str) -> None:
    """Choose which stored IBM-set score is shown. Never re-scores."""
    if choice not in SCORE_VIEWS:
        raise ValueError(choice)
    state["score_view"] = choice


# ---------------------------------------------------------------- password

def locked(state: MutableMapping) -> bool:
    return state.get("wrong_passwords", 0) >= MAX_WRONG_PASSWORDS


def record_wrong_password(state: MutableMapping) -> None:
    state["wrong_passwords"] = state.get("wrong_passwords", 0) + 1


# ---------------------------------------------------------------- dataset lock (11.1)

def lock_dataset(state: MutableMapping, dataset: str) -> None:
    """Lock the session to one dataset. Nothing from the other dataset is shown."""
    if dataset not in DATASET_KEYS:
        raise ValueError(dataset)
    state["dataset"] = dataset


def other_dataset(dataset: str) -> str:
    return DATASET_KEYS[1] if dataset == DATASET_KEYS[0] else DATASET_KEYS[0]


def reset_run(state: MutableMapping) -> None:
    """Forget this session's run (scores, run log, selection, filters, cut-offs)."""
    for k in RUN_KEYS:
        state.pop(k, None)
    state["run_log"] = []
    state["selected_invoice"] = None
    state["current_draft"] = None


def switch_dataset(state: MutableMapping) -> str:
    """Switch dataset: unlock, reset this session's run, and activate the other dataset."""
    new = other_dataset(state.get("dataset") or DATASET_KEYS[1])
    reset_run(state)
    state["dataset"] = new
    state["page"] = PAGES[0]
    return new


def has_run(state: MutableMapping) -> bool:
    """True once "Run today's batch" has been clicked for the locked dataset."""
    return bool(state.get("run_log"))


def add_run_line(state: MutableMapping, line: dict) -> None:
    state.setdefault("run_log", []).append(line)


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

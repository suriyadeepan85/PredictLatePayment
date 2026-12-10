"""Per-session state for the Late Payment Risk app (specs/app.md 3, 4.2 and 11).

Everything a reviewer changes lives in ``st.session_state``, so two sessions never
affect each other (D-082): the locked dataset, today's run, cut-offs, capacity, draft
count, wrong-password count, selected invoice and page. A reload starts a new session
and resets the caps (R16, accepted).

The functions here take the state mapping as an argument, so tests can call
them with a plain dict.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import os
import re
import uuid
from pathlib import Path
from typing import MutableMapping

REPO_ROOT = Path(__file__).resolve().parent.parent

# Spec 11.1: the same pages, in this order, for both datasets.
# Spec 13 (D-160): Actions after Invoices.
PAGES = ["Start here", "Today's run", "Invoices", "Actions", "Evidence and charts",
         "Trust and limits"]
DATASET_KEYS = ("invoice_set", "ibm_set")
MAX_WRONG_PASSWORDS = 5     # I8: lockout after 5 wrong tries per session
DRAFT_CAP = 5               # I8: drafts per session
AI_CALL_CAP = 20            # 14.5 (D-165): AI calls per session, drafts and briefs together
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
    state.setdefault("ai_calls_used", 0)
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


# ---------------------------------------------------------------- AI calls (14.5, D-165)

def ai_calls_left(state: MutableMapping) -> int:
    """AI calls left this session (drafts, regenerations and call briefs share the cap)."""
    return max(AI_CALL_CAP - state.get("ai_calls_used", 0), 0)


def count_ai_call(state: MutableMapping) -> None:
    state["ai_calls_used"] = state.get("ai_calls_used", 0) + 1


# ---------------------------------------------------------------- actions (13, D-160, D-031)
# Session-only follow-up work: drafts approved or rejected, the simulated Outbox, follow-up
# status per invoice and the action log. Held per dataset under ACTIONS_KEY, which is not a run
# key: switching view never touches it, and Switch dataset keeps it but the page shows only the
# locked dataset's part (11.1). Nothing here sends, posts or writes a file; the CSV is built in
# memory for the user's own download.

ACTIONS_KEY = "actions"
STATUS_OPTIONS = ("Contacted", "Promised to pay", "Disputed", "Resolved")
NOTE_MAX = 200
EVENTS = {
    "draft_created": "Draft created",
    "draft_approved": "Draft approved",
    "draft_rejected": "Draft rejected",
    "sent_simulated": "Sent (simulated)",
    "status_set": "Status set",
    # 14.6 (D-165): AI events. The detail holds the model name or the reason, never AI text.
    "ai_draft_created": "AI draft created",
    "ai_draft_regenerated": "AI draft regenerated",
    "ai_draft_blocked": "AI draft blocked",
    "ai_unavailable": "AI unavailable",
    "call_brief_created": "Call brief created",
}
LOG_COLUMNS = ("time", "dataset", "event_code", "event", "invoice_id", "customer", "detail", "note")
MASKED_CUSTOMER = re.compile(r"^Customer \d{4}$")
# A company name typed into free text ("Acme Ltd", "Foo Bar Inc."): refused like a known name.
_COMPANY = re.compile(r"\b[A-Z][\w&'.-]*(?:\s+[A-Z][\w&'.-]*)*\s+(?:Inc|Incorporated|LLC|L\.L\.C|"
                      r"Ltd|Limited|Corp|Corporation|Co|Company|GmbH|PLC|plc|LLP|LP|AG|SA|S\.A|"
                      r"Pty|BV|NV|SARL|SpA)\b\.?")


class ActionError(ValueError):
    """An action the rules refuse (send before approval, a name in a note, unknown status)."""


def actions_for(state: MutableMapping, dataset: str) -> dict:
    """This dataset's actions in this session (created empty on first use)."""
    allx = state.setdefault(ACTIONS_KEY, {})
    return allx.setdefault(dataset, {"drafts": {}, "outbox": [], "log": [], "status": {},
                                     "seq": 0})


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _check_customer(customer) -> str:
    c = str(customer or "").strip()
    if not MASKED_CUSTOMER.match(c):
        raise ActionError("customer must be a masked label like 'Customer 0001'")
    return c


def log_event(state: MutableMapping, dataset: str, code: str, invoice_id, customer,
              detail: str = "", note: str = "") -> dict:
    if code not in EVENTS:
        raise ActionError(code)
    a = actions_for(state, dataset)
    a["seq"] += 1
    rec = {"seq": a["seq"], "time": _now(), "dataset": dataset, "event_code": code,
           "event": EVENTS[code], "invoice_id": str(invoice_id),
           "customer": _check_customer(customer), "detail": str(detail), "note": str(note)}
    a["log"].append(rec)
    return rec


def log_newest_first(state: MutableMapping, dataset: str) -> list[dict]:
    return sorted(actions_for(state, dataset)["log"], key=lambda r: r["seq"], reverse=True)


def name_in_text(text: str, names=()) -> bool:
    """True when free text holds a known unmasked customer name or identifier from the app data
    (whole word, any case) or looks like a company name ("Acme Ltd")."""
    t = str(text or "")
    low = t.lower()
    for n in names or ():
        n = str(n).strip()
        if len(n) >= 3 and re.search(rf"(?<!\w){re.escape(n.lower())}(?!\w)", low):
            return True
    return bool(_COMPANY.search(t))


def subject_of(text: str) -> str:
    for line in str(text or "").splitlines():
        if line.lower().startswith("subject:"):
            return line.split(":", 1)[1].strip()
    return ""


def draft_created(state: MutableMapping, dataset: str, draft: dict) -> str:
    """Record a new draft (from app.outreach.draft) and return its id."""
    a = actions_for(state, dataset)
    draft_id = f"d{len(a['drafts']) + 1}"
    a["drafts"][draft_id] = {"draft_id": draft_id, "invoice_id": str(draft["invoice_id"]),
                             "customer": _check_customer(draft.get("customer")),
                             "state": "created", "subject": subject_of(draft.get("text", "")),
                             "text": str(draft.get("text", "")), "created": _now()}
    log_event(state, dataset, "draft_created", draft["invoice_id"], draft.get("customer"),
              f"draft {draft_id}")
    return draft_id


def set_draft_text(state: MutableMapping, dataset: str, draft_id: str, text: str,
                   source: str) -> dict:
    """Replace the text of a new (not yet approved or rejected) draft with an AI version that
    passed the checks (14.1: the AI text replaces only the body and subject shown)."""
    d = actions_for(state, dataset)["drafts"].get(draft_id)
    if d is None or d["state"] != "created":
        raise ActionError("only a new draft can be rewritten")
    d.update(text=str(text), subject=subject_of(text) or d["subject"], source=str(source))
    return d


def brief_of(state: MutableMapping, dataset: str, invoice_id) -> dict | None:
    """The call brief made this session for this invoice, if any (14.5). Reading adds nothing."""
    return (state.get(ACTIONS_KEY, {}).get(dataset, {}).get("briefs") or {}).get(str(invoice_id))


def save_brief(state: MutableMapping, dataset: str, invoice_id, brief: dict) -> dict:
    """Keep a call brief for this session (not a run key: a view switch keeps it)."""
    actions_for(state, dataset).setdefault("briefs", {})[str(invoice_id)] = dict(brief)
    return brief


def approve_draft(state: MutableMapping, dataset: str, draft_id: str, text: str,
                  names=()) -> dict:
    """Approve a created draft with the (possibly edited) text. A text with a customer name is
    refused; only masked labels may appear."""
    d = actions_for(state, dataset)["drafts"].get(draft_id)
    if d is None or d["state"] != "created":
        raise ActionError("only a new draft can be approved")
    if name_in_text(text, names):
        raise ActionError("the draft names a customer; use the masked label only")
    d.update(state="approved", text=str(text), subject=subject_of(text) or d["subject"],
             approved=_now())
    log_event(state, dataset, "draft_approved", d["invoice_id"], d["customer"],
              f"draft {draft_id}: {d['subject']}")
    return d


def reject_draft(state: MutableMapping, dataset: str, draft_id: str) -> dict:
    """Reject (discard) a created draft. A rejected draft can never be sent."""
    d = actions_for(state, dataset)["drafts"].get(draft_id)
    if d is None or d["state"] != "created":
        raise ActionError("only a new draft can be rejected")
    d.update(state="rejected", text="", rejected=_now())
    log_event(state, dataset, "draft_rejected", d["invoice_id"], d["customer"], f"draft {draft_id}")
    return d


def send_simulated(state: MutableMapping, dataset: str, draft_id: str) -> dict:
    """Move an approved draft to the in-session Outbox. Nothing is sent anywhere."""
    d = actions_for(state, dataset)["drafts"].get(draft_id)
    if d is None or d["state"] != "approved":
        raise ActionError("only an approved draft can be sent (simulated)")
    d.update(state="sent", sent=_now())
    item = {"invoice_id": d["invoice_id"], "customer": d["customer"], "time": d["sent"],
            "subject": d["subject"], "draft_id": draft_id}
    actions_for(state, dataset)["outbox"].append(item)
    log_event(state, dataset, "sent_simulated", d["invoice_id"], d["customer"],
              f"draft {draft_id}: {d['subject']}")
    return item


def approved_unsent(state: MutableMapping, dataset: str, invoice_id) -> dict | None:
    """The latest approved, not yet sent draft for this invoice, if any."""
    ds = [d for d in actions_for(state, dataset)["drafts"].values()
          if d["invoice_id"] == str(invoice_id) and d["state"] == "approved"]
    return ds[-1] if ds else None


def set_status(state: MutableMapping, dataset: str, invoice_id, customer, status: str,
               when: dt.date, note: str = "", names=()) -> dict:
    """Record a follow-up status. The note is short free text; a customer name is refused."""
    if status not in STATUS_OPTIONS:
        raise ActionError(f"status must be one of {STATUS_OPTIONS}")
    note = " ".join(str(note or "").split())
    if len(note) > NOTE_MAX:
        raise ActionError(f"the note is longer than {NOTE_MAX} characters")
    if name_in_text(note, names):
        raise ActionError("the note names a customer; use the masked label only")
    if not isinstance(when, dt.date):
        raise ActionError("a date is needed")
    rec = {"invoice_id": str(invoice_id), "customer": _check_customer(customer),
           "status": status, "date": when.isoformat(), "note": note, "time": _now()}
    actions_for(state, dataset)["status"][str(invoice_id)] = rec
    log_event(state, dataset, "status_set", invoice_id, customer, f"{status} on {rec['date']}",
              note)
    return rec


def status_of(state: MutableMapping, dataset: str, invoice_id) -> dict | None:
    return actions_for(state, dataset)["status"].get(str(invoice_id))


_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _csv_safe(value):
    """Neutralise spreadsheet formulas: a text cell starting with = + - @ gets a leading apostrophe."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def log_csv(state: MutableMapping, dataset: str) -> str:
    """The action log as CSV text, newest first, masked labels only (built in memory)."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(LOG_COLUMNS), extrasaction="ignore")
    w.writeheader()
    for r in log_newest_first(state, dataset):
        _check_customer(r["customer"])
        w.writerow({k: _csv_safe(v) for k, v in r.items()})
    return buf.getvalue()

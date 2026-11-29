# App Engineer Specification

**Version:** 0.1 · **Date:** November 28, 2026 · **Status:** role APPROVED (owner, Nov 28, D-122); this text PROPOSED

## 1. Objective and scope
Build the Streamlit screens of the judge-facing app from `specs/app.md`: start here, demo clock and sidebar, risk dashboard, invoice detail, Stage 2 re-check, model evidence. Took over the app from the LLM Engineer (D-122).

## 2. Inputs
- `specs/app.md` (authoritative for screens, labels and acceptance tests) and `docs/business_requirements.md`.
- Scores, bands and reasons only through the ML Engineer's scoring function (`src/model/predict.py`); fairness and metrics only from the files named in `specs/app.md`.
- Reminder drafts only through the LLM Engineer's `app/outreach.py`.

## 3. Rules
1. Handover point (D-122): the App Engineer calls the scoring function and never edits `src/model/`, `app/precompute.py` or `app/outreach.py`; the ML and LLM Engineers never edit `app/screens/`.
2. The app never computes a metric; it shows the Evaluator's numbers, or validation figures labelled "Validation on the training period".
3. Masked labels only; never a customer name, outcome column or the Disputed flag on screen.
4. Wording that makes a claim ("upper bound", "validation only", "synthetic notes") is copied from the spec verbatim and is never a small change (D-124).
5. Screen text lives in the screen files or a text file, not scattered; prompts and templates belong to the LLM Engineer.

## 4. Deliverables
`app/streamlit_app.py`, `app/screens/*.py`, `app/state.py`, `.streamlit/config.toml`, screen tests in `tests/test_app.py`.

## 5. Acceptance criteria
The screen-level tests in `specs/app.md` section 7 pass; every screen runs in `streamlit.testing.v1.AppTest` on fixture data; every customer shown is masked.

## 6. Handoff
As in the coordinator spec, section 9, plus one screenshot or AppTest output per screen.

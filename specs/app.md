# Component Spec: Streamlit App and Outreach Draft

**Version:** 0.3 · **Date:** November 28, 2026 · **Owner:** Suriyadeepan Narayanasamy · **Builder role:** LLM Engineer (app, for now)
**Status:** PROPOSED. Nothing here changes an approved decision. Coordinator settlements are cited "coordinator, Nov 28, T-002" or "coordinator, Nov 28, T-005"; items left for the owner are in section 10.

## 1. Objective and scope
A hosted app that judges open on their own (D-082). It shows which invoices are likely to be paid late, why, how much cash is at risk, and what a collector would do next. Due November 30, 2026; build budget 8 hours or less. The estimate below is 9.0 hours, so the list carries a cut line (coordinator, Nov 28, T-005, M3).

Must list, in D-052 build order (model and core screens, then notes and Stage 2, then outreach). Each step works end to end before the next starts. Everything above the cut line is the minimum hosted-able Stage 1 demo.

| # | Must item | Source | Hours |
|---|---|---|---|
| 1 | Synthetic fixtures for both datasets and tiny fixture bundles (4.10); `src/model/predict.py`; `app/precompute.py` Stage 1 part: loading split from transforms, masked labels, Stage 1 scores and reasons, Stage 1 cut-offs, fairness copy and checks, allow-lists; tests A2, A7, A13, A14 | D-052, P2, P3 | 2.25 |
| 2 | Shell: password, session caps, sidebar with demo clock (the D-030 "control panel"), start-here walkthrough | D-030, D-082 | 1.0 |
| 3 | Risk dashboard with adjustable bands and live estimated cash at risk; invoice detail with plain-word reasons; "review" vs "chase" | D-030, D-085, D-102, D-105 | 1.5 |
| 4 | Model evidence page | D-030, D-071 | 0.5 |
| 5 | Owner-machine precompute run (Stage 1 files) with the checklist in 4.9, smoke run on real files; builder available during the run | P2 | 1.0 |
| | **Cut line: minimum hosted-able Stage 1 demo** (start-here, demo clock, dashboard with bands, invoice detail with reasons, review/chase, evidence page) | | **6.25** |
| 6 | Stage 2: precompute Stage 2 part (population, pinned-notes check, N6 and pattern checks, notes cut-off, Stage 2 cut-offs); re-check screen (precomputed lookup) with the what-if curve; tests A4 to A6 | D-050, D-051, D-103, D-104 | 1.5 |
| 7 | Outreach draft from a fixed template, human approval, log, cap | D-030, D-031, Q-003 | 0.75 |
| 8 | Owner-machine precompute re-run with Stage 2 files (4.9) | P2 | 0.5 |
| | **Total** (tests are written inside each step) | | **9.0** |

| Priority | Item | Source |
|---|---|---|
| Could | Bedrock prompt file and LLM output schema check (only after Q-003 is answered); alerts | D-030, Q-003; coordinator, Nov 28, T-002 |
| Later | Business impact page and IBM setup page: deferred per D-052; a short spec follows after outreach and goes to the owner | D-030, D-052 |

Cut from v0.1 (coordinator, Nov 28, T-002): live Stage 2 re-score, "Regenerate" for drafts, business-unit filter, "+1/+7" on the Stage 2 clock.
Out of scope: retraining, sending any message, AWS resources and uptime (`specs/infrastructure.md`, which carries D-082's "uptime through the judging window"), computing any metric in the app (the Evaluator does that).

## 2. Inputs and dependencies
**Model and fairness files** (from notebooks 06 and 07; not in git; each `.joblib` is a dict `{"model", "numeric", "categorical", ...}` with a `.json` card beside it). Coordinator, Nov 28, T-002 (P1) and T-005 (M2):

| File | Use |
|---|---|
| `models/stage1_xgboost.joblib` (+ `categories`) | Stage 1 scores and reasons, run in precompute only |
| `models/model_b_logistic.joblib` | Stage 2 scores, run in precompute only |
| `models/stage1_fairness.json`, `models/stage2_fairness.json` | D-102 tables written by `fairness_report` in notebooks 06 and 07; copied by precompute, never recomputed (2.1) |
| `models/model_a_logistic.json`, `models/ceiling_logistic.json`, other cards | Figures on the evidence page and in the what-if curve. Model A never scores an invoice in the app (D-071). The ceiling is never loaded or scoring (D-073); its figure is labelled "evaluation-only ceiling model" |

The app loads no model file: every score is precomputed. The status line still reads "Scoring: precomputed (packaged model)" for I4.

**2.1 Fairness files** (coordinator, Nov 28, T-005, M1, M2). Each file is `{"rule", "model", "fold", "flag_share", "limits", "groups"}`; `groups` maps a group column (Stage 1: `business_code`, `hist_group`; Stage 2: `country_code`, `hist_group`) to `{value: {"invoices", "late_rate", "flag_rate", "false_alarm_rate", "miss_rate", "false_alarm_ratio", "flag_vs_own_late", "check"}}`. Values are keys as strings (country code 406 is `"406"`); each table has an `ALL` row; infinite or undefined ratios are stored as `null`. Folds: Stage 1 uses its last rolling-validation fold; Stage 2 uses fold 4, the last rolling-validation fold (inside D-111's folds 2 to 4, which govern headline figures; fold 1 is excluded as a cold start). Precompute copies both files unchanged into `fairness.json` as `{"stage1": ..., "stage2": ...}` and stops unless each has `rule == "D-102"` and `flag_share == 0.2`. It never recomputes the rule, and does not call `group_rates`, `fairness_table` or `fairness_check`.

**Pinned notes for Stage 2** (R4). The saved Model B was trained in `notebooks/build_stage2_notebook.py` on notes from `build(0.7)`: `generate_notes(b, seed=42, late_noted_share=0.3)` (70% of disputes noted by the Stage 2 day, A-008, D-104), masked with `mask_notes(raw, contacts, load_rules("config/masking.yaml"))`, read with `extract(masked)` (rules-based reader, per its card), turned into features with `aggregate(masked, signals, b)`, trained on Stage 2 training invoices known by `CUT_B`. Notebook 05 writes `data/generated/notes_masked.csv` with `generate_notes(b, seed=42)` and the same masking rules. The precompute reads that file and first proves it is the pinned set: it regenerates the pinned notes in memory (never written to disk), masks them, and stops unless the result equals `notes_masked.csv` row for row. It then reads with `extract(masked, reader="rules")` and stops unless those signals equal the default reader's.

**App data files** (written by `app/precompute.py` where the raw data and models exist; the app reads them from `APP_DATA_DIR`, default `app/data/`, git-ignored; the app itself needs no raw data). Coordinator, Nov 28, T-002 (P2). Every file has a column allow-list; precompute fails if any other column is present, and always fails on `name_customer`, `clear_date`, `days_late`, `late`, any settled or payment date, `disputed` or the set label (R6):

| File | Allowed contents |
|---|---|
| `stage1_replay.parquet` | Dataset A replay (open) invoices, 9,654 rows: masked label, invoice ID, amount, posting and due dates, business unit, history group, invoice count, score, top 3 reasons as text |
| `stage2_demo.parquet` | The 320 IBM test invoices in the D-103 population (scores only, no outcomes): masked label, invoice ID, amount, due date, Stage 2 date, country code, history group, signals S1 to S7, Model B score |
| `stage2_notes.parquet` | Masked notes (derived from `notes_masked.csv` only) for those invoices, dated on or before each invoice's Stage 2 date |
| `fairness.json` | Copy of the two T-004 fairness files (2.1): D-102 result per stage and group at the top 20% flagged, with the fold string each file stores |
| `thresholds.json` | Default cut-offs per stage from last rolling-validation fold scores (out-of-fold, D-105; P4) |
| `whatif.json` | Hand-written: the D-112 curve points and range, Model A and ceiling figures, with their source record |

Masked labels ("Customer 0001") are keyed on the customer number, made once in precompute and shared by both stages (Dataset A has several name spellings per number, D-044). IBM customers get masked labels the same way (contract 11).

## 3. Screens
The sidebar always shows the Stage 1 and Stage 2 demo dates, a status line ("Scoring: precomputed"; "Drafts: template", I4) and drafts left this session. The sidebar and demo clock are the D-030 control panel (R9).

### 3.1 Start here
Shown first after the password. Five steps, each with a "Go" button that opens its screen: (1) what the app predicts (late = paid more than 3 days after due); (2) set the demo date; (3) the dashboard and bands; (4) open one invoice and read why; (5) the 10-day re-check and the draft. Until steps 6 and 7 are built, step 5 is hidden. One line: "All data is public or synthetic; customer names are masked."

### 3.2 Demo clock (per session, D-082; P6)
Two dates in `st.session_state`, so judges never affect each other. Stage 1 date (Dataset A years): pick a date, "+1 day", "+7 days", "Reset"; default is the replay set's first posting date. Stage 1 views show invoices posted on or before it. Stage 2 date (IBM years): a plain date picker; default is the earliest Stage 2 date in `stage2_demo.parquet`.

### 3.3 Risk dashboard (Stage 1)
Shown: count and amount per band (high, medium, low), total "estimated cash at risk" (probability × amount, D-085; probabilities run low against actual, D-100), and a table sorted by score: masked customer, invoice ID, amount, due date, probability, band, action.
Actions: two sliders for the medium and high cut-offs, defaulting to `thresholds.json` (D-105: high = riskiest 20%, medium = next 30%); "Reset to defaults"; filter by band or action; click a row for the detail. Totals update live. High must stay above medium; the app blocks a crossing move. When the high cut-off is not the default, a caption reads "Fairness checked at 20% flagged" (m4).

### 3.4 Invoice detail
Shown: masked customer, invoice ID, amount, posting and due dates, probability, band, action, history group, invoice count, and the top 3 reasons in plain words (for example "Paid late on 4 of the last 5 invoices"). Reasons are the top 3 positive XGBoost `pred_contribs` (TreeSHAP, consistent with D-020), mapped through `app/reason_words.yaml`, which turns a feature and its value into a sentence. Computed in precompute; `shap` is not needed.
Actions: "Draft reminder" (high-band "chase" only, 3.7), "Back to dashboard".

### 3.5 Action label (D-102; P5, R2)
Only high-band invoices get an action. A high-band invoice whose group has `check == "REVIEW"` in `fairness.json` shows "review: check before acting" with the reason ("this business unit is flagged far more often than it pays late"); other high-band invoices show "chase". Medium and low show no action label. Groups: business unit and history group (Stage 1); country code and history group (Stage 2). Groups are looked up as `str(value)`; `ALL` rows are skipped; a value missing from the table shows "review" with the reason "this group could not be checked for fairness" (coordinator, Nov 28: unchecked is not the same as passing). The result was computed at 20% flagged and is applied to whatever is in the high band (R12). The app reads only `check`; it does not recompute the rule.

### 3.6 Stage 2 re-check from notes (D-051, D-103; R3)
A lookup, no live scoring. Lists only invoices in `stage2_demo.parquet` (unpaid on their Stage 2 date) whose Stage 2 date is on or before the Stage 2 demo date. Pick one to see: the masked notes dated on or before its Stage 2 date, the signals S1 to S7, the Model B score, its band from the Stage 2 defaults and its action (3.5). Banner: "Synthetic notes anchored to real dispute events" (contract 6, rule 8).
What-if panel, drawn from `whatif.json`: Model B 0.78 at 0% of disputes logged by day −10 to 0.85 at 100%, with the 5-generation range; flat lines for Model A 0.79 and the "evaluation-only ceiling model" 0.87 (figures, not scores, D-071, D-073); the default 70% marked (A-008). Label, verbatim: "Upper bound: the value of knowing early that a dispute was logged, read by a near-perfect rules-based reader. Validation on the training period." (D-104, D-111). No single "gain from notes" number. Switch-over (R11): if `reports/evaluation/metrics.json` holds a Stage 2 curve, show that instead, labelled as the test set.

### 3.7 Outreach draft (D-031, Q-003)
Template only: `app/prompts/outreach_template.txt` fills in masked customer, invoice ID, amount and due date. Offered only for high-band "chase" invoices (Stage 1 or Stage 2); "review" invoices show the reason instead.
Shown: the draft in an editable box and "Nothing is sent. A person approves every message."
Actions: "Approve" (logs), "Discard" (logs). Every generated draft counts toward the cap of 5 per session (I8) and is logged; after that the button is disabled with a message.

### 3.8 Model evidence (O4)
Shown per stage: AUC, PR-AUC, top-20% capture, mean predicted vs actual late rate, the D-102 fairness table from `fairness.json` (not the model cards, R5) with the fold string stored in it, and the what-if curve. Model A and ceiling appear here as figures only.
Until `reports/evaluation/metrics.json` (written by the Evaluator) exists: figures come from the cards' `validation` fields under "Validation on the training period" (Stage 1 per D-100; Stage 2 folds 2 to 4 per D-112; the app's Model B is the seed-42 model inside D-112's range). After: test-set metrics with real outcomes only, from that file. Replay invoices are never in any metric (contract 9, 10).

## 4. Technical requirements
1. Streamlit (`streamlit>=1.28`, pinned in `requirements.txt`), Python 3, one process. Runs locally with `streamlit run app/streamlit_app.py` and in the hosted container unchanged.
2. Layout: `app/streamlit_app.py` (entry, auth, navigation), `app/screens/`, `app/state.py` (both demo dates, cut-offs, draft count, wrong-password count), `app/outreach.py`, `app/precompute.py`, `app/reason_words.yaml`, `app/prompts/outreach_template.txt`, `app/data/` and `logs/` (both git-ignored).
3. Templates are text files under version control (llm_engineer rule 5); no prompt text inside Python.
4. Password from `APP_PASSWORD`; none in the repo. Lockout after 5 wrong tries in a session (I8). Caps and lockout are per session, so a reload resets them: accepted for the demo (R16).
5. `.streamlit/config.toml` sets `client.showErrorDetails = false`. Data loaded once with `st.cache_resource` from `APP_DATA_DIR` (default `app/data/`).
6. No names shown (D-017, contract 11): the app reads only masked labels; precompute drops `name_customer` and fails if it reaches an output.
7. Notes safety (R7): precompute reads notes only from a path ending `notes_masked.csv`, refuses any path containing `notes_raw`, re-runs the N6 check (`leftover_pii` with the regenerated contacts) plus a pattern check for emails and phone numbers on `stage2_notes.parquet`, and stops if anything is found.
8. Draft log: one JSON line per draft to `logs/outreach_drafts.jsonl` (time, session ID, invoice ID, masked label, "template", action). No names, no note text. The log is lost on container restart: accepted for the demo (R17).
9. Owner-machine checklist (each precompute run): models, fairness files and raw files present; `load_a`/`load_b` run with `check_sha=True` and pass; notebook 05 output present (Stage 2 run); precompute runs with no stop (fairness rule and flag share, allow-lists; Stage 2 run adds pinned-notes match and N6); report the replay high-band share for G3; copy `app/data/` to the build.
10. Precompute structure (coordinator, Nov 28, T-005, M4): `load_inputs(paths)` is the only function that touches disk; it calls `load_a(path, check_sha=True)` and `load_b(path, check_sha=True)` (`_check_sha` enforces SHA-256), reads the bundles, the two fairness files and `notes_masked.csv`. `build(frames, bundles, fairness, notes) -> dict[str, DataFrame | dict]` and its helpers are pure transforms with all checks; `write(files, out_dir)` writes them. Tests call `build` directly with fixture frames, so no SHA check runs in tests. Fixture bundles are tiny models trained on synthetic rows inside a pytest fixture, in the same `{"model", "numeric", "categorical", ...}` shape (A7 fixes their size or coefficients so expected scores can be worked out by hand); fixture fairness files are small dicts in the same shape as 2.1. AppTest (A11) sets `APP_DATA_DIR` to a fixture folder written by `build` and `write`.

## 5. Interface
Existing functions, all called by precompute only: `src.model.train`: `stage1_frame`, `xgb_matrix`, `ibm_inputs`, `ibm_frame`, `stage2_population`, `known_by`, `rolling_validation` (last-fold scores for cut-offs only). `src.features.notes`: `extract`, `aggregate`. `src.data`: `load_a`, `load_b`, `generate_notes`, `load_rules`, `mask_notes`, `leftover_pii`. The D-102 functions (`group_rates`, `fairness_table`, `fairness_check`, `fairness_report`) run in notebooks 06 and 07 only.
New (coordinator, Nov 28, T-002, P3): `src/model/predict.py` with `load_bundle(path) -> dict`, `score(bundle, df) -> ndarray`, `reasons(bundle, df, words, top=3) -> list[list[str]]`. `app/precompute.py`: `load_inputs`, `build`, `write` (4.10). `app/outreach.py`: `draft(invoice: dict) -> dict` returning `{"text", "source"}`; `log_draft(draft, action, session_id)`.

## 6. Constraints (from the approved contract)
- Masked labels in every user-facing view; no raw names in the app or logs (contract 11).
- Notes come from `notes_masked` only (contract 6, D-088).
- Stage 2 uses only notes dated on or before the Stage 2 date, and only invoices unpaid on that date (contract 4, D-103).
- The Disputed flag is never a model input and never in an app file (contract 10, rule 4).
- No outcome column for any invoice in an app file; replay invoices never in any metric (contract 10, rule 6).
- Stage 2 results are labelled as synthetic notes anchored to real dispute events (contract 6, rule 8).

## 7. Testing requirements
All run with `pytest` on small synthetic fixtures (4.10), without raw data, notebook models, AWS or a browser.

| Test | Pass condition |
|---|---|
| A1 Bands | Moving cut-offs changes band counts and cash at risk exactly; defaults match `thresholds.json`; a crossing move is blocked; the m4 caption shows only off-default |
| A2 No names, no outcomes | `build` fails if `name_customer`, a non-masked label, an outcome column, a payment date or `disputed` reaches any app file |
| A3 Action label | High band, `REVIEW` group: "review"; high band, `ok` group: "chase"; integer group value found via its string key; `ALL` row ignored; medium and low: no label, no draft button |
| A4 Stage 2 cut-off | Notes dated after the Stage 2 date are absent from `stage2_notes.parquet` and do not change the score |
| A5 Stage 2 population | Only invoices unpaid on their Stage 2 date reach `stage2_demo.parquet` (D-103) |
| A6 Notes safety | A planted `@example.com` email or `555` number in the notes stops precompute; a `notes_raw` path is refused |
| A7 Precompute output | On a 6-invoice fixture, `build` output equals expected values written in the test without precompute code: Stage 1 scores from a one-stump XGBoost fixture (sigmoid of its dumped leaf margin); masked labels by customer number, cut-offs and bands as literals; `fairness.json` equal to the two fixture files; a fairness file with `rule != "D-102"` or `flag_share != 0.2` stops `build`. Step 6 adds Stage 2: Model B fixture with coefficients set to fixed values, scores from the logistic formula |
| A8 Draft content | Every draft has the right invoice ID, amount and due date and no word from a banned list (legal, threat) |
| A9 Draft cap and log | The 6th draft in a session is refused; every draft writes one log line with no name or note text |
| A10 Password | Wrong password shows nothing; 5 wrong tries lock the session |
| A11 Smoke | `streamlit.testing.v1.AppTest` with `APP_DATA_DIR` on fixture files runs every screen, including each "Go" button, with no exception |
| A12 Clock | Two sessions keep separate dates and counts; default dates are the first replay posting date and the earliest Stage 2 date |
| A13 Zero late rate (m1) | In `tests/test_fairness.py`: a never-late group with all invoices flagged is `REVIEW` when its false-alarm ratio is above 1.25; a never-late, never-flagged group is `ok`; both ratios are `null` in `fairness_report` |
| A14 Invoice level (m2) | In `tests/test_fairness.py`: 10 invoice rows, exactly 2 flagged by `group_rates`; `fairness_table` gives hand-computed rates, false-alarm ratios against the `ALL` row, and checks |

## 8. Acceptance criteria
1. A1 to A14 pass (covers live sliders and D-105 defaults).
2. Owner machine: precompute completes the 4.9 checklist and the app runs on the replay set without errors (llm_engineer section 5).
3. Every customer shown is masked.
4. Every draft names the invoice, amount and due date correctly, has no threat or legal language, and is shown for approval before anything else.
5. The what-if curve carries the upper-bound label; the evidence page labels validation figures as validation.
6. No screen shows Model A or ceiling scores for an invoice.

## 9. Deliverables
`app/streamlit_app.py`, `app/screens/*.py`, `app/state.py`, `app/outreach.py`, `app/precompute.py`, `app/reason_words.yaml`, `app/prompts/outreach_template.txt`, `.streamlit/config.toml`, `src/model/predict.py`, `tests/test_app.py` with fixtures, A13 and A14 in `tests/test_fairness.py`, 3 sample drafts in the handoff.

## 10. Evidence and open issues
Evidence: `reports/T-002_review.md`, `reports/T-005_review.md`; D-071, D-082, D-085, D-102 to D-105 (APPROVED); D-030, D-031, D-052, D-100, D-111, D-112 (PROPOSED); `src/model/train.py` `fairness_report`, `fairness_check`; `src/data/load.py` `load_a`, `load_b`; `notebooks/build_notes_notebook.py` lines 30-41; `notebooks/build_stage2_notebook.py` lines 41-49, 146; `specs/infrastructure.md` I4, I8.

Settled by the coordinator (Nov 28, T-002), recorded as PROPOSED: P1 Stage 1 XGBoost, Stage 2 Model B logistic, no Model A scoring; P2 precompute builds `app/data/`; P3 `src/model/predict.py`; P4 out-of-fold cut-offs; P5 actions and drafts for the high band only; P6 two demo dates; O1 Stage 2 demo on test invoices, scores only; O4 `reports/evaluation/metrics.json`; O5 D-102 for both stages (notebook 06 fixed in T-004); O6 later pages deferred. D-073 is read as "never loaded or scoring", so the ceiling's validation figure may be shown.
Settled by the coordinator (Nov 28, T-005), recorded as PROPOSED: M1 Stage 2 fairness on fold 4; M2 fairness copied, never recomputed; M3 9.0-hour estimate with a cut line; M4 precompute split, fixture bundles, `APP_DATA_DIR`, new A7; m1 to m6 as in the change log.

Open for the owner:
- Budget: the estimate (9.0 h) is 1 hour over the 8-hour budget. Above the cut line is 6.25 h. The owner decides whether to accept 9 hours or ship at the cut line if time runs out.
- Q-020 Stage 2 fairness rule: the app reads `fairness.json` whichever rule is chosen. Stage 2 group results come from the notebook 07 re-run under D-102.
- Q-003 Bedrock: drafts stay template until answered; the Bedrock prompt and schema check are Could.
- Q-001 hosting waits on it. A local run is a fallback only: D-082 requires hosting, and only the owner can relax that.

## Change log
| Date | Change |
|---|---|
| Nov 28, 2026 | v0.1: first draft (T-001) |
| Nov 28, 2026 | v0.2: fixes from review T-002 (R1 to R8 and minors), coordinator settlements P1 to P6, O1, O4 to O6; Stage 2 made a lookup; notes pinned; 7-hour Must list (T-003) |
| Nov 28, 2026 | v0.3: fixes from review T-005 (T-006): Stage 2 fairness on fold 4 (M1); fairness files copied and checked, never recomputed (M2); 9.0-hour estimate with cut line at 6.25 h (M3); precompute split, fixture bundles, `APP_DATA_DIR`, A7 rewritten (M4); A13, A14 (m1, m2); stale 406 line dropped (m3); off-default fairness caption (m4); last-fold cut-offs (m5); `.gitignore` clause dropped (m6) |

# Component Spec: Streamlit App, Scoring and Outreach Draft

**Version:** 0.7 · **Date:** December 10, 2026 · **Owner:** Suriyadeepan Narayanasamy · **Builders (D-122):** ML Engineer (scoring, precompute, notebook outputs), App Engineer (screens, state, AppTest), LLM Engineer (drafts)
**Status:** Owner decisions D-117 to D-125 and D-155 to D-160 APPROVED; this text PROPOSED until the owner check. Coordinator settlements are cited "coordinator, Nov 28, T-00x"; spec-author proposals are marked "(T-007 proposal)" and listed in section 10.

## 1. Objective and scope
A hosted app that judges open on their own (D-082), for a billing manager and a technical reviewer (business req. 1). It shows which invoices are likely to be paid late, why, the estimated late-payment exposure (D-118), what a collector would consider next, how notes change the picture (D-117), and whether the models work. Due November 30, 2026. Build order (D-121): Stage 1 (ML then App), model evidence page, Stage 2 side by side, reminder drafts. Each step works end to end before the next starts.

| # | Step (owner) | Content | Hours |
|---|---|---|---|
| 1a | Stage 1 scoring (ML) | Fixtures and fixture bundles (4.10); `src/model/predict.py` `score` and logistic reasons; `app/reason_words.yaml`; `app/precompute.py` Stage 1 part (masked feature rows, cut-offs, fairness copy and checks, allow-lists, manifest); notebook 06 re-run writes logistic fairness; tests A2, A7, A13, A14 | 3.0 |
| 1b | Stage 1 screens (App, from fixtures in parallel with 1a) | Shell, password, sidebar, demo clock with lower limit, start here; dashboard (exposure, labels, sort, sliders, summary); invoice detail with reasons; actions; capacity box; tests A1, A3, A10 to A12, A18 | 3.25 |
| 1c | Owner-machine run 1 (ML, App on call) | Checklist 4.9, Stage 1 files; smoke run on real files | 0.75 |
| 2a | Evidence inputs (ML) | Notebooks 06 and 07 write `models/validation_metrics.json` (2.2): counts, precision and recall at the high cut-off, calibration groups, Model A vs B bootstrap, XGBoost comparison, integrity fields; notebook 07 writes the Model A fairness file | 2.0 |
| 2b | Evidence page (App) | Section 3.8; test A16 | 1.5 |
| 3a | Stage 2 scoring (ML) | Stage 2 precompute (population, Model A feature rows, pinned-notes check, N6 and pattern check); `score` for Model A and Model B with live notes; tests A4 to A6, A17 | 1.5 |
| 3b | Stage 2 screen (App) | Section 3.6 side by side, queue, what-if; test A15 | 1.5 |
| 3c | Owner-machine run 2 (ML) | Checklist 4.9 with Stage 2 and metrics files | 0.5 |
| 4 | Drafts (LLM; button by App) | Section 3.7; tests A8, A9 | 0.75 |
| | **Total effort** (tests written inside each step) | ML 7.75, App 6.25, LLM 0.75 | **14.75** |

Elapsed time with the three roles in parallel is about 8.5 to 9.5 hours (ML path 1a, 1c, 2a, 3a, 3c = 7.75 h, plus integration of 3b and drafts after run 2). This is over the 8-hour budget of v0.3 (section 10).
**Drop list, in order** (first two owner-approved, D-121; the rest are T-007 proposals for the owner): (1) capacity box, A18 (0.25 h); (2) calibration table (0.5 h across ML and App); (3) drafts, step 4 (0.75 h); (4) Model A vs B bootstrap interval, keeping the differences labelled "reliability not tested" (0.5 h). **Minimum demo** = steps 1a to 2b.
Left out on purpose (D-121): changing the grace period in the app (needs retraining, Q-005); "payment received" for test invoices before the Evaluator's pass. Also out: retraining, sending any message, the SageMaker endpoint and its switch (D-120), AWS resources and uptime (`specs/infrastructure.md`), computing any metric in the app (the Evaluator does that), business impact and IBM setup pages (deferred, D-052).

## 2. Inputs and dependencies
**Model files** (from notebooks 06 and 07; not in git; each `.joblib` is a dict `{"model", "numeric", "categorical", ...}` with a `.json` card). Read from `MODEL_DIR` (default `models/`); the owner-machine run copies the three bundles to the build.

| File | Use |
|---|---|
| `stage1_logistic.joblib` | Stage 1 scores and reasons, live in the app (D-119, D-120) |
| `model_a_logistic.joblib` | Stage 2 "History only", live (D-117) |
| `model_b_logistic.joblib` | Stage 2 "History plus notes", live (D-117); the seed-42 model inside D-112's range |
| `stage1_xgboost.json`, `ceiling_logistic.json`, other cards | Figures only: XGBoost in the evidence comparison (D-119); the ceiling is never loaded or scoring (D-073), labelled "evaluation-only ceiling model" |

Cards hold `validation` with `auc`, `pr_auc`, `top20_capture` only (averaged over folds); every other evidence figure comes from 2.2.

**2.1 Fairness files** (coordinator, Nov 28, T-005, M1, M2; extended for D-117, D-119). Written by `fairness_report` in the notebooks: `models/stage1_fairness.json` (notebook 06, re-run for `stage1_logistic`; today's file holds XGBoost), `models/stage2_fairness.json` (Model B) and `models/stage2a_fairness.json` (Model A, new, notebook 07, same function and fold). Each is `{"rule", "model", "fold", "flag_share", "limits", "groups"}`; `groups` maps a group column (Stage 1: `business_code`, `hist_group`; Stage 2: `country_code`, `hist_group`) to `{value: {"invoices", "late_rate", "flag_rate", "false_alarm_rate", "miss_rate", "false_alarm_ratio", "flag_vs_own_late", "check"}}`; values are string keys (`"406"`); each table has an `ALL` row; infinite or undefined ratios are `null`. Folds: Stage 1 its last rolling-validation fold; Stage 2 fold 4 (inside D-111's folds 2 to 4; fold 1 is a cold start). Precompute copies the three files unchanged into `fairness.json` as `{"stage1", "model_a", "model_b"}` and stops unless each has `rule == "D-102"`, `flag_share == 0.2` and `model` equal to the bundle it describes (`stage1_logistic`, `model_a_logistic`, `model_b_logistic`). It never recomputes the rule and does not call `group_rates`, `fairness_table` or `fairness_check`.

**2.2 Validation metrics file** (ML Engineer; T-007 proposal for name and shape). Notebooks 06 and 07 write `models/validation_metrics.json`: for each of `stage1`, `stage1_xgboost`, `model_a`, `model_b`: `fold`, `invoices`, `late`, `auc`, `pr_auc`, `high_cutoff`, `precision_high`, `recall_high`, `top20` (`flagged`, `late_in_top20`, `late_total`, `capture`), `mean_predicted`, `actual_late_rate`, `calibration` (list of `{"group", "invoices", "mean_predicted", "actual_rate"}`), `card_validation` (the card's averaged figures). `b_vs_a`: for `auc`, `pr_auc`, `top20_capture`: `a`, `b`, `diff`, `diff_pp`, `ci_low`, `ci_high` (95% bootstrap on the same fold-4 IBM-set invoices, fixed seed, `resamples`), plus `late_caught_diff` (late invoices in the top 20%, B minus A, the practical-significance line). `integrity` per stage: `evaluation_period`, `data_cutoff`, `outcome_definition`, `model_version` (model name and card `data_sha256`), `population`, `method`, `limitations` (list). Stage 1 counts are the last fold (4,420 invoices, 676 late, D-126). Precompute copies it to `metrics.json` and stops if a required key is missing. Test-set figures come only from the Evaluator's `reports/evaluation/metrics.json` (O4).

**Pinned notes for Stage 2** (R4, D-125). Model B was trained in `notebooks/build_stage2_notebook.py` on notes from `generate_notes(b, seed=42, late_noted_share=0.3)` (70% of disputes noted by the Stage 2 day, A-008, D-104), masked with `mask_notes(raw, contacts, load_rules("config/masking.yaml"))`, read with `extract(masked)` (rules reader), featured with `aggregate(masked, signals, b)`. The masked file is committed as `data/synthetic/notes_masked.csv` (D-125); the raw notes stay local. Precompute proves it is the pinned set: it regenerates the seed-42 notes in memory (never written), masks them, and stops unless the result equals the committed file row for row; it stops unless `extract(masked, reader="rules")` equals the default reader's signals; it runs the N6 and pattern checks (4.7); it records the file's SHA-256 in `manifest.json`.

**App data files** (written by `app/precompute.py` on the owner's machine; read from `APP_DATA_DIR`, default `app/data/`, git-ignored; the app needs no raw data). Precompute only prepares inputs that need raw data (D-120); it writes no scores. Every file has a column allow-list; precompute fails on any other column, and always on `name_customer`, `clear_date`, `days_late`, `late`, any settled or payment date, `disputed` or the set label (R6):

| File | Allowed contents |
|---|---|
| `stage1_rows.parquet` | Replay (open) invoices of the invoice set: masked label, invoice ID, posting date, due date, amount, currency, business unit, history group, invoice count, and the Stage 1 bundle's input columns computed as of each posting date |
| `stage2_rows.parquet` | IBM-set invoices in the D-103 population (unpaid on their Stage 2 date; no outcomes): masked label, `customer_key` (salted one-way hash, join key for notes only, never shown; D-136), invoice ID, amount, invoice date, due date, Stage 2 date, country code, history group, and Model A's input columns (no note signals, no Disputed flag) |
| `fairness.json` | Copy of the three fairness files (2.1) |
| `metrics.json` | Copy of `validation_metrics.json` (2.2) |
| `thresholds.json` | Default cut-offs for `stage1`, `model_a`, `model_b` from last-fold scores (D-105, m5; Stage 1 today high ≥ 0.141, medium ≥ 0.059, D-126), with the fold; `cad_to_usd: 0.75` (coordinator, Nov 28, T-007: approximate 2019 to 2020 average; owner assumption) |
| `whatif.json` | Hand-written: D-112 curve points and range, Model A and ceiling figures, with source record |
| `manifest.json` | SHA-256 of `notes_masked.csv` and the three bundles; precompute date; first replay posting date |

Masked labels ("Customer 0001") are keyed on the customer number, made once in precompute and shared by both sets (D-044, contract 11). Names: "the invoice set" (Kaggle, Stage 1) and "the IBM set" (Stage 2) (D-117).

## 3. Screens
**Sidebar (business req. 3; D-030 control panel, R9):** "Late Payment Risk"; the two demo dates (3.2); status lines "Scoring: live, in-app model" and "Drafts: template" (I4); drafts left this session; navigation: Start here, Dashboard, Invoice detail, Stage 2 re-check, Model evidence. **Source tags** used throughout: "Actual (public data)", "Synthetic", "What-if (hypothetical)". Every customer is a masked label.

### 3.1 Start here (business req. 4)
Shown first after the password. Short sections: what is predicted (whether an invoice will be paid late); the late definition ("more than 3 days after the due date"; fixed in this app, D-121); when predictions are made (Stage 1 on the posting date; Stage 2 ten days before due, using notes up to then); Stage 1 vs Stage 2 ("the invoice set" vs "the IBM set", different invoices); how to read a probability ("an estimate, not a guarantee"); the actions chase / review / monitor (3.5); how to read the evidence (validation vs test, 3.8); the source tags. Five steps with "Go" buttons: (1) set the demo date; (2) the dashboard and labels; (3) open one invoice and read why; (4) the Stage 2 re-check; (5) the model evidence. A step whose screen is not built is hidden. Line: "All data is public or synthetic; customer names are masked."

### 3.2 Demo clock (per session, D-082; P6)
Two dates in `st.session_state`, so judges never affect each other. Stage 1 date: date picker, "+1 day", "+7 days", "Reset"; default and lower limit are the first replay posting date from `manifest.json` (training-period dates never selectable; a move below it is blocked). Stage 1 views show invoices posted on or before it; "days until due / overdue" counts from it. Stage 2 assessment date: a plain picker; default the earliest Stage 2 date among the test-period invoices (2013-07-21; D-137, D-141), so the queue is never empty at the start.

### 3.3 Risk dashboard (Stage 1; D-118, business req. 5)
Probabilities come from `score("stage1", rows)`, cached per session; sliders never rescore (business req. 5B). Exposure = amount (USD) × probability; CAD amounts × 0.75 with a "CAD converted" tag; the rate is shown on screen.
**Summary:** count and total value per band; total outstanding value; total "estimated late-payment exposure" with the line "Exposure = amount (USD) × probability of late payment; an expected amount, not a loss"; number needing follow-up (the high band). Total value is never called "at risk".
**Cut-offs:** sliders for medium and high, defaults from `thresholds.json`, current values shown, "Reset to defaults"; high must stay above medium (a crossing move is blocked). Line under the sliders: "Likely late: N invoices, X% of total exposure". Off default, caption "Fairness checked at 20% flagged" (m4). Bands apply to the dashboard and the detail alike.
**Table** (columns in order): masked customer, invoice ID, posting date, due date, days until due / overdue, amount (USD, "CAD converted" tag), probability, "Exposure (amount × probability)", label ("Likely late" / "Watch" / "Likely on time"), action, dispute status ("not available" for the invoice set). Sorted by band (high first), then exposure. Filter by label or action; click a row for the detail.
**Capacity box** (business req. 5D; drop 1): "We can follow up on N invoices today" (number input, default 10) highlights the first N rows of the sorted table.

### 3.4 Invoice detail (business req. 6)
Invoice: masked customer, invoice ID, amount (USD with tag), posting and due dates, status "Open; outcome not yet known", payment history (history group, invoice count). Assessment: probability, label, action with its meaning, model ("Stage 1, logistic regression"), assessed as of the posting date, scored at the current time. Reasons: 3 to 5 positive contributions of the logistic model (coefficient × transformed value, largest first; fewer if fewer are positive, with "No other factor raised this estimate"), mapped to words by `app/reason_words.yaml` and shown under "Payment history" and "This invoice" (e.g. "Paid late on 4 of the last 5 invoices"). Operational context: "No notes or dispute data for the invoice set". Actions: "Draft reminder" (3.7), "Back to dashboard".

### 3.5 Action label (D-102; P5, R2; business req. 5C)
High band: "chase" ("Consider a proactive payment reminder or customer follow-up"), or "review: check before acting" ("Investigate the invoice before deciding on a collection action") when its group has `check == "REVIEW"` in `fairness.json`, with the reason ("this business unit is flagged far more often than it pays late"). Medium and low: "monitor" ("No immediate intervention is required"). Groups: business unit and history group (Stage 1); country code and history group (Stage 2, using the table of the model that made the score). Look up `str(value)`; skip `ALL`; a missing value shows "review" with "this group could not be checked for fairness" (unchecked is not passing). The group result was computed at 20% flagged and applies to whatever is in the high band (R12). The app reads only `check`.

### 3.6 Stage 2 re-check (D-117, D-103; business req. 7)
Banner explains the two stages and: "Both scores are for the same IBM-set invoice, never the invoice set."
**Queue:** only the 320 test-period invoices in `stage2_rows.parquet` (invoice date on or after the test boundary, never used in training; D-137) whose Stage 2 date is on or before the Stage 2 demo date: masked customer, invoice ID, due date, Stage 2 date, History-only probability, status ("Re-check due; unpaid on its Stage 2 date").
**Side by side** for the picked invoice, from `score("model_a", row)` and `score("model_b", row, notes)`: rows probability, label, action, exposure; columns "History only" (assessed as of the invoice date) and "History plus notes" (assessed on the Stage 2 date). Bands use each model's default cut-offs (no sliders). Wrong-way note, one sentence (D-141): "Notes can move a single invoice's score the wrong way; on the evidence page, the gain from notes is not statistically reliable." (second clause only while every Model A vs B interval includes zero). What changed, two labelled parts (D-141): "Signals that read yes" and "What moved the score" (Model B's "Notes" reasons, including the absence of notes); no other cause is claimed.
**Notes timeline:** masked notes dated on or before the Stage 2 date, each labelled "Synthetic note, anchored to a real dispute event" (contract 6, rule 8).
**Signals:** open dispute, missing PO or contact (D-141), promise to pay, escalation (and the other S1 to S7 signals in `specs/note_features.md`) as yes / no / "not available" when the invoice has no notes; display only, the model input is unchanged (missing is never "no").
**What-if panel** from `whatif.json`, tagged "What-if (hypothetical)": Model B 0.78 at 0% of disputes logged by the Stage 2 day to 0.85 at 100%, with the 5-generation range; flat lines for Model A 0.79 and the "evaluation-only ceiling model" 0.87 (figures, not scores, D-073); 70% marked (A-008). Label, verbatim: "Upper bound: the value of knowing early that a dispute was logged, read by a near-perfect rules-based reader. Validation on the training period." (D-104, D-111). No single "gain from notes" number. Switch-over (R11): if `reports/evaluation/metrics.json` holds a Stage 2 curve, show it instead, labelled as the test set.

### 3.7 Outreach draft (D-031, Q-003; business req. 6)
From `draft(invoice)` only. Template `app/prompts/outreach_template.txt` fills masked customer, invoice ID, amount and due date. Offered for high-band "chase" invoices: Stage 1, and Stage 2 by the "History plus notes" action (T-007 proposal). Never while the open-dispute signal is yes (button replaced by "Open dispute: no reminder"); a warning when escalation is yes; Stage 1 shows "Dispute status not available for the invoice set; check before approving". Shown in an editable box with "Draft only. Nothing is sent. A person approves every message." Actions "Approve", "Discard" (both logged). Cap 5 per session (I8); then the button is disabled with a message.

### 3.8 Model evidence (business req. 8; D-120)
Every number is read from `metrics.json`, `fairness.json` or the cards; the app computes none. Each metric has a plain-language line beside it.
**Progression:** Training (done), Validation (done, "Validation on the training period"), Test set ("waiting for the Evaluator" until `reports/evaluation/metrics.json` exists; then its figures with real outcomes), Open invoices ("forecast only, no accuracy claim"; replay invoices are never in any metric).
**Stage 1 and Stage 2 side by side** (Stage 1 logistic; Stage 2 Model B, with Model A beside it): AUC, PR-AUC, precision and recall at the high cut-off, top-20% capture as a worked calculation with real counts ("Of the 676 invoices that turned out late on the last fold, 451 were in the riskiest 20%: 451 ÷ 676 = 66.7%"), predicted vs actual late rate, invoices evaluated, fold string; the card's fold-averaged figure beside it. Plain lines say what is measured: capture is "share of all late invoices found by checking the riskiest 20%"; precision is "of the invoices labelled Likely late, the share actually late"; never "X% of chased invoices will be late" for capture.
**Does Stage 2 add value:** only Model A vs Model B on the same IBM-set invoices: values, absolute and percentage-point differences, bootstrap interval, "not statistically reliable" when the interval includes zero, and the practical line from `late_caught_diff`. Disclosure: "Stage 1 (the invoice set) and Stage 2 (the IBM set) are different invoices; their figures are not compared directly."
**Stage 2 tag (contract section 6, rule 8; review T-022 M1):** a visible caption, outside any expander, above every Stage 2 result block (Model B and Model A blocks, the A vs B table, Stage 2 calibration and fairness tables): "10-day check figures use synthetic notes anchored to real dispute events; the gain is an upper bound." (renamed from "Stage 2 figures…" under D-149 names; QA T-032 M1) The Stage 1 block is tagged "Actual (public data)".
**Calibration** (drop 2): table of probability groups, predicted vs actual rate and invoice count, with the line on whether a 70% estimate means about 70% late, and "Estimates in this range run a little low" wherever a group's average estimate is more than 5 points below its actual rate with at least 30 invoices (D-140).
**Fairness** (all three tables): group, invoice count, false-alarm ratio, flag rate vs own late rate, comparison with `ALL`, status OK / REVIEW, why flagged (the two D-102 conditions with the stored ratios), "small sample" when under 30 invoices (coordinator, Nov 28, T-007), fold string.
**Evaluation integrity** per stage from `integrity`, plus test-set status.
**XGBoost vs logistic:** both from `metrics.json` with the reason (D-119: logistic catches slightly more late invoices in the riskiest 20%, 63.4% vs 62.8% averaged; one probability per invoice).

## 4. Technical requirements
1. Streamlit (`streamlit>=1.28`, pinned), Python 3, one process; `streamlit run app/streamlit_app.py` locally and in the hosted container unchanged.
2. Layout: `app/streamlit_app.py`, `app/screens/`, `app/state.py` (dates, cut-offs, capacity, draft count, wrong-password count) (App); `src/model/predict.py`, `app/precompute.py`, `app/reason_words.yaml` (ML); `app/outreach.py`, `app/prompts/` (LLM); `app/data/`, `logs/` git-ignored. Handover rule (D-122): screens get scores, reasons, signals and notes only from `score(...)` and drafts only from `draft(...)`; nobody edits another role's files.
3. Templates are text files under version control; no prompt text in Python.
4. Password from `APP_PASSWORD`; none in the repo. Lockout after 5 wrong tries per session (I8); a reload resets caps (R16, accepted).
5. `.streamlit/config.toml` sets `client.showErrorDetails = false`. Data and bundles loaded once with `st.cache_resource`.
6. No names (D-017, contract 11): only masked labels reach the app; precompute drops `name_customer` and fails if it reaches an output.
7. Notes safety (R7, D-125): notes are read only from a path ending `notes_masked.csv`; any path containing `notes_raw` is refused, both in precompute and in `predict.load_notes`. Precompute runs the N6 check (`leftover_pii` with the regenerated contacts) and a pattern check for emails and phone numbers, and stops if anything is found. At start-up the app refuses a notes file whose SHA-256 differs from `manifest.json`.
8. Draft log: one JSON line per draft to `logs/outreach_drafts.jsonl` (time, session ID, invoice ID, masked label, "template", action); no names, no note text; lost on restart (R17, accepted).
9. Owner-machine checklist (each run): bundles, fairness files (logistic Stage 1, Model A, Model B), `validation_metrics.json` and raw files present; `load_a`/`load_b` with `check_sha=True` pass; precompute runs with no stop (fairness rule, flag share and model names, allow-lists, metrics keys; run 2 adds pinned-notes match and N6); report the replay high-band share; copy `app/data/` and the three bundles to the build.
10. Precompute structure (M4): `load_inputs(paths)` is the only function that touches disk (`load_a`/`load_b` with SHA-256, bundles, fairness and metrics files, notes). `build(frames, bundles, fairness, metrics, notes) -> dict` and helpers are pure, with all checks; `write(files, out_dir)` writes. Tests call `build` with fixture frames. Fixture bundles are tiny logistic models with fixed coefficients, in the real bundle shape, built in a pytest fixture; fixture fairness and metrics files are small dicts in the real shapes. AppTest sets `APP_DATA_DIR` and `MODEL_DIR` to fixture folders written by `build` and `write`.

## 5. Interface
Existing, used by precompute or `predict.py` only: `src.model.train`: `stage1_frame(a)`, `rolling_validation(train_df, n_splits=5, kinds=..., numeric=..., categorical=..., label=None)` (last-fold scores for cut-offs), `ibm_frame(b, note_features)`, `stage2_population(df)`. `src.features.notes`: `extract(notes, reader="rules", client=None, model_id=None)`, `aggregate(notes, signals, invoices)`. `src.data`: `load_a`, `load_b`, `generate_notes`, `load_rules`, `mask_notes`, `leftover_pii`. `group_rates`, `fairness_table`, `fairness_check`, `fairness_report` run in notebooks 06 and 07 only.
New, ML Engineer, `src/model/predict.py`: `load_bundle(path) -> dict`; `load_notes(path, expected_sha256) -> DataFrame` (4.7 guards); `score(model, rows, notes=None) -> DataFrame` with `model` in `{"stage1", "model_a", "model_b"}`, returning `invoice_id`, `probability`, `reasons` (list of `{"group", "text"}`, groups "Payment history", "This invoice", "Notes"), and for `model_b` also `signals` (name to "yes" / "no" / "not available") and `notes` (masked notes dated on or before the Stage 2 date). For `model_b`, `score` runs `extract` and `aggregate` on the notes (cached by file hash). Today `score` calls the in-app bundle; it is the single hook for a SageMaker endpoint later, with no visible switch until one exists (D-120). `app/precompute.py`: `load_inputs`, `build`, `write`.
New, LLM Engineer, `app/outreach.py`: `draft(invoice: dict) -> dict | None` returning `{"text", "source"}`, `None` when the open-dispute signal is yes; `log_draft(draft, action, session_id)`.

## 6. Constraints (from the approved contract)
- Masked labels in every view; no raw names in the app or logs (contract 11).
- Notes come from `notes_masked` only (contract 6, D-088, D-125).
- Stage 2 uses only notes dated on or before the Stage 2 date, and only invoices unpaid on that date (contract 4, D-103).
- The Disputed flag is never a model input and never in an app file (contract 10, rule 4).
- No outcome column for any invoice in an app file; replay invoices never in any metric (contract 10, rule 6).
- Stage 2 results are labelled as synthetic notes anchored to real dispute events (contract 6, rule 8).

## 7. Testing requirements
All run with `pytest` on small synthetic fixtures (4.10), without raw data, notebook models, AWS or a browser. Owner of each test in brackets.

| Test | Pass condition |
|---|---|
| A1 Bands and exposure [App] | A CAD 1,000 invoice at probability 0.2 shows amount 750.00 USD with the tag and exposure 150.00; totals per band and total exposure equal hand sums; labels by band; sort is band then exposure; the high-band line shows count and share; moving cut-offs changes bands but not probabilities; defaults match `thresholds.json`; crossing blocked; m4 caption only off default |
| A2 No names, no outcomes [ML] | `build` fails if `name_customer`, a non-masked label, an outcome column, a payment date, `disputed` or a column outside the allow-list reaches any app file |
| A3 Action label [App] | High, `REVIEW` group: "review"; high, `ok`: "chase"; high, missing group: "review"; integer value found by string key; `ALL` ignored; medium and low: "monitor"; each action shows its meaning; Stage 2 uses the scoring model's table |
| A4 Notes cut-off [ML] | A note dated after the Stage 2 date changes neither the Model B score nor the returned `notes` |
| A5 Stage 2 population [ML] | Only invoices unpaid on their Stage 2 date reach `stage2_rows.parquet` (D-103) |
| A6 Notes safety [ML] | A planted `@example.com` email or `555` number stops precompute; a `notes_raw` path is refused by precompute and `load_notes`; a hash mismatch is refused |
| A7 Precompute and score [ML] | On a 6-invoice fixture with fixed coefficients: `score` equals probabilities computed in the test from the logistic formula; reasons are the positive coefficient × value terms, largest first, 3 to 5, in the right group; masked labels by customer number, cut-offs as literals; `fairness.json` equals the fixture files; a fairness file with `rule != "D-102"`, `flag_share != 0.2` or the wrong `model` stops `build`; a metrics file missing a key stops `build` |
| A8 Draft content [LLM] | Right invoice ID, amount and due date; no word from a banned list (legal, threat) |
| A9 Draft rules [LLM, App] | 6th draft refused; one log line per draft with no name or note text; `draft` returns `None` and no button shows when the open-dispute signal is yes |
| A10 Password [App] | Wrong password shows nothing; 5 wrong tries lock the session |
| A11 Smoke [App] | AppTest with fixture folders runs every screen and each "Go" button with no exception; status line reads "Scoring: live, in-app model" |
| A12 Clock [App] | Two sessions keep separate dates and counts; defaults as in 3.2; a date before the first replay posting date cannot be set |
| A13 Zero late rate [ML] | As v0.3 (m1), in `tests/test_fairness.py` |
| A14 Invoice level [ML] | As v0.3 (m2), in `tests/test_fairness.py` |
| A15 Side by side [App] | Both columns for the same invoice ID with their assessment dates; the same-invoice line and wrong-way note present; signals "not available" for an invoice with no notes; every note carries the synthetic label; upper-bound label verbatim; queue shows the History-only probability |
| A16 Evidence from files [App] | With a fixture `metrics.json`, every figure on the page equals the file; the worked capture shows the file's counts; "not statistically reliable" appears exactly when the interval includes zero; "small sample" exactly under 30 invoices; test step reads "waiting for the Evaluator" without the Evaluator file; no screen module imports `sklearn.metrics` |
| A17 Pinned notes [ML] | `build` stops when the fixture notes file differs by one row from its seed regeneration |
| A18 Capacity [App] | N = 3 highlights exactly the first 3 sorted rows (dropped with the capacity box) |

## 8. Acceptance criteria
1. A1 to A18 pass (A18 only if the capacity box is built).
2. Owner machine: precompute completes the 4.9 checklist and the app scores live on the real files without errors.
3. Every customer shown is masked; no outcome, payment date or Disputed flag in an app file.
4. Exposure is in USD with the CAD tag and rate shown; total value is never called "at risk".
5. Every draft names invoice, amount and due date correctly, has no threat or legal language, is shown for approval first, and is never offered with an open dispute.
6. The what-if curve carries the upper-bound label; validation figures are labelled as validation; test figures come only from the Evaluator.
7. Each business acceptance question (business req. 11) is answered on screen without help:

| Question | Screen |
|---|---|
| How many invoices are at risk? / What is their total outstanding value? | Dashboard summary (3.3) |
| Which invoices first? | Dashboard table sort and capacity box (3.3) |
| Why is this invoice risky? | Invoice detail reasons (3.4) |
| What changed between assessments? | Stage 2 side by side, signals, notes (3.6) |
| What action to consider? | Action labels and meanings (3.5), detail (3.4) |
| How effective is Stage 1? / Does Stage 2 add value? | Model evidence: side by side, Model A vs B (3.8) |
| Can I trust the evaluation? / Limitations? | Evidence progression, integrity, fairness (3.8); Start here (3.1) |
| Reviewer: metrics, comparisons, populations, fairness | Model evidence (3.8) |

## 9. Deliverables
ML Engineer: `src/model/predict.py`, `app/precompute.py`, `app/reason_words.yaml`, notebook 06 and 07 outputs (`stage1_fairness.json` for logistic, `stage2a_fairness.json`, `validation_metrics.json`), tests A2, A4 to A7, A13, A14, A17. App Engineer: `app/streamlit_app.py`, `app/screens/*.py`, `app/state.py`, `.streamlit/config.toml`, `tests/test_app.py` (A1, A3, A9 button, A10 to A12, A15, A16, A18). LLM Engineer: `app/outreach.py`, `app/prompts/outreach_template.txt`, A8, A9, 3 sample drafts.

## 10. Evidence and open issues
Evidence: `docs/business_requirements.md`; `reports/T-005_review.md`; D-071, D-085, D-102, D-105, D-117 to D-125 (APPROVED); D-100, D-112, D-113, D-114, D-116, D-126 (PROPOSED); `src/model/train.py`, `src/features/notes.py` signatures; `models/*.json` card keys; `specs/agents/app_engineer.md`, `ml_engineer.md` section 12, `llm_engineer.md`, `coordinator.md` section 16.
Superseded within v0.3: D-113's "Stage 1 XGBoost" (D-119) and "all scores precomputed, no model loaded" (D-120); "Model A never scores" (D-117 amends D-071); "cash at risk" (D-118); `stage2_notes.parquet` and precomputed scores (live notes, D-125). All other v0.3 safeguards are kept.

Open for the owner:
- Budget: 14.75 h effort, about 8.5 to 9.5 h elapsed in parallel, against 8 h. Drop items 3 and 4 in section 1 are T-007 proposals; the minimum demo (steps 1a to 2b) is about 10.5 h effort, about 6.5 h elapsed.
- CAD rate 0.75 USD per CAD is a coordinator assumption, recorded as A-009 for the owner to confirm.
- Checked by the coordinator (Nov 28): the IBM set states no currency, so its amounts and exposure are shown as "currency not stated", not USD, and are never added to invoice-set totals (A-010); S1 open dispute, S2 missing PO, S3 promise to pay, S4 escalation (`specs/note_features.md`); notes join to IBM rows on `invoiceNumber`; open invoices after cleaning: 9,654 (business req. 9's 9,681 is before cleaning, D-015).
- Q-020 Stage 2 fairness rule; Q-003 Bedrock (drafts stay template); Q-001 hosting (a local run is a fallback only; D-082 requires hosting).

## 11. First UX cut for non-technical reviewers (v0.5, D-149)
Owner review of the live app (Nov 29) found it hard to follow for people who do not know ML. This section changes the screens only. **No model, threshold, metric or data rule changes; no retraining.** Where this section and sections 3.1 to 3.6 disagree, this section wins.

### 11.1 Dataset lock (one dataset at a time)
- Top of the sidebar: choose **"Invoice-day check: the invoice set"** or **"10-day check: the IBM set"**, then **Lock**. A banner on every screen: "Showing: the invoice set" (or the IBM set). Nothing from the other dataset appears anywhere. **Switch dataset** unlocks, resets that session's run, and activates the other.
- Same pages, same layout for both datasets: **1 Start here · 2 Today's run · 3 Invoices · 4 Evidence and charts · 5 Trust and limits**. A part that does not apply shows a grey box "Not applicable for this dataset" with the reason (e.g. invoice set: "no customer notes in this data, so no 10-day check").
- Names everywhere: "Stage 1" → **"Invoice-day check"**, "Stage 2" → **"10-day check"**, with a small timeline: invoice created → invoice-day check → 10 days before due: 10-day check → due date → paid or late.

### 11.2 Go-live replay ("today is the run")
- The app opens on **today's real date**. No date pickers, no "+1 day". Story: "Imagine the model went live today. Tonight's batch is waiting."
- **Invoice set:** every open invoice (9,654) is shown as created today: posting date := today; due date and baseline date shift by the same number of days, so payment terms are unchanged.
- **IBM set:** each of the 320 test-period invoices is shown with its 10-day check today (due in 10 days); its invoice date, due date and note dates shift by that invoice's same number of days. Its invoice-day score (Model A) shows as an earlier result: "scored on its invoice day, N days ago".
- Display only: scores come from the unchanged inputs (no model input uses the calendar, coordinator check Nov 29), so they equal the scores on the real dates. Notes available to the model are still those dated on or before the real 10-day date.
- **"Run today's batch"** button on Today's run: before it, invoices read "Not scored yet"; clicking scores them live through `score(...)` in front of the reviewer and adds a run-log line: time, model, invoices scored, how many "Likely late". Scores are kept for the session.
- **Disclosure banner, verbatim, on Today's run, Invoices and the detail:** invoice set: "Demo replay: each open invoice is shown as if it was created today. Its due date moves by the same number of days, so its payment terms don't change. The model's inputs come from the invoice's real dates, so the scores are exactly what they were on the real date." IBM set: "Demo replay: each invoice is shown as if its 10-day check is today. Its invoice date, due date and notes move by the same number of days. The scores are exactly what they were on the real dates."
- Real dates only on the invoice detail, in a collapsed section "Original dates (for reviewers)".
- **Due on receipt (75 invoices, zero-day terms):** label "Due on receipt: no time for early action"; action "monitor"; no reminder draft; kept in all counts and metrics.

### 11.3 Today's run (the dashboard)
- After the run: summary cards per band (count, total value, exposure in USD for the invoice set, "currency not stated" for the IBM set), "Likely late" count, follow-up count, sliders as today (D-118, D-138).
- **IBM set adds:** cards "Moved up a band / Moved down / Same band" between the invoice-day score and today's score, and band counts before vs after notes.

### 11.4 Invoices (one screen)
- One table with every scored invoice, sorted by band then exposure (IBM set: also invoice-day score, today's score, change), filters by label and action. **Clicking a row opens its detail below the table on the same page** (no drop-down page).
- Detail: invoice facts, estimated chance of late payment ("72%, about 7 in 10"), label, action and why, **"Why this invoice" bar chart** of its top reasons (from `score(...)` reasons, plain words), history vs this invoice, IBM set: notes timeline and signals, draft panel (unchanged rules, D-031, D-127, D-141), "Original dates (for reviewers)".

### 11.5 Start here: beginner walkthrough and dataset summary
- Short steps with no jargon: what the app does, what "late" means (more than 3 days after the due date), what today's run does, how to read a chance, what the actions mean, where the proof is.
- **Dataset summary card** for the locked dataset: source (public / synthetic), number of invoices, period, main fields in plain words, what is predicted, which invoices trained the model and which are new, what is masked or synthetic.
- **Why two checks**, side by side: invoice-day check = early warning (weeks to act: check PO and contacts, watch the account, plan cash); 10-day check = new information (disputes, promises, escalations): decide chase, resolve first, or hold.

### 11.6 Evidence and charts (business charts with explanations)
- Charts are produced by a new notebook `notebooks/09_business_charts.ipynb` (ML Engineer) that **loads the saved models and the Evaluator's test populations; no retraining, no tuning, cut-offs from the saved files**. Test figures must equal `reports/evaluation/metrics.json`.
- Per dataset: (1) what drives the risk (top factors up and down, plain names); (2) late invoices caught as the team works down the list (test set, 20% point marked); (3) flagged vs actually late at the saved cut-off (test set, four boxes in words); (4) estimated vs actual late rate by risk group (test set); (5) fairness by group (test set, D-102, the review routing stated); IBM set also (6) invoice-day vs 10-day check (Model A vs B on the same test invoices, with the reliability statement).
- Every chart has: a title stating the takeaway, "How to read it", "What it means for the business". Saved as PNG under `docs/img/business/` (D-144) and copied with `app/data/charts.json` (titles, texts, file names) by precompute; the app shows them and computes nothing.
- The current evidence tables (T-028) move under an expander "Technical details for reviewers".

### 11.7 Trust and limits
- One page: tested once on unseen invoices (headline test figures from the file), fairness checked and five groups always sent to review (D-146), a person approves every message and nothing is sent, notes are synthetic and the 10-day gain is an upper bound, and "What this cannot do yet" (real notes, fairness fixes, retraining at a client, cost figures for business impact).

### 11.8 Plain words
- No raw field names or codes on any screen (e.g. `hist_group` → "payment history available"); hover tips on technical terms; every "chance" shown with "about N in 10".

### 11.9 Tests and acceptance (additions)
- The lock hides the other dataset on every page; Switch resets the run; N/A boxes show with a reason.
- Replay: shifted posting date = today; due minus posting unchanged for every row; scores identical before and after the shift; banner text verbatim; original dates only inside the collapsed section.
- "Not scored yet" before the run; run-log line after; due-on-receipt rows never "chase" and never offered a draft.
- Charts: every chart in `charts.json` has its three texts; chart test figures equal `reports/evaluation/metrics.json`.
- No raw column name appears in any screen's text (list checked by a test).

### 11.10 Build split (D-149)
- **First merge (this section):** ML Engineer: notebook 09, `charts.json`, precompute copy. App Engineer: 11.1 to 11.5, 11.7, 11.8 and the chart display in 11.6. Then owner check, QA, review, merge.
- **Second merge, only on the owner's instruction:** today's worklist, early-warning lead time, dollar value caught (Evaluator-computed), simulated send with an Outbox (needs a D-031 decision), business-impact calculator (needs Q-004).

## 12. Dual-lens polish for an IT judge (v0.6, D-155 to D-158)

Owner request, Nov 30 (text, 6:13 pm), with answers to the coordinator's questions (6:20 pm). First-merge polish only; no Second Merge items. Unchanged: `src/model/predict.py`, `app/precompute.py`, model bundles, default cut-offs, contract, PII, outcome and leakage rules. One exception: the single user-facing string in `app/outreach.py` (12.2).

### 12.1 View toggle (D-155)
- `st.session_state.view_mode`, values `"IT View"` (default) and `"Business View"`, set in the sidebar and shown in the status strip.
- Switching view never re-scores, never resets the batch, the lock, the date, cut-offs or drafts, and never changes a number, probability, band or action. It changes wording and which supporting detail is shown.
- **IT View:** batch status and run log; model and checkpoint context (model name, model bundle SHA-256 prefix (from `manifest.json`), cut-offs in use); cut-off controls; feature and signal attribution; governance and data caveats.
- **Business View:** billing and AR wording; probability as a percentage plus "about N in 10"; hover help (`help=`) on technical terms such as AUC, cut-off, exposure, model; actions and exposure in plain words.
- Tests: toggling view on every page leaves the scored frame, bands, actions and KPI values identical.

### 12.2 Risk band labels (D-156)
- Bands are labelled **High risk**, **Medium risk**, **Low risk** in KPI cards, filters and tables in both views. The `LABELS` map in `app/screens/common.py` is the single source.
- Business View (including the invoice detail) adds the gloss; IT View keeps the short label in tables and detail alike: "High risk (likely late)", "Medium risk (watch)", "Low risk (likely on time)".
- Action stays a separate column and chip, never merged with the band. IT View: chase, review, monitor. Business View: Contact early, Check first, Keep an eye on. A high-risk invoice routed to review reads "High risk · review" (IT) or "High risk · Check first" (Business).
- `app/outreach.py`: only `REASON_NOT_HIGH` text changes, "Likely late" to "High risk". Draft text, refusal logic and the `band == "high"` check are unchanged; the legacy `label == "likely late"` check stays.
- Tests: `tests/test_app.py` updated; in `tests/test_qa_t021.py` and `tests/test_qa_t032.py` only expected label strings change (owner, Nov 30, 6:20 pm).

### 12.3 IBM set: models named, three-way score switch (D-157)
- One atomic "Run today's batch" button per locked dataset (unchanged).
- On the IBM set the run log states (model letters inside "Technical details for reviewers", plain names in the main line) that both Model A (history only, no notes) and Model B (history plus notes) scored the batch, with counts per model.
- IT View adds, inside "Technical details for reviewers" and on the invoice set only (a locked dataset shows nothing from the other): "Stage 1 XGBoost figures come from the offline test evaluation (`reports/evaluation/metrics.json`), not live in-app scoring."
- Today's run and Invoices on the IBM set get one switch: **10-day check (history plus notes)** (default), **Invoice-day (history only)**, **Side by side**. Invoice-day shows Model A's probability, band and action only; Side by side shows both with the band move. No new page; the 10-day check page stays.
- The switch changes which stored score is shown, never re-scores.

### 12.4 Planned layout (D-158)
- A compact status strip at the top of every page after the lock: dataset, view mode, batch state (not run, or run at time with N scored), currency and data caveat ("USD, CAD at 0.75" or "currency not stated").
- KPIs, controls and guardrail states are grouped: one notice block per page holds "Not scored yet", "Not applicable for this dataset", blocked reminder drafts and drafts left this session, instead of a banner above each sub-block.
- Desktop only (judging and testing on desktop, owner Nov 30): tables keep a few core columns (invoice, customer, band, action, probability, amount, due), full detail in the invoice detail; fixed column widths, no clipped headers; no floating badge overlaps text or buttons at 1280 to 1920 px widths. No mobile-specific work.

### 12.6 Goal line by view (D-159)
- One line under the app title on every page after the lock, worded for the current view:
  - Business View: "Spot invoices likely to be paid late, early enough to act, see why, and decide what to do. A person approves every action."
  - IT View, invoice set: "A logistic regression model scores every open invoice on its invoice day, with per-invoice reasons, cut-offs set on validation data, results from a single test, and a person approving every action."
  - IT View, IBM set: "Two logistic regression models (history only, and history plus notes) score every open invoice, on invoice day and 10 days before the due date, with per-invoice reasons, cut-offs set on validation data, results from a single test, and a person approving every action."
- Start here adds: "Built for commercial insurance billing; this demo uses public business-to-business invoice data and synthetic collector notes. The approach carries over, and the models are retrained on client data."
- Test: the line changes with the view; numbers do not.

### 12.5 Acceptance
- All tests pass; new tests for 12.6 (goal line per view), 12.1 (no state change on toggle), 12.2 (labels, action separate), 12.3 (switch, run log) and 12.4 (strip present, single notice block).
- Owner check on the live app, desktop, both datasets, both views.
- After merge: refresh the deploy package; owner updates `late-payment-risk-app`; clean desktop walkthrough on https://late-payment-risk-app.streamlit.app/.

## 13. Actions page (v0.6, D-160, D-031 simulated send)

Built after the section 12 merge, on its own branch. Session-only: nothing persists across a refresh and nothing leaves the app; the page says so and offers a CSV export.

- **New page "Actions"**, after Invoices: Start here · Today's run · Invoices · Actions · Evidence and charts · Trust and limits.
- **Worklist (top):** high-risk invoices with no status yet, oldest due date first; columns invoice, customer (masked), band, action, due, amount.
- **Invoice detail draft panel:** after approval, a button "Send (simulated)" moves the draft to the Outbox with a timestamp; a "Set status" control with Contacted, Promised to pay, Disputed, Resolved, a date (default today) and a short note (no customer names; masking rules apply).
- **Outbox (middle):** simulated sends with invoice, customer label, time, draft subject; banner "Simulated: nothing leaves the app".
- **Action log (bottom):** every draft created, approved, rejected, sent (simulated) and status change, newest first; "Download action log (CSV)".
- Unchanged: draft rules and limits in `app/outreach.py`, scoring, cut-offs, masking, no outcomes on screen. View toggle applies (IT View shows action codes; Business View plain words).
- Tests: send moves a draft to the Outbox only after approval; rejected drafts cannot be sent; status changes appear in the log; CSV holds only masked labels; nothing calls a network or mail function; switching view keeps the Outbox and log.

## 14. Generative AI drafts and call brief (v0.7, D-165, D-166)

Owner request, Dec 10 (text, 7:11 am): build the AI features shown in the Dec 9 mock-up on a new branch. Status: APPROVED (owner, Dec 10, D-165, D-166). Unchanged: `src/model/predict.py`, `app/precompute.py`, `app/outreach.py`, model bundles, `app/data/`, cut-offs, masking, outcome and leakage rules, the person-approves-every-action rule.

### 14.1 Scope
- **AI draft:** in the invoice-detail draft panel (invoice set and IBM set), an "AI draft" option next to the template draft, for invoices where `app/outreach.py` already allows a draft (High risk with action chase). The existing 5-drafts-per-session limit and refusal rules still apply.
- **Call brief:** for High risk invoices, a one-page AI summary: why it is at risk, history (IBM set: from note signals; invoice set: from payment history), open issues, suggested talking points, what to ask for.
- **Deferred:** turning a collector's call notes into structured fields (a later task).

### 14.2 Provider and configuration
- Anthropic Messages API called directly (no AWS). Key from Streamlit secret or env `ANTHROPIC_API_KEY`; model from `AI_MODEL`, default `claude-haiku-5-5`. Timeout 15 s.
- No key, an error or a timeout: the template draft is shown with "AI unavailable: template used", and an event is logged. The app never fails because of the AI.
- All AI calls live in one new module, `app/ai_assist.py`. Screens and `app/state.py` do not import network libraries (QA test `test_13_source_has_no_network_or_mail_calls` stays as is).

### 14.3 Data sent to the AI (masked only)
- Sent: masked customer label, invoice ID, amount and currency, due date and days to due, risk band and probability, the plain-language reasons shown in "Why this invoice", note signals S1 to S7 as values (IBM set), tone and recipient chosen.
- Never sent: customer keys or names, raw note text, any field the app does not display.
- The exact fields sent are shown in the "What the AI saw" panel.

### 14.4 Checks before a draft is shown
Run in code on every AI output; any failure discards the output, shows the template with "AI draft blocked by a check", and logs it:
- no customer identifier other than the masked label (reuse the name guard in `app/state.py`);
- the amount and due date in the text match the invoice;
- no blocked phrases (threats, legal action, cancellation warnings, payment-account requests);
- length within limits; plain text only.
Passed checks are listed under "Checks passed".

### 14.5 Screen elements (per the Dec 9 mock-up)
- Purple badge "AI draft" and "Generated by an AI model · not sent".
- Controls: Tone (Friendly, Firm), Send to (Insured, Broker), Regenerate.
- Panels: "What the AI saw", "Checks passed". Buttons Approve, Edit, Reject, Send (simulated) unchanged.
- Sidebar: "AI drafts left this session: N of 20" (session cap on AI calls, drafts and briefs together).
- IT View adds the model name and "masked fields only"; Business View shows plain wording only.
- Call brief opens in an expander from the invoice detail and from the Actions worklist row; it is read-only text plus a "Copy" button.

### 14.6 Audit and wording
- Action log events: AI draft created (with model name), AI draft regenerated, AI draft blocked (a blocked call brief uses this event with "call brief" in the detail), AI unavailable, call brief created. CSV stays masked.
- The phrase check ignores the exact fact text the app sent (note-signal values; for briefs also the reasons), so a sent dispute reason such as "duplicate charge" can be repeated (review T-046 R1).
- Outbox banner becomes "Simulated: nothing is sent to customers". Actions page session note becomes "Kept for this session only. Nothing is sent to customers; download the log to keep it." and adds: "AI drafts are written by an AI service from masked invoice details." Sidebar status line reads "Drafts: template or AI". The call brief's first section is titled "Why it is High risk" (QA T-021 bans "at risk" on Invoices).
- Deploy: secrets `ANTHROPIC_API_KEY` (required for AI) and `AI_MODEL` (optional); `.streamlit/secrets.toml` is git-ignored.

### 14.7 Files and tests
- New `app/ai_assist.py` (prompt building, API call, checks, fallback); screens and state updated; `requirements.txt` adds `anthropic`; `app/outreach.py` unchanged (called, not modified).
- Tests mock the AI client (no network in tests): payload holds only 14.3 fields; each check blocks a bad output; fallback on no key, error and timeout; session cap; events logged; view switch keeps drafts and log; no change to any score, band, action or KPI.
- Acceptance: owner check on the deployed app with a real key; deploy package lists the two new secrets.

## Change log
| Date | Change |
|---|---|
| Dec 10, 2026 | v0.7 (coordinator, owner request Dec 10; D-165, D-166 APPROVED Dec 10; D-167): section 14, generative AI drafts and call brief |
| Nov 30, 2026 | v0.6.1 (coordinator, owner Nov 30 7:23 pm, D-161): T-039 questions settled (goal line per dataset, bundle SHA-256, technical-details placement, gloss in Business View); sections 12 and 13 share one QA round |
| Nov 30, 2026 | v0.6 (coordinator, owner approvals Nov 30; D-155 to D-160, D-031): section 12 dual-lens polish with 12.6 goal line; section 13 Actions page (simulated send) |
| Nov 28, 2026 | v0.1: first draft (T-001) |
| Nov 28, 2026 | v0.2: fixes from review T-002, coordinator settlements P1 to P6, O1, O4 to O6 (T-003) |
| Nov 28, 2026 | v0.3: fixes from review T-005: M1 to M4, m1 to m6 (T-006) |
| Nov 29, 2026 | v0.5.1 (coordinator): Stage 2 caption wording uses the D-149 name "10-day check" (QA T-032 M1); meaning unchanged, contract rule 8 still met |
| Nov 29, 2026 | v0.5 (coordinator, owner review of the live app; D-149): section 11, first UX cut for non-technical reviewers |
| Nov 29, 2026 | v0.4.4 (coordinator): section 3.8 Stage 2 tag, as the approved contract rule 8 requires (review T-022 M1) |
| Nov 29, 2026 | v0.4.3 (coordinator, after QA m7 and review m-R5): body text aligned with D-137, D-140, D-141 (Stage 2 date default, queue, wrong-way sentence, What changed, signal label, calibration sentence) |
| Nov 29, 2026 | v0.4.2 (owner, D-136 to D-140): `customer_key` allowed in `stage2_rows`; Stage 2 screen shows only the 320 test-period invoices (D-137); calibration sentence (D-140) |
| Nov 28, 2026 | v0.4.1 (coordinator): IBM-set amounts "currency not stated" (A-010); verified facts in section 10 |
| Nov 28, 2026 | v0.4 (T-007): live scoring through `score(...)` (D-120); Stage 1 logistic with logistic reasons and D-126 cut-offs (D-119); exposure in USD, labels, column order, sort (D-118); monitor action; Stage 2 side by side with Model A (D-117); notes read live from the committed file (D-125); fairness for logistic Stage 1 and Model A; metrics file and evidence page (business req. 8); start here, clock lower limit, capacity box; roles (D-122); build order, re-estimate, drop list and left-out items (D-121); tests A1 to A18 and business acceptance mapping |

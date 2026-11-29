# T-018 handoff: Stage 2 scoring and precompute (step 3a)

**Agent:** ML Engineer · **Date:** November 29, 2026 · **Branch:** `stage2-build` (not committed; the coordinator commits)
**Spec:** `specs/app.md` v0.4 step 3a, sections 2, 3.6, 4.7, 4.10, 5, 7 (A4 to A6, A17) · **Brief:** `tasks/T-018.md`

No test-set figure is reported. Every Stage 2 figure below is either a validation figure (training period) or a check (equal or not equal).

## 1. Files

| File | Change |
|---|---|
| `src/model/predict.py` | `score("model_b", rows, notes)` now works (live notes); new `check_notes_path`, `customer_key`, `note_signals`, `note_features`, `signals_for`, `notes_for`; `load_notes` now uses `check_notes_path` and stores the file hash in `df.attrs["sha256"]`; reason text for missing note inputs and the `s1_reason` value |
| `app/precompute.py` | Stage 2 part: `load_inputs(stage=2)` reads the IBM file (SHA-256 checked), the committed notes file (path guard, SHA-256) and the masking rules; `build(stage=2)` does the pinned-notes check, reader check, N6 and pattern check, `stage2_rows.parquet`, Model A and Model B cut-offs, `whatif.json`, the notes hash in `manifest.json`, and a live-vs-training score check. CLI default is now `--stage 2` (`--stage 1` still works) |
| `tests/fixtures/stage2.py` | New. IBM-shaped fixture frame (4 customers, 160 invoices), pinned fixture notes, Model A and Model B bundles with fixed coefficients, `build_stage2_fixture` |
| `tests/test_stage2_scoring.py` | New. 30 tests: A4, A5, A6, A17, Stage 2 parts of A2 and A7, and one real-file test (skipped when the raw IBM file or bundles are absent) |
| `tests/test_predict.py` | `model_b` no longer raises `NotImplementedError` (now `ValueError` without notes); `load_notes` hash attribute; `customer_key` test |

Not touched: `app/screens/`, `app/outreach.py`, `app/reason_words.yaml`, notebooks, specs, records. The ceiling bundle is never loaded. No raw notes are written: precompute regenerates them in memory and drops them. (`data/generated/notes_raw.csv` exists from notebook 05, Nov 28, git-ignored. It was there before this task, and precompute does not read or write it.)

## 2. Interface for the App Engineer

```python
from src.model.predict import score, load_notes

notes = load_notes("data/synthetic/notes_masked.csv", manifest["notes_masked_sha256"])  # refuses notes_raw paths,
                                                                                         # other names, hash mismatch
score("model_a", rows)          -> DataFrame[invoice_id, probability, reasons]
score("model_b", rows, notes)   -> DataFrame[invoice_id, probability, reasons, signals, notes]
#   rows: one or more rows of app/data/stage2_rows.parquet, as read (same index and order are returned)
#   model_b without notes -> ValueError; rows without customer_key -> ValueError
```

- `probability`: float. Bands come from `thresholds.json["model_a"]` / `["model_b"]` (high if >= `high`, medium if >= `medium`).
- `reasons`: list of `{"group", "text", "feature", "contribution"}`: positive terms only, largest first, at most 5. The group is `"Payment history"`, `"This invoice"` or `"Notes"` (Model B only). "What changed" = the `"Notes"` items.
- `signals` (model_b): dict, display only:
  - yes / no / `"not available"`: `open_dispute`, `missing_po_or_contact`, `promise_to_pay`, `escalation`, `open_claim`. "Not available" means there was no note to read. It is never shown as "no".
  - `has_invoice_note`: `"yes"` or `"no"`.
  - `dispute_reason`: `"wrong amount"`, `"duplicate charge"`, `"pricing"`, `"goods or service issue"`, `"other"`, `"not stated"`, or `"not available"`.
  - `promised_days_vs_due`: whole number as text, or `"not available"`.
  - `contacts_30d`: whole number as text (`"0"` when the customer has no notes).
  - `tone`: `"negative"`, `"neutral"`, `"positive"` or `"not available"`.
- `notes` (model_b): list of dicts, oldest first. Keys: `note_id`, `note_date` (YYYY-MM-DD), `invoice_id` (None for a customer-level note), `scope` (`"this invoice"`, `"another invoice"` of the same customer, or `"customer account"`), `author_role`, `channel`, `note_text` (masked), `source_label` (`"Synthetic note, anchored to a real dispute event"`). It holds every note that feeds the signals: this invoice's notes and all of the customer's notes dated on or before the Stage 2 date. That can be 20 or more for a long-standing customer, so filter by `scope` if the timeline should be shorter. The customer number is never returned.
- Speed (build workspace): one invoice with `model_b` takes about 0.4 s the first time (the rules reader runs once per notes hash and is then cached) and less after that. All 1,665 rows with `model_b` take about 11 s. The queue needs only `model_a`, which takes under 1 s for all rows.
- `MODEL_DIR` is read at call time; `predict.clear_cache()` also clears the notes cache.

## 3. App data files (new or changed)

**`stage2_rows.parquet`**: 1,665 rows (the D-103 population, training and test periods), sorted by `stage2_date` then `invoice_id`.

| Column | Type | Note |
|---|---|---|
| `customer_label` | str | "Customer 1424" to "Customer 1523" (IBM customers are numbered after every invoice-set customer, so Stage 1 labels are unchanged) |
| `customer_key` | str | 16 hex characters. A one-way join key for notes, **never shown** (open point 1) |
| `invoice_id` | str | 10 digits, leading zeros kept |
| `amount` | float | currency not stated (A-010) |
| `invoice_date`, `due_date`, `stage2_date` | datetime64 | `stage2_date` = due date minus 10 days |
| `country_code`, `hist_group` | str | fairness group keys for Stage 2 actions |
| `hist_n_paid` | int | |
| `log_amount`, `paperless`, `hist_late_share`, `hist_avg_days_late`, `hist_days_since_last_late`, `hist_std_days_late`, `hist_last_late` | float / int | rest of the Model A inputs, history frozen at the invoice date; NaN = no value |

**`thresholds.json`** now also has `model_a` `{"high": 0.671253, "medium": 0.402376, ...}` and `model_b` `{"high": 0.740351, "medium": 0.369561, ...}`. Both use fold `"4 (last rolling-validation fold, training period; note generation seed 42, 70% noted)"` and 269 invoices. Stage 1 is unchanged (0.140658 / 0.058729).

**`whatif.json`** (hand-written in `app/precompute.py` `WHATIF`, from D-112 and the notebook 07 section 3 output):
- `tag`: "What-if (hypothetical)"
- `label`, verbatim: "Upper bound: the value of knowing early that a dispute was logged, read by a near-perfect rules-based reader. Validation on the training period."
- `metric`: "AUC"
- `x_axis`
- `curve`: 7 points `{noted_share, model_b_auc, auc_min, auc_max}`. Model B AUC by share of disputes logged: 0.0 → 0.781, 0.2 → 0.785, 0.4 → 0.800, 0.6 → 0.810, 0.7 → 0.816, 0.8 → 0.826, 1.0 → 0.848.
- `range_note`
- `app_default_noted_share`: 0.7, with `app_default_source` "A-008"
- `flat_lines`: `model_a` 0.790; `ceiling` 0.867 with label "evaluation-only ceiling model"
- `evaluation`, `source`, `switch_over`

**`manifest.json`** now also has `notes_masked_sha256` = `611be44851c8b925e739ec9f52eac006862fcd1cccc541736a2c0d602fa69223`, `first_stage2_date` = `2012-01-23`, `stage: 2`, and the two new files in `files`.

## 4. Live vs notebook match (real data)

**Method.**
- **Notebook path:** exactly what notebook 07's `build(0.7)` does for seed 42. It runs `generate_notes(b, seed=42, late_noted_share=0.3)` in memory, then `mask_notes`, `extract`, `aggregate`, `ibm_frame` and `stage2_population`. Each saved bundle is then applied with `predict_proba`.
- **Live path:** the committed `data/synthetic/notes_masked.csv` goes through `load_notes`, then the `stage2_rows` rows go through `score(...)`.

| Check | Invoices | Model A max abs diff | Model B max abs diff |
|---|---|---|---|
| Fold-4 population (last of 4 rolling folds, training period) | 269 | 0.0 | 0.0 |
| Whole D-103 population | 1,665 | 0.0 | 5.6e-17 |

The tolerance was 1e-6, and both models pass. The live note inputs (all 10 Model B note columns) equal the notebook-path inputs on all 1,665 invoices, missing values included.

**Fold-4 rolling-validation scores.** These come from the fold model inside notebook 07 (trained on folds 1 to 3), not from the saved bundle, so they cannot be compared one for one with live scores. Instead, precompute re-runs notebook 07's rolling validation on the training-path frame. The D-105 high cut-off from its fold-4 scores equals the `high_cutoff` that notebook 07 wrote to `models/validation_metrics.json`: Model A 0.671253 = 0.671253 and Model B 0.740351 = 0.740351. So the fold-4 scores are reproduced too.

This check is built in. Every `build(stage=2)` stops if the live and training paths differ by more than 1e-6. `test_real_live_scores_match_notebook_path_on_fold4` runs the fold-4 comparison whenever the raw files are present (it ran and passed here).

## 5. Precompute report (`python3 -m app.precompute`, real files, Nov 29, 2026)

The run finished with no stop, in about 43 s, and wrote all 7 files to `app/data/`.

- **Stage 1:** unchanged from T-016. 9,654 replay rows, 692 customers, cut-offs 0.140658 / 0.058729, high 12.3%, medium 28.8%, low 58.9%. `stage1_rows.parquet` is equal in content to the previous file (`DataFrame.equals`), labels included.
- **Stage 2 rows:**
  - **1,665** invoices (96 customers), of which 1,345 are training period and 320 test period, matching D-103.
  - Stage 2 dates **2012-01-23 to 2013-12-22**.
  - Invoice dates 2012-01-03 to 2013-12-02.
- **Notes SHA-256:** `611be44851c8b925e739ec9f52eac006862fcd1cccc541736a2c0d602fa69223` (2,319 notes).
- **Pinned notes (D-125):** the committed file equals the seed-42 regeneration row for row (2,319 rows, every column). The rules reader equals the default reader.
- **N6 and pattern check:** N6 (`leftover_pii` with the regenerated contacts) found 0. The email pattern found 0 and the phone/555 pattern found 0.
- **Forbidden-column check:** passed for both parquet files: no `name_customer`, `customer_id`, `clear_date`, `days_late`, `late`, `disputed`, `set`, or settled or payment date. JSON key check passed for all 5 JSON files. An extra scan found no raw IBM customer number in any app file.
- **A5 guard:** every row's settled date is after its Stage 2 date. This is checked inside `build` and not written.
- **Fairness:** all three fairness files were copied (`stage1_logistic`, `model_a_logistic`, `model_b_logistic`), and the metrics keys check passed.

## 6. Tests

`python3 -m pytest -q tests`: **167 passed, 4 warnings in 66.16s** (was 131). The warnings are the existing sklearn imputer warnings on tiny fixture folds.

| Test | Where |
|---|---|
| A4 notes cut-off | `test_a4_note_after_stage2_date_changes_nothing` (1, 5 or 9 days after: probability, notes, signals and reasons all unchanged). The control `test_a4_same_note_on_the_stage2_date_does_count` shows the same note dated on the Stage 2 date does change them |
| A5 population | `test_a5_only_invoices_unpaid_on_their_stage2_date`, `test_a5_build_stops_if_population_rule_breaks` |
| A6 notes safety | planted `@example.com` email, `555-0199` and `555 0123` stop precompute; an N6 contact-name hit stops it; a `notes_raw` path is refused by `build` and `load_notes`; a hash mismatch is refused |
| A17 pinned notes | one changed row, one missing row, or another seed: `build` stops |
| A2 / A7 (Stage 2) | allow-list and forbidden columns, masked labels, Stage 1 labels unchanged, Model A and Model B probabilities equal the logistic formula computed in the test, Notes reasons, cut-off literals, manifest hash, `whatif.json` label verbatim |

## 7. Open points for the coordinator or owner

1. **`customer_key` is outside the spec's `stage2_rows` allow-list (needs approval).** Three customer-level note signals and part of a fourth use all of the customer's notes, not only the invoice's: S5 contacts in 30 days, S6 tone, S7 claim, and the S2 window. So live Model B scoring has to know each invoice's customer. The spec's allow-list has no customer column, and precompute forbids `customer_id`. Without a customer link, live scores cannot match training. I added `customer_key`, a salted SHA-256 of the IBM customer number cut to 16 hex characters. It is a join key only, is never shown, and is not the customer number. The committed notes file already holds the customer numbers in the clear (D-088, D-125). The alternative would be the plain customer number, which the forbidden list blocks. This needs a spec line in section 2 (allow-list) or another choice by the owner. The spec text is still PROPOSED. If it is rejected, `score("model_b")` cannot reproduce the training features.
2. **The population includes 1,345 training-period invoices**, and the saved bundles were trained on most of them (1,278 paid before the cut-off). Their scores in the queue are in-sample. The 320 test-period invoices are unseen. The spec asks for the D-103 population with no split. If the screen should show only unseen invoices, the App Engineer can filter on `invoice_date >= 2013-07-01` (the set label is not in the file, by rule). Owner choice.
3. **Wrong-way moves are common:** across the 1,665 rows, Model B minus Model A ranges from -0.29 to +0.52 (median -0.03). The wrong-way note on the screen is needed.
4. **The rules reader misreads some routine notes on purpose** (D-092). For example, "Customer's payment run is on hold until month end; no issue with the invoice." is read as an open dispute. The signals show what the reader read, not the truth.
5. **`whatif.json` uses D-112, which is PROPOSED.** The figures are copied from the notebook 07 output (3 decimals), which rounds to the spec's 0.78 / 0.85 / 0.79 / 0.87.
6. **`notes` per invoice can be long** (all customer notes up to the Stage 2 date). The screen may want to show `scope == "this invoice"` first.
7. No records were created. The match result and precompute figures could go into a PROPOSED observation if the coordinator wants one.

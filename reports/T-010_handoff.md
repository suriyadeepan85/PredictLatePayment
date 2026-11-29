# T-010 handoff: Stage 1 scoring, precompute (Stage 1), notebook 06 logistic fairness

**Agent:** ML Engineer · **Date:** November 28, 2026 · **Branch:** `stage1-build` (not committed; the coordinator commits)
**Spec:** `specs/app.md` v0.4 step 1a, sections 2, 2.1, 4.10, 5, 7 (A2, A7, A13, A14)

## 1. Files

| File | Change |
|---|---|
| `src/model/predict.py` | New. `score`, `reasons`, `contributions`, `load_bundle`, `load_notes`, `load_words`, `clear_cache` |
| `app/precompute.py` | New. `load_inputs`, `build`, `write`, checks; Stage 2 hooks marked `STAGE 2 HOOK` |
| `app/reason_words.yaml` | New. Words for every Stage 1, Model A and Model B input |
| `notebooks/build_stage1_notebook.py`, `notebooks/06_stage1_model.ipynb` | Fairness file now written for `stage1_logistic` (D-119); notebook re-run on the raw data |
| `tests/fixtures/__init__.py`, `tests/fixtures/stage1.py` | New. Fixture frame, fixture bundle (fixed coefficients), fixture fairness and metrics dicts, `write_app_fixture` for AppTest |
| `tests/test_predict.py`, `tests/test_precompute.py` | New. A7 (score and build), A2, `load_notes` guards (A6 part) |
| `tests/test_fairness.py` | A13, A14 added (existing tests unchanged) |

Not touched: `app/screens/`, `app/streamlit_app.py`, `app/state.py`, `app/outreach.py`, `app/prompts/`, `tests/test_app.py`, `tests/test_outreach.py`, any spec or record. No `app/__init__.py` was needed (`app` imports as a namespace package under `python3 -m pytest` from the repo root).

## 2. Interface for the App Engineer

```python
from src.model.predict import score, reasons

score(model, rows, notes=None, *, bundle=None) -> pandas.DataFrame
#   model: "stage1" | "model_a" | "model_b"  ("model_b" raises NotImplementedError until step 3a)
#   rows:  DataFrame with invoice_id and the bundle's input columns (stage1_rows.parquet as read)
#   bundle: optional preloaded bundle (tests); default reads MODEL_DIR/<model>_logistic.joblib, cached
#   returns: same index and order as rows; columns
#     invoice_id  (str)
#     probability (float, 0 to 1)
#     reasons     (list of {"group": "Payment history"|"This invoice"|"Notes",
#                           "text": str, "feature": str, "contribution": float}),
#                 positive terms only, largest first, at most 5; may hold 0 to 2 items
#                 (show "No other factor raised this estimate" when fewer than 3)

reasons(bundle, rows, words=None, max_reasons=5) -> list[list[dict]]   # same dicts as above, one list per row
```

`MODEL_DIR` (default `models/`) is read at call time; call `predict.clear_cache()` after changing it in a test.

## 3. App data files (`APP_DATA_DIR`, default `app/data/`)

**`stage1_rows.parquet`**: 9,654 rows, one per replay (open) invoice, sorted by posting date then invoice ID. Columns in this order:

| Column | Type | Note |
|---|---|---|
| `customer_label` | str | "Customer 0001" ... (keyed on customer number) |
| `invoice_id` | str | |
| `posting_date`, `due_date` | datetime64 | |
| `amount` | float | in `currency` |
| `currency` | str | "USD" or "CAD" (CAD x `cad_to_usd` for exposure) |
| `business_code`, `hist_group` | str | fairness group keys (`hist_group`: none / limited / enough) |
| `hist_n_paid` | int | invoice count for "payment history" |
| `log_amount`, `terms_days`, `payment_terms`, `hist_late_share`, `hist_avg_days_late`, `hist_days_since_last_late`, `hist_std_days_late`, `hist_last_late` | float / int / str | remaining model inputs, as of the posting date; NaN means "no value" (never 0) |

**`thresholds.json`**
```json
{"stage1": {"high": 0.140658, "medium": 0.058729,
            "fold": "5 (last rolling-validation fold, training period)", "invoices": 4420,
            "rule": "D-105: high = riskiest 20%, medium = next 30%"},
 "model_a": null, "model_b": null,
 "cad_to_usd": 0.75, "cad_to_usd_source": "Approximate 2019 to 2020 average (coordinator, Nov 28, T-007; A-009)"}
```
Bands: high if probability >= `high`; medium if >= `medium` and < `high`; else low.

**`fairness.json`**: `{"stage1": <models/stage1_fairness.json unchanged>, "model_a": null, "model_b": null}` (Stage 2 files are copied once notebook 07 writes `stage2a_fairness.json`). Shape as spec 2.1.

**`manifest.json`**: `{"precompute_date", "stage": 1, "first_replay_posting_date": "2020-02-27", "bundles_sha256": {"stage1_logistic", "model_a_logistic", "model_b_logistic"}, "notes_masked_sha256": null, "files": [...]}`.

**`metrics.json`**: not written yet (step 2a writes `models/validation_metrics.json`); when present, precompute copies it after checking every key in spec 2.2.

Fixture folders for AppTest: `tests.fixtures.stage1.write_app_fixture(app_data_dir, model_dir)` writes all five files (with fixture metrics) and `stage1_logistic.joblib`.

## 4. Notebook 06 re-run

`python3 -m nbconvert --to notebook --execute --inplace notebooks/06_stage1_model.ipynb` ran without error. `models/stage1_fairness.json` now has `model: "stage1_logistic"`, `rule: "D-102"`, `flag_share: 0.2`, fold 5 (4,420 invoices). The retrained bundles are byte-identical to the previous ones (same SHA-256) and `docs/img/stage1_validation.png` is unchanged.

| Group | Invoices | Late rate | Flag rate | False-alarm ratio | Flag vs own late | Check |
|---|---|---|---|---|---|---|
| business_code CA02 | 362 | 0.561 | 0.925 | 7.29 | 1.65 | REVIEW |
| business_code U001 | 3,981 | 0.111 | 0.121 | 0.64 | 1.08 | ok |
| business_code U002 | 10 | 0.200 | 0.600 | 4.32 | 3.00 | REVIEW (small sample) |
| business_code U013 | 67 | 0.418 | 0.940 | 7.76 | 2.25 | REVIEW |
| hist_group enough | 4,200 | 0.146 | 0.178 | 0.84 | 1.23 | ok |
| hist_group limited | 163 | 0.270 | 0.491 | 3.56 | 1.82 | REVIEW |
| hist_group none | 57 | 0.368 | 0.965 | 8.41 | 2.62 | REVIEW |

## 5. Precompute report (real files, `python3 -m app.precompute`, Nov 28, 2026)

- Ran with no stop. Checks passed: SHA-256 of the raw file (`load_a`), fairness rule / flag share / model name, column allow-list, forbidden columns, masked labels, JSON keys.
- `stage1_rows.parquet`: **9,654** replay invoices (matches the 9,654 after cleaning in spec 10), 692 customers, USD 8,952 / CAD 702. First replay posting date 2020-02-27.
- Cut-offs from logistic scores on the last fold (4,420 invoices, 676 late): **high 0.140658, medium 0.058729** (D-126: 0.141 / 0.059).
- Open invoices at the default cut-offs: **high 12.3% (1,189)**, medium 28.8%, low 58.9%; mean probability 0.099. The high band holds 60.3% of the USD exposure.
- Forbidden columns: none present (`name_customer`, `clear_date`, `days_late`, `late`, `set`, `disputed`, `customer_id`, any settled or payment date). The raw name column is never read by precompute (`usecols` for the currency). An extra scan found no raw customer name in any app file.
- `python3 -m pytest -q tests`: **112 passed, 4 warnings in 31.82s** (includes other builders' tests; warnings are sklearn imputer warnings on tiny fixture folds and existing ones).

## 6. Limits and points for the owner or coordinator

1. **High-band share on open invoices is 12.3%, not 20%.** The cut-offs come from the last validation fold (D-105); open invoices score lower on average. Nothing is wrong, but "Likely late: N invoices" will read lower than the 20% the fairness check used.
2. **Most high-band invoices will show "review", not "chase".** Business unit CA02 is REVIEW, and all 679 CAD invoices in the high band are CA02 (57% of the 1,189); "limited" and "none" history groups are REVIEW as well (185 high-band invoices). This follows D-102 as approved, but it changes the demo story, so the owner should see it before G6.
3. **Reasons:** one-hot inputs (payment terms, business unit, history group) contribute coefficient x 1 with no reference level, so a strong code (e.g. payment terms NAX2) can come first. 1,932 of 9,654 invoices have fewer than 3 positive terms (11 have none); the screen shows the "No other factor" line. "Paid late on N of the last M invoices" counts all the customer's paid invoices before the posting date.
4. **Stage 2 hooks only:** `score("model_b", ...)` raises `NotImplementedError`; `build(stage=2)` raises; `stage2_rows.parquet`, `whatif.json`, the pinned-notes check, N6 and the pattern check are step 3a. `score("model_a", ...)` works with the same code path, but no Model A rows exist yet.
5. **Metrics are optional for now:** precompute writes `metrics.json` only once `models/validation_metrics.json` exists (step 2a). The spec says precompute stops if a required key is missing; it does when the file is present.
6. **Thresholds are recomputed** in precompute by `rolling_validation` (about 10 seconds), so they always match the current training code. A7's cut-off literal test uses fixed fixture scores; a second test runs the real rolling-validation path on the fixture with a 1e-4 tolerance (sklearn version drift could move it).
7. D-126 is still PROPOSED; precompute reproduces its figures (0.141 / 0.059, 4,420 / 676).

# T-017 handoff: Model evidence page (step 2b)

**Agent:** App Engineer · **Date:** November 29, 2026 · **Branch:** `evidence-metrics` (not committed; the coordinator commits) · **Status of this work:** PROPOSED
**Spec:** `specs/app.md` 3.8, 2.1, 2.2, 7 (A16), 8 · **Brief:** `tasks/T-017.md`

## 1. Files

| File | Change |
|---|---|
| `app/screens/model_evidence.py` | "Coming next" stub replaced with spec 3.8. Pure builders (dict in, table or text out) plus `render`. Reads `metrics.json` from `APP_DATA_DIR`, `fairness.json` and `thresholds.json` through the already-loaded app data, and the Evaluator's `reports/evaluation/metrics.json` if it exists (`EVALUATION_METRICS_PATH` overrides the path, used by the tests) |
| `app/screens/start_here.py` | `"Model evidence"` added to `BUILT`, so step 5 now shows with its "Go" button |
| `tests/app_fixtures/build_fixtures.py` | New `METRICS` dict in the 2.2 shape (plus T-016's extras `high_counts`, `includes_zero`, `late_caught`, `seed`), written as `metrics.json`. Stage 1 counts are whole; Stage 2 20% counts are fractional, as on the real IBM fold. One `b_vs_a` line has no `includes_zero` flag (tests the fallback). Fairness fixture: U013 has ratios 2.5 / 1.8 (for the "why" text); Model B country 407 has 29 invoices and a `null` ratio |
| `tests/test_app.py` | A16 (6 tests), A11 updated for the step-5 button, autouse fixture points `EVALUATION_METRICS_PATH` at an empty temp path |

Not touched: `src/`, `app/precompute.py`, `app/outreach.py`, `app/screens/common.py`, notebooks, specs, records, `tests/fixtures/`.

## 2. Sections built (spec 3.8)

1. **Progression:** Training "done"; Validation "done: Validation on the training period"; Test set "waiting for the Evaluator" (or "done: figures with real outcomes, from the Evaluator" and the file's contents as JSON once it exists); Open invoices "forecast only, no accuracy claim". A banner says every figure is "Validation on the training period".
2. **Stage 1 and Stage 2 side by side:** Stage 1 logistic on the left; Model B with Model A below it on the right. Each table: AUC, PR-AUC, top-20% capture, precision and recall at the high cut-off, the high cut-off, predicted vs actual late rate, invoices evaluated (and late); "Last fold" beside the card's fold-averaged column (named "Model card: average of the 5 validation folds" for Stage 1; "average of folds 2 to 4 (and of 5 note generations)" for Model B); a plain line for every measure; fold string as caption. The disclosure appears verbatim.
   - Worked capture, Stage 1 (real data): "Of the 676 invoices that turned out late on the last fold, 451 were in the riskiest 20% (884 invoices): 451 ÷ 676 = 66.7%."
   - Stage 2: the 20% counts are not whole numbers, so the page says so and uses the whole counts at the high cut-off: "46 were labelled Likely late (54 invoices at or above the high cut-off): 46 ÷ 121 = 38.0%" (Model A: 47 of 54, 47 ÷ 121 = 38.8%). Fractional counts (53.8, 45.8) are never shown. The page picks the worked form by whether the file's counts are whole.
   - Precision worked line: "451 of the 884 invoices labelled Likely late were late: 51.0%".
   - Stage 1 also shows the app's default high cut-off from `thresholds.json` (0.141).
3. **Does Stage 2 add value:** Model A vs Model B table with A, B, difference (B minus A), percentage points, 95% interval (absolute and pp), reading. The reading is "not statistically reliable" when the interval includes zero (stored `includes_zero`; if absent, the stored `ci_low`/`ci_high` are compared with zero), otherwise "interval excludes zero". On the real file all three lines read "not statistically reliable". Caption gives the resamples (1,000) from the file. Practical line from `late_caught_diff`: "In practice: Model B finds 1 fewer late invoice than Model A in its riskiest 20% on the same 269 invoices." Disclosure repeated.
4. **Calibration** (built; under 0.5 h): table per model (Stage 1, Model B, Model A) with probability group, invoices, average estimate, actual late rate, "small sample" under 30; plus the 70% line from the group starting "0.7", e.g. "In the 0.7-0.8 group (74 invoices), the average estimate is 73.9% and 82.4% turned out late."
5. **Fairness:** three tables (Stage 1 logistic, Model A, Model B) with group type, group, invoices, late rate, flag rate and ALL's flag rate, false-alarm rate and ALL's, false-alarm ratio (vs ALL), flag rate ÷ own late rate, status OK / REVIEW (read from `check`), why, "small sample" under 30, fold string and flagged share. The D-102 rule is written with the limits from the file. "Why" for REVIEW: "Both conditions hold: false alarms 7.29 times the overall rate (limit 1.25); flagged at 1.65 times its own late rate (limit 1.25)." For an OK group where only one condition holds (countries 406 and 818 in Stage 2, the Q-020 pattern) it says "Only one condition holds: ..., but ...". `null` ratios show "not defined".
6. **XGBoost vs logistic:** last-fold and card-average AUC, PR-AUC, top-20% for both, plus "Why the app uses logistic regression (D-119): averaged over the validation folds it catches 63.4% of late invoices in the riskiest 20%, against 62.8% for XGBoost, and it gives one probability per invoice."
7. **Evaluation integrity:** test-set status line, then one expander per stage (Stage 1 open, Model A, Model B, XGBoost) with evaluation period, data cut-off, outcome definition, model version (model, bundle and data SHA-256), population, method, test-set status and the limitations list, all from `integrity`.

No metric is computed. The page only rounds, adds percent signs, scales a share to pp for display, and compares stored values with stored limits or zero to choose wording.

## 3. Tests

```
$ python3 -m pytest -q tests/test_app.py
........................                                                 [100%]
24 passed in 6.67s

$ python3 -m pytest -q tests
138 passed, 4 warnings in 34.55s
```
(Was 131 after T-016; +7 = 6 new A16 tests and 1 net from the A11 rewrite. The 4 warnings are the existing sklearn imputer ones.)

A16 coverage: every side-by-side figure against hand-written expected strings from the fixture file; worked capture with the file's counts (Stage 1 20% counts; Stage 2 high-cut-off counts, no fractional count shown); "not statistically reliable" exactly on the lines whose interval includes zero (stored flag true, stored flag false, fallback, plus edge cases at 0); "small sample" at 29 and not at 30 (fairness and calibration); test step "waiting for the Evaluator" without the file and the Evaluator figures when a file exists; page without `metrics.json` shows a warning, no crash; no screen imports `sklearn` (existing test). A11 now expects Go buttons `go_1`, `go_2`, `go_3`, `go_5`.

**Real data:** AppTest on the real `app/data/` with the real `src/model/predict.py` and `models/`: the Model evidence page runs with no exception; the figures shown match T-016's tables (above).

## 4. Left out or for the coordinator

1. **Test-set figures:** the Evaluator file's shape is not specified yet, so when it exists the page shows its contents as JSON under "Test set (Evaluator, real outcomes)". A formatted table needs the Evaluator's shape.
2. **Card fold wording is text in code:** "average of the 5 validation folds" and "folds 2 to 4 (and of 5 note generations)" are labels, not figures, taken from the spec 2.2 / T-016 and the cards' `validation_folds` field. The Stage 1 card has no `validation_folds` field. If wanted, the ML Engineer could add one to every card or to `card_validation`, and the page would read it.
3. **Rule constants in code:** the "small sample" limit of 30 (coordinator, Nov 28, T-007) and "riskiest 20%" wording. The D-102 limits (1.25) are read from `fairness.json`.
4. **Calibration line** reports the 0.7-0.8 group's figures and does not judge them. For Stage 1 it reads 73.9% estimated vs 82.4% late. The owner may want a fixed sentence on whether that counts as "about 70%".
5. **Model card files** in `MODEL_DIR` are not read: `card_validation` in `metrics.json` already holds the cards' figures (T-016), so the page needs one fewer source.
6. `common.py` was not changed; metrics loading sits in the screen, so `load_app_data` and its cached shape stay as they were.
7. No screenshot; the AppTest runs above stand in for it.

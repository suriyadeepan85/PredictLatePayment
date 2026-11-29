# T-028 handoff: evidence page leads with the test set (G3)

**Agent:** App Engineer · **Date:** 2026-11-29 · **Branch:** `evidence-test` (nothing committed or pushed) · **Brief:** `tasks/T-028.md` · **Status of this work:** PROPOSED

## Files changed
| File | Change |
|---|---|
| `app/screens/model_evidence.py` | New text constants at the top (test wording, D-145 note, D-146 line, Model A caption, ceiling and XGBoost lines). New pure builders: `test_ready`, `test_side_by_side`, `test_worked_capture`, `test_cutoff_worked`, `test_practical_line`, `ceiling_line`, `d145_note`, `d146_line`, `review_count`, `fairness_heading`, `test_xgb_table`, `xgb_test_line`, `test_integrity_rows`. `render` now picks `_render_test` (test file complete) or `_render_validation` (the earlier page). The raw `st.json` dump is gone. Display rounding is now half-up on the stored decimal (see note 1). |
| `tests/app_fixtures/build_fixtures.py` | New `EVALUATION` dict in the T-027 file's shape (synthetic, distinct values; Stage 1's 20% flagged count is fractional and the baseline's late count is an expected count, as in the real file) and `write_evaluation(path)`. |
| `tests/test_app.py` | 10 new T-028 tests; the old "Evaluator file present" test now checks that an incomplete file is ignored with a warning; the T-023 caption test now expects the history-only caption above Model A. |

Not touched: `src/`, `app/precompute.py`, `reports/evaluation/`, notebooks, specs, records, `app/screens/common.py` (no helper was needed there).

## What the page shows with `reports/evaluation/metrics.json` present
1. **Progression:** Test set "done: real outcomes, scored once (Nov 29)"; Open invoices "forecast only, no accuracy claim".
2. **Stage 1, Model B, Model A blocks** (one under another, so the wide tables fit). Each table's columns are: Test set (unseen invoices, real outcomes), Validation on the training period (last fold), Validation on the training period (model card average), and Baseline for comparison (test set, "late last time"). The rows are AUC, PR-AUC, top-20% capture with counts, precision and recall at the saved cut-off with counts, the cut-off, predicted vs actual, and invoices (late). Worked lines on real data:
   - "Test set: of the 1,690 invoices that turned out late, 1,078 were in the riskiest 20% of the 12,526 invoices: 1,078 ÷ 1,690 = 63.8%."
   - "Test set, precision at the saved high cut-off (0.141): 1,020 of the 2,204 invoices labelled Likely late were late: 1,020 ÷ 2,204 = 46.3%." Recall: 1,020 ÷ 1,690 = 60.4%.
   - Fractional counts (2,505.2 flagged; the baseline's 821.33) are never shown; those cells show the percentage only.
3. **Model B vs Model A (test):** the table reads AUC "statistically reliable"; PR-AUC and top 20% "not statistically reliable" (taken from the file's `includes_zero`). Then: "In practice: Model B finds 3 more late invoices than Model A in its riskiest 20% on the same 320 invoices (43 against 40 of 115 late). This difference is not statistically reliable." The ceiling line gives AUC 49.5%, PR-AUC 23.9%, top 20% 30.0%, with the ceiling's test AUC of 0.824. The validation A vs B table follows, labelled "Validation on the training period (for comparison)". The synthetic-notes caption is in view above both tables.
4. **Captions:** "History only: no notes used; shown as the baseline for Stage 2." sits above the Model A results, the Model A calibration table and the Model A fairness table. The synthetic-notes caption sits above Model B's tables and the A vs B tables.
5. **Fairness:** the test-set D-102 tables (flag rule read from the file: "score >= saved validation high cut-off 0.140658") and a visible warning: "G3 accepted with a condition (D-146): five Stage 1 groups fail the fairness check; the app always routes them to review, never chase." ("five" is the length of the file's `review` list.) The validation fairness tables are in an expander.
6. **D-145 note** under the Model B block: "...where 45% of invoices were late, so on the test set it flags only 8.4%...". 45% is the validation `model_b.actual_late_rate` (0.4498). 8.4% is the test fairness ALL `flag_rate` (0.0844).
7. **Calibration:** test tables first, using the D-140 rule. On real data, Stage 1 groups 0.1-0.2 and 0.8-0.9 and Model A group 0.7-0.8 get "Estimates in this range run a little low". The validation calibration tables are in an expander.
8. **XGBoost vs logistic:** test AUC and top 20% beside the validation card averages. The existing D-119 line stays, plus: "On the test set: XGBoost AUC 0.850 against 0.845 for logistic regression; top-20% capture 64.9% against 63.8%. The app's choice was made on validation and was not changed after seeing test results."
9. **Integrity:** the test integrity fields and model bundle SHA-256s from the file, then the existing validation expanders.

**Fallback:** with no file, the page renders the validation page as before ("waiting for the Evaluator"). A file that exists without the Stage 1, Model A and Model B blocks is ignored, with a warning. With a test file but no validation `metrics.json`, the test figures still show, and validation cells read "not loaded".

**Real-data check:** AppTest on the real `app/data/`, `models/` and `reports/evaluation/metrics.json`: no exception, and every figure above matches `reports/evaluation_2026-11-29.md`.

## Tests
`python3 -m pytest -q tests`: **223 passed, 4 warnings in 172.14s** (the 4 warnings are the existing sklearn ones). `tests/test_app.py` alone: 51 passed. Expected values in the new tests are written by hand from the fixture file. There are also hand checks of the real file's reading pattern (AUC reliable, PR-AUC and top 20% not), the 1,078 of 1,690 worked line, the 45% / 8.4% note and the "five groups" line.

## Notes for the coordinator and owner
1. **Rounding changed (display only), on both the test and validation pages.** Binary-float rounding showed one stored value two ways: real Model A PR-AUC 0.6435 showed 0.643 in its block and 0.644 in the A vs B table (0.643501). The baseline AUC 0.6845 also showed 0.684 against the report's 0.685. `f3`, `f2` and `pct` now round the stored decimal half up. Visible effect on the validation page: Model B validation PR-AUC now shows 0.768 instead of 0.767 (stored 0.7675).
2. **The Model A caption applies to the validation page too.** Item 4 is a wording fix, so I applied it wherever a Model A block appears. Strictly, that means the validation page is not "exactly as now". Revert in `_stage2_caption` if the owner wants the old caption there.
3. **Left out:**
   - The Evaluator's `verdict` block ("G3 NOT PASSED: M4 fail"). D-146 has since accepted G3 with a condition, so showing it would contradict the D-146 line.
   - The `stage1_vs_baseline` bootstrap intervals (not in the brief; the baseline column is there).
   - `fairness_top20_view` (T-027 says it gives the same REVIEW groups).
4. **Text constants that carry a number:** "Nov 29" in the progression text is from the brief, not read from the file. Every metric, count, rate and the "five" are read from the files.
5. The validation fairness and calibration tables are now in expanders when the test file is present (the test figures lead). The integrity limitations still say "test-set figures come from the Evaluator", which is accurate.

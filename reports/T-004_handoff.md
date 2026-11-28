# T-004 handoff: D-102 in notebooks 06 and 07, fairness files for the app

Written by the coordinator from the builder's report (the brief's "Must not" list omitted this file; brief defect, coordinator Nov 28).

## Done
- `src/model/train.py`: `fairness_check(rates)` (D-102: REVIEW when false_alarm_ratio > 1.25 AND flag_rate / late_rate > 1.25), `fairness_table(df, score_col, group_col)`, `fairness_report(tables, model, fold)` (JSON with rule, fold, share flagged, per-group rates, ratios, check). `group_rates` logic unchanged; docstring cites D-102.
- `notebooks/build_stage1_notebook.py` section 4: cites D-102; business_code and hist_group for XGBoost and logistic; writes `models/stage1_fairness.json` (XGBoost, fold 5).
- `notebooks/build_stage2_notebook.py` section 2: shared function; country_code and hist_group; writes `models/stage2_fairness.json` (Model B logistic, fold 4, note seed 42, 70% noted).
- `.ipynb` files regenerated from the builders, not executed.
- `tests/test_fairness.py`: both conditions → REVIEW; one condition → ok; ratio exactly 1.25 → ok; JSON serialises and records rule and fold.

## Evidence
`python3 -m pytest -q tests`: 32 passed, 6 skipped (raw data absent). No "D-022" in notebook builders or `src/`.

## Limits and open points
1. Results exist only after notebooks 06 and 07 are re-run with raw data. D-091 and D-095 were computed under D-022 and are out of date until then.
2. A group with a late rate of 0 gives an infinite flag_vs_own_late, read as above 1.25 (REVIEW if the false-alarm condition also holds); stored as null in JSON.
3. Stage 2 fold: the file records fold 4 (last fold); D-111 headline figures use folds 2 to 4. Reviewer to confirm this is consistent with D-111's intent for the fairness check.

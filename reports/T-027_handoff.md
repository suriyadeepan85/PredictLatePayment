# T-027 handoff: one-time test-set evaluation (G3 verdict)

**Agent:** Evaluator, fresh session · **Date:** 2026-11-29 · **Branch:** `evaluation` (nothing committed or pushed) · **Full report:** `reports/evaluation_2026-11-29.md`

## Files written
- `src/model/evaluate.py` (new): pure helpers (`split_metrics`, `rates_at_cutoff`, `ceiling_recovery`, `m2_status`, `leakage_alarm`, `any_review`, `strip_versions`), plus `build_populations` and `score_bundle`. The M1 to M5 pass rules are in its docstring and were fixed before any test score was computed.
- `notebooks/build_evaluation_notebook.py` → `notebooks/08_evaluation.ipynb` (executed, no errors).
- `reports/evaluation/metrics.json`: per model, the same keys as `models/validation_metrics.json`, plus `split: "test"` and `model_version`; also `b_vs_a`, `stage1_vs_baseline`, `ceiling_recovery`, `fairness`, `fairness_top20_view`, `integrity`, `verdict`.
- `reports/evaluation_2026-11-29.md`, `tests/test_evaluation.py` (8 tests).
- Not touched: models, notebooks 05 to 07, `app/`, `src/model/predict.py`, specs, records (DECISIONS, OPEN_ITEMS, STATUS, session log).

## Populations (checked against contract section 9 before scoring)
- Invoice set test: 12,526 invoices, 1,690 late (13.5%), posted 2019-10-01 to 2020-02-27.
- IBM Stage 2 test (D-103): 320 invoices, 115 late (35.9%), 102 disputed.
- Model B note inputs match `data/generated/note_features.csv` on all 320 invoices. Notes file: `data/synthetic/notes_masked.csv`, SHA-256 `611be44851c8b925e739ec9f52eac006862fcd1cccc541736a2c0d602fa69223`.

## Headline test figures
| Model | Invoices (late) | AUC | PR-AUC | Top-20% late caught | At saved high cut-off: precision, recall | Mean predicted vs actual |
|---|---|---|---|---|---|---|
| Invoice baseline | 12,526 (1,690) | 0.685 | 0.308 | 821.33 of 1,690 (48.6%) | no cut-off | 0.104 vs 0.135 |
| Stage 1 logistic (app) | 12,526 (1,690) | 0.845 | 0.614 | 1,078 of 1,690 (63.8%) | 1,020 of 2,204 = 0.463; 1,020 of 1,690 = 0.604 (cut-off 0.1407) | 0.127 vs 0.135 |
| Stage 1 XGBoost | 12,526 (1,690) | 0.850 | 0.614 | 1,097 of 1,690 (64.9%) | 1,010 of 2,107 = 0.479; 0.598 (cut-off 0.1588) | 0.115 vs 0.135 |
| IBM baseline | 320 (115) | 0.634 | 0.451 | 34.29 of 115 (29.8%) | no cut-off | 0.350 vs 0.359 |
| Model A | 320 (115) | 0.750 | 0.644 | 40 of 115 (34.8%) | 34 of 47 = 0.723; 34 of 115 = 0.296 (cut-off 0.6713) | 0.382 vs 0.359 |
| Model B (app) | 320 (115) | 0.787 | 0.663 | 43 of 115 (37.4%) | 21 of 27 = 0.778; 21 of 115 = 0.183 (cut-off 0.7404) | 0.374 vs 0.359 |
| Ceiling (eval only) | 320 (115) | 0.824 | 0.725 | 50 of 115 (43.5%) | no cut-off | 0.375 vs 0.359 |

## Model B minus Model A (320 invoices, paired bootstrap, 1,000 resamples, seed 42)
- AUC +3.7 points, 95% +0.4 to +7.3: **excludes zero**.
- PR-AUC +2.0 points, −3.9 to +7.2: includes zero.
- Top-20% capture +2.6 points (43 vs 40 late), −2.9 to +8.7: includes zero.
- Share of the ceiling's gain recovered: AUC 49.5%, PR-AUC 23.9%, top 20% 30% (3 of 10 extra late invoices).
- Stage 1 minus baseline: AUC +16.1 (+15.0 to +17.2), top 20% +15.2 (+13.3 to +17.4).

## Fairness (D-102, flagged at the saved validation cut-off; the top-20%-of-test view gives the same result)
- Stage 1 logistic: **5 REVIEW groups**, the same as on validation. business_code CA02 (977 invoices; false alarms 468 of 493, ratio 8.69), U002 (33; 11 of 16, ratio 6.29), U013 (130; 66 of 91, ratio 6.64), history limited (397; 138 of 287, ratio 4.40), history none (137; 95 of 98, ratio 8.87). Overall false-alarm rate 10.9% (1,184 of 10,836). U001 and history enough: ok.
- Model B: all ok. Country 406's false-alarm ratio is 2.68 (4 of 51), but it passes because its flag rate (13.0%) is below its real late rate (33.8%). All 320 test invoices are in the "enough" history group, so the history check is uninformative.
- Model A: all ok.

## M1 to M5
| # | Result |
|---|---|
| M1 | PASS: AUC 0.845 vs 0.685; top 20% 1,078 vs 821.33 of 1,690 |
| M2 | PASS on AUC (interval +0.4 to +7.3 points); the PR-AUC and top-20% intervals include zero |
| M3 | PASS: Model B AUC 0.787 (< 0.95, < ceiling 0.824) |
| M4 | FAIL under D-102: 5 Stage 1 groups are REVIEW; Model B passes |
| M5 | PASS: an independent second run gave identical metrics |

## Verdict
**G3 not passed as written: M4 fails (Stage 1 fairness); M1, M2, M3 and M5 pass.** Owner decisions needed:
1. **M4 wording.** `ml_engineer.md` M4 ("unless that group's real late rate is also higher") would pass: every failing group's real late rate is above the 13.5% overall rate. D-102, the approved rule that replaced D-022, fails it. I scored M4 with D-102. The app already shows these invoices as "review".
2. **Stage 2 cut-off.** Model B's saved validation cut-off flags only 27 of 320 test invoices (8.4%; recall 18.3%), because it was set on a fold with a 45% late rate. Reported, not fixed.
3. **M2 margin.** M2 passes on AUC only, with a lower bound of +0.4 points, on one note generation. The gain is an upper bound, because the notes are synthetic and read by a near-perfect reader (D-111).

## Model versions (bundle SHA-256)
- stage1_logistic `208dedbeebc650fb714d314877c72f31354c22d86e4137bf4c4cf8ec59f0d4ba`
- stage1_xgboost `a11e41109459d2bf8c36aa1a81ac3f7dea84c7c0ee0bbb6f6729f5f4147d170a`
- model_a_logistic `9e2bb14ee9e370b93f1805c39a600af52c9f6da1e04520b09a6ab5d9fb031119`
- model_b_logistic `a32a237ae1b353cf1dcb5dc2517b7b735de487662747f04bf70c808bde505730`
- ceiling_logistic `0d90c79e1fe2a88355211587a2b9eee38c7bccd90b14c3d267dde926f79020df`
- Data: invoice set `3409441a…6cf88`, IBM `f5d488ea…5c19` (SHA-256 checked at load)

## Test output
`python3 -m pytest -q tests`: **212 passed, 1 xfailed, 4 warnings in 177.68s**. Includes 8 new tests in `tests/test_evaluation.py`.

## For the checkpoint (not done here; records are owner-gated)
- Suggested PROPOSED observation: test-set evidence as above, citing `reports/evaluation/metrics.json`.
- Open questions: the M4 wording against D-102; the Stage 2 cut-off on test.
- The evidence page still shows validation figures. Switching it to test figures is a separate task.

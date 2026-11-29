# T-016 handoff: evidence inputs (`validation_metrics.json`, Model A fairness), step 2a

**Agent:** ML Engineer · **Date:** November 29, 2026 · **Branch:** `evidence-metrics` (not committed; the coordinator commits)
**Spec:** `specs/app.md` v0.4 step 2a, sections 2.1, 2.2, 3.8 · **Brief:** `tasks/T-016.md`

All figures below are **validation figures on the training period**. No test-set row (`set == "test"`) was read by any new code, and no test figure is reported.

## 1. Files

| File | Change |
|---|---|
| `src/model/train.py` | New pure helpers: `high_cutoff`, `precision_recall_at`, `top_share_counts`, `calibration_groups`, `paired_bootstrap`, `evidence_metrics` (one 2.2 entry), `b_vs_a` (2.2 block), plus `merge_json` (lets both notebooks write their own part of one file) |
| `tests/test_metrics.py` | New. 10 tests on hand-made data, with expected values worked out by hand in the comments |
| `notebooks/build_stage1_notebook.py`, `06_stage1_model.ipynb` | New section 7 writes `stage1` and `stage1_xgboost` plus their `integrity` entries (after the bundles are saved, so the bundle SHA-256 is that of the saved file) |
| `notebooks/build_stage2_notebook.py`, `07_stage2_models.ipynb` | New section 2b writes `models/stage2a_fairness.json` (Model A, same function and fold-4 invoices as Model B); new section 6 writes `model_a`, `model_b`, `b_vs_a` and their `integrity` entries |
| `app/precompute.py` | `check_metrics` now also checks the nested keys (top20, calibration rows, each `b_vs_a` metric, `late_caught_diff`, the 7 integrity keys per entry, `integrity.stage1` present), and stops if an integrity entry's `bundle_sha256` differs from the bundle precompute found. The report lists the fairness tables and metrics stages present |
| `tests/test_precompute.py` | 9 new cases: nested key missing (7 cases), bundle hash mismatch, Model A fairness copied |

Not touched: `app/screens/`, `app/outreach.py`, `src/model/predict.py`, `tests/fixtures/`, any spec or record.

## 2. `models/validation_metrics.json` shape (spec 2.2, plus extras)

Per stage (`stage1`, `stage1_xgboost`, `model_a`, `model_b`): every 2.2 key. Extra keys, safe to ignore: `high_counts` (`flagged`, `late_flagged` at the high cut-off). `b_vs_a` extras: `includes_zero` per metric, `late_caught` (`a`, `b`), `seed`.
`integrity` has one entry per stage key (`stage1`, `stage1_xgboost`, `model_a`, `model_b`), each with the 7 keys of 2.2 plus `test_set_status: "not yet evaluated"`. `model_version` is a dict `{"model", "bundle_sha256", "data_sha256"}` (the brief asks for the bundle hash, the spec for the card's `data_sha256`; both are there).
Each model's `high_cutoff` is the D-105 rule on its own last-fold scores (Stage 1 logistic 0.140658 = `thresholds.json`). Calibration groups are fixed 0.1-wide probability bands (`0.0-0.1` ... `0.9-1.0`, last band includes 1.0), empty bands left out.

## 3. Headline numbers

### Stage 1, fold 5 (Aug 17 to Sep 30, 2019), 4,420 invoices, 676 late

| | Logistic (app) | XGBoost (comparison) |
|---|---|---|
| AUC / PR-AUC (fold 5) | 0.852 / 0.677 | 0.856 / 0.653 |
| Card, averaged over 5 folds: AUC / PR-AUC / top-20% | 0.816 / 0.613 / 63.4% | 0.830 / 0.594 / 62.8% |
| High cut-off | 0.140658 | 0.158801 |
| Precision at high cut-off | 0.510 (451 of 884) | 0.510 (451 of 884) |
| Recall at high cut-off | 0.667 (451 of 676) | 0.667 (451 of 676) |
| Mean predicted vs actual | 0.134 vs 0.153 | 0.134 vs 0.153 |

**Worked top-20% calculation (logistic):** of the 676 invoices that turned out late on the last fold, 451 were in the riskiest 20% (884 invoices): 451 ÷ 676 = **66.7%**. This matches D-126. No tied scores at the cut-off, so the counts are whole numbers. On fold 5 both models catch exactly 451; D-119's 63.4% vs 62.8% is the 5-fold average (the card figure).

**Calibration, Stage 1 logistic (fold 5):**

| Group | Invoices | Mean predicted | Actual rate |
|---|---|---|---|
| 0.0-0.1 | 3,258 | 0.041 | 0.055 |
| 0.1-0.2 | 519 | 0.139 | 0.204 |
| 0.2-0.3 | 127 | 0.245 | 0.268 |
| 0.3-0.4 | 68 | 0.346 | 0.250 |
| 0.4-0.5 | 46 | 0.447 | 0.391 |
| 0.5-0.6 | 63 | 0.563 | 0.571 |
| 0.6-0.7 | 87 | 0.657 | 0.598 |
| 0.7-0.8 | 74 | 0.739 | 0.824 |
| 0.8-0.9 | 79 | 0.845 | 0.937 |
| 0.9-1.0 | 99 | 0.975 | 0.990 |

A 70% estimate means roughly 70% to 80% late; the low bands run slightly low (D-100).

### Stage 2, fold 4 (Mar 7 to Jun 30, 2013), 269 IBM-set invoices unpaid on their Stage 2 date, 121 late (seed-42 notes, 70% noted)

| | Model A (history only) | Model B (history plus notes) |
|---|---|---|
| AUC / PR-AUC (fold 4) | 0.807 / 0.756 | 0.822 / 0.768 |
| Card, folds 2 to 4 (B over 5 generations): AUC / PR-AUC / top-20% | 0.790 / 0.723 / 39.1% | 0.816 / 0.757 / 39.3% |
| High cut-off | 0.671253 | 0.740351 |
| Precision at high cut-off | 0.870 (47 of 54) | 0.852 (46 of 54) |
| Recall at high cut-off | 0.388 (47 of 121) | 0.380 (46 of 121) |
| Top 20% (53.8 invoices) | 46.8 of 121 = 38.7% | 45.8 of 121 = 37.9% |
| Mean predicted vs actual | 0.433 vs 0.450 | 0.424 vs 0.450 |

**B minus A, paired bootstrap on the same 269 invoices (1,000 resamples, seed 42, 95% percentile interval):**

| Metric | A | B | Difference | Interval | Includes zero |
|---|---|---|---|---|---|
| AUC | 0.807 | 0.822 | +0.015 (+1.5 pp) | -0.019 to +0.046 | yes |
| PR-AUC | 0.756 | 0.768 | +0.012 (+1.2 pp) | -0.048 to +0.072 | yes |
| Top-20% capture | 38.7% | 37.9% | -0.8 pp | -5.2 to +4.2 pp | yes |

`late_caught_diff` = **-1** (Model B has one fewer late invoice in its riskiest 20% than Model A: 45.8 vs 46.8). All three intervals include zero, so the page shows "not statistically reliable" for every line.

Calibration groups for Model A and Model B are in the file (10 bands each, 3 to 44 invoices per band; small).

## 4. Model A fairness (`models/stage2a_fairness.json`)

`rule: "D-102"`, `model: "model_a_logistic"`, `flag_share: 0.2`, fold "4 (last rolling-validation fold, training period; same invoices as Model B)". **Every group is "ok".**

| Group | Invoices | Late rate | Flag rate | False-alarm ratio | Flag vs own late | Check |
|---|---|---|---|---|---|---|
| country 391 | 52 | 0.346 | 0.000 | 0.00 | 0.00 | ok |
| country 406 | 67 | 0.478 | 0.224 | 1.81 | 0.47 | ok |
| country 770 | 58 | 0.397 | 0.138 | 0.60 | 0.35 | ok |
| country 818 | 53 | 0.585 | 0.340 | 1.92 | 0.58 | ok |
| country 897 | 39 | 0.436 | 0.308 | 0.96 | 0.71 | ok |
| hist_group enough | 269 | 0.450 | 0.197 | 1.00 | 0.44 | ok |
| ALL | 269 | 0.450 | 0.197 | 1.00 | 0.44 | ok |

Countries 406 and 818 have false alarms above 1.25 times the overall rate, but they are flagged at under their own late rate, so the second D-102 condition never triggers (the Q-020 pattern, same as Model B). Fold 4 has only the "enough" history group.

## 5. Bundle hashes and other outputs

All 8 bundles (`*.joblib`), all model cards, `stage1_fairness.json`, `stage2_fairness.json` and every chart in `docs/img/` have **the same SHA-256 as before the re-run** (compared file by file). For example `stage1_logistic.joblib` 208dedbe..., `model_a_logistic.joblib` 9e2bb14e..., `model_b_logistic.joblib` a32a237a.... Notebook 06 ran in about 20 s, notebook 07 in about 8 min, both without error.

## 6. Precompute and tests

- `python3 -m app.precompute`: ran with no stop. `app/data/metrics.json` is written and equals `models/validation_metrics.json`; `fairness.json` holds `stage1_logistic`, `model_a_logistic` and `model_b_logistic`. All key checks passed, including the new bundle-hash cross-check. Replay figures unchanged from T-010 (high 12.3%, medium 28.8%, low 58.9%).
- `python3 -m pytest -q tests`: **131 passed, 4 warnings in 35.38s** (was 112; warnings are the existing sklearn imputer ones).

## 7. Points for the coordinator, App Engineer or owner

1. **Stage 2 top-20% counts are not whole numbers** (53.8 flagged, 46.8 / 45.8 late) because 20% of 269 is 53.8 and the capture shares the boundary proportionally (the same definition as the cards). The worked calculation for Stage 2 should either show one decimal or use the high-cut-off counts (47 of 54 for A, 46 of 54 for B), which are whole. The fairness file's flag rate uses exactly 53 flagged invoices (`rank <= 53.8`), so it differs slightly from 53.8. Stage 1 counts are whole.
2. **"Does Stage 2 add value" reads weak on this fold:** AUC and PR-AUC are higher for Model B, but every interval includes zero and Model B catches one fewer late invoice in its top 20%. With 269 invoices, the fold is too small to show a reliable difference. D-112's fold-averaged gain (0.79 to 0.82 AUC) is the card figure.
3. **Stage 1 fold-5 figures are higher than the averages** (AUC 0.852 vs 0.816 averaged), because the last fold has the most history. The page should show both (the card figure is in `card_validation`).
4. Logistic and XGBoost have identical precision, recall and top-20% counts on fold 5 (451 of 884), checked independently from the raw fold scores; they differ in AUC, PR-AUC and calibration.
5. No new records were created. The figures above could go into a PROPOSED observation record if the coordinator wants one.

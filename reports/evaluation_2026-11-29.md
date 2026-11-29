# Test-set evaluation, November 29, 2026 (G3)

**Evaluator:** fresh session (T-027), did not build the models · **Status:** for owner review at G3 · **Rerun:** `notebooks/08_evaluation.ipynb` (built by `notebooks/build_evaluation_notebook.py`) · **Figures:** `reports/evaluation/metrics.json`

## What was done
- The saved, frozen models were scored once on their held-out test sets. Nothing was trained, tuned or changed.
- Invoice set test population: paid invoices posted October 1, 2019 onward (`set == "test"`), **12,526 invoices, 1,690 late (13.5%)**, posted October 1, 2019 to February 27, 2020. Matches contract section 9.
- IBM set test population: invoices dated July 1, 2013 onward that were still unpaid on their Stage 2 date (due date minus 10 days, D-103), **320 invoices, 115 late (35.9%), 102 disputed**, dated July 1 to December 2, 2013. Matches contract section 9.
- Late means paid more than 3 calendar days after the due date (D-012).
- High cut-offs are the saved validation cut-offs in `models/validation_metrics.json`, never set on the test set. The baselines and the ceiling have no saved cut-off, so they have no precision or recall figure.
- Model B reads the committed masked notes `data/synthetic/notes_masked.csv` (SHA-256 `611be448…f79020df`; note generation seed 42, 70% of disputes noted by the Stage 2 day). Its note inputs on the 320 test invoices match `data/generated/note_features.csv` exactly. **Every Stage 2 figure uses synthetic notes anchored to real dispute events, read by a near-perfect rules-based reader, so the gain from notes is an upper bound on real note reading (D-111).**
- The pass rules for M1 to M5 were written into `src/model/evaluate.py` before any test score was computed.
- Ties: the "late last time" baseline gives many invoices the same score, so its top-20% count is the expected number under random tie-breaking (for example 821.33), as in validation.

## Model versions (SHA-256 of the saved bundle)
| Model | Bundle SHA-256 |
|---|---|
| stage1_logistic (the app) | `208dedbeebc650fb714d314877c72f31354c22d86e4137bf4c4cf8ec59f0d4ba` |
| stage1_xgboost (comparison) | `a11e41109459d2bf8c36aa1a81ac3f7dea84c7c0ee0bbb6f6729f5f4147d170a` |
| model_a_logistic | `9e2bb14ee9e370b93f1805c39a600af52c9f6da1e04520b09a6ab5d9fb031119` |
| model_b_logistic (the app) | `a32a237ae1b353cf1dcb5dc2517b7b735de487662747f04bf70c808bde505730` |
| ceiling_logistic (evaluation only) | `0d90c79e1fe2a88355211587a2b9eee38c7bccd90b14c3d267dde926f79020df` |

The first four match the hashes recorded at validation. The baselines are rules ("late last time"; customers with no history get the training late rate: 0.1461 on 24,634 invoice-set training invoices, 0.4249 on 1,278 IBM training invoices).

## Stage 1: invoice set (12,526 invoices, 1,690 late)
| Model | AUC | PR-AUC | Late caught in the top 20% (2,505 invoices) | High cut-off | Flagged at cut-off | Precision | Recall | Mean predicted vs actual |
|---|---|---|---|---|---|---|---|---|
| Baseline (late last time) | 0.685 | 0.308 | 821.33 of 1,690 (48.6%) | none | | | | 0.104 vs 0.135 |
| **Stage 1 logistic (app)** | **0.845** | **0.614** | **1,078 of 1,690 (63.8%)** | 0.1407 | 2,204 | 0.463 (1,020 of 2,204) | 0.604 (1,020 of 1,690) | 0.127 vs 0.135 |
| Stage 1 XGBoost | 0.850 | 0.614 | 1,097 of 1,690 (64.9%) | 0.1588 | 2,107 | 0.479 (1,010 of 2,107) | 0.598 (1,010 of 1,690) | 0.115 vs 0.135 |

- Stage 1 minus baseline (paired bootstrap, 1,000 resamples, seed 42): AUC +16.1 points (95% +15.0 to +17.2), PR-AUC +30.6 points (+28.9 to +32.4), top-20% capture +15.2 points (+13.3 to +17.4). No interval comes near zero.
- Test figures are close to validation (fold 5: AUC 0.852, top-20% capture 66.7%; 5-fold average AUC 0.816). XGBoost is slightly ahead on test (19 more late invoices in its top 20%), the reverse of validation; the app model choice (D-119) was made on validation and is not revisited here.
- Probabilities still run a little low: mean predicted 0.127 against an actual 0.135 (D-100). At the saved cut-off the logistic model flags 2,204 invoices (17.6%), close to the intended 20%.

Calibration, Stage 1 logistic (probability group: invoices, mean predicted, actual late rate): 0.0-0.1: 9,396, 0.043, 0.052 · 0.1-0.2: 1,427, 0.135, 0.196 · 0.2-0.3: 391, 0.247, 0.194 · 0.3-0.4: 128, 0.347, 0.297 · 0.4-0.5: 114, 0.450, 0.377 · 0.5-0.6: 199, 0.562, 0.497 · 0.6-0.7: 271, 0.651, 0.583 · 0.7-0.8: 230, 0.745, 0.696 · 0.8-0.9: 173, 0.845, 0.908 · 0.9-1.0: 197, 0.983, 0.970. The middle groups (0.2 to 0.8) run high by about 5 to 7 points; the low groups run low. All calibration groups for every model are in `metrics.json`.

## Stage 2: IBM set (320 invoices, 115 late)
| Model | AUC | PR-AUC | Late caught in the top 20% (64 invoices) | High cut-off | Flagged at cut-off | Precision | Recall | Mean predicted vs actual |
|---|---|---|---|---|---|---|---|---|
| Baseline (late last time) | 0.634 | 0.451 | 34.29 of 115 (29.8%) | none | | | | 0.350 vs 0.359 |
| Model A (no notes) | 0.750 | 0.644 | 40 of 115 (34.8%) | 0.6713 | 47 | 0.723 (34 of 47) | 0.296 (34 of 115) | 0.382 vs 0.359 |
| **Model B (notes, app)** | **0.787** | **0.663** | **43 of 115 (37.4%)** | 0.7404 | 27 | 0.778 (21 of 27) | 0.183 (21 of 115) | 0.374 vs 0.359 |
| Ceiling (Disputed flag; evaluation only) | 0.824 | 0.725 | 50 of 115 (43.5%) | none | | | | 0.375 vs 0.359 |

**Model B minus Model A, same 320 invoices (paired bootstrap, 1,000 resamples, seed 42):**
| Measure | A | B | B minus A | 95% interval | Includes zero? |
|---|---|---|---|---|---|
| AUC | 0.750 | 0.787 | +3.7 points | +0.4 to +7.3 | No |
| PR-AUC | 0.644 | 0.663 | +2.0 points | −3.9 to +7.2 | Yes |
| Top-20% capture | 34.8% (40 of 115) | 37.4% (43 of 115) | +2.6 points (3 more late invoices) | −2.9 to +8.7 | Yes |

**Share of the ceiling's gain that Model B recovers** ((B − A) / (ceiling − A)): AUC 49.5%, PR-AUC 23.9%, top-20% capture 30% (3 of the ceiling's 10 extra late invoices).

What this means in plain English:
- On the test invoices, reading the notes improves the ranking (AUC) by 3.7 points, and the interval just clears zero (lower end +0.4). On the measures closest to the app's job, PR-AUC and the riskiest 20%, the gain (3 more late invoices of 115) is not statistically reliable. This is one note generation (seed 42) on 320 invoices.
- All three IBM models score lower on test than on validation (fold 4: Model A AUC 0.807, Model B 0.822), as expected for a later period with a lower late rate (35.9% against 45.0%).
- **The saved cut-offs flag far fewer invoices on test than intended.** Model B's validation cut-off (0.7404) flags 27 of 320 invoices (8.4%) and catches 21 of 115 late (18.3%); Model A's flags 47 (14.7%). The cut-offs were set on a fold with a 45% late rate. Precision at the cut-off is high (77.8%), recall is low. Reported, not fixed.
- Model B probabilities run slightly high on test: mean 0.374 against an actual 0.359.

## Fairness (D-102), flagged at the saved validation cut-off
Rule: a group is REVIEW when its false-alarm rate is above 1.25 times the overall rate AND its flag rate is above 1.25 times its own real late rate. The literal "top 20% of test scores" view gives the same REVIEW groups for every model (in `metrics.json`, `fairness_top20_view`).

**Stage 1 logistic (12,526 invoices; overall: 2,204 flagged, false alarms 1,184 of 10,836 on-time = 10.9%, missed 670 of 1,690 late = 39.6%)**
| Group | Invoices | Real late rate | Flag rate | False-alarm rate | Miss rate | False-alarm ratio | Flag vs own late | Check |
|---|---|---|---|---|---|---|---|---|
| business_code CA02 | 977 | 49.5% (484) | 96.7% (945) | 94.9% (468 of 493) | 1.4% (7 of 484) | 8.69 | 1.95 | REVIEW |
| business_code U001 | 11,386 | 10.1% (1,150) | 9.9% (1,129) | 6.2% (639 of 10,236) | 57.3% (659 of 1,150) | 0.57 | 0.98 | ok |
| business_code U002 | 33 | 51.5% (17) | 84.8% (28) | 68.8% (11 of 16) | 0% (0 of 17) | 6.29 | 1.65 | REVIEW |
| business_code U013 | 130 | 30.0% (39) | 77.7% (101) | 72.5% (66 of 91) | 10.3% (4 of 39) | 6.64 | 2.59 | REVIEW |
| history enough | 11,992 | 12.9% (1,541) | 15.4% (1,852) | 9.1% (951 of 10,451) | 41.5% (640 of 1,541) | 0.83 | 1.20 | ok |
| history limited | 397 | 27.7% (110) | 55.2% (219) | 48.1% (138 of 287) | 26.4% (29 of 110) | 4.40 | 1.99 | REVIEW |
| history none | 137 | 28.5% (39) | 97.1% (133) | 96.9% (95 of 98) | 2.6% (1 of 39) | 8.87 | 3.41 | REVIEW |

Five groups fail, the same five as on validation. In each, the model flags nearly every invoice, well beyond the group's real late rate. Under D-102 these invoices show in the app as "review", not "chase". Group counts are worked out from the rates stored in `metrics.json`.

**Model B (320 invoices; overall: 27 flagged, false alarms 6 of 205 = 2.9%, missed 94 of 115 = 81.7%)**
| Group | Invoices | Real late rate | Flag rate | False-alarm rate | Miss rate | False-alarm ratio | Flag vs own late | Check |
|---|---|---|---|---|---|---|---|---|
| country 391 | 64 | 26.6% (17) | 1.6% (1) | 0% (0 of 47) | 94.1% (16 of 17) | 0.00 | 0.06 | ok |
| country 406 | 77 | 33.8% (26) | 13.0% (10) | 7.8% (4 of 51) | 76.9% (20 of 26) | 2.68 | 0.38 | ok |
| country 770 | 79 | 29.1% (23) | 1.3% (1) | 0% (0 of 56) | 95.7% (22 of 23) | 0.00 | 0.04 | ok |
| country 818 | 51 | 47.1% (24) | 17.6% (9) | 3.7% (1 of 27) | 66.7% (16 of 24) | 1.27 | 0.38 | ok |
| country 897 | 49 | 51.0% (25) | 12.2% (6) | 4.2% (1 of 24) | 80.0% (20 of 25) | 1.42 | 0.24 | ok |

Country 406's false-alarm ratio is 2.68 (4 false alarms of 51), but it passes because its flag rate (13.0%) is far below its real late rate. All 320 IBM test invoices are in the "enough" history group, so the history-group check says nothing for Stage 2. Model A: all groups ok (country 406 ratio 2.16, 7 of 51 false alarms; passes for the same reason).

## Criteria M1 to M5 (`ml_engineer.md` section 7; thresholds PROPOSED, owner approves at G3)
| # | Result | Evidence |
|---|---|---|
| M1 Stage 1 beats the baseline on AUC and top-20% capture | **PASS** | AUC 0.845 vs 0.685; top 20% catches 1,078 vs 821.33 of 1,690 late (12,526 invoices) |
| M2 Model B beats Model A on the same test invoices, with a bootstrap interval | **PASS** (on AUC) | AUC +3.7 points (95% +0.4 to +7.3), 320 invoices, 115 late. PR-AUC and top-20% capture intervals include zero |
| M3 Model B not near-perfect (leakage alarm) | **PASS** | Model B AUC 0.787: below the 0.95 alarm and below the ceiling's 0.824 |
| M4 Fairness | **FAIL** under D-102 | Stage 1: business_code CA02, U002, U013 and history groups limited and none are REVIEW. Model B: none |
| M5 Same seed gives the same metrics | **PASS** | A second independent run in the notebook (bundles reloaded, populations rebuilt, notes re-read) gave identical metrics |

**Note on M4 wording.** `ml_engineer.md` M4 says a group passes when its real late rate is also higher than the overall rate. Every failing Stage 1 group has a higher real late rate than overall (13.5%): CA02 49.5%, U002 51.5%, U013 30.0%, limited 27.7%, none 28.5%. Under that older wording M4 would pass. I scored M4 with D-102, the approved rule that replaced D-022. The owner should confirm which wording M4 uses.

## Verdict
**G3 not passed as written: M4 fails for the Stage 1 model; M1, M2, M3 and M5 pass.**
- **Stage 1** clearly beats its baseline on the test set and holds its validation performance. It is unfair to five groups by the D-102 rule, the same groups found on validation. The app already shows those invoices as "review" (D-102). Whether that mitigation is enough to accept M4 is the owner's call.
- **Stage 2 (Model B)** beats Model A on test AUC, and the interval just excludes zero. The gain in the riskiest 20% (3 more late invoices of 115) is not statistically reliable. The gain is an upper bound, because the notes are synthetic and read by a near-perfect reader. No leakage alarm. Fair by D-102. Its saved cut-off flags only 8.4% of test invoices.
- Every figure above uses real outcomes on the time-based test sets. These are the first and only test-set figures for these model versions. Any change to a model makes a new version, and that version needs a new evaluation.

## Not covered
- Grace-period sensitivity at 0, 5 and 7 days (Q-005, open).
- The D-104 curve across the share of disputes noted (not part of T-027).
- XGBoost versions of Model A, Model B and the ceiling (not in the brief).

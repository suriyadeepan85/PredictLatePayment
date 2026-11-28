# T-006 Handoff: app spec v0.3 (fixes from review T-005)

**Date:** November 28, 2026 · **Role:** LLM Engineer (app, for now) · **Brief:** `tasks/T-006.md`
**Changed:** `specs/app.md` only (v0.2 to v0.3, status still PROPOSED, change-log line added). **Created:** this file.
**Read:** `reports/T-005_review.md`, `specs/app.md`, `src/model/train.py` (`fairness_check`, `fairness_report`, plus `group_rates` lines 122-140 to confirm the `ALL` row), `src/data/load.py` signatures of `load_a`, `load_b`, `_check_sha`. No tests run (spec-only change). Nothing approved here; the owner approves.

## Fix table
| Finding | Fix in `specs/app.md` v0.3 | Where |
|---|---|---|
| M1 Stage 2 fairness fold | Stage 2 fairness is fold 4, the last rolling-validation fold, inside D-111's folds 2 to 4 (which govern headline figures; fold 1 excluded as cold start). Stage 1 is its last fold. Evidence page shows the fold string stored in the JSON. "Folds 2 to 4" for fairness removed (the remaining "folds 2 to 4 per D-112" is the validation-figure source, unchanged) | 2.1; App data files table (`fairness.json`); 3.8 |
| M2 Fairness source / rule drift | `models/stage1_fairness.json` and `models/stage2_fairness.json` added as inputs. Precompute copies them unchanged into `fairness.json` (`{"stage1", "stage2"}`), stops unless `rule == "D-102"` and `flag_share == 0.2`, never recomputes the rule and calls none of `group_rates`, `fairness_table`, `fairness_check`. JSON shape documented from `fairness_report`; keys are strings; `ALL` rows skipped; app reads only `check` | Section 2 table; 2.1; 3.5; 5 |
| M3 Estimate | Re-estimated at 9.0 h (reviewer: 8.5 to 9). Step 1 split: Stage 1 precompute 2.25 h above the cut, Stage 2 precompute moved into step 6. Owner-machine run 1.0 h with builder available. D-052 order kept; cut line marked (see below). Budget overrun listed as an owner item | Section 1; section 10 |
| M4 Testability | `app/precompute.py` split into `load_inputs` (only disk access; `load_a`/`load_b` with `check_sha=True`), pure `build(frames, bundles, fairness, notes)`, and `write`. Tests call `build` with fixture frames. Fixture bundles are tiny models trained on synthetic rows in a pytest fixture. App reads `APP_DATA_DIR` (default `app/data/`); AppTest points it at fixtures. A7 replaced: `build` output against expected values written in the test independently of precompute code (stump XGBoost leaf margin, fixed-coefficient logistic, literal labels/cut-offs/bands, fairness copy, rule/flag-share stop) | 4.5; 4.10; 5; 7 (A7, A11) |
| m1 Zero late rate | New test A13 in `tests/test_fairness.py`: never-late flagged group is REVIEW when false-alarm ratio > 1.25; never-late unflagged group is ok; both `null` in JSON | 7; 9 |
| m2 Integration test | New test A14: 10 invoice rows, 2 flagged, hand-computed rates, ratios against `ALL`, checks | 7; 9 |
| m3 Stale 406 claim | "country 406 passes today" dropped; now "Stage 2 group results come from the notebook 07 re-run under D-102" | 10 (Q-020) |
| m4 Caption | When the high cut-off is off default, caption "Fairness checked at 20% flagged"; covered in A1 | 3.3; 7 (A1) |
| m5 Cut-off scores | "Last rolling-validation fold scores (out-of-fold, D-105)"; `rolling_validation` listed for cut-offs only | App data files table; 5 |
| m6 `.gitignore` | "the builder adds them to `.gitignore`" removed | 4.2 |

Acceptance: every finding has a fix (above); the spec never says precompute recomputes D-102 (2.1, 3.5 and 5 say the opposite); line count below 200.

## New estimate and cut line
| # | Step | Hours |
|---|---|---|
| 1 | Fixtures, `predict.py`, precompute Stage 1 part, tests A2, A7, A13, A14 | 2.25 |
| 2 | Shell, password, caps, demo clock, start-here | 1.0 |
| 3 | Dashboard with bands, invoice detail with reasons, review/chase | 1.5 |
| 4 | Evidence page | 0.5 |
| 5 | Owner-machine run (Stage 1 files) + smoke, builder available | 1.0 |
| | **Cut line: minimum hosted-able Stage 1 demo, 6.25 h** | |
| 6 | Stage 2 precompute part + lookup screen with what-if | 1.5 |
| 7 | Template outreach | 0.75 |
| 8 | Owner-machine re-run with Stage 2 files | 0.5 |
| | **Total** | **9.0** |

9.0 h is 1 h over the 8-hour budget in section 1; the spec says so and leaves the choice (accept 9 h, or ship at the cut line) to the owner. The reviewer's other option (moving A12 and the Stage 1 "+1/+7" buttons to Should) was not taken: the coordinator asked for an honest re-estimate, not a scope cut.

## Line count
`specs/app.md`: 166 lines (v0.2: 155).

## Notes for the coordinator
1. Added by me, not in the review or brief: in 3.5 a group value missing from the fairness table counts as passing ("chase"). Needed so the lookup is defined; flag if the coordinator prefers "review" for unknown groups.
2. Added by me: start-here step 5 is hidden until Stage 2 and outreach are built, so the cut-line demo has no dead "Go" button.
3. The group-column keys in the fairness JSON (`business_code`, `hist_group`, `country_code`) are taken from the T-005 review; I did not open the notebook builders to confirm the exact key strings. The builder should confirm them in step 1.
4. A7's Stage 1 expectation uses a one-stump XGBoost's dumped leaf margin; if that proves awkward, a fixed-coefficient logistic bundle with the same shape is an acceptable substitute for the A7 fixture only.
5. CLAUDE.md says no spec changes without the owner's explicit approval in the session. This change was made under the coordinator's T-006 brief and leaves the spec PROPOSED; it still needs the owner's review.

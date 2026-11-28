# T-001 Handoff: `specs/app.md` v0.1

**Date:** November 28, 2026 · **Role:** LLM Engineer (app) · **Status of output:** PROPOSED, waiting for the owner

## What was written
- `specs/app.md` (156 lines): a PROPOSED v0.1 component spec in the 10-section format, copied from `specs/features.md`, with a change log.
- No other file was changed. No notebook was run; raw data and models are not present.

## Decisions cited and where
| Record | Status | Where in `specs/app.md` |
|---|---|---|
| D-017 masked names | PROPOSED | 4.6 |
| D-030 Must / Should / Could | PROPOSED | 1, 3.3, 3.4, 3.8, 10 O6 |
| D-031 human approves, nothing sent, every draft logged | PROPOSED | 1, 3.7 |
| D-050, D-051 notes and two predictions | PROPOSED | 1, 3.6 |
| D-052 build order | PROPOSED | 1, 10 O6 |
| D-082 hosted, walkthrough, per-session clock, password, draft cap | APPROVED | 1, 3.1, 3.2, 4.4 |
| D-085 adjustable bands, live cash at risk | APPROVED | 1, 3.3 |
| D-088 masking, `notes_masked` only | APPROVED | 2, 6 |
| D-100 Stage 1 validation figures | PROPOSED (observation) | 3.8, 10 P1 |
| D-102 "review" vs "chase" | APPROVED | 3.5, 7 A3 |
| D-103 Stage 2 only for invoices unpaid on the Stage 2 date | APPROVED | 2, 3.6, 6 |
| D-104 curve, not one number | APPROVED | 3.6 |
| D-105 default cut-offs | APPROVED | 3.3, 8.4 |
| D-111 upper-bound label | PROPOSED | 3.6 |
| D-112 Stage 2 curve figures | PROPOSED (observation) | 3.6, 3.8 |
| Q-001, Q-003, Q-020, A-008 | OPEN | 3.6, 3.7, 10 O2, O3 |
| `specs/infrastructure.md` I4, I8 | PROPOSED | 3, 3.7, 4.4, 4.5, 8.7 |

D-073 and D-071 are cited through `specs/features.md` and the contract, not read directly. D-111 was read because the brief names it in the required content, though it is not in the context list.

## Conflicts and gaps found
1. `specs/agents/llm_engineer.md` section 2 says scores and reasons come from `src/model/predict.py`; that file does not exist. Proposed as new (P3).
2. Notebook 06 says per-invoice reasons "come from SHAP in the app", but no reason code exists in `src/`. The spec uses XGBoost per-invoice contributions plus a word map.
3. Notebook 06's fairness cell still applies the superseded D-022 rule, not D-102 (O5). No fairness result is saved to a file, so the app needs a precompute step (P2).
4. No notebook saves training scores or cut-offs; D-105 defaults must be computed (P4). "Training scores" could mean in-sample or out-of-fold; the spec proposes in-sample from the final model.
5. Notebook 07 generates notes in memory; I could not confirm a saved masked notes file the app could load (notebook 05 was outside the context list). The spec proposes `app/data/stage2_notes_masked.parquet` from precompute.
6. CLAUDE.md says every reported metric uses real test-set outcomes; the Evaluator pass has not run. The evidence page shows validation figures under an explicit "not the test set" heading until then.
7. Showing IBM test-set invoices in the Stage 2 demo before the Evaluator pass is not ruled on (O1).
8. Datasets A and B are years apart, so one demo clock cannot drive both (P6).

## Open questions for the owner
- O1 Stage 2 demo set: show IBM test invoices (scores only) before the Evaluator pass, or training invoices only?
- O2 Q-020 decides which Stage 2 groups show "review".
- O3 Q-003 (template drafts until answered) and Q-001 (hosting; local fallback).
- O4 Where will the Evaluator write test metrics for the evidence page?
- O5 Confirm the precompute step applies D-102, not notebook 06's D-022 rule.
- O6 Business impact and IBM setup pages: a short spec after outreach (D-052)?

Proposed items to approve or reject: P1 app models (Stage 1 XGBoost, Stage 2 Model B logistic, Model A as "before notes"), P2 precompute files, P3 `src/model/predict.py`, P4 cut-offs from in-sample training scores, P5 drafts only for "chase", P6 two clock dates.

## Could not confirm from the files
- That `load_a` returns a masked customer label column (`src/data/load.py` was outside the context list).
- That `streamlit` is in `requirements.txt` (not read).
- The date range of the replay set, so the demo clock's default start date is not set.
- The currency of Dataset A amounts.
- How `aggregate` needs the full Dataset B frame (`b`) for one live re-score; the precompute may need to store the columns it uses.

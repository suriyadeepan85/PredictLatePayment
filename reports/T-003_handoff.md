# T-003 Handoff: `specs/app.md` v0.2

**Date:** November 28, 2026 · **Role:** LLM Engineer (app) · **Status of output:** PROPOSED, waiting for the owner
**Read:** only the context package in `tasks/T-003.md`. No notebook run; no data or models opened. Changed only `specs/app.md`; created this file.

## Result
- `specs/app.md` v0.2: **155 lines** (target under 200). Change-log line added. Status stays PROPOSED.
- Must list ordered by D-052 with a build estimate of **7.0 hours** (section 1), including the owner-machine precompute run.
- Model A appears only as a figure (evidence page, what-if curve); no screen scores an invoice with it (sections 2, 3.6, 3.8, AC 6).

## Blocker and major findings: fixes
| ID | Finding | Fix in v0.2 | Where |
|---|---|---|---|
| R1 | Live Model A "before notes" score breaks D-071 | Model A dropped as a scorer; only its card figure is shown. The app loads no model at all. No "with/without notes" Model B comparison added (signals zeroed would be out of distribution; not asked by coordinator) | 2, 3.6, 3.8, 8.6, 10 |
| R2 | "chase" on every non-review invoice | Action only for the high band; medium and low show none; drafts only for high-band "chase"; A3 rewritten | 3.5, 3.7, 7 A3 |
| R3 | Live `aggregate` needs raw IBM frame | Stage 2 is a precomputed lookup (notes, signals S1-S7, Model B score); no live scoring | 2, 3.6, 5 |
| R4 | Notes source not pinned | Pinned to the notes the saved Model B used (see below); precompute regenerates in memory and stops unless they equal `notes_masked.csv`; A7 score-match test; checklist step compares 3 real scores | 2, 4.9, 7 A7 |
| R5 | Evidence fairness from cards (old D-022 rule); fold mismatch | Evidence page reads `fairness.json` (D-102) for both stages; Stage 1 last validation fold, Stage 2 folds 2 to 4 (D-111); notebook 06 left to T-004 | 2, 3.8, 10 |
| R6 | Outcomes and Disputed could travel with test invoices | Column allow-list per file; precompute fails on outcome columns, payment dates, `disputed`, set label; A2 extended | 2, 6, 7 A2 |
| R7 | No guard on notes path | Read only a path ending `notes_masked.csv`, refuse `notes_raw`, re-run N6 plus email/phone pattern check, stop on any hit; A6 with planted `@example.com` and `555` | 4.7, 7 A6 |
| R8 | Over budget (11-14 h) | Stage 2 lookup; Bedrock prompt and schema check to Could; "Regenerate" and business-unit filter dropped; Stage 2 plain date picker; fixtures first; owner-machine run as an explicit step with checklist; 7.0 h | 1, 3.2, 3.3, 3.7, 4.9 |

## Minor findings
| ID | Fixed? | Note |
|---|---|---|
| R9 | Yes | Sidebar and clock named as the D-030 control panel |
| R10 | Yes | Ceiling figure labelled "evaluation-only ceiling model"; D-073 reading stated in section 10 |
| R11 | Partly | Curve read from `app/data/whatif.json`, not hard-coded; switch-over to `metrics.json` added. The values in `whatif.json` still come from D-112 by hand, because notebook 07 saves the curve only as a PNG; precompute rerunning 35 note generations was not worth the budget |
| R12 | Yes | Rule computed at 20% flagged, applied to whatever is in the high band |
| R13 | Yes | `pred_contribs` (TreeSHAP), top 3 positive, YAML maps feature plus value |
| R14 | Yes | Out-of-fold cut-offs (P4); replay high-band share reported at G3 (checklist) |
| R15 | Yes | Masked label keyed on customer number, once in precompute, both stages |
| R16 | Yes | Per-session caps accepted for the demo; `showErrorDetails = false` |
| R17 | Yes | `logs/` git-ignored (the builder edits `.gitignore`; I did not, per scope); ephemeral log accepted; every draft counts and is logged |
| R18 | Yes | A5 population test; AC 2 marked owner machine; old AC 4 folded into A1; default clock dates set; uptime cross-referenced to `specs/infrastructure.md`; `streamlit>=1.28`; "estimated cash at risk" |

No minor finding was left unfixed; R11 is partial as noted.

## Pinned notes file and settings (R4)
Source: `notebooks/build_stage2_notebook.py` lines 41-49, 132-146; `notebooks/build_notes_notebook.py` lines 30-41.
- Saved `models/model_b_logistic.joblib` was trained on `build(0.7)`: `generate_notes(b, seed=42, late_noted_share=0.3)` (70% of disputes noted by the Stage 2 day), `mask_notes(raw, contacts, load_rules("config/masking.yaml"))`, `extract(masked)`, `aggregate(masked, extract(masked), b)`, then `stage2_population`, `set == "train"`, `known_by(CUT_B)`. Card: "trained on note generation seed 42", rules-based reader.
- The app's file: `data/generated/notes_masked.csv` from notebook 05, `generate_notes(b, seed=42)` with the same masking rules.
- **Unverified:** that `generate_notes`'s default `late_noted_share` is 0.3 (notebook 05 only prints a 0.30 target) and that `extract`'s default reader is `"rules"`. `src/` was outside my context list. The spec makes precompute check both and stop on a mismatch rather than assume.
- The app shows the single seed-42 Model B; D-112's 0.82 headline is a 5-generation average (range 0.81-0.83). The evidence page says so.

## Conflicts with approved records
No new conflict that requires an owner change. Two readings to note for the coordinator:
1. **D-071** says Model A is "shown on the model evidence screen". Following P1, its 0.79 figure also appears as a flat line in the what-if curve on the Stage 2 screen. It scores nothing, so I read this as consistent; if the owner reads D-071 strictly, move the curve's Model A line to the evidence page only.
2. **D-102** says "flagged invoices" (top 20%) from a failing group show "review". With the high-band slider moved, the label follows the high band (R12). At the default cut-off they coincide.

## Other notes
- `OPEN_ITEMS.md` Q-001 begins "Do the organizers accept the dataset licences"; the spec keeps v0.1's wording that hosting waits on it, as the brief describes Q-001 as hosting. Worth confirming which question hosting actually waits on.
- D-044 and D-073 are cited from the T-002 review, not read directly (outside the context list).

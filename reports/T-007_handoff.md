# T-007 Handoff: `specs/app.md` v0.4

**Date:** November 28, 2026 · **Role:** App Engineer (spec author) · **Branch:** `app-v04` (not committed, per instruction)
**Changed:** `specs/app.md` (v0.3 to v0.4, 189 lines, under the 260 limit). **Created:** this file. No other file touched.
**Read:** only the T-007 context package. Signatures checked in `src/model/train.py` and `src/features/notes.py`; card keys in `models/*.json`; `models/stage1_fairness.json` confirmed to hold `stage1_xgboost`, fold 5.
**Status:** spec text PROPOSED; nothing here changes an approved decision.

## Item-by-item (brief items 1 to 14)

| # | Item | Where in v0.4 |
|---|---|---|
| 1 | Live scoring (D-120): three bundles, one `score(...)`, precompute only prepares feature rows; notes read live from `data/synthetic/notes_masked.csv` (D-125); pinned-notes and N6/pattern checks kept; status "Scoring: live, in-app model" | 1 (steps 1a, 3a); 2 (model files, pinned notes, app data files, `manifest.json`); 3 sidebar; 4.7; 5 |
| 2 | Stage 1 logistic (D-119), D-126 cut-offs recomputed into `thresholds.json`, 3 to 5 logistic reasons split "Payment history" / "This invoice", XGBoost only on the evidence page | 2 (thresholds), 3.4, 3.8, 5 |
| 3 | Exposure in USD, CAD 0.75 with tag, column order, labels, sort, summary, "not at risk" rule, line under sliders | 2 (thresholds), 3.3; A1; 8.4 |
| 4 | Actions: chase/review for high (D-102 rules incl. unchecked → review), monitor for medium/low, meanings from req. 5C | 3.5; A3 |
| 5 | Stage 2 side by side (D-117): both columns, same-invoice line, wrong-way note, assessment dates, signals yes/no/not available, synthetic label per note, queue with History-only probability, what-if with verbatim label, no draft with open dispute | 3.6, 3.7; A9, A15 |
| 6 | Fairness for Stage 1 logistic and Model A written by notebooks 06/07 with `fairness_report`; precompute copies and checks | 2.1; 4.9; A7; 9 |
| 7 | Evidence page: progression, side by side metrics, worked capture (451 of 676), plain lines, Model A vs B with differences, bootstrap, "not statistically reliable", population disclosure, calibration, fairness with counts and small-sample flag, integrity panel, XGBoost comparison; metrics file from notebooks | 2.2, 3.8; A16 |
| 8 | Start here | 3.1 |
| 9 | Clock lower limit | 3.2; A12 |
| 10 | Capacity box (drop 1) | 3.3; A18; 1 drop list |
| 11 | Roles (D-122) on every deliverable and test; handover rule | 1 table, 4.2, 5, 7 (owner in brackets), 9 |
| 12 | Build order with hours and drop list, honest re-estimate | 1 |
| 13 | Left out on purpose | 1 |
| 14 | Tests and acceptance updated; business req. 11 mapped to screens | 7, 8 |

## Business requirement coverage (sections 3 to 11)

| Req. section | Covered in | Left out or changed, with reason |
|---|---|---|
| 3 Navigation | 3 sidebar, 3.2 | none |
| 4 Start here | 3.1 | none |
| 5 Dashboard (A to D) | 3.3, 3.5 | dispute status "not available" for the invoice set (no dispute data) |
| 6 Invoice detail and draft | 3.4, 3.7 | operational context "not available" for the invoice set (no notes); "payment received" left out (D-121) |
| 7 Stage 2 re-check | 3.6 | queue shows the History-only (Model A) probability, not the Stage 1 probability: Stage 1 scores a different set (D-117) |
| 8 Model evidence | 3.8, 2.2 | Stage 1 vs Stage 2 compared only as Model A vs B on the same invoices; populations disclosed (D-117, brief item 7) |
| 9 Data and demonstration | 2, 3.2, 3.6, 3.8 | none |
| 10 Design principles | 3 (source tags), 3.3, 3.5, 3.7 | none |
| 11 Acceptance questions | 8.7 mapping table | none |
| 2 (grace configurable) | 3.1 states the fixed definition | left out on purpose (D-121, needs retraining, Q-005) |

## New estimate and drop list
- Effort: **14.75 h** (ML 7.75, App 6.25, LLM 0.75), up from 9.0 h in v0.3 because of live scoring with live notes, the new metrics file (counts, precision/recall, calibration, bootstrap), two new fairness tables, the larger evidence page and the side-by-side screen.
- Elapsed with roles in parallel: **about 8.5 to 9.5 h** (ML path 7.75 h plus integration). Over the 8-hour budget.
- Minimum demo (steps 1a to 2b: Stage 1 plus evidence page): 10.5 h effort, about 6.5 h elapsed.
- Drop order: (1) capacity box, 0.25 h, owner-approved (D-121); (2) calibration table, 0.5 h, owner-approved (D-121); (3) reminder drafts, 0.75 h, proposal; (4) bootstrap interval, 0.5 h, proposal (differences then labelled "reliability not tested").

## Brief items or business requirements not fully covered
- All 14 brief items are in the spec. No business requirement is dropped beyond the D-121 left-outs and the D-117 replacements in the table above.
- Req. 6 "previous reminders", "payment promises", "missing PO": shown only on Stage 2 through note signals; the invoice set has no such data.
- Req. 7D "explain what caused the change": limited to the signals that are yes and Model B's note contributions; no other cause is claimed.

## Open issues for the owner
1. **Budget:** 14.75 h effort, about 8.5 to 9.5 h elapsed, against 8 h. Accept, or cut by the drop list (items 3 and 4 need your approval).
2. **CAD rate 0.75 USD per CAD:** a coordinator assumption, not yet a record; please confirm.
3. **Defaults rest on D-126 (PROPOSED observation):** precompute recomputes them, so the app stays correct, but the spec quotes 0.141 / 0.059.
4. **Spec-author proposals (T-007):** metrics file name and shape (2.2); third fairness file name `stage2a_fairness.json`; precompute checks each fairness file's `model` field (new safeguard); evidence counts from the last fold beside the card's fold-averaged figures; Stage 2 drafts follow the "History plus notes" action; app refuses a notes file whose SHA-256 differs from `manifest.json`; escalation shows a warning but does not block a draft.
5. **Not verified (outside the context package):** IBM-set currency (spec treats it as USD, no tag); which S1 to S7 signals map to open dispute, missing PO, promise to pay, escalation (`specs/note_features.md`); the join key between `notes_masked.csv` and the masked Stage 2 rows; the replay count (v0.3 says 9,654; business req. 9 says 9,681 open).
6. **Model files in the hosted build:** with live scoring, the three bundles (not in git) must ship in the container. DevOps and `specs/infrastructure.md` need to know.
7. **Conflicts with approved decisions:** none found. D-113 (PROPOSED) is superseded in part by D-119 and D-120; you may want to mark it.
8. Carried over: Q-020, Q-003, Q-001.

## Line count
`specs/app.md`: 189 lines (limit 260).

## Coordinator follow-up (Nov 28)
- IBM-set currency: no currency column in `data/raw/ibm_ar.csv`; show "currency not stated", no conversion (A-010). The spec should not label IBM amounts as USD.
- Signals: S1 open dispute, S2 missing PO or wrong contact, S3 promise to pay, S4 escalation (`specs/note_features.md` lines 26-29).
- Open-invoice count: 9,654 after cleaning (`load_a` set "replay"); the business document's 9,681 is before the cleaning drop (D-015, D-047).
- Notes join to invoices on `invoiceNumber` (notes columns: note_id, customerID, invoiceNumber, topic, note_date, author_role, channel, note_text).
- CAD rate recorded as A-009. Model bundles shipped inside the container are covered by `specs/infrastructure.md` v0.3 (branch `infra-spec-update`).

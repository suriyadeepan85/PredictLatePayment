# T-019 handoff: Stage 2 re-check screen and calibration sentence (step 3b)

**Agent:** App Engineer · **Date:** November 29, 2026 · **Branch:** `stage2-build` (not committed; the coordinator commits) · **Status of this work:** PROPOSED
**Spec:** `specs/app.md` 3.5, 3.6, 3.7, 3.8 (calibration), 4, 7 (A15), 8 · **Brief:** `tasks/T-019.md` · **Decisions:** D-102, D-117, D-136, D-137, D-140; A-010

## 1. Files

| File | Change |
|---|---|
| `app/screens/stage2_recheck.py` | The "Coming next" stub is replaced with spec 3.6. It has pure builders (queue, assessment, side by side, signals, what changed, notes order, what-if frame and table, draft invoice) plus `render`. |
| `app/screens/model_evidence.py` | D-140 only. New constants at the top of the file: `CALIBRATION_LOW_TEXT`, `CALIBRATION_LOW_GAP = 0.05` and `CALIBRATION_LOW_MIN_INVOICES = 30`. New `runs_low(row)`. The sentence goes into the calibration table's Note column and at the end of the 70% line. |
| `app/screens/common.py` | Stage 2 display helpers: `STAGE2_TEST_START = "2013-07-01"`. `stage2_test_start(manifest)` uses the manifest's `stage2_test_start` / `test_boundary` / `test_start` if one is present. Also new: `stage2_test_rows`, `stage2_defaults`, `amount_not_stated`. In `load_app_data`, the default Stage 2 date is now the earliest **test-period** Stage 2 date (see 4.1). |
| `app/state.py` | `notes_path()` (`NOTES_PATH`, default `data/synthetic/notes_masked.csv`) |
| `app/streamlit_app.py` | `_load_notes` (`st.cache_resource`, loads once per process) calls `predict.load_notes(path, manifest["notes_masked_sha256"])`, so the path guard and SHA-256 check stay in the ML code. The loader is passed to the screen as `data["load_notes"]`, and the notes are read the first time it is used. |
| `app/screens/start_here.py` | `"Stage 2 re-check"` added to `BUILT`, so step 4 now shows its Go button |
| `tests/app_fixtures/build_fixtures.py` | Stage 2 fixture: 1 training-period row (2000) and 3 test-period rows (2001 has notes and gets chase; 2002 has no notes and is a wrong-way move; 2003 has an open dispute). Also added: `customer_key` column, `whatif.json`, and `notes_masked_sha256` in the manifest. |
| `tests/app_fixtures/fake_predict.py` | The test double now covers `model_a`, `model_b` (signals, notes, a "Notes" reason) and `load_notes` |
| `tests/test_app.py` | 6 A15 tests, 1 Stage 2 helper test, 1 D-140 test. A11 now expects `go_4` and no "Coming next". |

Not touched: `src/`, `app/precompute.py`, `app/outreach.py`, `app/screens/invoice_detail.py` (its draft functions are imported and reused), notebooks, specs, records.

## 2. What the screen shows

- **Banner:** explains the two stages and ends with "Both scores are for the same IBM-set invoice, never the invoice set." The line is repeated under the side-by-side table.
- **Queue:**
  - Contents: only the test-period invoices (`invoice_date >= 2013-07-01`; D-137) whose Stage 2 date is on or before the session's Stage 2 date.
  - Columns: masked customer, invoice ID, due date, Stage 2 date, "History only probability" and status "Re-check due; unpaid on its Stage 2 date".
  - Scoring: Model A scores all 320 test invoices once per session.
  - Default pick: the most recent re-check.
- **Side by side:**
  - Columns: "History only" and "History plus notes".
  - Rows: Invoice ID (the same in both columns), probability, label, action, exposure and "Assessed" ("as of the invoice date (YYYY-MM-DD)" / "on the Stage 2 date (YYYY-MM-DD)").
  - Bands use each model's default cut-offs from `thresholds.json`. Actions follow D-102, each with its own model's fairness table.
  - Exposure = amount × probability, shown "(currency not stated)" (A-010). It is never converted or added to totals.
  - Each action's meaning and review reason is shown below the table.
- **Scoring Model B:** it scores the picked invoice only and caches the result per session in `ss["stage2_b"]`, so each invoice is scored once. On real data a pick takes about 0.4 to 0.8 s, including the render. If the notes cannot be loaded, Model A stays on screen and a warning names the error type.
- **Wrong-way note:** see 4.2 on the wording.
- **What changed:** only the yes/no signals that read "yes" and Model B's `"Notes"` reasons. A caption says no other cause is claimed.
- **Signals:**
  - Open dispute, Missing PO, Promise to pay and Escalation show as yes / no / "not available", read directly from `score`.
  - An expander holds the other readings (open claim, dispute reason, promised days vs due, contacts in 30 days, tone, note on this invoice).
  - Caption: display only, missing is never "no", and the rules reader can misread a routine note (T-018 point 4).
- **Notes timeline:** "This invoice" notes first, then account notes ("another invoice" and "customer account") in an expander. Each note carries the caption "Synthetic note, anchored to a real dispute event".
- **What-if panel:**
  - Tagged "What-if (hypothetical)", with the upper-bound label verbatim (a spec constant).
  - Altair chart: the Model B curve with its 5-generation band, dashed flat lines for Model A (0.790) and the "evaluation-only ceiling model" (0.867), and a dotted rule at 70% marked as the app default (A-008). A table view sits in an expander.
  - No single gain number is shown.
- **Draft panel:**
  - It follows the History plus notes action and calls `draft()` through `invoice_detail`'s `_make_draft` / `_finish_draft` (cap, logging, notice).
  - The invoice is sent with `currency: "currency not stated"`, `signals` and `stage: 2`.
  - When `open_dispute == "yes"` (or `refusal_reason` says so), the button is replaced by "Open dispute: no reminder".
  - Outreach warnings (escalation, no dispute data) are shown.
- **Never shown:** `customer_key`, outcomes, the Disputed flag. A test checks that the key value and "disputed" do not appear on the page.

## 3. Tests

```
$ python3 -m pytest -q tests/test_app.py
32 passed in 10.75s

$ python3 -m pytest -q tests
175 passed, 4 warnings in 73.93s
```
The count was 167. The 4 warnings are the existing sklearn imputer warnings.

A15 coverage:
- **Queue:** only test-period rows (training row 2000 is excluded even though its Stage 2 date is earlier). It shows the History-only probability, and the default date is the earliest test-period date.
- **Side by side:** both columns carry the same invoice ID and their assessment dates. Labels, actions and exposure use "currency not stated". The same-invoice line, the wrong-way note and the upper-bound label (verbatim) are present.
- **Notes:** every note carries the synthetic label, and "this invoice" notes come before an older account note.
- **Signals:** all "not available" for an invoice with no notes.
- **Scoring:** Model B is scored once per invoice per session, and Model A once.
- **Drafts:** the button appears for a Model B chase invoice. "Open dispute: no reminder" appears with no button when the dispute signal is yes. There is no button for Watch.

D-140 coverage: the sentence appears at a gap of 8.5 points with 74 invoices and at 30 invoices. It does not appear at 29 invoices (which shows "small sample" instead), at a gap of exactly 5 points, or when estimates run high. The constants are checked.

**Real data** (AppTest, real `app/data/`, `src/model/predict.py`, `models/`, `data/synthetic/notes_masked.csv`):
- Every screen runs with no exception.
- The default Stage 2 date of 2013-07-21 gives a queue of 1 invoice; 2014-01-31 gives all 320.
- 5 random picks rendered with no error.
- Drafts: a Model B high invoice with an open dispute shows "Open dispute: no reminder". A high chase invoice without one produced a draft reading "24.90 (currency not stated)".
- The what-if chart renders (vega-lite element present).
- On the 320 test invoices: Model B is high for 27, and 20 of those have the open-dispute signal yes. Model B minus Model A ranges from -0.26 to +0.52 (median -0.04).

## 4. Choices and open points for the coordinator or owner

1. **Default Stage 2 date changed.** Spec 3.2 says the default is the earliest Stage 2 date in the file (2012-01-23). Under D-137 that date would show an empty queue, so the default is now the earliest test-period Stage 2 date (2013-07-21). The picker is unchanged. Spec 3.2 needs a line to match (owner approval).
2. **Wrong-way wording: the spec and the brief differ.** Spec 3.6 says: "For some invoices the notes move the score the wrong way; judge the method on the Model evidence page, not on one invoice." The brief says: "Notes can move a score the wrong way for a single invoice; on the evidence page, the gain from notes is not statistically reliable." The spec is authoritative for claim wording (D-124), so the spec sentence is always shown. The brief's sentence is shown as a caption **only while every Model A vs Model B interval in `metrics.json` includes zero**, so it can never contradict the evidence page. It shows on the real file. The owner should pick one wording.
3. **D-140 fires in more places than the example.** On the real `metrics.json` the sentence appears for 5 groups:
   - Stage 1: 0.1-0.2 (13.9% vs 20.4%, 519 invoices), 0.7-0.8 (73.9% vs 82.4%, 74) and 0.8-0.9 (84.5% vs 93.7%, 79).
   - Two Stage 2 groups: 0.2-0.3 (25.3% vs 36.4%, 44) and 0.3-0.4 (35.4% vs 41.7%, 36).

   This is the rule as stated in the brief. The limits are constants at the top of `model_evidence.py` if the owner wants them changed.
4. **"Missing PO" label.** The signal is `missing_po_or_contact` (S2: PO *or* contact). The screen label follows the brief ("Missing PO"), and the Notes reason text from `score` names both. The owner may prefer "Missing PO or contact".
5. **Left out:** the R11 switch-over (show an Evaluator Stage 2 curve instead of `whatif.json`) is not built, because the Evaluator file's shape is not specified (same gap as T-017 point 1).
6. **Account notes can be long** (13 for the first real queue invoice). They are collapsed in an expander, and "this invoice" notes are always shown.
7. The test-period boundary is a constant (`2013-07-01`, D-137) because `manifest.json` has no boundary key. The code reads one of `stage2_test_start` / `test_boundary` / `test_start` if precompute adds it later.
8. No screenshot; the AppTest runs above stand in for it. No records were created.

# T-030 handoff: first UX cut, screens (spec 11)

**Agent:** App Engineer · **Date:** 2026-11-29 · **Branch:** `ux-first-cut` (nothing committed or pushed) · **Brief:** `tasks/T-030.md` · **Status of this work:** PROPOSED

## Files changed
| File | Change |
|---|---|
| `app/streamlit_app.py` | Sidebar dataset lock ("Lock" / "Switch dataset"), new page set, banner on every page, process-wide cache for the IBM-set scores (keyed on data, bundle and notes hashes). Password gate, start-up notes check and Stage 1 cache unchanged. Demo-clock pickers removed. |
| `app/state.py` | `PAGES` = Start here · Today's run · Invoices · Evidence and charts · Trust and limits. `today` read once per session. Functions for lock, switch, reset run and run log. Clock functions removed. |
| `app/screens/common.py` | Spec 11 wording (verbatim replay banners, labels, N/A box), plain-word mapping `PLAIN_NAMES`, test list `RAW_COLUMNS`, `plain()`, `chance_text()` ("72%, about 7 in 10"), replay builders `invoice_set_table` / `ibm_table`, note date shift, due on receipt, band moves, display tables, `reasons_frame`, chart loading. `summary()` takes a value column (USD, or plain amount for the IBM set). |
| `app/screens/start_here.py` | Rewritten for 11.5 (see below). |
| `app/screens/today_run.py` | New (11.2, 11.3). |
| `app/screens/invoices.py` | New (11.4, with the 3.4 to 3.7 detail). |
| `app/screens/evidence_charts.py` | New (11.6 chart display). |
| `app/screens/trust_limits.py` | New (11.7). |
| `app/screens/model_evidence.py` | Builders unchanged. Old `render` replaced by `render_details(data, dataset)`: the T-028 tables filtered to the locked dataset. Inner expanders became bordered groups, because the tables now sit inside an expander and Streamlit does not nest expanders. Integrity text goes through `plain()`. |
| `app/screens/invoice_detail.py` | Now only the invoice-set draft panel; its page render was removed. Drafts use the due date shown on screen. A due-on-receipt invoice gets no draft. |
| `app/screens/stage2_recheck.py` | Now only the 10-day check wording, builders, what-if panel and draft panel; its page render, queue and old side-by-side were removed. Same due-date and due-on-receipt draft rules. The what-if table moved from an expander to a group. |
| `app/screens/dashboard.py` | Deleted (old page, not reused). |
| `tests/app_fixtures/build_fixtures.py` | Invoice 1009 (zero-day terms, high band, chase-eligible group). A fixture `charts/` folder (charts.json in the T-029 shape, 1x1 PNGs). |
| `tests/app_fixtures/fake_predict.py` | `contribution` added to the fixture reasons; probability for 1009. |
| `tests/test_app.py`, `tests/test_qa_t021.py` | See "Tests". |

## What each page shows
- **Before the lock.** The sidebar offers "Invoice-day check: the invoice set" or "10-day check: the IBM set", then **Lock**. The main area shows a welcome, "Choose a dataset in the sidebar and press Lock to begin" and the timeline. No page menu yet.
- **Every page after the lock.** Banner "Showing: the invoice set" or "Showing: the IBM set". The sidebar shows the locked set and a **Switch dataset** button. Switch clears the run, scores, selection, filters, cut-offs and draft in progress, then locks the other dataset and opens Start here. The draft cap carries over.
- **1 Start here.**
  - Masked line, what the app does, what "late" means, and the timeline with this dataset's check in bold.
  - Five steps with Go buttons `go_1` to `go_5`, and the action meanings.
  - Dataset summary card: source, invoice count, period (month and year), main fields in plain words, what is predicted, which invoices trained the model and which are new, what is masked or synthetic.
  - "Why two checks", side by side. The invoice set also gets the N/A box "No customer notes in this data, so no 10-day check."
- **2 Today's run.**
  - Verbatim replay banner, the story line, the timeline, today's date.
  - Before the run: invoice count, "Not scored yet." and **Run today's batch**.
  - After the run:
    - Run log line: time · model · invoices scored · Likely late.
    - Band cards (count, total value, exposure; USD, or "(currency not stated)" for the IBM set), total value, exposure, follow-up count, and a due-on-receipt caption.
    - IBM set: cards "Moved up a band / Moved down a band / Same band" and a before vs after band-count table, under the Stage 2 synthetic-notes caption. Invoice set: N/A box.
    - Sliders (D-118, m4 caption, crossing blocked) and the Likely late line. For the IBM set the sliders band today's score (Model B); the invoice-day score keeps Model A's saved cut-offs.
- **3 Invoices.**
  - Verbatim replay banner.
  - Before the run: "Not scored yet.", a Go-to-run button, and the waiting invoices with their replay dates.
  - After the run: capacity box, label and action filters (plus "Due on receipt" when present), and one table sorted by band then exposure.
    - Invoice set columns: replay posting and due dates, days until due, amount (USD, CAD tag), chance, exposure, label, action, dispute status.
    - IBM set columns: invoice date, 10-day check (today), due date, invoice-day chance, today's chance, change, exposure, label, action.
  - Clicking a row (or the "Open an invoice" box) opens the detail below. The detail shows:
    - facts in plain words;
    - the chance as "N%, about n in 10", label, action and why, and exposure;
    - a **"Why this invoice"** horizontal bar chart from the `contribution` values of `score(...)` reasons, with the reason lists under Payment history / This invoice (/ Notes);
    - the draft panel (D-031, D-127 rules unchanged);
    - a collapsed **"Original dates (for reviewers)"** section.
  - IBM-set detail adds:
    - the invoice-day vs today table ("scored on its invoice day, N days ago");
    - the same-invoice line and the D-141 wrong-way sentence;
    - "What changed" ("Signals that read yes" / "What moved the score");
    - the signals table, and the notes timeline with dates moved by the invoice's shift, each note labelled "Synthetic note, anchored to a real dispute event".
  - Invoice set: the N/A box in place of notes.
- **4 Evidence and charts.**
  - Each chart in `charts.json` for the locked dataset: title as the subheader (shown as is), PNG, "How to read it", "What it means for the business". IBM set: the synthetic-notes caption in view at the top. Invoice set: an N/A box for chart (6).
  - Collapsed expander **"Technical details for reviewers"**:
    - IBM set: the what-if panel (upper-bound label verbatim);
    - then the T-028 tables for this dataset only (IBM: Model B, Model A, B vs A, ceiling, D-145; invoice set: Stage 1, D-146, XGBoost), and integrity.
- **5 Trust and limits.**
  - Headline test figures from `reports/evaluation/metrics.json`: worked top-20%, precision and recall, AUC; IBM also the B vs A practical line and the D-145 note.
  - Fairness: D-146 line for the invoice set; for the IBM set the Model B review count from the file ("no group fails the check").
  - The draft notice, the synthetic-notes caption (IBM) or N/A box, and "What this cannot do yet".

**Replay (display only).**
- Invoice set: shift = today − real posting date; shown posting = today; due moves by the same shift.
- IBM set: shift = today − real 10-day date; invoice, due and note dates move by it.
- Scoring always uses the unchanged rows from `app/data/`.
- `today` is read once per session.

**Due on receipt.**
- Rule: posting date equals due date (IBM set: invoice date equals due date).
- Label "Due on receipt: no time for early action", action monitor, no draft.
- These invoices keep their band in all counts.
- On real data: 75 invoices (D-150).

**Real-data run** (`app/data/`, `models/`, real notes, real Evaluator file), every page, both datasets: no exception.
- Invoice set run: 9,654 scored, 1,189 Likely late (matches D-138).
- IBM set run: 320 scored, 27 Likely late (matches the test confusion chart at the saved cut-off).
- Run times: invoice-set batch about 7 s on first scoring; IBM batch about 4 s (Model B, all 320 at once).
- No raw column name appeared on any page. Checked in a headless browser: Invoices table and detail chart.

## Tests
`python3 -m pytest -q tests`: **249 passed, 4 warnings in 234.74s** (the 4 warnings are the existing sklearn ones). `tests/test_app.py`: 68 passed. `tests/test_qa_t021.py`: 17 passed; the real-file tests ran, because the real files are present.

**`tests/test_app.py`.** Pure tests are kept verbatim: A1 (helpers), A3, A10, A16 builders, D-140, T-023 m5/m-R3/m-R6, and the T-028 builders. Screen tests were rewritten for the new pages, and spec 11.9 tests were added:
- lock hides the other dataset on every page;
- Switch resets the run;
- N/A boxes show with their reason;
- replay: shifted posting = today; due minus posting unchanged; scores identical to the unshifted table;
- IBM: check = today and due in 10 days;
- banners verbatim on Today's run, Invoices and the detail;
- real dates visible only inside the collapsed section;
- "Not scored yet" before the run and a run-log line after;
- due on receipt is never chase and never offered a draft;
- every chart has its three texts and image;
- a real-file test: chart-title figures equal `reports/evaluation/metrics.json`;
- no raw column name on any page, both datasets, with and without the test file;
- "Why this invoice" chart and `reasons_frame`;
- Trust and limits;
- two sessions separate.

Fixture-driven expectations changed because invoice 1009 was added (hand sums, sort order, "Likely late: 5").

**QA tests changed in `tests/test_qa_t021.py`.** Every check is kept; only the page or route changed:
1. `test_qa_a18_first_three_sorted_rows_highlighted_on_screen`
   - The page is now Invoices, after lock and run; the old "+7 days" step is gone.
   - Label and action cells now also carry colour, so only cells of the `#fff3cd` rule are counted. It is still "exactly rows 0 to 2".
   - The expected first three IDs became 1002, 1003, 1009, because of the new fixture invoice.
2. `test_qa_stage2_draft_shows_nothing_is_sent`: now the IBM-set Invoices detail for invoice 2001 (was the Stage 2 page). Same assertions.
3. `real_session` fixture: locks and runs both datasets. Pages are keyed `"<dataset>:<page>"` (10 pages instead of 5). It also collects the note texts.
4. `test_qa_real_smoke_every_page_and_go_button`: same checks, plus a count of 10 pages.
5. `test_qa_real_screens_show_no_names_ids_keys_or_outcomes`
   - The name, ID and key scan is unchanged and still covers the note texts.
   - **One narrowing:** the forbidden-word scan now skips synthetic note bodies, because a note can say "disputed invoice". The new detail opens the riskiest invoice, and on real data that one has such a note. The old page passed only because it opened a different invoice.
   - Added: no table column named Disputed.
   - Please review this narrowing.
6. `test_qa_real_dashboard_and_detail_agree_and_totals_equal_hand_sums`
   - Now the Invoices table plus the Today's run cards, over all open invoices (no demo date any more).
   - The detail's chance text must equal both the table's chance and `chance_text(score(...))`. The old check was on the 3-decimal probability text.
7. `test_qa_real_slider_never_changes_a_probability`: the sliders are on Today's run. It compares the chance column and also the stored session probabilities (exact equality).
8. `test_qa_real_stage2_queue_is_the_320_test_period_invoices`: now the IBM-set Invoices table. It still checks 320 rows equal to the expected set. The table's invoice-day chance must equal the detail's invoice-day column.
9. `test_qa_real_claim_wording_present`: same strings, now read from the evidence pages of both datasets plus the IBM-set Invoices page.
10. `test_qa_real_every_note_carries_the_synthetic_label`: now the IBM-set Invoices detail, with scores read from `ibm_scores`. Same label and date checks; dates are compared on the real note dates.
11. `test_qa_real_stage1_draft_nothing_is_sent_and_log_is_clean`: opens the invoice through the Invoices page. Same checks.

## Choices and points for the owner and reviewer
1. **Stage 2 caption.** Spec 3.8 wanted the caption outside any expander. Spec 11.6 moves the tables into an expander, and section 11 wins. The caption is still the element directly above every Model B / A vs B / calibration / fairness block inside the expander. It is also shown outside the expander at the top of the IBM-set evidence page, on Today's run (IBM) and in the IBM detail.
2. **Names in the technical details.** The T-028 tables keep their labels ("Stage 1 logistic regression", "Stage 2 Model B") and claim lines (D-146 "five Stage 1 groups", the contract caption "Stage 2 figures ..."). A caption at the top of the expander maps the names: "Stage 1" = invoice-day check, "Stage 2" = 10-day check. All new screens use the new names.
3. **"Never the invoice set".** The IBM-set detail keeps the same-invoice line verbatim: "Both scores are for the same IBM-set invoice, never the invoice set." It names the other set but shows none of its data. The lock test checks for the other set's banner, dataset name, invoice IDs and chart titles.
4. **Dates inside note text** (for example "will be made on 2013-08-12") move with the invoice, so no real date shows outside the reviewer section. The model reads the real notes; this is display only.
5. **Drafts.** Drafts now carry the due date shown on screen (the replay date), so a draft matches what the reviewer sees. The rules are unchanged.
6. **Fairness table for today's band (IBM set).** Today's action uses Model B's fairness table; the invoice-day column uses Model A's. If the notes file is refused, Model A sets the band and the run log names the history-only model.
7. **Hard-coded facts on Start here:**
   - the training cut-offs "before October 2019" and "before July 2013", taken from `metrics.json` integrity `data_cutoff`;
   - "public Kaggle dataset", from that file's population text.

   Counts and periods are read from the data.

## Left out
- Spec 11.10 second merge (worklist, lead time, dollar value caught, Outbox, calculator): not in scope.
- The owner-facing records (`STATUS.md`, `DECISIONS.md`, `OPEN_ITEMS.md`, session log) were not touched; they are outside my allowed files.
- No change to `src/`, `app/precompute.py`, `app/outreach.py`, notebooks, `docs/img/business/`, specs or records.
- `app/reason_words.yaml` (ML Engineer's file) still produces reason text such as "Country code 897". I did not post-process model reason text.

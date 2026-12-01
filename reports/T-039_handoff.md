# T-039 handoff: dual-lens polish for an IT judge (spec 12)

| Field | Value |
|---|---|
| Agent | App Engineer |
| Branch | `ui-dual-lens` |
| Base | `766c544` (Resume T-039) |
| Date | Nov 30, 2026 |
| Status | PROPOSED, waiting for owner check, QA and review |

## What was built
- **12.1 View toggle (D-155).** `st.session_state.view_mode`, default "IT View", set by a radio (`view_choice`) in the sidebar, shown in the status strip. It is not a run key, so Switch dataset keeps it too. Switching changes only wording and which supporting detail is shown:
  - IT View: run log; a "Technical details for reviewers" expander on Today's run and in the invoice detail with model name, bundle name, SHA-256 prefix (12 characters) and cut-offs in use; cut-off sliders; on the IBM set the per-model run-log lines.
  - Business View: a plain batch line instead of the run log; the gloss in the detail; the plain action words; hover help on the band cards, follow-up card, exposure and cut-off. The sliders are hidden, but the cut-offs stay in the session (tested).
- **12.2 Labels (D-156).** `LABELS` in `app/screens/common.py` is the single source: High risk, Medium risk, Low risk, used in cards, filters and tables in both views. `GLOSS` holds the Business View glosses. `ACTION_WORDS` maps the stored action to the word shown: IT chase / review / monitor, Business Contact early / Check first / Keep an eye on. The stored action values (`ACTION_*`, for example "review: check before acting") are not changed. The action is still its own column and chip, for example "High risk · review" (IT) and "High risk · Check first" (Business). Each band keeps its colour, for the label and for the gloss. The action filter stores the action value and shows the view's word, so changing view keeps the filter.
- **12.3 IBM set (D-157).** One "Run today's batch" button as before. The run-log entry now has `models`: Model A (history only, no notes) and Model B (history plus notes), each with invoices scored and its High risk count (real data: 320 / 47 and 320 / 27). One switch, shared by Today's run (`score_choice_run`) and Invoices (`score_choice_inv`), stored in `score_view`:
  - "10-day check (history plus notes)", the default;
  - "Invoice-day (history only)": Model A's chance, band and action only, in Model A's priority order;
  - "Side by side": both scores plus the band move.
  The switch only picks which stored score is shown and never re-scores (tested with the fake scorer's call log). The Stage 1 XGBoost note is shown word for word in the IT View.
- **12.4 Layout (D-158).**
  - A status strip on every page after the lock: "Showing: …", "View: …", "Batch: not run" or "run at HH:MM, N scored", and "Currency: USD, CAD at 0.75" or "currency not stated".
  - One notice block per page (grey, headed "Notices"). It holds "Not scored yet", "Not applicable for this dataset" with its reason, blocked reminder drafts (not High risk or not chase, due on receipt, open dispute, draft limit, History plus notes not available) and "Drafts left this session". The draft panel keeps a one-line pointer to the block.
  - Tables show core columns only, with fixed widths:
    - invoice set: Invoice ID, Customer, Label, Action, Chance, Amount (USD), Due date, Exposure;
    - IBM set (default): the same, with Today's chance and Invoice-day chance.
    Posting date, days until due and dispute status moved to the detail.
- **12.6 Goal line (D-159).** One line under the app title on every page after the lock, word for word per view. Start here adds the line about the data domain.
- `app/outreach.py`: only `REASON_NOT_HIGH` changed, from "(Likely late)" to "(High risk)". The draft text, the refusal logic, the `band == "high"` check and the old `label == "likely late"` check are unchanged.

## Files changed
`app/streamlit_app.py`, `app/state.py`, `app/screens/common.py`, `app/screens/today_run.py`, `app/screens/invoices.py`, `app/screens/invoice_detail.py`, `app/screens/stage2_recheck.py`, `app/screens/start_here.py`, `app/screens/evidence_charts.py`, `app/screens/trust_limits.py`, `app/screens/model_evidence.py` (label words only: "Likely late" to "High risk" in 9 strings), `app/outreach.py` (one string), `tests/test_app.py`, `tests/test_qa_t021.py`, `tests/test_qa_t032.py`.
Not touched: `src/model/predict.py`, `app/precompute.py`, `app/data/`, model bundles, default cut-offs, specs, DECISIONS.md, OPEN_ITEMS.md, STATUS.md. No Actions page.

## Tests
`python3 -m pytest -q tests`: **291 passed, 1 failed**. The failure, `test_qa_git_images_only_aggregate_charts`, was already failing on the base commit (see Q-5).

New tests in `tests/test_app.py` (11):
- `test_t039_default_view_is_it_and_state_helpers`
- `test_t039_12_1_toggle_on_every_page_never_rescores_or_changes_state`: every page, both datasets. Checks scores object identity, frame (probability, band, label, action, exposure), run log, lock, date, cut-offs, drafts, selection, KPIs and the scorer call log.
- `test_t039_12_1_kpi_values_identical_in_both_views`
- `test_t039_12_1_view_lock_before_dataset_and_toggle_before_run`
- `test_t039_12_6_goal_line_changes_with_the_view_numbers_do_not`
- `test_t039_12_2_labels_single_source_and_action_separate`
- `test_t039_12_2_table_filters_cards_and_detail_by_view`
- `test_t039_12_3_ibm_run_log_names_both_models_with_counts`
- `test_t039_12_3_three_way_switch_shows_stored_scores_only`
- `test_t039_12_4_status_strip_on_every_page_after_the_lock`
- `test_t039_12_4_one_notice_block_per_page`

Existing `tests/test_app.py` tests updated for the new wording and layout:
- label strings;
- core column lists in `test_a1_cad_amount_and_exposure` and `test_a15_table_test_period_only_with_both_scores`;
- "Showing" is now read from the strip, not `st.info`;
- the radio list now includes `view_choice`.

## Test lines changed in QA files (expected label strings only)
- `tests/test_qa_t021.py:426`: `"Invoices needing follow-up (Likely late)"` → `"Invoices needing follow-up (High risk)"`
- `tests/test_qa_t021.py:429`: `f"Likely late: {...} invoices, ..."` → `f"High risk: {...} invoices, ..."`
- `tests/test_qa_t021.py:433`: `shown["Label"] == "Watch"` → `shown["Label"] == "Medium risk"`
- `tests/test_qa_t021.py:532`: `shown["Label"] == "Likely late"` → `shown["Label"] == "High risk"`
- `tests/test_qa_t032.py:515`: `... {late:,} Likely late"` → `... {late:,} High risk"`
- `tests/test_qa_t032.py:516`: `... {late} Likely late"` → `... {late} High risk"`
- `tests/test_outreach.py`: no change. Line 98 still tests the old `label == "Likely late"` check, which 12.2 keeps.

## How "no number changes" was checked
1. A script ran the base commit `766c544` (in a temporary worktree) and this branch on the real `app/data/`, models and masked notes, for both datasets. Each run clicked "Run today's batch" and recorded:
   - every KPI value on Today's run;
   - the SHA-256 of the scored frame (invoice_id, probability, band, action, exposure);
   - the run-log counts;
   - the cut-offs.
   The output was **identical**:
   - invoice set: 9,654 scored, 1,189 High risk (70 due on receipt), frame `30f953a8…`;
   - IBM set: 320 scored, 27 High risk, frame `412a84d4…`;
   - KPIs equal, cut-offs equal.
2. On this branch the same check was run for each view: IT View and Business View gave the same KPIs, frame hash and run log.
3. Smoke test: Streamlit AppTest with `APP_PASSWORD` set to a local value, on the real `app/data/`. It covered every page for both datasets in both views, opened the first and last invoice on Invoices, and tried all three score-switch options on Today's run and Invoices (IBM set). There were no exceptions and never more than one notice block on a page.
4. The new AppTest tests check the fake scorer's call log, so neither a view switch nor the score switch scores anything again.

## Known limits
- The 1280 to 1920 px layout was not checked in a real browser. AppTest cannot render, so there is no screenshot. The table columns have fixed widths and no floating badge was added; the owner's desktop check (12.5) is still needed.
- The SHA-256 prefix shown is the **model bundle** hash from `manifest.json`, labelled as such. The spec says "model-card SHA-256 prefix" (Q-3).
- The "Not applicable" reasons are now lines in the notice block. They are no longer grey boxes placed where the missing feature would be; each line names what it is about, for example "What a 10-day check would change: Not applicable for this dataset. …".
- The open-dispute refusal on the IBM set (`OPEN_DISPUTE_NO_REMINDER`) was a yellow `st.warning` beside the draft panel. It is now a line in the notice block, as 12.4 asks for blocked drafts. The refusal logic is unchanged.
- In the IBM "Invoice-day" view, a due-on-receipt invoice gets the label "Due on receipt" and the action monitor, the same rule as today's score (11.2). The real IBM set has 0 such invoices.
- "Drafts left this session" now appears in the notice block on Invoices and is still in the sidebar caption, which existing tests read.

## Open questions for the owner
- **Q-1. Old names versus 12.3 (conflict with an approved check).** 12.3 asks the run log to name Model A and Model B and gives the IT note "Stage 1 XGBoost figures come from …". The QA test `test_old_names_and_record_ids_stay_inside_technical_details` (11.8 plain names) only allows "Stage 1/2", "Model A/B" and "XGBoost" inside "Technical details for reviewers". I took the safer reading:
  - the main run-log line keeps plain names ("10-day check, history plus notes (logistic regression)");
  - the per-model lines (Model A / Model B with counts) and the XGBoost note sit in a "Technical details for reviewers" expander on Today's run, IT View only.
  Confirm, or approve showing the model letters outside that expander, which would also change that QA test.
- **Q-2. XGBoost note on the IBM set.** 12.3 lists the note under the IBM set, but it is about Stage 1 (invoice set), and 11.1 says nothing from the other dataset appears anywhere. It is shown only on the invoice set (IT View). Confirm.
- **Q-3. "Model-card SHA-256".** The app shows the bundle SHA-256 from `manifest.json`. The card's `data_sha256` (training data hash) is in `metrics.json` integrity. Which one do you want?
- **Q-4. Goal line versus the invoice set.** The IT goal line ("Two logistic regression models score every open invoice, on invoice day and 10 days before the due date") is shown word for word on both datasets. On the invoice set only one model scores and there is no 10-day check. Keep it word for word, or word it per dataset?
- **Q-5. Test failing before this task.** `tests/test_qa_t021.py::test_qa_git_images_only_aggregate_charts` fails on the base commit too, because 9 presentation screenshots are tracked under `docs/presentation/screens/` (D-144 allows images only under `docs/img/`). This is outside T-039's files: either move the screenshots or approve a test change.
- **Q-6. Gloss in the detail.** 12.2 says "Business View and detail text add the gloss". The QA test checks that the detail label equals the table label in the default view, so the gloss is shown in Business View, detail included, and not in the IT View detail. Confirm.

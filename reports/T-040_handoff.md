# T-040 handoff: fixes after T-039 and the Actions page (spec 12.6 v0.6.1, section 13)

| Field | Value |
|---|---|
| Agent | App Engineer |
| Branch | `ui-dual-lens` |
| Base | `0fbe97d` (Spec v0.6.1 and D-161; T-040 brief) |
| Date | Nov 30, 2026 |
| Status | PROPOSED, waiting for owner check, QA and review (one round for sections 12 and 13, D-161) |

## What was built

### Fix 1: the Invoices table fits the screen (12.4)
- Each column now has a short header and a fixed width in pixels (`COLUMN_LAYOUT` in `app/screens/invoices.py`), for example:
  - "Exposure (amount × probability)" is shown as "Exposure";
  - "Chance of late payment" is shown as "Chance late".
- The full name of each column is in its hover help. The data frame keeps the full column names, which the tests and the QA checks read. The invoice detail is unchanged, so no information is lost.
- Total column widths:

  | Table | Core columns | With Exposure |
  |---|---|---|
  | Invoice set | 755 px | 850 px |
  | IBM set, default view | 805 px | 900 px |

  At 1280 px with the sidebar open, the main area is about 780 px; at 1440 px it is about 940 px. Exposure is the last column and is not one of the 12.4 core columns.
- Invoice ID and Customer are pinned, so they stay on screen when a wide view scrolls sideways (see Known limits for Side by side).

### Fix 2: IT goal line worded per dataset (12.6 v0.6.1)
- The IT View line now depends on the locked dataset. `C.GOAL_LINE_IT` holds both lines word for word from the spec, and `C.goal_line(state, ds)` picks one.
- `C.GOAL_LINE["IT View"]` is now the IBM-set line from v0.6.1 ("Two logistic regression models (history only, and history plus notes) …").
- The Business View line and the Start here domain line are unchanged.

### Section 13: the Actions page (D-160, D-031 simulated send only)
- **Page order.** Start here · Today's run · Invoices · **Actions** · Evidence and charts · Trust and limits (`S.PAGES`).
- **Banner** at the top of the page, word for word: "Kept for this session only. Nothing leaves the app; download the log to keep it."
- **Worklist.**
  - Shows invoices labelled High risk on screen that have no follow-up status yet, oldest due date first (ties are broken by invoice ID).
  - Columns: Invoice ID, Customer (masked), Label, Action, Due date, Amount. The amount is in USD for the invoice set and "currency not stated" for the IBM set.
  - Action words follow the view: chase / review / monitor in IT View, Contact early / Check first / Keep an eye on in Business View.
  - "Open in Invoices" opens the chosen invoice's detail and clears the table filters, so the invoice is in the table.
  - Before the run, the page's notice block shows "Not scored yet" with a "Go to Today's run" button.
- **Invoice detail, on both datasets.**
  - After Approve, a "Send (simulated)" button appears. It is offered only for an approved draft that has not been sent yet, and clicking it puts the draft in the Outbox with a timestamp.
  - Discard counts as reject. A rejected draft keeps no text and can never be approved or sent.
  - A "Follow-up status" section is shown for every invoice, below the draft panel:
    - status: Contacted, Promised to pay, Disputed or Resolved;
    - date: defaults to the session's today;
    - a short note: at most 200 characters, masked labels only;
    - a "Set status" button.
  - It shows the invoice's current status.
- **Outbox.** Banner, word for word: "Simulated: nothing leaves the app". Columns: Invoice ID, Customer, Time, Subject (the draft's subject line).
- **Action log.**
  - Lists every draft created, approved, rejected and sent (simulated), and every status change, newest first.
  - IT View shows the event codes (`draft_created`, `draft_approved`, `draft_rejected`, `sent_simulated`, `status_set`). Business View shows plain words ("Draft created" …).
  - "Download action log (CSV)" builds the CSV in memory with these columns: `time, dataset, event_code, event, invoice_id, customer, detail, note`. The draft body is never logged.
- **State.**
  - Everything is in `st.session_state["actions"]`, kept separately for each dataset. It is not a run key.
  - A view switch never touches it.
  - "Switch dataset" keeps each dataset's actions, but the page shows only the locked dataset's (11.1). See Q-2.
- **Masking.**
  - Every log record and every Outbox item must have a customer label of the form "Customer NNNN"; anything else is refused (`S.ActionError`).
  - A note, or an edited draft at Approve, is refused if it contains either of these:
    - an unmasked name or identifier from the app data (`C.name_terms`: name-like columns plus the hashed `customer_key`; the real app data has no name column);
    - text that looks like a company name ("Acme Trading Ltd").
  - A refused note is not saved and nothing is logged. A refused draft stays open for editing.
- **Draft rules unchanged.** Draft limits, refusals and the open-dispute rule all still come from `app/outreach.py`, which I only call. The existing `log_draft` on Approve and Discard (spec 3.7 and 4 item 8) is kept, and Send and Set status never call it.

## Files changed
- `app/state.py`: `PAGES`, plus the actions helpers (`actions_for`, `draft_created`, `approve_draft`, `reject_draft`, `send_simulated`, `set_status`, `log_csv`, `name_in_text` …).
- `app/streamlit_app.py`: Actions route, goal line for the locked dataset, and name terms set once per session.
- `app/screens/actions.py` (new).
- `app/screens/invoice_detail.py`: hooks for draft created, approved and rejected; `followup_panel`; the Approve message now points to Send.
- `app/screens/invoices.py`: `COLUMN_LAYOUT`, `column_config`, and `followup_panel` in both details.
- `app/screens/common.py`: `GOAL_LINE_IT`, `goal_line(state, ds)` and `name_terms`.
- `tests/test_app.py`
- `tests/test_qa_t032.py`: one line.

Not touched: `src/model/predict.py`, `app/precompute.py`, `app/outreach.py`, `app/data/`, model bundles, default cut-offs, specs, DECISIONS.md, OPEN_ITEMS.md, STATUS.md.

## Tests
`python3 -m pytest -q tests`: **304 passed, 0 failed.** The base had 292.

New tests in `tests/test_app.py` (12):
- `test_t040_fix1_table_headers_short_widths_fixed_full_names_kept`
- `test_t040_13_state_send_only_after_approval_and_never_after_rejection`
- `test_t040_13_send_in_the_detail_moves_the_approved_draft_to_the_outbox`: both datasets, plus the Outbox table and both banners.
- `test_t040_13_rejected_draft_cannot_be_sent`
- `test_t040_13_status_changes_appear_in_the_log_and_leave_the_worklist`: also checks worklist order and columns, the status options and the default date.
- `test_t040_13_note_or_edited_draft_with_a_customer_name_is_refused`
- `test_t040_13_name_terms_come_from_the_app_data_and_are_never_shown`
- `test_t040_13_csv_holds_only_masked_labels`
- `test_t040_13_nothing_calls_a_network_mail_or_file_function`. It works two ways:
  - it scans the source for socket, smtp, urllib, requests, boto3, open and write calls;
  - while Send, Set status and a view switch run, it patches socket connect, SMTP and urlopen so that any call fails the test, and records every file opened for writing.
- `test_t040_13_switching_view_keeps_outbox_and_log_and_never_rescores`: both datasets and 4 pages. Checks the actions state, the 12.1 snapshot, the scorer call log, and the event codes or words.
- `test_t040_13_switch_dataset_keeps_each_log_and_shows_only_the_locked_one`
- `test_t040_13_actions_page_before_the_run_and_one_notice_block`

Existing tests updated:
- `test_t039_12_6_goal_line_changes_with_the_view_numbers_do_not` now expects the line for each dataset.
- `test_a11_smoke_every_page_both_datasets_and_go_buttons` now has the page list with Actions.

## QA test lines changed
- `tests/test_qa_t032.py:451`: `assert len(sess["excs"]) == 10` → `assert len(sess["excs"]) == 12`. This is the page count (6 pages × 2 datasets) for the new Actions page.

No other QA line was changed. `tests/test_qa_t021.py` iterates `S.PAGES`, so it needed no change.

## How I checked that no number changed
1. I ran the base commit `0fbe97d` (in a temporary worktree) and this branch on the real `app/data/`, models and masked notes, for both datasets in both views. Each run clicked "Run today's batch" and recorded:
   - every KPI on Today's run;
   - the SHA-256 of the scored frame (invoice_id, probability, band, action, exposure);
   - run-log counts, the High risk count and the cut-offs.

   The two JSON outputs are **byte-identical** (`diff`), and both views gave the same results:

   | Dataset | Scored | High risk | Frame hash | Cut-offs (medium / high) |
   |---|---|---|---|---|
   | Invoice set | 9,654 | 1,189 | `30f953a8…` | 0.058729 / 0.140658 |
   | IBM set | 320 | 27 | `412a84d4…` | 0.369561 / 0.740351 |

   These are the same hashes as in T-039.
2. A smoke run with Streamlit AppTest (`APP_PASSWORD` set to a local value), on the real `app/data/`. **It passed (no exceptions).** For each dataset it did the following:
   - Opened every page in both views, before and after the run.
   - Opened the first and last invoice on Invoices in each view.
   - Opened a High risk chase invoice from the worklist. On the IBM set the first 3 were blocked by the open-dispute rule, as expected, so the run moved on to the next one.
   - Drafted, approved, sent (simulated) and set a status on that invoice, then drafted and discarded on a second invoice. The second invoice got no Send button.
   - Checked the Actions page:
     - the worklist dropped the invoice that got a status: 1,118 on the invoice set (1,189 High risk, minus 70 due on receipt, minus 1 with a status) and 26 on the IBM set;
     - the Outbox held 1 item;
     - the log held 6 events, newest first, with codes in IT View and words in Business View.
   - Confirmed that the actions state was identical after all view switches and that every CSV row had a masked label.
3. Masking:
   - The tests check that the CSV customer column is always "Customer NNNN" and that raw column names and the draft body are absent.
   - `S.log_event` refuses a label that is not masked.
   - Notes and edited drafts that contain a name are refused.

## Known limits
- **Not checked in a browser.** AppTest cannot render, so the 1280 / 1440 / 1920 px layout was not seen. Widths are set from a pixel estimate, so the owner's desktop check is still needed.
- **Side by side is wider than the screen.** The IBM "Side by side" view has 11 columns (about 1,115 px), more than the main area at 1440 px. Invoice and Customer are pinned and the rest scrolls sideways. To avoid that, Amount and Due date would have to move to the detail in that view only (Q-4).
- **The name check is a guard, not a proof.** The app data has no customer names, only masked labels and hashed keys, so the check uses those keys plus a company-suffix pattern (Inc, LLC, Ltd, Corp, Co, GmbH …). A bare person or company name with no suffix (for example "John" or "Acme") is not caught, because the app has no list to check it against. It may also refuse harmless text such as "… AG".
- **Lost on refresh.** Everything is session-only, so a refresh clears the Outbox, the statuses and the log. This is by design (section 13).
- **Today's score only.** The worklist uses today's stored score and the session cut-offs. On the IBM set this is the 10-day check, or Model A if notes are not available, whatever the score switch shows on other pages.
- **Statuses.** A status can be set on any invoice; only High risk invoices are on the worklist. A new status replaces the current one for that invoice, and every change stays in the log.
- **Send button placement.** "Send (simulated)" sits below the draft panel, in the follow-up section. It sends the latest approved, unsent draft for the invoice, even if cut-offs have changed since and the invoice is no longer High risk chase.

## Open questions for the owner
- **Q-1. Existing draft log file versus "nothing written to disk".** The T-040 brief says nothing is written to disk except the CSV download. Spec 3.7 and 4 item 8 (approved) still have Approve and Discard append one JSON line to `logs/outreach_drafts.jsonl` through `app/outreach.py` (masked label, no text). I kept it: removing it would change an approved spec, and `app/outreach.py` is off-limits. Send and Set status write nothing (tested). Should the file log be dropped now that the in-session action log exists?
- **Q-2. Switch dataset.** Actions are kept for each dataset. After a switch, the page shows only the locked dataset's Outbox and log (11.1), and the other dataset's actions come back when you switch again. The alternative is to clear them on a switch, like the run. Which do you want?
- **Q-3. Due-on-receipt invoices.** These invoices are in the High risk band, but the screen labels them "Due on receipt" with action monitor (11.2). They are left off the worklist because the worklist uses the label shown. Confirm.
- **Q-4. Side by side width.** Keep the horizontal scroll with pinned Invoice and Customer columns, or move Amount and Due date to the detail in that view only?
- **Q-5. Rejected drafts.** The spec says "rejected"; the button still says "Discard" (spec 3.7). The log records it as `draft_rejected` / "Draft rejected". Rename the button to "Reject"?

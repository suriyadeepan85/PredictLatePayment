# T-042 Review: `ui-dual-lens` before merge (sections 12 and 13)

| Field | Value |
|---|---|
| Agent | Reviewer |
| Branch | `ui-dual-lens`, reviewed at `7a9c5d1` (includes `a4e746c`) |
| Date | Nov 30, 2026 |
| Brief | `tasks/T-042.md` |
| Status | PROPOSED |
| Verdict | **Ready to merge.** 0 Major, 6 minor (new). Known QA minors m1, m2 and m5 still stand; none of them blocks the merge. |

## How I reviewed
- Read only what the brief lists: `specs/app.md` sections 12 and 13, `specs/agents/reviewer.md`, `DECISIONS.md` D-031 and D-155 to D-162, the T-039 and T-040 handoffs, the T-041 QA report, `git diff fecaac7..HEAD -- app tests` and commit `a4e746c`.
- Checked the handoff and QA claims myself instead of taking them on trust (see "Claims checked").
- Full suite, run once: `python3 -m pytest -q tests` gave **335 passed, 0 failed, 4 warnings** in 8 min 01 s. That is 334 from T-041 plus the one new `a4e746c` test. The 4 warnings are old and harmless (public demo masking salt, an sklearn imputer note). `git status` was clean afterwards.
- I looked at no test-set metrics. The counts quoted below are in-app scoring counts, not evaluation metrics.

## Findings

No Major findings.

| ID | Area | Rating | Finding | Evidence | Suggested fix |
|---|---|---|---|---|---|
| R-m1 | Actions, D-031 "every draft is logged" | minor | An open draft can be left "created" with no outcome. If the user drafts on invoice A and then presses "Draft reminder" on invoice B, `current_draft` is overwritten. A Switch dataset or re-run has the same effect, because `reset_run` clears `current_draft`. Draft A stays in state `created` for good: the action log shows "Draft created" with no approve or reject, and `log_draft` never writes it to `logs/outreach_drafts.jsonl`. It still counts against the draft limit. Nothing is sent, so this is about how complete the audit trail looks. | `app/screens/invoice_detail.py:70-82` (`_make_draft` overwrites `current_draft`); `app/state.py:42,128` (`current_draft` in `RUN_KEYS`, cleared by `reset_run`) | Before a new draft, or in `reset_run`, auto-reject the open draft and log it ("draft_rejected", detail "abandoned"). Or show the open draft's invoice and block a new draft until it is approved or rejected. |
| R-m2 | Actions, demo risk | minor | The follow-up controls are shared across invoices. `fu_status`, `fu_note` and `fu_date` are single session keys, not per invoice, and they are not in `RUN_KEYS`. A note typed on one invoice and not saved is still in the box when the next invoice opens, so in a live demo it can be saved against the wrong invoice. `fu_date` is set once and then kept for the whole session. | `app/screens/invoice_detail.py:136-141,172-177`; `app/state.py:42-44` | Key the widgets by invoice (for example `fu_note_{inv}`), or clear them when `selected_invoice` changes. |
| R-m3 | Masking (extends QA m5) | minor | The company-suffix pattern also misses "&" forms. Checked with real `name_terms` (96 terms, all hashed keys): "Called Acme Ltd" → refused; "Paid via Wells Fargo & Co" → accepted; "spoke to John Smith" → accepted (QA m5); "Sent to ABC SA team" → refused, a false positive for an ordinary word. Nothing unmasked is in the app data, so no real name can leak from the app. The risk is only text a presenter types in. | `app/state.py:204-206` (`_COMPANY`); run with `S.name_in_text(..., C.name_terms(data))` on the real `app/data/` | Keep m5's decision. If a heuristic is added later, allow `&` between words and test both false positives and false negatives. |
| R-m4 | Test quality (pre-existing) | minor | The label assertion changed in T-039 is vacuous. `tests/test_qa_t032.py:514-516` ends with `or f"{n:,} invoices scored" in ...`, so the "High risk" wording can be wrong and the test still passes. The `or` was there before T-039, so this branch did not weaken it. The real label wording is covered by `test_qa_t041.py` and `test_qa_t021.py:426-429`. | `git diff fecaac7..HEAD -- tests/test_qa_t032.py` (third alternative unchanged) | The QA Engineer drops the last `or` alternative in a later QA task. |
| R-m5 | Test quality | minor | A QA test pins a known defect. `test_12_2_old_label_left_only_in_guarded_charts_json` asserts that "Likely late" is still in `app/data/charts/charts.json` (QA m1). If the owner approves a chart-text refresh, that test has to change in the same task, or it fails. | `reports/T-041_qa.md` m1 row; `tests/test_qa_t041.py` | Name the test change in the m1 decision record when the owner decides. |
| R-m6 | Governance | minor | The role spec and the task brief disagree. `specs/agents/reviewer.md` section 2.2 says the Reviewer writes `reports/review_<date>.md` and "does not commit or push". `tasks/T-042.md` and the coordinator's instruction ask for `reports/T-042_review.md`, committed and pushed. I followed the brief and the instruction. | `specs/agents/reviewer.md` section 2 item 2 and section 6; `tasks/T-042.md` "Must not" | The coordinator proposes a reviewer.md update (file name per task; commit allowed for the report only) for the owner to approve. |

### Known QA minors (status checked, not re-rated)
- **m1** "Likely late" in the guarded `charts.json`: still present. Owner decision pending.
- **m2** Business View hover help is partial (no `help=` for AUC or "model" on Trust and limits, Evidence and charts, Start here): still present. AUC has an inline explanation.
- **m3** "Draft discarded." after Reject: **fixed** in `a4e746c` (`app/screens/invoice_detail.py:113` now says "Draft rejected.").
- **m4** CSV formula injection: **fixed** in `a4e746c`. `_csv_safe` prefixes `'` to text cells that start with `= + - @ \t \r` (`app/state.py:351-368`). The new test is `tests/test_app.py::test_t041_m4_csv_neutralises_formulas`. Notes are whitespace-normalised before saving, so a leading space cannot get past the check. The `detail` cells always start with "draft …" or a status word.
- **m5** Plain names are not caught: still present; see R-m3.

## Checks that passed

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Guarded files | Pass | `git diff fecaac7..HEAD -- src/model/predict.py app/precompute.py` is empty. `app/outreach.py` has exactly one changed line, `REASON_NOT_HIGH` "(Likely late)" → "(High risk)" (D-156). The `band == "high" or label == "likely late"` check at `app/outreach.py:76-78` is unchanged. `app/data/` and `models/` are git-ignored, so I checked file times instead: of 39 files, none is newer than the base commit `fecaac7` (2026-11-30 09:11:45 -0500). |
| 2 | No number, probability, band, action or cut-off changed | Pass | I compared every scoring and banding function in `app/screens/common.py` against `fecaac7`, body by body: `canonical_stage1`, `stage2_test_rows`, `score_stage1`, `band_of`, `action_for`, `stage1_table`, `summary`, `stage1_scores_now`, `session_scores`, `_due_on_receipt`, `invoice_set_table`, `ibm_rows`, `ibm_scores_now`, `session_ibm_scores`, `current_table`, `chance_text`. All are identical. The only changed scoring-area function is `ibm_table`, and only by adding display columns `label_a`, `action_a`, `exposure_a`. These use Model A's saved cut-offs and fairness table, the same rule as the detail's `R.assessment` (`STAGE2_GROUPS` = country_code, hist_group, the same as `ibm_table:684`). Default cut-offs are untouched. QA's separate base-commit comparison (identical hashes) agrees. |
| 3 | 12.1 view toggle | Pass | `view_mode` is not a run key. The tests check identity of scores, KPIs and actions state across toggles (`tests/test_app.py` t039 12.1 tests; `tests/test_qa_t041.py::test_12_1_*`). |
| 4 | 12.2 labels | Pass | `LABELS` is the single source; the action is a separate column and chip; glosses only in Business View (D-161). The outreach draft input still passes `band` (`app/screens/invoice_detail.py:25-39`), so the label rename cannot block drafts. |
| 5 | 12.3 IBM switch | Pass | `shown_frame` only re-labels and re-sorts stored columns (`app/screens/invoices.py:299-307`); the detail always shows both scores side by side. Model letters and the XGBoost note sit inside "Technical details for reviewers", invoice set only (D-161). |
| 6 | 12.4 and 12.6 | Pass | Status strip, one notice block and per-dataset goal lines match the spec wording; covered by the t039 and QA 12.4 tests. The 1280 to 1920 px layout cannot be tested in AppTest; the owner's desktop check passed (D-162). |
| 7 | 13 no-send guarantee | Pass | No `smtplib`, `socket`, `requests`, `urllib`, `http` or `boto3` import anywhere under `app/`. Send only moves an approved draft to an in-session list (`app/state.py` `send_simulated`). A rejected draft has its text wiped and cannot be approved or sent (`reject_draft`, `send_simulated` state checks). The CSV is built in memory (`io.StringIO`). The only disk write is the approved `log_draft` JSONL (D-162), which holds no text and no name and goes under the git-ignored `logs/` (`.gitignore:15`). |
| 8 | 13 masking | Pass, with R-m3 | `log_event` and `draft_created` refuse any customer value that is not `^Customer \d{4}$` (`app/state.py:224-228`), and `log_csv` checks again for every row. `name_terms` are used only for refusal and never shown. Join keys are untouched (no change to masking code). |
| 9 | Test integrity | Pass | QA-file edits are only the approved label strings (`test_qa_t021.py:426,429,433,532`; `test_qa_t032.py:515-516`) and the page count 10 → 12 (`test_qa_t032.py:451`). I diffed every removed assertion in `tests/test_app.py`. The removals are old label words and the table columns that 12.4 moved to the detail; the moved facts are still asserted elsewhere (for example `tests/test_app.py:603`, dispute text; `:874`, "10 days until due"). `a4e746c` changes no QA test. |
| 10 | Plan review (checklist 10) | Pass | Every instruction in `tasks/T-042.md` points to spec 12 and 13 or to D-031 and D-155 to D-162. |

## Claims checked
- T-039 and T-040: "only `REASON_NOT_HIGH` changed in `app/outreach.py`" is true; "not touched: predict, precompute, app/data, models" is true (git diff plus file times).
- T-040: "nothing calls a network or mail function" is true (import scan and code read). "Discard counts as reject" is true; since D-162 the button reads "Reject" (`invoice_detail.py:225`).
- T-041: "334 passed" matches my 335 less the one later `a4e746c` test. The m3 and m4 fixes are confirmed in code and by test.
- Not independently re-run: the frame-hash base comparison (QA did it in a worktree). My body-by-body function comparison above covers the same risk statically.

## Judge-facing notes (no action needed for merge)
- The Invoice-day view sorts and labels by Model A, but the opened detail leads with today's chip. The side-by-side table directly above it makes this clear.
- A refresh clears the Outbox, statuses and log by design (banner says so). Presenters should not refresh mid-demo.

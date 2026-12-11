# T-046 Review: `genai-drafts` before merge (spec section 14)

| Field | Value |
|---|---|
| Agent | Reviewer (independent; fresh session, repository only) |
| Branch | `genai-drafts`, reviewed at `d4d31fc` |
| Date | Dec 10, 2026 |
| Brief | `tasks/T-046.md` |
| Status | PROPOSED |
| Verdict | **Not ready to merge: 1 Major, 6 minor.** The Major is a single-cause defect with a small fix (the brief prompt and the blocked-phrase check contradict each other on data the app sends). Safety, secrets, fallback, guarded files and numbers all pass. |

## How I checked
- Read `specs/app.md` section 14, `specs/agents/reviewer.md`, `DECISIONS.md` D-031 and D-165 to D-167, `reports/T-043_handoff.md` (with fix round 1), `reports/T-044_qa.md`, and `git diff main..HEAD -- app tests requirements.txt .gitignore`.
- Read `app/ai_assist.py` in full and the screen diff of `app/screens/invoice_detail.py`.
- **Independent probe** (my own scripts in `/tmp/t046`, outside the repo, no network, no key). They load the real `app/data/` and masked notes, score both sets, and list every distinct reason text and note-signal value. Then they build real 14.3 payloads for every High risk invoice: 1,189 on the invoice set at cut-off 0.140658, and 27 on the IBM set at cut-off 0.740351. Each payload is run through `check_output` against:
  - six reminder drafts written the way the system prompt asks (and the way a model would plausibly write them);
  - three call briefs, plus the app's own `template_brief`.

  No customer name was printed or written.
- Full suite run once, with no key: see Tests.

## Findings

| ID | Rating | Area | Finding | Evidence | Suggested fix |
|---|---|---|---|---|---|
| R1 | **Major** | 14.4 checks vs 14.3 data and prompt | **An AI call brief is always blocked for High risk IBM invoices whose note dispute reason is "duplicate charge". That is 6 of the 27 High risk IBM invoices (22%).** The app sends the signal `S1 dispute reason: duplicate charge` and the reason text "Dispute reason in notes: duplicate charge". The brief prompt asks for "Open issues" from those signals. But `charge[sd]?` (added in T-045) is in `BLOCKED_PATTERNS`, which applies to briefs too. So a faithful brief can never pass. The collector then gets the template brief with "AI call brief blocked by a check (No blocked phrases)". The panel tells the owner that the AI wrote a banned phrase when it only repeated a fact the app gave it. The same contradiction applies to any future signal or reason value that contains a blocked word. My probe: a faithful brief, and even the app's own `template_brief`, fail "No blocked phrases" on exactly those 6 of 27. All 1,189 invoice-set briefs pass. This will show in the owner's acceptance check (14.7), which uses the IBM set and the Actions worklist brief. | `app/ai_assist.py:269` (`r"charge[sd]?"`), `:416-419` (`_check_phrases` ignores the payload); value list `src/features/notes.py:15`; probe `/tmp/t046/rates.py` | Before matching blocked patterns, strip from the reply every reason text and signal value that was in the payload (or allow the exact phrase "duplicate charge"). Add a test: a brief that quotes each `REASONS` value passes. |
| m1 | minor | Prompt vs checks (drafts) | **Prompt-compliant drafts pass, but common harmless wording is blocked, and the prompt does not tell the model about it.** All 3 plain variants pass on all 1,216 invoices (friendly; firm; "due in N days"). Every invoice was blocked for each of these lines: "If any charges on the invoice look incorrect" (`charge`), "your swift attention" (`swift`), "contact us within 5 business days" (any number not in the facts). Also blocked, from the regexes: "immediately", "pin", "flagged", "log in", "24/7" (read as a date) and "3rd" (read as a day). Most drafts will pass, so this does not block the merge, but Firm-tone drafts are the ones at risk. | `app/ai_assist.py:206-229` (prompt), `:260-281`, `:295-298`; probe results | In `_COMMON_RULES`, add "write no number other than the invoice ID, amount, due date and days to due" and list the words to avoid ("immediately", "charges", "fees", "swift"). Prompt-only, no check change. |
| m2 | minor | Demo risk: model ID | **The default model ID `claude-haiku-5-5` was not checked against the live API.** I could not reach the docs here. If the ID is wrong, every call errors: the app falls back safely, but the AI feature is silently gone ("AI unavailable" each time, with the error type in the log). | `app/ai_assist.py:35`; handoff "Known limits" | At deploy, check one call, or set `AI_MODEL` in secrets to a model ID confirmed in the console. The owner check (14.7) covers it if done before the demo. |
| m3 | minor | Demo risk: cost | **The cap of 20 is per Streamlit session only.** A browser refresh starts a new session with a fresh 20, and there is no process-wide or daily cap. Exposure is limited by the password gate, the 15 s timeout, `max_retries=0` and Haiku-sized `max_tokens` (600/900), so it is low. | `app/state.py` `AI_CALL_CAP`, `init`; `app/ai_assist.py:36-38` | Set a monthly spend limit on the API key in the Anthropic console before sharing the link. Optional: a process-wide counter. |
| m4 | minor | Governance | **Spec change log row says "D-165, D-166 PROPOSED".** Both are APPROVED (owner, Dec 10, 7:15 am), and the 14 header says so. The row is stale. | `specs/app.md:341`; `DECISIONS.md:181-182` | The coordinator adds a change-log line (owner approval needed to edit the spec). |
| m5 | minor | Spec conformance: audit codes | **A blocked call brief is logged as `ai_draft_blocked` with detail "call brief: ...".** 14.6 has no brief-blocked event, so this is a reasonable reading, but the event name is misleading in the CSV. The builder disclosed it. | `app/screens/invoice_detail.py` `_log_fallback`; handoff "Known limits" | Accept as is, or add a `call_brief_blocked` code with a spec line. |
| m6 | minor | Tests | **The builder's `env` fixture stubs `get_api_key`, so the `st.secrets` path is not tested in `tests/test_app.py`.** QA's `test_14_2_no_key_real_path_template_and_event` covers the no-key real path, but no test has a secrets file holding a key that reaches `make_client` (with a fake SDK). | `tests/test_app.py:54-59` | Add one test that writes a temp `secrets.toml` and asserts `get_api_key()` returns it and that it never appears in the log or screen. |

QA m3 (Copy button versus copy icon) is with the owner and is not re-rated here.

## Checks that passed
- **Spec conformance (14.1, 14.2, 14.5, 14.6).**
  - AI draft only where `outreach` allows a draft, because the template is made first through `_make_draft`.
  - The cap is shared by drafts, regenerations and briefs.
  - Badge, "Generated by an AI model · not sent", Tone, Send to, Regenerate, "What the AI saw" and "Checks passed" are present.
  - IT View shows the model name and "masked fields only"; Business View shows a plain sentence.
  - Wording matches 14.6 (`STATUS_DRAFTS` "Drafts: template or AI", Outbox banner, session note).
  - The brief's first section is "Why it is High risk" (D-167).
- **Data sent (14.3).**
  - `build_payload` is an allowlist (`PAYLOAD_FIELDS` plus an `assert`). It checks the masked label against `^Customer \d{4}$`, runs the name guard and a "Customer NNNN" guard over everything else, and sends no customer key, raw note or `has_invoice_note`.
  - "What the AI saw" shows `payload_text`, the exact string sent.
  - Reasons and signals are code-generated text (my probe lists all of them), not free text, so prompt injection from the data is not possible.
- **Checks (14.4).** All six run in code on every reply. A failure discards the text, shows the template and logs the event. T-045's stricter amount and date logic does what it claims: a wrong bare figure, M/D and an ordinal day are blocked, and a correct `amount_text` and `due_date_text` pass.
- **Secrets.**
  - No key in code or git history (`git log --all -p | grep -c sk-ant` gives 0).
  - `.streamlit/secrets.toml` is git-ignored (`git check-ignore` confirms `.gitignore:20`), and only `config.toml` exists.
  - The key is read in `get_api_key` and is never logged or shown. Errors are logged as the exception type name only.
- **Fallback safety.**
  - `generate` catches everything at three levels. No key, a missing SDK, an error, a timeout, an empty reply or a broken factory all give the template.
  - A failed Regenerate goes back to the template, never to earlier AI text.
  - The `anthropic` import sits only inside `make_client`.
- **Guarded files.** `git diff main..HEAD -- src/model/predict.py app/precompute.py app/outreach.py models app/data` is empty.
- **No number changes.** No scoring code changed. The QA invariance tests against `main` pass in the full suite (`test_scores_bands_actions_kpis_cutoffs_identical_to_main`, `test_ai_actions_leave_scores_and_run_log_unchanged`).
- **Test quality.**
  - On `main`'s tests, only two expected strings changed, both to 14.6 wording: `tests/test_app.py` "Drafts: template or AI" and `tests/test_qa_t041.py` banner. No assertion was removed or weakened.
  - In `tests/test_qa_t044.py`, the only change since QA (`7d340d7..HEAD`) is the removal of the 8 strict-xfail decorator lines.
  - Those tests now pass. A strict xfail that passes would have failed the suite, so they were removed only after passing.
- **Network.** Only `app/ai_assist.py` imports a network library (QA AST test). The tests use fake clients, and my run had no key set.

## Tests
`python3 -m pytest -q tests` (no `ANTHROPIC_API_KEY`, no `AI_MODEL`): **408 passed, 0 failed, 0 xfailed, 4 warnings, 10 min 03 s.** This matches the T-045 handoff total.

## Files
- `reports/T-046_review.md` (this report). Nothing else was changed. The probe scripts live in `/tmp/t046`, outside the repository.

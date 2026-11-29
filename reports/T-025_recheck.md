# T-025 Recheck of the T-023 and T-024 fixes before merge

**Agent:** Reviewer · **Date:** November 29, 2026 · **Branch:** `stage2-build` at `e36a7a7` (read only; nothing committed) · **Status:** PROPOSED
**Brief:** `tasks/T-025.md` · **Read:** `reports/T-022_review.md`, `reports/T-023_handoff.md`, `reports/T-024_handoff.md`, `git diff 174b7ff..HEAD` (code, tests, `specs/app.md`, plus `tasks/T-023.md` and `tasks/T-024.md`, which are in the diff) and the lines around each change.

## Verdict

**Ready to merge: yes.** M1 is fixed and in view on both pages. No new blocker or major problem was found. Two minors are partly open (QA m5, m-R5). One minor (m-R2) is fixed in code but not in the spec. Three minors (QA m3, QA m6, m-R8) were left out of scope without a written reason. None of these should hold up the merge.

## What I ran

| Run | Result |
|---|---|
| `python3 -m pytest -q tests -p no:cacheprovider` | `204 passed, 1 xfailed, 4 warnings in 144.09s`. This matches T-023. The xfail is QA m4 (PNGs under `docs/img/`), left for the owner as the brief says |
| `app/data/metrics.json` against `thresholds.json` | `high_cutoff` stage1 0.140658, model_a 0.671253, model_b 0.740351. All three keys exist, so the new cut-off stop is active for all three stages on the real files (it does nothing only when a key is missing) |
| `app/data/manifest.json` | It has no `stage2_test_start` key yet (see QA m5) |
| `git status` after the tests | Clean, apart from the untracked brief `tasks/T-025.md` |

## Per-finding status

| ID | Status | Evidence |
|---|---|---|
| **M1** | **Fixed** | Evidence page: the caption "Synthetic: Stage 2 figures use synthetic notes anchored to real dispute events; the gain is an upper bound." is outside any expander. It is directly above the Model B and Model A blocks, the A vs B table, both Stage 2 calibration tables and both Stage 2 fairness tables. Stage 1 is tagged "Actual (public data)" (`app/screens/model_evidence.py:395-402, 439, 452, 470-471, 485-486`). Stage 2 screen: the what-if label now carries "Synthetic notes, anchored to real dispute events." in the same element (`app/screens/stage2_recheck.py:45, 245`). Spec 3.8 v0.4.4 records it. Tests walk the element tree and skip expanders (`tests/test_app.py::test_t023_m1_*`) |
| QA m1 (CAD draft) | Fixed | `_invoice_for_draft` passes the native `amount` and `currency` (`app/screens/invoice_detail.py:29-42`). `state_currency` replaces "{amt} (currency not stated)" with "CAD {amt}". IBM-set and USD drafts are unchanged. The strict xfail was removed, and the on-screen test asserts "CAD 1,000.00" and no "750.00" |
| QA m2 (notes check at start-up) | Fixed | `check_notes_at_startup` runs on every page when Stage 2 data is present. A refusal shows a sidebar warning and turns Model B off (`app/streamlit_app.py:49-80, 170-175`). The test lands on "Start here" and proves the file is loaded there |
| QA m3 (AppTest double for `predict`) | Open, no reason given | Not in the T-023 brief, and no handoff mentions it |
| QA m4 (PNGs tracked) | Open (known xfail) | For the owner, as the brief says |
| QA m5 (one test-period start) | Partly fixed | The app has one constant and one manifest key (`app/screens/common.py:202-216`). Precompute does not yet write `stage2_test_start` (the manifest has no such key). T-023 states this as the remaining step |
| QA m6 / m-R8 (R11 switch-over; raw `st.json`) | Open, no reason given | Not in the T-023 brief. It cannot show today, because `reports/evaluation/metrics.json` does not exist. When it does exist, its raw dump will also have no Stage 2 synthetic caption |
| QA m7 / m-R5 (spec lags decisions) | Mostly fixed | v0.4.3 brings the body in line with D-137, D-140 and D-141 (`specs/app.md` 3.2, 3.6, 3.8). Still open: the header reads "Version: 0.4 · Date: November 28, 2026" (`specs/app.md:3`). The change log order is mixed: v0.1 to v0.3 go up, then v0.4.4 to v0.4 go down |
| m-R1 (cut-off stop) | Fixed | `check_cutoffs_match` raises `PrecomputeError` when the difference exceeds `MATCH_TOL` 1e-6. It runs for stage1 in `build` and for model_a and model_b in `_build_stage2`, before anything is written (`app/precompute.py:349-358, 480, 576`). `not abs(...) <= tol` also stops on NaN. Four tests were added. The fixture's `high_cutoff` is now computed by the D-105 rule and no longer hard-coded at 0.3 |
| m-R2 (`customer_key` wording) | Fixed in code; the spec still says "one-way" | The comments and docstrings in `app/precompute.py` and `src/model/predict.py` now say "salted hash used as a join key; not secret". The key values are unchanged. But `specs/app.md:49` still says "salted one-way hash" (D-136), and T-022 suggested changing the spec or D-136. This needs an owner-approved spec edit, so I am noting it, not editing it |
| m-R3 (fallback sentence) | Fixed | `WRONG_WAY` holds the D-141 sentence verbatim. The fallback is that sentence's first clause alone (`app/screens/stage2_recheck.py:28-35`). The test checks it |
| m-R4 (what-if folds) | Fixed | A caption names folds 2 to 4 and the 5-generation average, and explains why the AUCs differ from the evidence page. `whatif.json` `evaluation` is added when present (`stage2_recheck.py:47, 246`) |
| m-R6 (silent fallbacks) | Fixed as a visible warning | The fallback still happens, but now with a warning at the top of every page (`app/screens/common.py:93-140, 183-187`). T-022 asked for a stop (`AppDataError`), and the T-023 brief asked for a warning, so this follows the brief. Neither case happens with today's files |
| m-R7 (rescore per session) | Fixed | `st.cache_data` is keyed on the `stage1_rows.parquet` SHA-256 and the Stage 1 bundle SHA-256 (`app/streamlit_app.py:34-46`, `app/screens/common.py:134-156`). `app/state.py` `model_dir()` and `predict.model_dir()` resolve to the same `models/stage1_logistic.joblib` that `score` loads. Sessions still keep their own copy, so the sliders never rescore. The test proves a second session makes no second `score("stage1")` call |

## The checks the brief named

- **`st.cache_data` keying:** sound. The rows argument is `_rows` (not hashed) and the data hash stands in for it. A change to the data or the bundle on disk gives a new key, and the file hash is read again when the size or modification time changes. The scorer code itself is not part of the key, but the cache is in memory and clears on restart. Each session gets a copy, so one session's changes do not leak to another. `scored_at` now means "when the process scored", and T-023 says so.
- **Currency in drafts:** sound for the Stage 1 template drafts. The native amount and currency go into the draft. If `app/outreach.py` ever changes its wording, `state_currency` will fail quietly and the draft will say "currency not stated" again. That is vague but not wrong. T-023 already points to `_format_amount` as the proper long-term home.
- **Notes check at start-up:** sound. One point to note (observation): `_notes_at_startup` catches every exception and `st.cache_resource` keeps it for the life of the process (`app/streamlit_app.py:50-59`). So a passing error, for example an import or I/O error, turns Model B off until a restart, even after the cause is fixed. The cache key (path and expected hash) does pick up a fixed manifest. This is acceptable for the demo. Restarting the app clears it.
- **The cut-off stop:** sound (see m-R1). Both sides are rounded to 6 decimals, so the check compares rounded values. A false stop could happen only when a value sits exactly on a rounding edge, and it would show as a clear error.
- **Tests:** meaningful. The M1 tests check that the caption is the element directly above each block and is not inside an expander. The draft test runs through the real screen. The start-up test lands on a page with no Stage 2 content. The cache test uses a fresh data file. The cut-off tests include the 1e-6 edge. Gap: the M1 test does not assert the captions above the two Stage 2 fairness tables, although the code draws them.

## New issues

| ID | Grade | Finding | Suggested action |
|---|---|---|---|
| n1 | minor | `reports/T-024_handoff.md` says "PROPOSED, with one blocker for the owner (below)", but the file has no blocker section. Either something is missing or the phrase is left over from a draft | Coordinator asks the ML Engineer whether a blocker exists, and then corrects the handoff |
| n2 | minor (wording) | The caption above the **Model A** block, calibration and fairness tables says "Stage 2 figures use synthetic notes...; the gain is an upper bound". Model A uses no notes. Placing it there follows spec 3.8 v0.4.4 and the brief, but a judge could read it as saying Model A uses notes | Owner's choice. One option: a Model A variant such as "Stage 2 (IBM set); compared with Model B, which uses synthetic notes..." |
| n3 | observation | The start-up notes refusal is cached for the life of the process (see above) | None needed for the demo |

No customer name was printed or written. No test-set metric was opened or computed.

## Files
- Created: `reports/T-025_recheck.md` (this file). Nothing else was changed or committed.

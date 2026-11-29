# T-022 Independent review of `stage2-build` before merge (D-135)

**Agent:** Reviewer (`specs/agents/reviewer.md`) · **Date:** November 29, 2026 · **Branch:** `stage2-build` (read only; nothing committed) · **Status:** PROPOSED
**Brief:** `tasks/T-022.md` · **Read:** `specs/agents/reviewer.md`, `specs/app.md`, `CLAUDE.md` project rules, `DECISIONS.md` (D-017, D-071, D-073, D-088, D-102, D-103, D-117 to D-121, D-125 to D-127, D-134 to D-141), `reports/T-021_qa.md` with handoffs T-018 and T-019, `git diff main...stage2-build --stat`, the code under `app/`, `src/model/predict.py`, the new notebook builder sections, and `tests/`. Contract section 6 rule 8 (`docs/data_contract.md`) was looked up because spec section 6 cites it.

## Verdict

**Ready to merge: yes.** There is no blocker. There is 1 major finding (M1). Spec section 7 says it must be fixed, or have an owner decision on record, before the demo is submitted. It does not need to hold up the merge to main. There are 8 minor findings. I agree with the grade of all 7 QA minors. QA's m7 is wider than it says (see m-R5).

| Grade | Count |
|---|---|
| Blocker | 0 |
| Major | 1 (M1) |
| Minor | 8 new (m-R1 to m-R8), plus QA's m1 to m7 confirmed |

No test-set metric was opened or computed. No customer name was printed or written.

## 1. What I ran (own code under `/tmp/t022`, outside the repo)

| Run | Result |
|---|---|
| `python3 -m pytest -q tests` | `190 passed, 2 xfailed, 4 warnings in 129.66s`. This matches T-021 |
| Stage 1 last fold, recomputed. Scores came from `T.rolling_validation`. AUC, PR-AUC, top-20% counts, cut-off and flagged counts came from my own code (sklearn and numpy) | Logistic: AUC 0.8524, PR-AUC 0.6766, cut-off 0.140658, 884 flagged, 451 of 676 late. XGBoost: AUC 0.8563, PR-AUC 0.6527, cut-off 0.158801, 884 flagged, 451 late. **All equal `app/data/metrics.json`.** The two models catching the same 451 is a real tie, not a copy error. No score sits exactly on either cut-off |
| D-138 split, recomputed from `app/data/` with my own D-102 lookup | 1,189 high (12.32%): 859 review, 2 unchecked (business unit `OTHER`, so review), 328 chase. **This equals D-138** (861 review, 328 chase). 0 CAD invoices are chase: all 702 CAD rows are CA02, which is REVIEW. This confirms that QA m1 cannot happen on today's files |
| Stage 2 population and D-137 | 320 rows with an invoice date on or after `CUT_B` (2013-07-01). The first test-period Stage 2 date is 2013-07-21. Every Stage 2 test value of `country_code` and `hist_group` is in both the Model A and the Model B fairness tables, so no Stage 2 invoice is "unchecked" |
| Notes cut-off, own pandas, 25 random test invoices | `score("model_b")` returned exactly the notes dated on or before due date minus 10 days for the invoice and its customer. 0 mismatches. 46 later notes were correctly left out. `stage2_date` equals due minus 10 on every sampled row |
| `fairness.json` against the three model-folder files | Identical. `metrics.json` is identical to `models/validation_metrics.json` |
| Outcome words in the masked notes ("paid in full", "payment received", "settled") | 0 hits. The `topic` column (generator label) is in the committed file, but `src/features/notes.py` never reads it, and `notes_for` never returns it |

## 2. Findings

| ID | Area | Grade | Finding | File and line | Suggested fix |
|---|---|---|---|---|---|
| **M1** | Honesty (contract 6 rule 8; spec 6; spec 3 source tags) | **major** | On the Model evidence page, the Stage 2 results are not labelled in view as using synthetic notes anchored to real dispute events. This covers the Model B block, the Model A vs B table and the Model B calibration table. The "upper bound" caveat is not in view either. Both appear only inside the Model B integrity expander at the bottom of the page, and only Stage 1's expander opens by default. The page carries none of the spec's source tags. On the Stage 2 screen, the what-if label (verbatim, correct) says "upper bound" but not "synthetic". The only "synthetic" there is in the page caption far above it. Contract rule 8: "Every reported Stage 2 result is labelled as using synthetic notes anchored to real dispute events." A judge who reads only the evidence page sees Model B AUC 0.822 with no synthetic or upper-bound caveat. QA checked the wording on the Stage 2 screen but did not check this | `app/screens/model_evidence.py:61-64` (stage names), `:392-400` (`_model_block`), `:438-452` (Does Stage 2 add value), `:457-461`, `:492` (`expanded=key == "stage1"`); `app/screens/stage2_recheck.py:237` | Add one visible caption to each Model B / Stage 2 block and to the A vs B table: "Synthetic notes, anchored to real dispute events; read by a near-perfect rules-based reader, so the gain is an upper bound." Add the tag "Synthetic" to Stage 2 headings and "Actual (public data)" to Stage 1. Add "synthetic notes" to the what-if caption. A test in A15 and A16 should check the wording |
| m-R1 | Correctness hot spot (cut-offs) | minor | Precompute works out the Stage 2 cut-offs again and compares them with `metrics.json` `high_cutoff`, but it only reports the result (`high_matches_validation_metrics`). It never stops. Stage 1 has no comparison at all. Today they match: 0.140658, 0.671253 and 0.740351. If they drift, the evidence page and the bands would describe different cut-offs without anyone noticing | `app/precompute.py:561-566`, `:462` | Stop when `abs(thresholds[k].high - metrics[k].high_cutoff) > 1e-6` for `stage1`, `model_a` and `model_b` |
| m-R2 | Safety (D-136 wording) | minor | `customer_key` is described as a "salted one-way hash". The salt is a constant in the public repo, and the raw IBM customer numbers are in the committed `notes_masked.csv` (D-088, D-125). So every key can be reversed: I reversed 100% of them in one line. This is no new exposure, because the numbers are already public and they are not names. But "one-way" overstates the protection | `src/model/predict.py:99-106` | Describe it as "a join key; not secret" in D-136 or the spec, or accept this on record. No code change is needed for the demo |
| m-R3 | Claim wording (D-141) | minor | D-141 (APPROVED) sets **one** wrong-way sentence. The code shows a second, shorter wording if any A vs B interval ever leaves out zero. QA logged this as an observation. It is a deviation from an approved record, even though it does not show today | `app/screens/stage2_recheck.py:30-33`, `:135`, `:387` | Show the D-141 sentence always, and stop `build` or the page if the stored intervals ever contradict it, or ask the owner for a wording for that case |
| m-R4 | Judge's challenge | minor | The what-if panel gives Model A 0.790 and Model B 0.816 at 70% (averages over folds 2 to 4 and 5 generations). The evidence page gives Model A 0.807 and Model B 0.822 (fold 4, seed 42). The what-if panel does not say which folds it uses (`whatif.json` `evaluation` is never displayed), so the same models show two different AUCs on two pages with no explanation | `app/screens/stage2_recheck.py:266-270`; `app/precompute.py:97` | Show `whatif["evaluation"]` in the caption, for example "average of validation folds 2 to 4; the evidence page shows fold 4 alone" |
| m-R5 | Governance (extends QA m7) | minor | The spec change log says v0.4.2 added "Stage 2 screen shows only the 320 test-period invoices (D-137)" and the "calibration sentence (D-140)". Only the allow-list line (D-136) was actually changed. Sections 3.6 (queue) and 3.8 (calibration) say nothing about D-137 or D-140. The header still reads v0.4, and the v0.4.2 log row sits above v0.4.1 | `specs/app.md:1`, `:68` (3.2), `:83-84` (3.6), `:98` (3.8), change log | One spec update for the owner covering D-137, D-140 and D-141 (QA m7), with the version fixed |
| m-R6 | Robustness | minor | Silent fallbacks could misstate money if the data shape changes. A missing currency column turns every amount into "USD", and a missing `cad_to_usd` falls back to 0.75 without showing that. Precompute guarantees both today, so neither can happen with current files | `app/screens/common.py:95-97`, `:139` | Raise `AppDataError` instead of falling back |
| m-R7 | Usability / demo risk | minor | Stage 1 scores and reasons for all 9,654 rows are computed **once per session**, about 7 s (T-021). Each judge waits for this on first opening the dashboard, and every reload starts again. The scores do not depend on the session, so they can be cached per process | `app/screens/common.py:327-333` | Cache `score_stage1` with `st.cache_resource`, keyed on the data folder. Only the per-session `scored_at` needs to stay per session |
| m-R8 | Spec conformance (3.8, R11) | minor | When the Evaluator file exists, the page dumps it raw with `st.json`, with no plain-language lines and no figure-by-figure layout. Same family as QA m6. This is acceptable only while the file does not exist | `app/screens/model_evidence.py:413-415` | Specify the Evaluator file's shape and render it like the validation blocks, at the same time as m6 |

## 3. The QA round (T-021)

**Adequacy:** good. QA mapped every section 7 test, added 17 tests, and ran precompute and the smoke test on real files. It checked leaks against every name and ID, used an audit hook to prove `notes_raw` is never opened and the ceiling and XGBoost bundles are never loaded, compared dashboard figures with hand sums, and checked wording on the Stage 2 screen. I reproduced its test result exactly. **Gap:** its wording check stopped at the Stage 2 screen and did not apply contract 6 rule 8 to the evidence page (M1). It did not check whether the change log matches the spec body (m-R5). It left m-R1 and m-R3 as code reading or observations.

| QA ID | QA grade | My grade | Comment |
|---|---|---|---|
| m1 CAD draft amount | minor | minor (agree) | Confirmed unreachable: 0 CAD chase invoices. It is latent: it becomes major the moment a CAD invoice can be "chase", for example after any fairness change. Fix before any retraining |
| m2 notes hash checked on first Stage 2 load, not at start-up | minor | minor (agree) | The file is still refused on a mismatch, and only the timing differs from spec 4.7 |
| m3 AppTest uses a test double for `predict` | minor | minor (agree) | Without raw data (CI, hosted build), the screens are never tested against the real `score` |
| m4 PNGs tracked | minor | minor (agree) | Aggregate charts with no customer rows. Needs an owner record; not specific to this branch |
| m5 duplicate `2013-07-01` boundary | minor | minor (agree) | Fix: precompute writes `stage2_test_start` into `manifest.json`. The screen already reads that key |
| m6 R11 switch-over not built | minor | minor (agree) | See m-R8 |
| m7 spec lags D-141 | minor | minor (agree) | The gap is wider than reported (m-R5) |

## 4. Checks that passed

**1. Spec conformance**
- **Screens:**
  - Start here: sections, five Go steps, masked line.
  - Sidebar status lines.
  - Dashboard: column order, sort by band then exposure, summary wording ("exposure", never "at risk"), the high-band line, the m4 caption shown only off default, crossing moves blocked.
  - Invoice detail: positive logistic terms, largest first, up to 5, with "No other factor…" when fewer than 3.
  - Stage 2 re-check: queue, side by side with assessment dates, D-141 headings and the "Missing PO or contact" label, signals shown as "not available" and never "no", a synthetic label on each note, the upper-bound label verbatim, no single gain number.
  - Evidence page: progression, worked capture with real counts (451 ÷ 676 = 66.7%), "not statistically reliable" read from `includes_zero`, small-sample rule, D-140 sentence, all three fairness tables, XGBoost comparison.
- **`score` interface:** matches spec section 5.
- **Precompute:** keeps the M4 structure (`load_inputs` / `build` / `write`), allow-lists and forbidden columns, fairness rule, share and model checks, metrics key check, pinned-notes check, reader check, N6 and pattern checks, notes SHA-256 in the manifest.
- **APPROVED records:** I found no contradiction with any record in scope, apart from the wording deviation in m-R3.

**2. Honesty**
- **No metric in the app:** no screen imports `sklearn.metrics`. The only sums are display totals.
- **Labels:** every evidence block is labelled "Validation on the training period". The test step reads "waiting for the Evaluator".
- **No test-set figure anywhere:** the D-137 queue shows scores only, with no outcomes. The notebook sections read only training-period folds.
- **Stage 2 caveats in view on the Stage 2 screen:** "not statistically reliable" (all three intervals include zero) and the wrong-way sentence (D-141) are shown. On the evidence page they are not in view (M1).

**3. Safety**
- **Customer data:** labels match `Customer \d{4}`. `name_customer` is never read: precompute reads only `doc_id` and `invoice_currency` from the raw CSV. There is no outcome, payment date, `set` or `disputed` column in any app file. `customer_key` is not in any rendered table, draft or log.
- **Notes:** read only through `check_notes_path` and the SHA-256 check. Raw notes are regenerated in memory only.
- **Models:** the ceiling is never loaded (the only references are display figures and a guard that stops on `disputed`).
- **Nothing sent:** there are no network, email or AWS calls in `app/` or `predict.py`.
- **Drafts and access:** drafts are refused on an open dispute before any other rule. The log has no text or names. The password is compared with `hmac.compare_digest`, with a 5-try lockout. `showErrorDetails = false`.

**4. Correctness hot spots**
- **Model B live features:** live features equal training features. The precompute match check passes (max difference 0.0 and 5.6e-17), and the fold-4 cut-off reproduces notebook 07's `high_cutoff` exactly. That is independent evidence that the reconstructed training path is the notebook's path.
- **D-102 actions:** first REVIEW group wins; a missing value or `ALL` gives "review / could not be checked"; values are looked up as strings; Stage 2 uses the scoring model's own table. The 2 unchecked Stage 1 invoices behave as specified.
- **Exposure and currency:** exposure is amount × probability, with CAD × 0.75 tagged and the rate shown. IBM-set amounts read "currency not stated" and are never added to Stage 1 totals (A-010).
- **Demo clock:** the floor (2020-02-27) is enforced both in the picker and in `set_stage1_date`. Dates are kept per session.

**6. Merge**
- Nothing found should block the merge to main. M1 is a wording fix of a few lines with a test. It should be done, or decided by the owner, before the demo (spec section 7).

## 5. Files
- Created: `reports/T-022_review.md` (this file). Nothing else in the repo was changed, and nothing was committed. My check scripts are in `/tmp/t022` (outside the repo).

# T-011 handoff: Stage 1 screens from fixtures (App Engineer)

**Date:** November 28, 2026 · **Branch:** `stage1-build` (not committed; the coordinator commits) · **Status of this work:** PROPOSED

## Files
| File | What |
|---|---|
| `app/streamlit_app.py` | Shell: password gate and lockout, sidebar (name, demo clock, Stage 2 date, status lines, drafts left, navigation), loads app data once (`st.cache_resource`), routes to screens |
| `app/state.py` | Session state: `APP_DATA_DIR` / `MODEL_DIR` settings, dates with lower limit, cut-offs with crossing block, capacity, draft count, wrong-password count |
| `app/screens/common.py` | Spec wording, app-data loading, the only call to `src.model.predict.score(...)`, bands, USD/CAD conversion, exposure, action label (reads `check` only), table in spec column order, summary |
| `app/screens/start_here.py` | 3.1 |
| `app/screens/dashboard.py` | 3.3 (summary, sliders, table, filters, capacity box, open a row) |
| `app/screens/invoice_detail.py` | 3.4, 3.5 on screen, 3.7 Draft button and panel |
| `app/screens/stage2_recheck.py`, `app/screens/model_evidence.py` | Stubs: "Coming next" |
| `app/screens/__init__.py` | Empty |
| `.streamlit/config.toml` | `client.showErrorDetails = false` (4.5), minimal toolbar, no usage stats |
| `tests/test_app.py` | A1, A3, A10, A11, A12, A18, A9 (button part), no `sklearn` in screens |
| `tests/app_fixtures/build_fixtures.py` | Writes a small fixture app-data folder (8 Stage 1 invoices, 2 Stage 2 rows, fairness, thresholds, manifest) to a pytest temp folder. Parquet is generated at test time; nothing binary is committed |
| `tests/app_fixtures/fake_predict.py` | Marked TEST DOUBLE for `src.model.predict.score`, injected into `sys.modules` by the tests only; fixed probabilities so hand sums can be checked |

No file outside the brief's list was touched.

## Spec items per screen
**Sidebar and shell (3, 3.2, 4.4, 4.5):** "Late Payment Risk"; Stage 1 date picker with `min_value` = `manifest.json` `first_replay_posting_date`, "+1 day", "+7 days", "Reset"; a move below the floor is blocked (`state.set_stage1_date`) with a warning; Stage 2 assessment date defaults to the earliest `stage2_date` in `stage2_rows.parquet` (caption "Stage 2 data not loaded yet" when the file is absent); "Scoring: live, in-app model", "Drafts: template", "Drafts left this session: N"; navigation with all five pages. Password from `APP_PASSWORD` (app refuses to open if unset); wrong password shows nothing; 5 wrong tries lock the session.

**Start here (3.1):** what is predicted, late definition ("more than 3 days after the due date", fixed), when predictions are made, Stage 1 vs Stage 2 ("the invoice set" / "the IBM set", different invoices), "an estimate, not a guarantee", the three actions with meanings, how to read the evidence, the three source tags, the masked-data line. Steps 1 to 3 have "Go" buttons; steps 4 and 5 are hidden until their screens are built (`BUILT` set in `start_here.py`).

**Dashboard (3.3, D-118):** probabilities from `score("stage1", rows)`, once per session (sliders never rescore, tested); invoices posted on or before the demo date. Summary: count and total value per band, total outstanding value, total "Estimated late-payment exposure", the exposure line verbatim, invoices needing follow-up; total value is never called "at risk". Rate line "CAD amounts converted at 0.75 USD per CAD". Medium and High sliders, defaults from `thresholds.json`, current and default values shown, "Reset to defaults", crossing blocked with a warning, "Likely late: N invoices, X% of total exposure", "Fairness checked at 20% flagged" only off default. Table columns in spec order, amount with "(CAD converted)" tag, "Exposure (amount × probability)", labels "Likely late" / "Watch" / "Likely on time", action, dispute status "not available"; sorted by band then exposure; filters by label and by action; click a row (or pick one) to open the detail. Capacity box "We can follow up on N invoices today", default 10, highlights the first N rows of the sorted table.

**Invoice detail (3.4, 3.5):** masked customer, invoice ID, amount in USD with tag and rate, posting and due dates with days until due / overdue, "Open; outcome not yet known", history group and earlier paid invoice count; probability, label, action with meaning (and the review reason), exposure, "Stage 1, logistic regression", assessed as of the posting date, scored-at time. Reasons from `score(...)` grouped under "Payment history" and "This invoice"; "No other factor raised this estimate" when fewer than 3 reasons. "No notes or dispute data for the invoice set". "Back to dashboard". Bands follow the session cut-offs, same as the dashboard.

**Action label (3.5):** high band: "chase", or "review: check before acting" when any group (business_code, hist_group) has `check == "REVIEW"`, with "this business unit is flagged far more often than it pays late" (or the history-group / country wording); a missing value or `ALL` shows "review" with "this group could not be checked for fairness"; lookups by `str(value)`; medium and low: "monitor". Stage 2 callers pass the scoring model's table (tested with fixture `model_a` / `model_b`).

**Draft panel (3.7, D-127):** button only for high-band "chase" invoices; calls `app.outreach.draft(invoice, drafts_used=...)` (the LLM Engineer's real module, T-012); "Template draft" in an editable box; "Draft only. Nothing is sent. A person approves every message."; "Dispute status not available for the invoice set; check before approving"; "Approve" and "Discard" both call `log_draft(...)`; each draft counts toward the cap of 5; at the cap the button is disabled with a message.

## Test output
```
$ python3 -m pytest -q tests/test_app.py
.................                                                        [100%]
17 passed in 5.36s
```
Extra manual check (not a committed test): AppTest on the real `app/data/` (written by T-010's precompute) with the real `src/model/predict.py` and `models/`: every page ran with no exception; first scoring of the whole replay set takes about 6 seconds once per session; at the floor date + 7 days the dashboard showed 1,042 invoices, 163 Likely late, "Likely late: 163 invoices, 64% of total exposure". These are display counts on open invoices, not metrics.

## Interface assumptions to reconcile with T-010
1. **`score` signature:** used as `score("stage1", rows)` with `rows` = the whole `stage1_rows.parquet` frame; expects `invoice_id`, `probability`, `reasons` (list of `{"group", "text", ...}`). Matches T-010's `src/model/predict.py` as of this run. The app does not call a separate `reasons(...)`: T-010's `reasons(bundle, rows)` needs a bundle, and the handover rule (4.2) keeps bundles out of the screens, so reasons come from `score`'s `reasons` column.
2. **`MODEL_DIR`:** the app does not pass a model path; it relies on `predict` reading `MODEL_DIR` from the environment (it does, `predict.model_dir()`). The app only sets the default if unset.
3. **Column names in `stage1_rows.parquet`:** the screens accept aliases (`common.STAGE1_ALIASES`): customer `customer_label`; posting date `posting_date` or `invoice_date`; currency `currency` (if absent, treated as USD); invoice count `hist_n_paid`. T-010 writes `customer_label`, `posting_date`, `currency`, `hist_n_paid`, so this already matches; the aliases can be trimmed once T-010 is final.
4. **`thresholds.json`:** reads `thresholds["stage1"]["medium"]`, `["high"]` and top-level `cad_to_usd` (default 0.75 if missing). Matches T-010.
5. **`manifest.json`:** reads `first_replay_posting_date` (ISO date). Matches T-010.
6. **`fairness.json`:** reads `fairness["stage1"]["groups"][col][str(value)]["check"]` for `business_code` and `hist_group`.
7. **Empty reasons:** T-010 returns an empty list when no term is positive; the screen shows "No other factor raised this estimate" whenever fewer than 3 reasons come back, and never adds a reason of its own.
8. **Stage 2 rows:** only `stage2_date` is read now (for the Stage 2 date default). If T-010 writes no `stage2_rows.parquet` yet, the sidebar says Stage 2 data is not loaded.

## Limits and open points
- Spec 4.10 says AppTest should use folders written by precompute's `build` and `write` with fixture bundles. This task used its own fixture folder and a test double because T-010 was not there when the work started. Switching `tests/test_app.py` to T-010's fixture builder is a small follow-up.
- Notes SHA-256 check at start-up (4.7) is a Stage 2 item and is not in this step.
- The Draft panel uses the extra `drafts_used` argument that T-012's `draft` takes (falls back to `draft(invoice)` if the signature changes). T-012 and the spec differ slightly: the spec says `draft` returns `None` only for an open dispute; T-012 also returns `None` for non-high, review or the cap. The screen only offers the button for high "chase" invoices under the cap, so both readings agree on screen.
- No screenshot: AppTest output above stands in for the per-screen evidence (agent spec section 6).
- Streamlit 1.67 is installed; `requirements.txt` lists `streamlit` without a pin (spec 4.1 asks for a pin). The dashboard uses `width="stretch"` and row selection, which need a recent Streamlit. Pinning is for the DevOps or ML owner of `requirements.txt`.

# T-036 Handoff: fixes for T-035 app findings (M-1, m-1, m-2, m-5)

Branch `ux-first-cut`. Changed: `app/screens/{invoices,stage2_recheck,today_run,trust_limits}.py`, `tests/test_app.py`. No model, metric, spec or decision changed.

| Finding | Fix | Where |
|---|---|---|
| M-1 | Second clause of the wrong-way sentence now follows the `b_vs_a` AUC interval of `reports/evaluation/metrics.json` when present, else validation. On the real files the test AUC interval excludes zero, so the detail shows the first clause alone (D-141 fallback). | `stage2_recheck.wrong_way_not_reliable`; `invoices.py` |
| m-1 | Counts unchanged. High-band card adds "Includes 70 due on receipt (shown as monitor)"; run log reads "N Likely late (incl. 70 due on receipt, shown as monitor)". Split beside D-138 (262 chase, 857 review, 70 monitor) is for the coordinator to record. | `today_run.py` |
| m-2 | Synthetic-notes caption now sits directly above the IBM test figures on Trust and limits. | `trust_limits.py` |
| m-5 | Run log appends "scores computed at HH:MM" from the cached scores (same time as the detail). | `today_run.py` |

Tests added: `test_t036_m1_*` (pure, and detail page with a test file), `test_t036_m5_*`, `test_t036_m2_*`.

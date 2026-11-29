# T-038 Recheck of T-036 and T-037 fixes

Branch `ux-first-cut` at `b3aaf3e`. Tests: `python3 -m pytest -q tests`: 281 passed, 4 warnings (known sklearn).

| ID | Status | Evidence |
|---|---|---|
| M-1 | Fixed | `wrong_way_not_reliable` reads `b_vs_a.auc` of `reports/evaluation/metrics.json`; on the real files includes_zero is false, so the function returns False and the detail shows only "Notes can move a single invoice's score the wrong way." Fallback to validation when no test file. Tests cover both paths and the rendered detail page. |
| M-2 | Fixed | All 6 IBM chart texts in `docs/img/business/charts.json` contain "synthetic" and "upper bound"; no "fair preview" anywhere. All 6 `ibm_*.png` regenerated; footnote seen on before/after and gains. `app/data/charts` is identical to `docs/img/business` (diff -rq clean). |
| m-1 | Fixed | Card caption "Includes 70 due on receipt (shown as monitor)" and the run-log line carry the note; counts unchanged. |
| m-2 | Fixed | `C.STAGE2_SYNTHETIC` caption now directly above the IBM test lines on Trust and limits. |
| m-3 | Fixed | Invoice-set fairness text now says Likely late invoices in marked groups go to review, never chased; every invoice still scored. |
| m-5 | Fixed | Run log appends "scores computed at HH:MM" from the cached scores, the same time as the detail. |

## New issues (none blocking)
- n-1 (nit): `test_t036_m2_synthetic_caption_above_test_figures_on_trust_page` locates the figure with `A and B or C`, where C is just "Ranking score" in the line; precedence makes it looser than intended. It still checks caption-before-figure order and the invoice-set absence, so it is meaningful.
- n-2 (note): `app/data/` is gitignored, so the refreshed `app/data/charts` is not in the branch; run `python3 -m app.precompute` after merge. Contents match locally.
- n-3 (note): D-146 owner wording "the app always routes them to review" (`model_evidence.py:126`, `trust_limits.py:50,58`) remains; it is owner-approved, left as is.
- No test weakened; T-036 and T-037 added tests only. Changes touch no model, metric, spec or decision file.

## Verdict
Ready to merge.

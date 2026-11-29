# T-029 handoff: business charts notebook (spec 11.6)

**Agent:** ML Engineer · **Date:** 2026-11-29 · **Branch:** `ux-first-cut` (nothing committed or pushed)

## Files
- New: `notebooks/build_business_charts.py` -> `notebooks/09_business_charts.ipynb` (executed, no errors), `docs/img/business/` (11 PNGs + `charts.json`), `tests/test_charts.py` (9 tests).
- Changed: `app/precompute.py` (added `check_charts`, `copy_charts`, called from `main`; copies to `app/data/charts/`; `app/data` is git-ignored, copy run once locally).
- Changed (needs a look): `tests/test_qa_t021.py`, one line. The real-app-files test did `iterdir()` and failed on the new `app/data/charts/` folder. It now scans `.parquet` and `.json` files recursively, so `charts.json` gets the same name/ID/outcome leak scan; PNGs are skipped.
- Not touched: models, notebooks 05 to 08, `src/model/predict.py`, `app/screens/`, specs, records.

## Method
Populations via `evaluate.build_populations`, scores via `evaluate.score_bundle`, cut-offs from `models/validation_metrics.json`. App models: Stage 1 logistic (invoice set), Model B (IBM set); Model A only in the before/after chart. No fitting. Drivers = saved logistic coefficient x standard deviation of each input column on the test invoices (one bar per input value; missing-value flags shown as "(not on record)"); plain names from `app/reason_words.yaml` plus a few hand-written ones. Colours copied from `app/screens/common.py`.

## Chart list (titles are built from the files)

### invoice_set
- `invoice_set_drivers.png`: The biggest push toward late payment is "Share of past invoices paid late"; the biggest push toward on time is "Payment terms code NAM4"
- `invoice_set_gains.png`: Working the riskiest 20% of invoices reaches 1,078 of the 1,690 late ones (64%)
- `invoice_set_confusion.png`: At the saved alert line the model flags 2,204 invoices and 1,020 of them are really late (46%); it catches 60% of all late invoices
- `invoice_set_calibration.png`: Estimated risk is close to the real late rate overall (12.7% estimated, 13.5% actual)
- `invoice_set_fairness.png`: 5 of 7 customer groups get too many false alarms and are always sent to a person for review

### ibm_set
- `ibm_set_drivers.png`: The biggest push toward late payment is "Typical days paid after the due date"; the biggest push toward on time is "No dispute reason in notes"
- `ibm_set_gains.png`: Working the riskiest 20% of invoices reaches 43 of the 115 late ones (37%)
- `ibm_set_confusion.png`: At the saved alert line the model flags 27 invoices and 21 of them are really late (78%); it catches 18% of all late invoices
- `ibm_set_calibration.png`: Estimated risk is close to the real late rate overall (37.4% estimated, 35.9% actual)
- `ibm_set_fairness.png`: No group is flagged unfairly often: all 6 groups pass the fairness check
- `ibm_before_after.png`: Adding notes lifts the ranking score from 0.75 to 0.79, and late invoices caught from 40 to 43 of 115

## Equality check: PASSED (50 figures, notebook stops otherwise)
Recomputed from saved models on the test sets and asserted equal to `reports/evaluation/metrics.json`: invoices and late counts, AUC, top-20% counts and capture, flagged and late-flagged at the saved cut-off, precision, recall, mean estimated and actual rate, the full risk-group table, the D-102 fairness tables and REVIEW lists, Model A and B AUC and late caught in top 20%. Bundle SHA-256 and cut-offs also match the metrics file. The Model B minus Model A interval (+3.7 points, +0.4 to +7.3; late caught +2.6 points, -2.9 to +8.7) is read from the file, not re-bootstrapped.

## Test output
`python3 -m pytest -q tests`: **232 passed, 4 warnings in 164.79s**.

## Notes for the owner and App Engineer
- `charts.json` shape: `{"invoice_set": [chart, ...], "ibm_set": [chart, ...]}`, chart = `file`, `title`, `how_to_read`, `business_meaning`. Spec 11.6 says `app/data/charts.json`; the brief says `app/data/charts/`, which I followed (copy holds `charts.json` + PNGs together).
- Titles are fixed text built from the files; the app must show them as is.
- Drivers chart: top bars are payment-terms codes and the late-share input; these are model weights, not causes (stated in the chart text).
- Calibration charts say "close overall"; both texts also name the widest group gap. Stage 1 under-estimates in the 10-20% group (13.5% vs 19.6%).
- IBM fairness: the history group has one member, so only the 5 countries are comparable (stated in the text). Title says "all 6 groups pass".
- Open: the Stage 2 alert line flags only 27 of 320 invoices (T-027 point 2); the confusion chart shows it as saved, unchanged.

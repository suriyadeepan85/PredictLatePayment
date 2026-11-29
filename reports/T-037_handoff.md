# T-037 handoff (ML Engineer)

Fixes review T-035 M-2 and m-3. No model, metric or threshold changed; all 50 figures still equal `reports/evaluation/metrics.json` (notebook 09 section 2 passed).

## Changed
- `notebooks/build_business_charts.py`:
  - M-2: new `SYN_NOTE` = "Synthetic notes, anchored to real dispute events; the gain from notes is an upper bound". `add()` appends it to `business_meaning` of every IBM-set chart (drivers, gains, confusion, calibration, fairness, before/after). `save()` prints it as a small grey footnote on every `ibm_*.png` (before/after lower, below its statement).
  - M-2: IBM gains text no longer says "a fair preview of what to expect"; it now says the notes are synthetic and the result is a best case, not a forecast. Invoice-set gains text is unchanged (real data).
  - m-3: invoice-set fairness text now says every invoice is still scored, and that Likely late invoices in the marked groups are always sent to a person to review, never chased (D-102).
- `tests/test_charts.py`: new tests that every IBM chart text contains "synthetic" and "upper bound" (and not "fair preview"), and that the old "always routes them" wording is gone.
- Regenerated: notebook 09 (executed), `docs/img/business/` (charts.json, 6 IBM PNGs), `app/data/charts/` (copied from `python3 -m app.precompute --out /tmp/pc_t037`; only that folder).

## Test
`python3 -m pytest -q tests/test_charts.py tests/test_qa_t032.py`: 37 passed in 64.13s

## Notes
- Only the IBM PNGs and charts.json changed in the chart folders; invoice-set PNGs are unchanged in git.
- Did not run the full suite or touch app screens/tests/test_app.py. Nothing committed.

# T-034 handoff: IBM fairness chart title (QA T-032 m3)

Changed: `notebooks/build_business_charts.py` (fairness title no longer counts a single payment-history group as passing), notebook 09 regenerated and re-run, `docs/img/business/`, `app/data/charts/` (only `charts/` copied from `python3 -m app.precompute --out /tmp/pc_t034`).

New ibm_set_fairness title: All 5 countries pass the fairness check; payment history could not be compared (every test invoice has enough history)

Only this title and the ibm_set_fairness chart changed. `tests/test_charts.py`: see result below.

## Test result: 9 passed
`tests/test_charts.py::test_title_numbers_match_metrics` updated with the owner's approval (coordinator, T-034 scope). When no group needs review and the metrics file has a single payment-history group, it asserts "All {n_countries} countries pass", with n_countries = group count minus the history group. Every other assertion is unchanged. `python3 -m pytest -q tests/test_charts.py`: 9 passed.

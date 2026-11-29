# T-033 handoff: fixes for QA T-032 app findings (App Engineer)

| Finding | Fix | Where |
|---|---|---|
| M1 old names and record IDs outside the expander | "Stage 2" caption now "10-day check figures use synthetic notes ..."; fairness line "Accepted with a condition: N invoice-day check groups fail our fairness rule ..."; "(D-102)" replaced by "our fairness rule" on Trust and limits and Invoices; "Model A/B" in the "In practice" line and the validation-line note now read "history only" / "history plus notes (today's score)". Old names stay inside the expander. | `app/screens/common.py` (STAGE2_SYNTHETIC), `model_evidence.py` (D146_LINE, D145_NOTE, practical_line), `trust_limits.py`, `invoices.py` |
| m1 "real Disputed flag" | Ceiling line says "the evaluation-only reference model". The IBM population line from the Evaluator file also carried "102 disputed"; the count is stripped (`_no_flag_count`). | `model_evidence.py` |
| m2 "not yet evaluated" | When the Evaluator file is ready, the validation integrity tables show its status (`verdict.test_set_use`, plus the done line). | `model_evidence.py` (`evaluator_test_status`, `integrity_rows`) |
| xfail markers | Removed for M1 and m1; nothing else changed in `tests/test_qa_t032.py`. | |
| Test expectations | `tests/test_app.py` strings updated to the new wording. | |

Open points for the owner
- `specs/app.md:96` and `docs/data_contract.md:112` quote the old Stage 2 caption verbatim. Not edited (needs owner approval); the spec text should be updated.
- `test_chart_figures_equal_metrics_json_full` fails: it expects "all 6 groups pass" in the IBM fairness chart title, but `app/data/charts` now holds the ML Engineer's m3 title ("All 5 countries pass ..."). Not an app change; the test line (not an xfail marker) is outside my allowed edits.

Pytest: 274 passed, 1 failed (the test above), 4 warnings.

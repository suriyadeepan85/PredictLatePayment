# T-024 handoff: T-022 precompute minors (m-R1, m-R2)

**Agent:** ML Engineer · **Branch:** `stage2-build` (nothing committed) · **Status:** PROPOSED, the fixture issue raised as a blocker was resolved within scope (section "Fixture fix"); nothing open for the owner

## Changed
- `app/precompute.py`
  - m-R1: new `check_cutoffs_match(key, high, metrics)`. It raises `PrecomputeError` when `abs(recomputed high - metrics[key].high_cutoff) > MATCH_TOL (1e-6)`. It is called for `stage1` in `build` and for `model_a` and `model_b` in `_build_stage2`. It does nothing when metrics.json is absent or lacks the key. The report field `high_matches_validation_metrics` is kept.
  - m-R2: comments and docstrings now say "salted hash used as a join key; not secret, because the salt and the IBM customer numbers are public in this repo; never shown on screen".
- `src/model/predict.py`: m-R2, comments and docstrings only (module docstring, `customer_key`). The key's values are unchanged.
- `tests/test_precompute.py`: `_metrics_with_cutoff` helper; the default `_build` metrics now agree with the fixture cut-off (0.792); 4 new tests (stage 1 mismatch stops the build, the 1e-6 tolerance edge, a unit test for model_a and model_b, the `customer_key` wording).

## Fixture fix (coordinator approved, within T-024 scope)
The strict check exposed that `fixture_metrics()` carried `high_cutoff` 0.3 for every stage, while the fixture scores give 0.792, 0.74 and 0.784.
- `tests/fixtures/stage1.py`: `fixture_metrics(stage2_scores=None)` now computes `high_cutoff` with `PC.cutoffs` (the D-105 rule). Stage 1 comes from `FIXTURE_SCORES`. `model_a` and `model_b` come from `stage2_scores` when given. Nothing is hard-coded.
- `tests/fixtures/stage2.py`: `build_stage2_fixture` passes `STAGE2_SCORES`.

## Pytest
`python3 -m pytest -q tests/test_precompute.py tests/test_stage2_scoring.py tests/test_predict.py`: 79 passed, 2 warnings.

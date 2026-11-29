# T-026 handoff: colour pass

Status: done, awaiting owner review. Branch `colour-pass`. Not committed or pushed.

## Changed
- `.streamlit/config.toml`: `[theme]` light base, primary #2563EB, sans serif; `showErrorDetails = false` kept.
- `app/screens/common.py`: one colour map (`COLOURS`, `BAND_COLOURS`) and helpers `cell_style`, `style_labels_actions`, `coloured`, `band_card_css`. No other file holds a colour for labels or actions.
- `app/screens/dashboard.py`: the three band cards sit in keyed containers with a coloured left border; Label and Action columns coloured via a Styler chained after the existing capacity highlight.
- `app/screens/invoice_detail.py`: Label and Action coloured text in the Assessment list.
- `app/screens/stage2_recheck.py`: Label and Action rows of the side-by-side coloured via Styler; the action in the per-model action line coloured.

## Not changed
No wording, number or logic. Label and action text stays visible everywhere. The Stage 2 queue has no Label or Action column, so it is unstyled. Tests unchanged.

## Result
`python3 -m pytest -q tests/test_app.py`: 41 passed in 15.65s

## Fix round 1
- test_qa_a18_first_three_sorted_rows_highlighted_on_screen failed: it reads every `_rowN_colM` in the dashboard Styler CSS and expects only rows 0 to 2. Any per-value text colour in the dashboard table lights other rows, so the dashboard table is no longer coloured (capacity highlight only). Streamlit tables have no per-value colour option outside a Styler.
- test_qa_real_dashboard_and_detail_agree_and_totals_equal_hand_sums failed: it parses `Label: **x**` and `Action: **x**` from the detail markdown. Bullets restored to plain; a separate coloured label and action line now sits under the Assessment heading.
- Full suite: 204 passed, 1 xfailed.

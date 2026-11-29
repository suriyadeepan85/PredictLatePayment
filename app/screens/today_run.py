"""Today's run: the dashboard (specs/app.md 3.3, 11.2 and 11.3; D-118, D-138).

"Run today's batch" scores the locked dataset live through ``score(...)`` and adds a run-log
line. Before it, the invoices read "Not scored yet". Scores are kept for the session; the
sliders change bands, never a probability.
"""
from __future__ import annotations

import datetime as dt

import streamlit as st

from app import state as S
from app.screens import common as C

CROSSING_MSG = "The High cut-off must stay above the Medium cut-off; that move was blocked."
RUN_MODEL = {"invoice_set": C.MODEL_NAMES["stage1"], "ibm_set": C.MODEL_NAMES["model_b"]}


def _on_slider():
    ss = st.session_state
    if not S.set_cutoffs(ss, ss["sl_medium"], ss["sl_high"]):
        ss["sl_medium"], ss["sl_high"] = ss["cutoffs"]["medium"], ss["cutoffs"]["high"]
        ss["cutoff_msg"] = CROSSING_MSG


def _reset_cutoffs():
    ss = st.session_state
    S.reset_cutoffs(ss)
    ss["sl_medium"], ss["sl_high"] = ss["cutoffs"]["medium"], ss["cutoffs"]["high"]


def run_line(when: str, model: str, scored: int, likely_late: int, due_on_receipt: int = 0,
             scored_at: str = "") -> str:
    out = f"{when} · {model} · {scored:,} invoices scored · {likely_late:,} Likely late"
    if due_on_receipt:
        out += f" (incl. {due_on_receipt:,} due on receipt, shown as monitor)"
    if scored_at:
        out += f" · scores computed at {scored_at[-5:]}"
    return out


def run_batch(ss, data: dict) -> None:
    """Score the batch for the locked dataset and add the run-log line (11.2)."""
    ds = ss["dataset"]
    if ds == "ibm_set":
        sc = C.session_ibm_scores(ss, data)
        model = RUN_MODEL[ds] if sc.get("b") else C.MODEL_NAMES["model_a"]
    else:
        sc = C.session_scores(ss, data)
        model = RUN_MODEL[ds]
    df = C.current_table(ss, data)
    high = df["band"] == "high"
    S.add_run_line(ss, {"time": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "model": model,
                        "scored": int(len(df)), "likely_late": int(high.sum()),
                        "due_on_receipt": int((high & df["due_on_receipt"]).sum()),
                        "scored_at": str(sc.get("scored_at") or "")})


def _run(data: dict):
    run_batch(st.session_state, data)


def waiting_count(data: dict, ds: str) -> int:
    return int(len(data["stage1_view"])) if ds == "invoice_set" else int(len(C.ibm_rows(data)))


def _cards(df, ds: str, rate: float) -> None:
    value_col = "amount_usd" if ds == "invoice_set" else "amount_value"
    unit = "USD" if ds == "invoice_set" else C.CURRENCY_NOT_STATED
    suffix = "USD" if ds == "invoice_set" else f"({C.CURRENCY_NOT_STATED})"
    s = C.summary(df, value_col)
    st.markdown(C.band_card_css(), unsafe_allow_html=True)
    n_dor_high = int(((df["band"] == "high") & df["due_on_receipt"]).sum())
    cols = st.columns(3)
    for col, band in zip(cols, ("high", "medium", "low")):
        exp = float(df.loc[df["band"] == band, "exposure"].sum())
        with col.container(key=f"band_{band}"):
            st.metric(f"{C.LABELS[band]}: invoices", s[band]["count"])
            st.caption(f"Total invoice value: {C.money(s[band]['value'])} {suffix}")
            st.caption(f"Exposure: {C.money(exp)} {suffix}")
            if band == "high" and n_dor_high:
                st.caption(f"Includes {n_dor_high:,} due on receipt (shown as monitor).")
    cols = st.columns(3)
    cols[0].metric(f"Total outstanding invoice value ({unit})", C.money(s["total_value"]))
    cols[1].metric(f"Estimated late-payment exposure ({unit})", C.money(s["total_exposure"]),
                   help=C.EXPOSURE_HELP)
    cols[2].metric("Invoices needing follow-up (Likely late)", s["follow_up"])
    if ds == "invoice_set":
        st.caption(C.EXPOSURE_LINE)
        st.caption(f"Amounts in USD. CAD amounts converted at {rate} USD per CAD and tagged "
                   f"\"{C.TAG_CAD}\".")
    else:
        st.caption(f"Exposure = amount × probability of late payment; an expected amount, not a "
                   f"loss. Amounts: {C.CURRENCY_NOT_STATED}; the IBM set gives no currency.")
    n_dor = int(df["due_on_receipt"].sum())
    if n_dor:
        st.caption(f"{n_dor:,} invoices are \"{C.DUE_ON_RECEIPT}\": counted in their band above, "
                   "with the action monitor and no reminder.")
    return s


def _sliders(ds: str) -> None:
    ss = st.session_state
    ss.setdefault("sl_medium", ss["cutoffs"]["medium"])
    ss.setdefault("sl_high", ss["cutoffs"]["high"])
    st.subheader("Risk cut-offs")
    if ds == "ibm_set":
        st.caption("The cut-offs set the bands of today's score (history plus notes). The "
                   "invoice-day score keeps its saved cut-offs.")
    c1, c2 = st.columns(2)
    c1.slider("Medium cut-off (Watch from)", 0.0, 1.0, step=0.001, format="%.3f",
              key="sl_medium", on_change=_on_slider,
              help="Invoices with a chance at or above this are labelled Watch.")
    c2.slider("High cut-off (Likely late from)", 0.0, 1.0, step=0.001, format="%.3f",
              key="sl_high", on_change=_on_slider,
              help="Invoices with a chance at or above this are labelled Likely late.")
    if ss.pop("cutoff_msg", None):
        st.warning(CROSSING_MSG)
    cut, d = ss["cutoffs"], ss["cutoff_defaults"]
    st.write(f"Current: Watch from {cut['medium']:.3f}, Likely late from {cut['high']:.3f} "
             f"(defaults {d['medium']:.3f} and {d['high']:.3f}). Changing a cut-off never "
             f"changes a probability.")
    st.button("Reset to defaults", key="cut_reset", on_click=_reset_cutoffs)


def render(data: dict, ds: str) -> None:
    ss = st.session_state
    st.header("Today's run")
    st.info(C.REPLAY_BANNER[ds])
    st.write(C.STORY)
    st.markdown(C.timeline_md(ds))
    st.caption(f"Today: {ss['today']:%A, %B %d, %Y}")

    n = waiting_count(data, ds)
    if not S.has_run(ss):
        st.metric("Invoices in tonight's batch", f"{n:,}")
        st.markdown(f"**{C.NOT_SCORED}.** Press the button to score them now with the "
                    f"{RUN_MODEL[ds].split(' (')[0].lower()}.")
        st.button(C.RUN_BUTTON, key="run_btn", type="primary", on_click=_run, args=(data,))
        return

    st.button(C.RUN_BUTTON, key="run_btn", disabled=True,
              help="Today's batch is scored; the scores are kept for this session.")
    st.subheader("Run log")
    for line in ss["run_log"]:
        st.markdown(f"- {run_line(line['time'], line['model'], line['scored'], line['likely_late'], line.get('due_on_receipt', 0), line.get('scored_at', ''))}")
    if ds == "ibm_set":
        sc = C.session_ibm_scores(ss, data)
        st.caption("The invoice-day score (history only) of each invoice is shown as an earlier "
                   "result, scored on its invoice day.")
        if sc.get("notes_error"):
            st.warning(f"History plus notes cannot be scored: {sc['notes_error']}.")

    df = C.current_table(ss, data)
    st.subheader("Summary")
    s = _cards(df, ds, data["cad_to_usd"])

    if ds == "ibm_set":
        st.subheader("What the 10-day check changed")
        st.caption(C.STAGE2_SYNTHETIC)
        moves = C.move_counts(df)
        cols = st.columns(3)
        for col, m in zip(cols, C.MOVES):
            col.metric(m, moves[m], help="Band on the invoice day (history only) against today's "
                       "band (history plus notes), for the same invoice.")
        st.dataframe(C.before_after_counts(df), hide_index=True, width="stretch")
    else:
        st.subheader("What a 10-day check would change")
        C.na_box(C.NA_REASONS["no_notes"])

    _sliders(ds)
    st.markdown(f"**{C.high_band_line(s)}**")
    if not S.cutoffs_at_default(ss):
        st.caption(C.FAIRNESS_CAPTION)
    st.button("See the invoices", key="run_to_invoices", on_click=lambda: ss.__setitem__("page", "Invoices"))

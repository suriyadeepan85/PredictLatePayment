"""Risk dashboard, Stage 1 (specs/app.md 3.3; D-118; business req. 5)."""
from __future__ import annotations

import streamlit as st

from app import state as S
from app.screens import common as C

CROSSING_MSG = "The High cut-off must stay above the Medium cut-off; that move was blocked."


def _on_slider():
    ss = st.session_state
    if not S.set_cutoffs(ss, ss["sl_medium"], ss["sl_high"]):
        ss["sl_medium"], ss["sl_high"] = ss["cutoffs"]["medium"], ss["cutoffs"]["high"]
        ss["cutoff_msg"] = CROSSING_MSG


def _reset_cutoffs():
    ss = st.session_state
    S.reset_cutoffs(ss)
    ss["sl_medium"], ss["sl_high"] = ss["cutoffs"]["medium"], ss["cutoffs"]["high"]


def _open(invoice_id: str):
    st.session_state["selected_invoice"] = invoice_id
    st.session_state["page"] = "Invoice detail"


def render(data: dict) -> None:
    ss = st.session_state
    st.header("Risk dashboard")
    st.caption(f"Stage 1, {C.SET1} · {C.TAG_ACTUAL} · invoices posted on or before "
               f"{ss['stage1_date']:%b %d, %Y} · customers masked")

    ss.setdefault("sl_medium", ss["cutoffs"]["medium"])
    ss.setdefault("sl_high", ss["cutoffs"]["high"])
    df = C.current_stage1_table(ss, data)
    s = C.summary(df)
    rate = data["cad_to_usd"]

    # Summary (business req. 5A)
    st.subheader("Summary")
    st.markdown(C.band_card_css(), unsafe_allow_html=True)
    cols = st.columns(3)
    for col, band in zip(cols, ("high", "medium", "low")):
        with col.container(key=f"band_{band}"):
            st.metric(f"{C.LABELS[band]}: invoices", s[band]["count"])
            st.caption(f"Total invoice value: {C.money(s[band]['value'])} USD")
    cols = st.columns(3)
    cols[0].metric("Total outstanding invoice value (USD)", C.money(s["total_value"]))
    cols[1].metric("Estimated late-payment exposure (USD)", C.money(s["total_exposure"]))
    cols[2].metric("Invoices needing follow-up (Likely late)", s["follow_up"])
    st.caption(C.EXPOSURE_LINE)
    st.caption(f"Amounts in USD. CAD amounts converted at {rate} USD per CAD and tagged "
               f"\"{C.TAG_CAD}\".")

    # Cut-offs (business req. 5B)
    st.subheader("Risk cut-offs")
    c1, c2 = st.columns(2)
    c1.slider("Medium cut-off (Watch from)", 0.0, 1.0, step=0.001, format="%.3f",
              key="sl_medium", on_change=_on_slider)
    c2.slider("High cut-off (Likely late from)", 0.0, 1.0, step=0.001, format="%.3f",
              key="sl_high", on_change=_on_slider)
    if ss.pop("cutoff_msg", None):
        st.warning(CROSSING_MSG)
    cut = ss["cutoffs"]
    d = ss["cutoff_defaults"]
    st.write(f"Current: Watch from {cut['medium']:.3f}, Likely late from {cut['high']:.3f} "
             f"(defaults {d['medium']:.3f} and {d['high']:.3f}). Changing a cut-off never "
             f"changes a probability.")
    st.button("Reset to defaults", key="cut_reset", on_click=_reset_cutoffs)
    st.markdown(f"**{C.high_band_line(s)}**")
    if not S.cutoffs_at_default(ss):
        st.caption(C.FAIRNESS_CAPTION)

    # Capacity box (business req. 5D; drop 1)
    st.subheader("Invoices")
    cap = st.number_input("We can follow up on N invoices today", min_value=0, step=1,
                          key="capacity")
    f1, f2 = st.columns(2)
    labels = f1.multiselect("Filter by label", list(C.LABELS.values()), key="flt_label")
    actions = f2.multiselect("Filter by action", [C.ACTION_CHASE, C.ACTION_REVIEW, C.ACTION_MONITOR],
                             key="flt_action")
    mask = C.capacity_mask(len(df), cap)
    df = df.assign(_today=mask)
    if labels:
        df = df[df["label"].isin(labels)]
    if actions:
        df = df[df["action"].isin(actions)]
    df = df.reset_index(drop=True)
    table = C.display_table(df)
    if cap:
        st.caption(f"Highlighted: the first {int(cap)} invoices in priority order (band, then exposure).")
    highlight = df["_today"].tolist()
    styled = table.style.apply(
        lambda row: ["background-color: #fff3cd" if highlight[row.name] else "" for _ in row], axis=1)
    event = st.dataframe(styled, hide_index=True, width="stretch", key="dash_table",
                         on_select="rerun", selection_mode="single-row")
    st.caption("Sorted by band (Likely late first), then exposure. Actions: "
               + "; ".join(f"{a}: {m}" for a, m in C.MEANINGS.items()) + ".")

    # Open a row (click, or pick)
    rows = getattr(getattr(event, "selection", None), "rows", None) or []
    if rows and len(df):
        st.button(f"Open invoice {df.loc[rows[0], 'invoice_id']}", key="open_clicked",
                  on_click=_open, args=(df.loc[rows[0], "invoice_id"],))
    if len(df):
        st.selectbox("Open an invoice", df["invoice_id"].tolist(), key="dash_pick")
        st.button("Open invoice detail", key="dash_open",
                  on_click=lambda: _open(st.session_state["dash_pick"]))
    else:
        st.info("No invoices match for this demo date and filter.")

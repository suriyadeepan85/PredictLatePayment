"""Invoices: one table with every scored invoice, and the detail below it (specs/app.md 3.4 to
3.7, 11.2 and 11.4; D-102, D-117, D-127, D-141).

Clicking a row (or picking an invoice) opens its detail on the same page. Scores, reasons,
signals and notes come only from today's run, i.e. from ``score(...)``; drafts only from
``draft(...)``. Replay dates are a display shift; the real dates sit only in the collapsed
"Original dates (for reviewers)" section.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app import state as S
from app.screens import common as C
from app.screens import invoice_detail as D
from app.screens import model_evidence as ME
from app.screens import stage2_recheck as R

COL_A = "Invoice-day check (history only)"
COL_B = "10-day check today (history plus notes)"
WHY_HEADING = "Why this invoice"
WHY_CAPTION = ("Each bar is one reason that raised this invoice's estimate; a longer bar pushed "
               "it up more. These are the model's own weights for this invoice, not causes.")
REASON_COLOUR = C.BAND_COLOURS["high"]
IBM_STATUS = "10-day check due; unpaid ten days before its due date"


def _go_run():
    st.session_state["page"] = "Today's run"


def _pick():
    ss = st.session_state
    ss["selected_invoice"] = ss["inv_pick"]


def why_chart(reasons: list | None) -> None:
    """Horizontal bar chart of the score's reasons (display of model output, not a metric)."""
    frame = C.reasons_frame(reasons)
    if frame.empty:
        return
    try:
        import altair as alt
        chart = alt.Chart(frame).mark_bar(color=REASON_COLOUR, cornerRadiusEnd=4).encode(
            x=alt.X("Push:Q", title="Push toward late payment (model weight)",
                    axis=alt.Axis(grid=True, gridOpacity=0.3, tickCount=5)),
            y=alt.Y("Reason:N", sort=None, title=None,
                    scale=alt.Scale(paddingInner=0.35),
                    axis=alt.Axis(labelLimit=420, labelOverlap=False, labelFontSize=12)),
            tooltip=[alt.Tooltip("Reason:N"), alt.Tooltip("Group:N", title="About"),
                     alt.Tooltip("Push:Q", format=".2f", title="Push")],
        ).properties(height=alt.Step(30))
        st.altair_chart(chart, width="stretch")
    except Exception:          # the reason lists below carry the same reasons in words
        pass


def _reason_lists(reasons: list | None, groups=("Payment history", "This invoice")) -> None:
    g = C.reasons_by_group(reasons)
    for name in groups:
        if g.get(name):
            st.markdown(f"**{name}**")
            st.markdown("\n".join(f"- {t}" for t in g[name]))
    texts = [r.get("text", "") for r in reasons or []]
    if len(texts) < 3 and C.NO_OTHER_FACTOR not in texts:
        st.caption(C.NO_OTHER_FACTOR)


def _assessment_lines(row, unit: str, view: str = C.DEFAULT_VIEW) -> str:
    return (f"- Estimated chance of late payment: **{row['chance']}** (an estimate, not a guarantee)\n"
            f"- Label: **{C.label_word(row['label'], view, detail=True)}**\n"
            f"- Action: **{C.action_word(row['action'], view)}**: {row['action_meaning']}"
            + (f" ({row['action_reason']})" if row["action_reason"] else "") + "\n"
            f"- Exposure (amount × probability): {C.money(row['exposure'])} {unit}")


# ---------------------------------------------------------------- invoice set detail

def _model_context(data: dict, ds: str) -> None:
    """IT View: model name, bundle SHA-256 prefix and cut-offs in use (12.1)."""
    if C.view_of(st.session_state) != C.IT_VIEW:
        return
    with st.expander(C.TECH_DETAILS, expanded=False):
        st.markdown("**Model and checkpoint**")
        st.markdown("\n".join(f"- {x}" for x in C.model_context(data, ds, st.session_state["cutoffs"])))


def _detail_invoice_set(row, data: dict) -> None:
    ss = st.session_state
    view = C.view_of(ss)
    sc = C.session_scores(ss, data)
    st.subheader(f"{row['customer']}, invoice {row['invoice_id']}")
    st.caption(f"{C.CHECK_NAMES['invoice_set']}, {C.SET1} · {C.TAG_ACTUAL}")
    amount = C.amount_text(row["amount_usd"], row["cad_converted"]) + " USD"
    st.markdown(
        f"- Customer: **{row['customer']}**\n"
        f"- Invoice ID: {row['invoice_id']}\n"
        f"- Amount: {amount}\n"
        f"- Posting date: {row['shown_posting']:%b %d, %Y} (today) · Due date: "
        f"{row['shown_due']:%b %d, %Y} ({row['due_text']})\n"
        f"- Status: Open; outcome not yet known · Dispute status: {row['dispute']}\n"
        f"- Payment history: {C.history_words(row['hist_group'])}, {int(row['invoice_count'])} "
        f"earlier paid invoices · Business unit {row['business_code']}")
    if row["cad_converted"]:
        st.caption(f"{C.TAG_CAD} at {data['cad_to_usd']} USD per CAD.")

    st.markdown("**Assessment**")
    st.markdown(C.chip_html(row['label'], row['action'], view), unsafe_allow_html=True)
    st.markdown(_assessment_lines(row, "USD", view) + "\n"
                f"- Model: {C.MODEL_NAMES['stage1']}\n"
                f"- Assessed as of the posting date; scored in today's run ({sc['scored_at']})")
    if not S.cutoffs_at_default(ss):
        st.caption(C.FAIRNESS_CAPTION)
    _model_context(data, "invoice_set")

    reasons = sc["reasons"].get(row["invoice_id"]) or []
    st.markdown(f"**{WHY_HEADING}**")
    st.caption(WHY_CAPTION)
    why_chart(reasons)
    _reason_lists(reasons)

    C.na_box("No notes or dispute data for the invoice set. " + C.NA_REASONS["no_notes"],
             "Notes and the 10-day check")

    facts = D.ai_facts(row, reasons, None, "invoice_set")
    D.call_brief_panel(row, facts)
    D.draft_panel(row, facts)
    D.followup_panel(row)
    with st.expander(C.ORIGINAL_DATES, expanded=False):
        st.markdown(f"- Real posting date: {row['posting_date']:%b %d, %Y}\n"
                    f"- Real due date: {row['due_date']:%b %d, %Y}\n"
                    f"- Shown {int(row['shift_days']):,} days later in this demo; the payment "
                    "terms are unchanged.")


# ---------------------------------------------------------------- IBM set detail

def ibm_compare(row, a: dict, b_available: bool, view: str = C.DEFAULT_VIEW) -> pd.DataFrame:
    """Invoice-day score against today's score for the same invoice (no real dates)."""
    def col(x, when):
        if x is None:
            return [C.DISPUTE_NA] * 4 + [when]
        return [x["chance"], C.label_word(x["label"], view, detail=True),
                C.action_word(x["action"], view), C.amount_not_stated(x["exposure"]), when]
    b = ({"chance": row["chance"], "label": row["label"], "action": row["action"],
          "exposure": row["exposure"]} if b_available else None)
    a = {**a, "chance": C.chance_text(a["probability"])}
    return pd.DataFrame({
        "": ["Chance of late payment", "Label", "Action", "Exposure (amount × probability)",
             "Assessed"],
        COL_A: col(a, f"scored on its invoice day, {int(row['days_ago'])} days ago"),
        COL_B: col(b, "today, with the notes logged up to today"),
    })


def _detail_ibm(row, data: dict) -> None:
    ss = st.session_state
    view = C.view_of(ss)
    sc = C.session_ibm_scores(ss, data)
    inv = str(row["invoice_id"])
    bs = (sc.get("b") or {}).get(inv)
    st.subheader(f"{row['customer']}, invoice {inv}")
    st.caption(f"{C.CHECK_NAMES['ibm_set']}, {C.SET2} · {C.TAG_ACTUAL}; notes {C.TAG_SYNTHETIC.lower()}")
    st.markdown(
        f"- Customer: **{row['customer']}**\n"
        f"- Invoice ID: {inv}\n"
        f"- Amount: {C.amount_not_stated(row['amount_value'])}\n"
        f"- Invoice date: {row['shown_invoice']:%b %d, %Y} · 10-day check: today "
        f"({row['shown_check']:%b %d, %Y}) · Due date: {row['shown_due']:%b %d, %Y} "
        f"({row['due_text']})\n"
        f"- Status: {IBM_STATUS}; outcome not shown\n"
        f"- Payment history: {C.history_words(row['hist_group'])} · Country {row['country_code']}")

    a = R.assessment("model_a", sc["a"][inv]["probability"], row, data["thresholds"], data["fairness"])
    st.markdown("**Assessment**")
    st.caption(C.STAGE2_SYNTHETIC)
    sbs = C.style_labels_actions(ibm_compare(row, a, bs is not None, view).style,
                                 subset=pd.IndexSlice[[1, 2], [COL_A, COL_B]])
    st.dataframe(sbs, hide_index=True, width="stretch")
    st.markdown(C.chip_html(row['label'], row['action'], view), unsafe_allow_html=True)
    st.markdown(_assessment_lines(row, f"({C.CURRENCY_NOT_STATED})", view) + "\n"
                f"- Model: {C.MODEL_NAMES['model_b'] if bs else C.MODEL_NAMES['model_a']}")
    st.caption(f"The invoice-day score uses its saved cut-offs; today's score uses the cut-offs "
               f"on Today's run. Actions follow our fairness rule with each score's own fairness table, "
               f"checked at 20% flagged. Exposure: {C.CURRENCY_NOT_STATED}.")
    _model_context(data, "ibm_set")
    st.write(R.SAME_INVOICE)
    st.warning(R.wrong_way_sentence(
        R.wrong_way_not_reliable(ME.load_json(ME.evaluation_path()), ME.load_metrics())))
    if bs is None:
        st.warning(f"History plus notes cannot be scored: {sc.get('notes_error') or 'not available'}.")

    reasons = (bs or sc["a"][inv])["reasons"]
    st.markdown(f"**{WHY_HEADING}**")
    st.caption(WHY_CAPTION)
    why_chart(reasons)
    _reason_lists(reasons, ("Payment history", "This invoice", "Notes"))

    signals = bs["signals"] if bs else None
    st.markdown("**What changed**")
    if bs is None:
        st.write("Not available: History plus notes was not scored.")
    else:
        st.markdown(f"**{R.YES_HEADING}**")
        yes = R.yes_signals(signals)
        st.markdown("\n".join(f"- {n}: yes" for n in yes) if yes else R.NO_YES_SIGNAL)
        st.markdown(f"**{R.MOVED_HEADING}**")
        st.caption(R.MOVED_CAPTION)
        moved = R.moved_score(bs["reasons"])
        if moved:
            st.markdown("\n".join(f"- {t}" for t in moved))

    st.markdown("**Signals from the notes**")
    st.caption("Display only: the model input is unchanged. \"not available\" means there was "
               "no note to read, never \"no\". Read by a rules-based reader, which can misread a "
               "routine note.")
    st.dataframe(R.signals_table(signals), hide_index=True, width="stretch")
    with st.expander("Other readings from the notes"):
        st.dataframe(R.other_signals_table(signals), hide_index=True, width="stretch")

    st.markdown("**Notes timeline**")
    st.caption(f"Masked notes logged up to the 10-day check ({C.TAG_SYNTHETIC}); dates moved with "
               "the invoice.")
    if bs is None:
        st.write("Not available: History plus notes was not scored.")
    else:
        mine, account = R.ordered_notes(C.shift_notes(bs["notes"], int(row["shift_days"])))
        if not mine and not account:
            st.write("No notes for this invoice or its account up to the 10-day check.")
        st.markdown(f"**This invoice** ({len(mine)})")
        if not mine:
            st.caption("No note on this invoice.")
        for n in mine:
            body, label = R.note_lines(n)
            st.markdown(body)
            st.caption(label)
        with st.expander(f"Account notes ({len(account)})", expanded=False):
            for n in account:
                body, label = R.note_lines(n)
                st.markdown(body)
                st.caption(label)

    b_for_draft = ({"band": row["band"], "label": row["label"], "action": row["action"]}
                   if bs else None)
    facts = D.ai_facts(row, reasons, signals, "ibm_set")
    D.call_brief_panel(row, facts)
    R._draft_panel(row, b_for_draft, signals, facts)
    D.followup_panel(row)
    with st.expander(C.ORIGINAL_DATES, expanded=False):
        st.markdown(f"- Real invoice date: {row['invoice_date']:%b %d, %Y}\n"
                    f"- Real 10-day check date: {row['stage2_date']:%b %d, %Y}\n"
                    f"- Real due date: {row['due_date']:%b %d, %Y}\n"
                    f"- Shown {int(row['shift_days']):,} days later in this demo; the notes the "
                    "model read are those dated up to the real 10-day check date.")


# ---------------------------------------------------------------- page

# T-040 fix 1 (12.4): the core columns fit side by side from 1280 px (sidebar open) to 1920 px.
# The data frame keeps its full column names (tests and the detail read them); only the header
# shown is shortened, and the full name is in the header's hover help, so nothing is lost.
# Widths (px) sum to 755 for the invoice set's core columns (850 with Exposure) and 805 for the
# IBM set's default view (900 with Exposure): the main area is about 780 px at 1280 and 940 px
# at 1440 with the sidebar open. Invoice and Customer are pinned for wider views (Side by side).
# (shown header, width in px, hover help)
COLUMN_LAYOUT = {
    "Invoice ID": ("Invoice", 80, "Invoice ID"),
    "Customer": ("Customer", 100, "Masked customer label"),
    "Label": ("Label", 85, "Risk band label"),
    "Action": ("Action", 100, "Suggested action"),
    C.CHANCE_COL: ("Chance late", 130, C.CHANCE_HELP),
    C.CHANCE_B_COL: ("Today's chance", 130, "Today's chance, 10-day check (history plus notes). "
                     + C.CHANCE_HELP),
    C.CHANCE_A_COL: ("Invoice-day chance", 130, "Chance on the invoice day (history only). "
                     + C.CHANCE_HELP),
    C.LABEL_A_COL: ("Inv-day label", 85, "Invoice-day label (history only)"),
    C.ACTION_A_COL: ("Inv-day action", 100, "Invoice-day action (history only)"),
    C.AMOUNT_USD_COL: ("Amount (USD)", 165, "Amount in USD; CAD amounts converted"),
    C.AMOUNT_NS_COL: ("Amount", 85, f"Amount ({C.CURRENCY_NOT_STATED})"),
    "Due date": ("Due date", 90, "Due date as shown in this demo"),
    "Change": ("Change", 115, "Band move from the invoice day to today"),
    C.EXPOSURE_COL: ("Exposure", 95, f"{C.EXPOSURE_COL}. {C.EXPOSURE_HELP}"),
}
PINNED = ("Invoice ID", "Customer")


def column_config(table: pd.DataFrame) -> dict:
    """Short headers, fixed pixel widths and hover help for the core columns (12.4: desktop,
    no clipped headers, last column visible at 1280 to 1920 px)."""
    cfg = {}
    for col, (label, width, help_) in COLUMN_LAYOUT.items():
        if col not in table:
            continue
        kw = {"label": label, "width": width, "help": help_, "pinned": col in PINNED or None}
        if col == C.EXPOSURE_COL:
            cfg[col] = st.column_config.NumberColumn(format="%.2f", **kw)
        else:
            cfg[col] = st.column_config.Column(**kw)
    return cfg


def shown_frame(df: pd.DataFrame, ds: str, score_view: str) -> pd.DataFrame:
    """The rows with the label and action the table shows. On the IBM set's invoice-day view
    those are Model A's, in Model A's priority order; nothing is re-scored."""
    if ds == "ibm_set" and score_view == S.SCORE_VIEWS[1]:
        out = df.assign(_shown_label=df["label_a"], _shown_action=df["action_a"],
                        _o=df["band_a"].map(C.BAND_ORDER))
        out = out.sort_values(["_o", "exposure_a"], ascending=[True, False], kind="stable")
        return out.drop(columns="_o").reset_index(drop=True)
    return df.assign(_shown_label=df["label"], _shown_action=df["action"])


def render(data: dict, ds: str) -> None:
    ss = st.session_state
    view = C.view_of(ss)
    st.header("Invoices")
    st.info(C.REPLAY_BANNER[ds])
    if not S.has_run(ss):
        C.notice(f"**{C.NOT_SCORED}.** Run today's batch to score these invoices.")
        st.button("Go to Today's run", key="inv_go_run", on_click=_go_run)
        view_rows = data["stage1_view"] if ds == "invoice_set" else C.ibm_rows(data)
        st.dataframe(C.not_scored_table(ds, view_rows, ss["today"]), hide_index=True, width="stretch")
        return

    full = C.current_table(ss, data)
    score_view = S.DEFAULT_SCORE_VIEW
    if ds == "ibm_set":
        from app.screens import today_run as TR
        score_view = TR.score_switch("score_choice_inv")
    df = shown_frame(full, ds, score_view)
    cap = st.number_input("We can follow up on N invoices today", min_value=0, step=1,
                          key="capacity", help="Highlights the first N invoices in priority order.")
    f1, f2 = st.columns(2)
    label_opts = list(C.LABELS.values()) + ([C.DUE_ON_RECEIPT] if df["due_on_receipt"].any() else [])
    labels = f1.multiselect("Filter by label", label_opts, key="flt_label")
    actions = f2.multiselect("Filter by action", [C.ACTION_CHASE, C.ACTION_REVIEW, C.ACTION_MONITOR],
                             key="flt_action", format_func=lambda a: C.action_word(a, view))
    df = df.assign(_today=C.capacity_mask(len(df), cap))
    if labels:
        df = df[df["_shown_label"].isin(labels)]
    if actions:
        df = df[df["_shown_action"].isin(actions)]
    df = df.reset_index(drop=True)
    table = C.display_table(df, view) if ds == "invoice_set" else C.ibm_display_table(df, view, score_view)
    if cap:
        st.caption(f"Highlighted: the first {int(cap)} invoices in priority order (band, then exposure).")
    highlight = df["_today"].tolist()
    styled = table.style.apply(
        lambda r: ["background-color: #fff3cd" if highlight[r.name] else "" for _ in r], axis=1)
    styled = C.style_labels_actions(styled, subset=[c for c in ("Label", "Action", C.LABEL_A_COL,
                                                                C.ACTION_A_COL) if c in table])
    event = st.dataframe(styled, hide_index=True, width="stretch", key="inv_table",
                         on_select="rerun", selection_mode="single-row",
                         column_config=column_config(table))
    st.caption(f"Sorted by band ({C.LABELS['high']} first), then exposure. Click a row to open it "
               "below; the full detail is there. Actions: "
               + "; ".join(f"{C.action_word(a, view)}: {m}" for a, m in C.MEANINGS.items()) + ".")
    if df.empty:
        st.info("No invoices match this filter.")
        return

    ids = df["invoice_id"].astype(str).tolist()
    rows = getattr(getattr(event, "selection", None), "rows", None) or []
    clicked = ids[rows[0]] if rows and rows[0] < len(ids) else None
    if clicked is not None and clicked != ss.get("_inv_clicked"):
        ss["selected_invoice"] = clicked
    ss["_inv_clicked"] = clicked
    if ss.get("selected_invoice") not in ids:
        ss["selected_invoice"] = ids[0]
    ss["inv_pick"] = ss["selected_invoice"]
    st.selectbox("Open an invoice", ids, key="inv_pick", on_change=_pick)

    row = full[full["invoice_id"].astype(str) == ss["selected_invoice"]].iloc[0]
    st.divider()
    C.notice(f"Drafts left this session: {S.drafts_left(ss)} of {S.DRAFT_CAP}.")
    if ds == "invoice_set":
        _detail_invoice_set(row, data)
    else:
        _detail_ibm(row, data)

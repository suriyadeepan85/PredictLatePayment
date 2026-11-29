"""Stage 2 re-check (specs/app.md 3.6; D-117, D-103, D-137; business req. 7).

Two scores for the same IBM-set invoice, side by side: "History only" (Model A,
assessed as of the invoice date) and "History plus notes" (Model B, assessed on
the Stage 2 date, ten days before due). Scores, reasons, signals and notes come
only from ``score(...)`` (handover point, D-122); drafts only from ``draft(...)``.

- Queue: only test-period invoices (D-137) whose Stage 2 date is on or before the
  session's Stage 2 assessment date. Model A scores them once per session.
- Model B scores one invoice when it is picked (about 0.4 s), cached per session.
- Amounts: the IBM set states no currency (A-010); nothing is converted or added
  to invoice-set totals.
- Never shown: ``customer_key``, an outcome, the Disputed flag.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app import state as S
from app.screens import common as C
from app.screens import invoice_detail as D
from app.screens import model_evidence as ME

# ---------------------------------------------------------------- wording (spec 3.6 and T-019 brief, verbatim)

SAME_INVOICE = "Both scores are for the same IBM-set invoice, never the invoice set."
# D-141 (APPROVED): one wrong-way sentence, held once, verbatim. The fallback is never new
# wording: it is D-141's first clause alone, shown only if some stored Model A vs Model B
# interval excludes zero, so the page never claims "not statistically reliable" against the
# evidence page (review T-022 m-R3).
WRONG_WAY = ("Notes can move a single invoice's score the wrong way; on the evidence page, the "
             "gain from notes is not statistically reliable.")
WRONG_WAY_FIRST, WRONG_WAY_SECOND = WRONG_WAY[:-1].split("; ", 1)
WRONG_WAY_SHORT = f"{WRONG_WAY_FIRST}."
YES_HEADING = "Signals that read yes"
NO_YES_SIGNAL = "No signal reads yes"
MOVED_HEADING = "What moved the score"
MOVED_CAPTION = ("Factors from the notes that raised the History plus notes estimate, including "
                 "the absence of notes")
NOTE_LABEL = "Synthetic note, anchored to a real dispute event"
UPPER_BOUND = ("Upper bound: the value of knowing early that a dispute was logged, read by a "
               "near-perfect rules-based reader. Validation on the training period.")
# Shown with the upper-bound label (review T-022 M1, contract 6 rule 8).
WHATIF_SYNTHETIC = "Synthetic notes, anchored to real dispute events."
# The what-if curve's folds (review T-022 m-R4; whatif.json "evaluation", D-112).
WHATIF_FOLDS = ("Figures: validation folds 2 to 4, average of 5 note generations. The Model "
                "evidence page shows the last fold (fold 4, one note generation) alone, so its "
                "AUCs differ from these.")
QUEUE_STATUS = "Re-check due; unpaid on its Stage 2 date"
COL_A = "History only"
COL_B = "History plus notes"
NOT_AVAILABLE = "not available"
OPEN_DISPUTE_NO_REMINDER = "Open dispute: no reminder"

STAGE2_GROUPS = ["country_code", "hist_group"]

# Signals as named on screen (spec 3.6; keys from score("model_b") in reports/T-018_handoff.md).
MAIN_SIGNALS = [("open_dispute", "Open dispute"), ("missing_po_or_contact", "Missing PO or contact"),
                ("promise_to_pay", "Promise to pay"), ("escalation", "Escalation")]
OTHER_SIGNALS = [("open_claim", "Open claim"), ("dispute_reason", "Dispute reason"),
                 ("promised_days_vs_due", "Promised payment date vs due date (days)"),
                 ("contacts_30d", "Contacts in the last 30 days"), ("tone", "Tone"),
                 ("has_invoice_note", "Note on this invoice")]
YES_NO_KEYS = [k for k, _ in MAIN_SIGNALS] + ["open_claim"]
SIGNAL_NAMES = dict(MAIN_SIGNALS + OTHER_SIGNALS)


# ---------------------------------------------------------------- pure builders

def queue_rows(rows: pd.DataFrame, manifest: dict, stage2_date) -> pd.DataFrame:
    """Test-period invoices whose Stage 2 date is on or before the assessment date."""
    test = C.stage2_test_rows(rows, manifest)
    keep = pd.to_datetime(test["stage2_date"]).dt.date <= stage2_date
    return test[keep]


def queue_table(q: pd.DataFrame, a_probs: dict) -> pd.DataFrame:
    return pd.DataFrame({
        "Customer": q["customer_label"].tolist(),
        "Invoice ID": q["invoice_id"].astype(str).tolist(),
        "Due date": pd.to_datetime(q["due_date"]).dt.date.tolist(),
        "Stage 2 date": pd.to_datetime(q["stage2_date"]).dt.date.tolist(),
        f"{COL_A} probability": [round(float(a_probs[str(i)]), 3) for i in q["invoice_id"]],
        "Status": QUEUE_STATUS,
    })


def assessment(model: str, prob: float, row, thresholds: dict, fairness: dict) -> dict:
    """Band, label, action (D-102, with the scoring model's own fairness table) and exposure."""
    medium, high = C.stage2_defaults(thresholds, model)
    band = C.band_of(prob, medium, high)
    groups = (fairness.get(model) or {}).get("groups")
    act = C.action_for(band, {g: row[g] for g in STAGE2_GROUPS if g in row}, groups)
    return {"probability": float(prob), "band": band, "label": C.LABELS[band], **act,
            "exposure": float(row["amount"]) * float(prob)}


def side_by_side(row, a: dict, b: dict | None) -> pd.DataFrame:
    """Rows: invoice, probability, label, action, exposure, assessed; columns A and B."""
    inv = str(row["invoice_id"])
    inv_date = pd.Timestamp(row["invoice_date"]).date()
    s2_date = pd.Timestamp(row["stage2_date"]).date()

    def col(x, when):
        if x is None:
            return [inv, NOT_AVAILABLE, NOT_AVAILABLE, NOT_AVAILABLE, NOT_AVAILABLE, when]
        return [inv, f"{x['probability']:.3f}", x["label"], x["action"],
                C.amount_not_stated(x["exposure"]), when]

    return pd.DataFrame({
        "": ["Invoice ID", "Probability", "Label", "Action",
             "Exposure (amount × probability)", "Assessed"],
        COL_A: col(a, f"as of the invoice date ({inv_date:%Y-%m-%d})"),
        COL_B: col(b, f"on the Stage 2 date ({s2_date:%Y-%m-%d})"),
    })


def signals_table(signals: dict | None) -> pd.DataFrame:
    """The four named signals as yes / no / "not available"; missing is never "no"."""
    s = signals or {}
    return pd.DataFrame({"Signal": [n for _, n in MAIN_SIGNALS],
                         "Read from the notes": [s.get(k, NOT_AVAILABLE) for k, _ in MAIN_SIGNALS]})


def other_signals_table(signals: dict | None) -> pd.DataFrame:
    s = signals or {}
    return pd.DataFrame({"Signal": [n for _, n in OTHER_SIGNALS],
                         "Read from the notes": [s.get(k, NOT_AVAILABLE) for k, _ in OTHER_SIGNALS]})


def yes_signals(signals: dict | None) -> list[str]:
    """Only the signals that read exactly "yes"."""
    s = signals or {}
    return [SIGNAL_NAMES[k] for k in YES_NO_KEYS if s.get(k) == "yes"]


def moved_score(reasons: list | None) -> list[str]:
    """Model B's "Notes" reasons (what moved the score)."""
    return [r.get("text", "") for r in reasons or [] if r.get("group") == "Notes"]


def wrong_way_sentence(not_reliable: bool) -> str:
    return WRONG_WAY if not_reliable else WRONG_WAY_SHORT


def ordered_notes(notes: list | None) -> tuple[list, list]:
    """("this invoice" notes, then account notes), each oldest first as returned."""
    notes = notes or []
    return ([n for n in notes if n.get("scope") == "this invoice"],
            [n for n in notes if n.get("scope") != "this invoice"])


def note_lines(n: dict) -> tuple[str, str]:
    head = (f"**{n.get('note_date', '')}** · {n.get('scope', '')} · "
            f"{n.get('author_role', '')} · {n.get('channel', '')}")
    return f"{head}\n\n{n.get('note_text', '')}", NOTE_LABEL


def gain_not_reliable(metrics: dict | None) -> bool:
    """True when every stored Model A vs Model B interval includes zero (read, not computed)."""
    bva = (metrics or {}).get("b_vs_a") or {}
    lines = [bva[k] for k in ME.B_VS_A_METRICS if isinstance(bva.get(k), dict)]
    return bool(lines) and all(ME.interval_includes_zero(x) for x in lines)


def whatif_frame(w: dict) -> pd.DataFrame:
    """Long frame for the chart: Model B curve plus the two flat lines (figures, not scores)."""
    flat = w.get("flat_lines") or {}
    rows = []
    for p in w.get("curve") or []:
        x = float(p["noted_share"])
        rows.append({"share": x, "series": "Model B, history plus notes", "auc": p["model_b_auc"],
                     "low": p.get("auc_min"), "high": p.get("auc_max")})
        for key, name in (("model_a", "Model A, history only"),
                          ("ceiling", "Evaluation-only ceiling model")):
            if key in flat:
                rows.append({"share": x, "series": name, "auc": flat[key]["auc"],
                             "low": None, "high": None})
    return pd.DataFrame(rows)


def whatif_table(w: dict) -> pd.DataFrame:
    flat = w.get("flat_lines") or {}
    return pd.DataFrame({
        "Share of disputes logged by the Stage 2 day": [f"{p['noted_share']:.0%}" for p in w.get("curve") or []],
        "Model B AUC": [f"{p['model_b_auc']:.3f}" for p in w.get("curve") or []],
        "Range over note generations": [f"{p['auc_min']:.3f} to {p['auc_max']:.3f}"
                                        for p in w.get("curve") or []],
        "Model A AUC (flat)": [f"{flat['model_a']['auc']:.3f}" if "model_a" in flat else ""
                               for _ in w.get("curve") or []],
        "Ceiling AUC (flat)": [f"{flat['ceiling']['auc']:.3f}" if "ceiling" in flat else ""
                               for _ in w.get("curve") or []],
    })


def draft_invoice(row, b: dict, signals: dict | None) -> dict:
    return {
        "invoice_id": str(row["invoice_id"]),
        "customer": row["customer_label"],
        "amount": round(float(row["amount"]), 2),
        "currency": C.CURRENCY_NOT_STATED,
        "due_date": pd.Timestamp(row["due_date"]).date().isoformat(),
        "band": b["band"], "label": b["label"], "action": b["action"],
        "signals": dict(signals or {}),
        "stage": 2,
    }


# ---------------------------------------------------------------- scoring (cached per session)

def _a_scores(ss, rows: pd.DataFrame) -> dict:
    """Model A for every test-period invoice, once per session (under 1 s)."""
    if "stage2_a" not in ss:
        out = C.predict_module().score("model_a", rows)
        ss["stage2_a"] = {str(i): {"probability": float(p), "reasons": r}
                          for i, p, r in zip(out["invoice_id"], out["probability"], out["reasons"])}
    return ss["stage2_a"]


def _b_score(ss, row_df: pd.DataFrame, notes) -> dict:
    """Model B for one invoice, scored on pick and cached per session."""
    cache = ss.setdefault("stage2_b", {})
    inv = str(row_df["invoice_id"].iloc[0])
    if inv not in cache:
        out = C.predict_module().score("model_b", row_df, notes).iloc[0]
        cache[inv] = {"probability": float(out["probability"]), "reasons": out["reasons"],
                      "signals": out["signals"], "notes": out["notes"]}
    return cache[inv]


def _load_whatif() -> dict | None:
    p = S.app_data_dir() / "whatif.json"
    return ME.load_json(p) if p.exists() else None


# ---------------------------------------------------------------- render parts

def _whatif_panel(w: dict | None) -> None:
    st.subheader("What-if: how much could notes help?")
    st.caption(C.TAG_WHATIF)
    if not w:
        st.info("The what-if figures are not available (whatif.json is missing).")
        return
    st.markdown(f"**{UPPER_BOUND}** {WHATIF_SYNTHETIC}")
    st.caption(WHATIF_FOLDS + (f" ({w['evaluation']})" if w.get("evaluation") else ""))
    df = whatif_frame(w)
    default = float(w.get("app_default_noted_share", 0.7))
    try:
        import altair as alt
        colors = alt.Scale(domain=["Model B, history plus notes", "Model A, history only",
                                   "Evaluation-only ceiling model"],
                           range=["#257de0", "#f47230", "#00b894"])
        x = alt.X("share:Q", title=w.get("x_axis", "Share of disputes logged by the Stage 2 day"),
                  axis=alt.Axis(format="%"))
        y = alt.Y("auc:Q", title=w.get("metric", "AUC"), scale=alt.Scale(zero=False))
        tip = [alt.Tooltip("series:N", title="Line"), alt.Tooltip("share:Q", format=".0%", title="Share"),
               alt.Tooltip("auc:Q", format=".3f", title="AUC")]
        lines = alt.Chart(df).mark_line(strokeWidth=2).encode(
            x=x, y=y, color=alt.Color("series:N", scale=colors, title=None,
                                      legend=alt.Legend(orient="bottom")),
            strokeDash=alt.condition(alt.datum.series == "Model B, history plus notes",
                                     alt.value([1, 0]), alt.value([6, 4])),
            tooltip=tip)
        points = alt.Chart(df[df["series"] == "Model B, history plus notes"]).mark_point(
            size=64, filled=True).encode(x=x, y=y, color=alt.Color("series:N", scale=colors, legend=None),
                                         tooltip=tip)
        band = alt.Chart(df.dropna(subset=["low"])).mark_area(opacity=0.18).encode(
            x=x, y="low:Q", y2="high:Q", color=alt.Color("series:N", scale=colors, legend=None))
        rule = alt.Chart(pd.DataFrame({"share": [default]})).mark_rule(
            strokeDash=[2, 2], color="#666").encode(x="share:Q")
        st.altair_chart(band + lines + points + rule, width="stretch")
    except Exception:          # chart is a convenience; the table below carries every figure
        pass
    st.caption(f"Dotted vertical line: {default:.0%} of disputes logged by the Stage 2 day, the "
               f"app's default ({w.get('app_default_source', 'A-008')}). Shaded band: "
               f"{w.get('range_note', 'range over note generations')}. Model A and the "
               "evaluation-only ceiling model are flat lines: figures, not scores. "
               "No single gain-from-notes number is given.")
    with st.expander("Figures as a table"):
        st.dataframe(whatif_table(w), hide_index=True, width="stretch")


def _draft_panel(row, b: dict | None, signals: dict | None) -> None:
    ss = st.session_state
    st.subheader("Reminder draft")
    if b is None:
        st.caption("Reminders follow the History plus notes action, which is not available.")
        return
    mod = D.outreach_module()
    if mod is None:
        st.info("Drafts are not available yet.")
        return
    invoice = draft_invoice(row, b, signals)
    reason = mod.refusal_reason(invoice, 0) if hasattr(mod, "refusal_reason") else None
    if (signals or {}).get("open_dispute") == "yes" or reason == OPEN_DISPUTE_NO_REMINDER:
        st.warning(OPEN_DISPUTE_NO_REMINDER)
        return
    if b["band"] != "high" or b["action"] != C.ACTION_CHASE:
        st.caption("Reminders are offered only for invoices whose History plus notes label is "
                   "Likely late with the action \"chase\".")
        return
    msg = ss.pop("draft_msg", None)
    if msg:
        st.info(msg)
    current = ss.get("current_draft")
    if current and current.get("invoice_id") == invoice["invoice_id"]:
        st.markdown("**Template draft**")
        for w in current.get("warnings") or []:
            st.warning(w)
        st.text_area("Edit the draft", key="draft_text", height=260)
        st.caption(D.NOTICE)
        a, c = st.columns(2)
        a.button("Approve", key="s2_draft_approve", on_click=D._finish_draft, args=("approve",))
        c.button("Discard", key="s2_draft_discard", on_click=D._finish_draft, args=("discard",))
        return
    if S.drafts_left(ss) <= 0:
        st.button("Draft reminder", key="s2_draft_btn", disabled=True)
        st.warning(D.CAP_MSG)
        return
    st.button("Draft reminder", key="s2_draft_btn", on_click=D._make_draft, args=(invoice,))
    st.caption(D.NOTICE)


def render(data: dict) -> None:
    ss = st.session_state
    st.header("Stage 2 re-check")
    st.info("Stage 1 scores an invoice from the invoice set on its posting date. Stage 2 re-checks "
            "an invoice from the IBM set ten days before its due date, once with its payment "
            "history only and once with history plus the notes logged up to then. "
            + SAME_INVOICE)
    rows = data.get("stage2_rows")
    if rows is None or not len(rows):
        st.warning("Stage 2 data is not loaded.")
        return
    test = C.stage2_test_rows(rows, data.get("manifest"))
    if not len(test):
        st.warning("No test-period invoices are in the Stage 2 data.")
        return
    s2_date = ss.get("stage2_date")
    st.caption(f"Test-period invoices only (invoice date on or after "
               f"{C.stage2_test_start(data.get('manifest')):%b %d, %Y}; never used in training). "
               f"Amounts: {C.CURRENCY_NOT_STATED}; the IBM set gives no currency. {C.TAG_ACTUAL}; "
               f"notes {C.TAG_SYNTHETIC.lower()}.")

    a_scores = _a_scores(ss, test)
    q = queue_rows(rows, data.get("manifest"), s2_date)
    st.subheader("Re-check queue")
    st.caption(f"Invoices whose Stage 2 date is on or before the Stage 2 assessment date "
               f"({s2_date:%b %d, %Y}): {len(q)} of {len(test)}.")
    if q.empty:
        st.info("No test-period invoice has reached its Stage 2 date yet. Move the Stage 2 "
                "assessment date in the sidebar.")
        _whatif_panel(_load_whatif())
        return
    st.dataframe(queue_table(q, {k: v["probability"] for k, v in a_scores.items()}),
                 hide_index=True, width="stretch")

    ids = q["invoice_id"].astype(str).tolist()
    if ss.get("s2_selected") not in ids:
        ss["s2_selected"] = ids[-1]          # the most recent re-check
    ss["s2_pick"] = ss["s2_selected"]
    st.selectbox("Invoice", ids, key="s2_pick",
                 on_change=lambda: ss.__setitem__("s2_selected", ss["s2_pick"]))
    row_df = q[q["invoice_id"].astype(str) == ss["s2_selected"]].head(1)
    row = row_df.iloc[0]

    a = assessment("model_a", a_scores[str(row["invoice_id"])]["probability"], row,
                   data["thresholds"], data["fairness"])
    b = bscore = None
    try:
        notes = data["load_notes"]() if "load_notes" in data else None
        if notes is None:
            raise C.AppDataError("no notes loader")
        with st.spinner("Scoring History plus notes..."):
            bscore = _b_score(ss, row_df, notes)
        b = assessment("model_b", bscore["probability"], row, data["thresholds"], data["fairness"])
    except Exception as exc:     # Model A stays on screen; the reason is shown, no detail leaks
        st.warning(f"History plus notes cannot be scored: {type(exc).__name__}.")

    st.subheader(f"{row['customer_label']}, invoice {row['invoice_id']}")
    st.markdown(f"- Amount: {C.amount_not_stated(row['amount'])}\n"
                f"- Invoice date: {pd.Timestamp(row['invoice_date']):%b %d, %Y} · Due date: "
                f"{pd.Timestamp(row['due_date']):%b %d, %Y} · Stage 2 date: "
                f"{pd.Timestamp(row['stage2_date']):%b %d, %Y}\n"
                f"- Status: {QUEUE_STATUS}; outcome not shown")
    sbs = C.style_labels_actions(side_by_side(row, a, b).style, subset=pd.IndexSlice[[2, 3], [COL_A, COL_B]])
    st.dataframe(sbs, hide_index=True, width="stretch")
    st.caption(f"Bands use each model's default cut-offs (no sliders). Actions follow D-102 with "
               f"each model's own fairness table, checked at 20% flagged. Exposure = amount × "
               f"probability, {C.CURRENCY_NOT_STATED}; never added to invoice-set totals.")
    for name, x in ((COL_A, a), (COL_B, b)):
        if x:
            st.markdown(f"**{name}: {C.coloured(x['action'])}**: {x['meaning']}"
                        + (f" ({x['reason']})" if x["reason"] else ""), unsafe_allow_html=True)
    st.write(SAME_INVOICE)
    st.warning(wrong_way_sentence(gain_not_reliable(ME.load_metrics())))

    signals = bscore["signals"] if bscore else None
    st.subheader("What changed")
    if bscore is None:
        st.write("Not available: History plus notes was not scored.")
    else:
        st.markdown(f"**{YES_HEADING}**")
        yes = yes_signals(signals)
        if yes:
            st.markdown("\n".join(f"- {n}: yes" for n in yes))
        else:
            st.write(NO_YES_SIGNAL)
        st.markdown(f"**{MOVED_HEADING}**")
        st.caption(MOVED_CAPTION)
        moved = moved_score(bscore["reasons"])
        if moved:
            st.markdown("\n".join(f"- {t}" for t in moved))

    st.subheader("Signals from the notes")
    st.caption("Display only: the model input is unchanged. \"not available\" means there was "
               "no note to read, never \"no\". Read by a rules-based reader, which can misread a "
               "routine note.")
    st.dataframe(signals_table(signals), hide_index=True, width="stretch")
    with st.expander("Other readings from the notes"):
        st.dataframe(other_signals_table(signals), hide_index=True, width="stretch")

    st.subheader("Notes timeline")
    st.caption(f"Masked notes dated on or before the Stage 2 date ({C.TAG_SYNTHETIC}).")
    if bscore is None:
        st.write("Not available: History plus notes was not scored.")
    else:
        mine, account = ordered_notes(bscore["notes"])
        if not mine and not account:
            st.write("No notes for this invoice or its account on or before the Stage 2 date.")
        st.markdown(f"**This invoice** ({len(mine)})")
        if not mine:
            st.caption("No note on this invoice.")
        for n in mine:
            body, label = note_lines(n)
            st.markdown(body)
            st.caption(label)
        with st.expander(f"Account notes ({len(account)})", expanded=False):
            for n in account:
                body, label = note_lines(n)
                st.markdown(body)
                st.caption(label)

    _whatif_panel(_load_whatif())
    _draft_panel(row, b, signals)

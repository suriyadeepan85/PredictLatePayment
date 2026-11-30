"""10-day check parts for the IBM set (specs/app.md 3.6 and 11.4; D-117, D-103, D-137, D-141).

Since the first UX cut (11), this module holds the 10-day check wording, the pure builders, the
what-if panel and the draft panel used by the IBM-set invoice detail; it has no page of its own.

Two scores for the same IBM-set invoice, side by side: "History only" (Model A,
assessed as of the invoice date) and "History plus notes" (Model B, assessed on
the Stage 2 date, ten days before due). Scores, reasons, signals and notes come
only from ``score(...)`` (handover point, D-122); drafts only from ``draft(...)``.

- Only test-period invoices (D-137); scores come from today's run (common.session_ibm_scores).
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
WHATIF_FOLDS = ("Figures: validation folds 2 to 4, average of 5 note generations. The tables "
                "below show the last fold (fold 4, one note generation) alone, so their AUCs "
                "differ from these.")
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

def assessment(model: str, prob: float, row, thresholds: dict, fairness: dict) -> dict:
    """Band, label, action (D-102, with the scoring model's own fairness table) and exposure."""
    medium, high = C.stage2_defaults(thresholds, model)
    band = C.band_of(prob, medium, high)
    groups = (fairness.get(model) or {}).get("groups")
    act = C.action_for(band, {g: row[g] for g in STAGE2_GROUPS if g in row}, groups)
    return {"probability": float(prob), "band": band, "label": C.LABELS[band], **act,
            "exposure": float(row["amount"]) * float(prob)}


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


def wrong_way_not_reliable(evaluation: dict | None, metrics: dict | None) -> bool:
    """Second clause of the wrong-way sentence (D-141): follows the AUC interval of the test file
    (``b_vs_a``) when it is present, as the evidence page does; otherwise validation (read)."""
    auc = ((evaluation or {}).get("b_vs_a") or {}).get("auc")
    if isinstance(auc, dict):
        return ME.interval_includes_zero(auc)
    return gain_not_reliable(metrics)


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
        # The due date as shown on screen (the replay date, 11.2).
        "due_date": pd.Timestamp(row["shown_due"] if "shown_due" in row else row["due_date"]).date().isoformat(),
        "band": b["band"], "label": b["label"], "action": b["action"],
        "signals": dict(signals or {}),
        "stage": 2,
    }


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
    with ME._group("Figures as a table"):          # inside the technical-details expander
        st.dataframe(whatif_table(w), hide_index=True, width="stretch")


def _draft_panel(row, b: dict | None, signals: dict | None) -> None:
    ss = st.session_state
    st.subheader("Reminder draft")
    if b is None:
        D.blocked("Reminders follow the History plus notes action, which is not available.")
        return
    mod = D.outreach_module()
    if mod is None:
        st.info("Drafts are not available yet.")
        return
    invoice = draft_invoice(row, b, signals)
    reason = mod.refusal_reason(invoice, 0) if hasattr(mod, "refusal_reason") else None
    if (signals or {}).get("open_dispute") == "yes" or reason == OPEN_DISPUTE_NO_REMINDER:
        D.blocked(OPEN_DISPUTE_NO_REMINDER)
        return
    if bool(row.get("due_on_receipt", False)):
        D.blocked(f"{C.DUE_ON_RECEIPT}: no reminder is offered.")
        return
    if b["band"] != "high" or b["action"] != C.ACTION_CHASE:
        D.blocked("Reminders are offered only for invoices whose History plus notes label is "
                  f"{C.LABELS['high']} with the action "
                  f"\"{C.action_word(C.ACTION_CHASE, C.view_of(st.session_state))}\".")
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
        D.blocked(D.CAP_MSG)
        return
    st.button("Draft reminder", key="s2_draft_btn", on_click=D._make_draft, args=(invoice,))
    st.caption(D.NOTICE)

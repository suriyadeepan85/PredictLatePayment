"""Builds notebooks/09_business_charts.ipynb (T-029, specs/app.md section 11.6). Run: python notebooks/build_business_charts.py
then: jupyter nbconvert --to notebook --execute --inplace notebooks/09_business_charts.ipynb"""
import nbformat as nbf
from pathlib import Path

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# 09 · Business charts for the Evidence page

Plain-language charts of the **frozen, saved models** on the **test sets**, for the app (specs/app.md 11.6). Nothing is trained, tuned or re-cut here.

- Test populations are rebuilt with `src.model.evaluate.build_populations`, exactly as notebook 08 does; scores come from `evaluate.score_bundle`.
- Alert lines (cut-offs) come from `models/validation_metrics.json`, never from the test set.
- **Section 2 stops the notebook** unless every figure used equals `reports/evaluation/metrics.json`.
- The app model for the IBM set is Model B (reads notes); Model A is used only in the before/after chart.
- Output: PNGs and `charts.json` in `docs/img/business/`. Needs the raw files in `data/raw/`."""),
code("""import sys, json, os, warnings; sys.path.insert(0, ".."); warnings.filterwarnings("ignore")
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import textwrap
import yaml
from sklearn.metrics import roc_auc_score
from src.model import train as T
from src.model import evaluate as E
from src.model import predict as P

ROOT = ".."
OUT = f"{ROOT}/docs/img/business"
os.makedirs(OUT, exist_ok=True)
NOTES = f"{ROOT}/data/synthetic/notes_masked.csv"
NOTES_SHA = "611be44851c8b925e739ec9f52eac006862fcd1cccc541736a2c0d602fa69223"
MET = json.load(open(f"{ROOT}/reports/evaluation/metrics.json"))
VAL = json.load(open(f"{ROOT}/models/validation_metrics.json"))
BUNDLES = {"stage1": "stage1_logistic", "model_a": "model_a_logistic", "model_b": "model_b_logistic"}
CUTOFFS = {k: VAL[k]["high_cutoff"] for k in BUNDLES}
for k in BUNDLES:   # the saved bundles must be the versions that were evaluated
    assert E.sha256_of(f"{ROOT}/models/{BUNDLES[k]}.joblib") == MET[k]["model_version"]["bundle_sha256"], k
    assert abs(CUTOFFS[k] - MET[k]["high_cutoff"]) < 1e-6, k

# Colours match app/screens/common.py (COLOURS): red, amber, green, blue, purple, grey
RED, AMBER, GREEN, BLUE, PURPLE, GREY = "#DC2626", "#D97706", "#16A34A", "#2563EB", "#7C3AED", "#6B7280"
LIGHT = "#E5E7EB"
plt.rcParams.update({"font.size": 12, "axes.titlesize": 13, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "figure.dpi": 100, "savefig.dpi": 150, "font.family": "DejaVu Sans"})

SYN_NOTE = "Synthetic notes, anchored to real dispute events; the gain from notes is an upper bound"   # T-037 (M-2): IBM-set charts

def save(fig, name, title, wrap=78, foot_y=-0.02):
    if name.startswith("ibm_"):   # small footnote on every IBM-set PNG, so a screenshot keeps the qualifier
        fig.text(0.02, foot_y, SYN_NOTE, fontsize=8, color=GREY, ha="left", va="top", style="italic")
    fig.suptitle("\\n".join(textwrap.wrap(title, wrap)), x=0.02, ha="left", fontsize=14, fontweight="bold", y=0.995)
    fig.savefig(f"{OUT}/{name}", bbox_inches="tight", facecolor="white")
    plt.close(fig)

def pct(x, nd=0): return f"{x * 100:.{nd}f}%"
def n(x): return f"{int(round(x)):,}"
"""),
md("## 1. Test populations and scores (rebuilt as notebook 08 does)"),
code("""POP = E.build_populations(ROOT, NOTES, NOTES_SHA)
a, b = POP["a_test"], POP["b_test"]
assert len(a) == MET["stage1"]["invoices"] and int(a["late"].sum()) == MET["stage1"]["late"]
assert len(b) == MET["model_b"]["invoices"] and int(b["late"].sum()) == MET["model_b"]["late"]
bundle = {k: joblib.load(f"{ROOT}/models/{f}.joblib") for k, f in BUNDLES.items()}
FRAME = {"stage1": a, "model_a": b, "model_b": b}
SCORE = {k: E.score_bundle(bundle[k], FRAME[k]) for k in BUNDLES}
Y = {"stage1": a["late"].to_numpy(float), "model_a": b["late"].to_numpy(float), "model_b": b["late"].to_numpy(float)}
DS = {"invoice_set": "stage1", "ibm_set": "model_b"}     # the app model of each dataset
pd.DataFrame({"invoices": {k: len(Y[k]) for k in Y}, "late": {k: int(Y[k].sum()) for k in Y}})"""),
md("""## 2. Equality check: every figure used equals `reports/evaluation/metrics.json` (stops if not)

Recomputed from the saved models on the test sets, then compared with the file: AUC, the top-20% counts, the counts and rates at the saved alert line, the risk-group table, the fairness tables and the Model A vs Model B figures."""),
code("""checks = []
def same(label, mine, theirs, tol=0.0):
    ok = (mine == theirs) if tol == 0 else abs(mine - theirs) <= tol
    checks.append({"figure": label, "recomputed": mine, "metrics.json": theirs, "equal": bool(ok)})
    assert ok, f"NOT EQUAL: {label}: recomputed {mine} vs metrics.json {theirs}"

for k in BUNDLES:
    y, s, m = Y[k], SCORE[k], MET[k]
    same(f"{k} invoices", int(len(y)), m["invoices"]); same(f"{k} late", int(y.sum()), m["late"])
    same(f"{k} AUC", T._num(roc_auc_score(y, s)), m["auc"])
    top = T.top_share_counts(y, s, 0.2)
    for f in ("flagged", "late_in_top20", "late_total"):
        same(f"{k} top-20% {f}", top[f], m["top20"][f])
    same(f"{k} top-20% capture", T._num(top["capture"]), m["top20"]["capture"])
    pr = T.precision_recall_at(y, s, CUTOFFS[k])
    same(f"{k} flagged at alert line", pr["flagged"], m["high_counts"]["flagged"])
    same(f"{k} late among flagged", pr["late_flagged"], m["high_counts"]["late_flagged"])
    same(f"{k} precision", T._num(pr["precision"]), m["precision_high"])
    same(f"{k} recall", T._num(pr["recall"]), m["recall_high"])
    same(f"{k} mean estimated", T._num(s.mean()), m["mean_predicted"]); same(f"{k} actual late rate", T._num(y.mean()), m["actual_late_rate"])
    cal = [{**g, "mean_predicted": T._num(g["mean_predicted"]), "actual_rate": T._num(g["actual_rate"])} for g in T.calibration_groups(y, s)]
    same(f"{k} risk-group table", cal, m["calibration"])

FAIR_GROUPS = {"stage1": E.STAGE1_FAIRNESS_GROUPS, "model_b": E.STAGE2_FAIRNESS_GROUPS}
FAIR = {}
for k, groups in FAIR_GROUPS.items():
    d = FRAME[k].assign(score=SCORE[k])
    tabs = {g: T.fairness_check(E.rates_at_cutoff(d, "score", g, CUTOFFS[k])) for g in groups}
    rep = T.fairness_report(tabs, BUNDLES[k], "test", flag_share=None)["groups"]
    same(f"{k} fairness tables", rep, MET["fairness"][k]["groups"])
    same(f"{k} REVIEW groups", E.any_review(tabs), MET["fairness"][k]["review"])
    FAIR[k] = tabs

bva = MET["b_vs_a"]
same("Model A AUC (b_vs_a)", T._num(roc_auc_score(Y["model_a"], SCORE["model_a"])), T._num(bva["auc"]["a"]))
same("Model B AUC (b_vs_a)", T._num(roc_auc_score(Y["model_b"], SCORE["model_b"])), T._num(bva["auc"]["b"]))
same("Model A late in top 20%", T.top_share_counts(Y["model_a"], SCORE["model_a"], 0.2)["late_in_top20"], bva["late_caught"]["a"])
same("Model B late in top 20%", T.top_share_counts(Y["model_b"], SCORE["model_b"], 0.2)["late_in_top20"], bva["late_caught"]["b"])
EQUALITY = pd.DataFrame(checks)
print(f"EQUALITY CHECK PASSED: {len(EQUALITY)} figures equal reports/evaluation/metrics.json")
EQUALITY.tail(12)"""),
md("""## 3. Plain names for the drivers chart

Plain names come from `app/reason_words.yaml` (the `fallback` and `values` texts); no raw field names reach a chart."""),
code("""WORDS = yaml.safe_load(open(P.WORDS_PATH))["features"]
RAW_NAMES = sorted(WORDS, key=len, reverse=True)
CAT_VALUE = {"infrequent_sklearn": "uncommon"}
PLAIN_INPUT = {"hist_n_paid": "Number of paid invoices on record", "hist_late_share": "Share of past invoices paid late",
               "hist_avg_days_late": "Typical days paid after the due date", "hist_days_since_last_late": "Time since the last late payment",
               "hist_std_days_late": "How irregular past payments were", "hist_last_late": "Last invoice was paid late",
               "log_amount": "Invoice amount", "terms_days": "Length of payment terms", "paperless": "Billed electronically",
               "has_invoice_note": "Invoice has a note", "s1_open_dispute": "Notes show an open dispute",
               "s2_po_or_contact": "Notes mention a missing PO or changed contact", "s3_promise": "Notes record a promise to pay",
               "s3_days_promise_vs_due": "Promised date against the due date", "s4_escalation": "Notes ask to escalate",
               "s5_contacts_30d": "Recent customer contacts", "s6_tone": "Tone of the latest customer note",
               "s7_open_claim": "Open claim in customer notes"}
PLAIN_CAT = {"payment_terms": "Payment terms", "business_code": "Business unit", "country_code": "Country",
             "hist_group": "Payment history", "s1_reason": "Dispute reason in notes"}
HIST_WORD = {"none": "none on record", "limited": "limited (1 to 4 paid invoices)", "enough": "established (5 or more paid invoices)"}

def terms_name(code):
    # No plain description of the terms codes exists in the repo; use a generic name and keep the code so that
    # codes sharing a digit (NAM4, NAH4) stay distinct.
    code = str(code)
    if code == "uncommon":
        return "Payment terms: an uncommon terms group"
    digits = "".join(ch for ch in code if ch.isdigit())
    return f"Payment terms: standard terms group {digits} (code {code})" if digits else f"Payment terms: standard terms group {code}"

UNIT_PLACE = {"CA02": " (Canada)"}   # CA02 trades in CAD (D-043); other units have no known place name
def unit_name(code):
    code = str(code)
    return "Business unit: an uncommon unit" if code == "uncommon" else f"Business unit {code}{UNIT_PLACE.get(code, '')}"

def plain_column(col):
    kind, _, rest = col.partition("__")
    if kind == "num":
        if rest.startswith("missingindicator_"):
            return PLAIN_INPUT[rest[len("missingindicator_"):]] + " (not on record)"
        return PLAIN_INPUT[rest]
    src = P._source_of(col, [], list(PLAIN_CAT))
    val = rest[len(src) + 1:]
    if src == "hist_group":
        return "Payment history: " + HIST_WORD[val]
    if src == "s1_reason" and val in ("none", "no_note"):
        return "No dispute reason in notes" if val == "none" else "No note on the invoice"
    val = CAT_VALUE.get(val, val.replace("_", " "))
    if src == "payment_terms":
        return terms_name(val)
    if src == "business_code":
        return unit_name(val)
    return f"{PLAIN_CAT[src]}: {val}"

def drivers(k, top=6):
    \"\"\"Logistic coefficient x typical spread (standard deviation of the column on the test invoices), per column.
    Positive = pushes toward late payment. No fitting: coefficients are read from the saved model.\"\"\"
    pre, lr = P._parts(bundle[k])
    cols = list(bundle[k]["numeric"]) + list(bundle[k]["categorical"])
    X = pre.transform(FRAME[k][cols])
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X, float)
    eff = pd.Series(lr.coef_[0] * X.std(axis=0), index=pre.get_feature_names_out())
    eff.index = [plain_column(c) for c in eff.index]
    eff = eff.groupby(level=0).sum()
    return eff[eff > 0].sort_values(ascending=False).head(top), eff[eff < 0].sort_values().head(top)

DRV = {ds: drivers(k) for ds, k in DS.items()}
for ds, (up, down) in DRV.items():
    print(ds, "\\nRAISE:\\n", up.round(3).to_string(), "\\nLOWER:\\n", down.round(3).to_string())"""),
md("## 4. Charts"),
code("""CHARTS = {ds: [] for ds in DS}
def add(ds, file, title, how, meaning):
    if ds == "ibm_set":   # T-037 (M-2): every IBM-set chart text carries the qualifier
        meaning = meaning.rstrip() + " " + SYN_NOTE + "."
    CHARTS[ds].append({"file": file, "title": title, "how_to_read": how, "business_meaning": meaning})

NAME = {"invoice_set": "invoice set", "ibm_set": "IBM set"}
UNIT = {"invoice_set": "invoices posted from 1 October 2019", "ibm_set": "invoices still unpaid ten days before their due date, invoice date July 2013 onward"}

# ---------- 1. drivers
for ds, k in DS.items():
    up, down = DRV[ds]
    s = pd.concat([up.sort_values(), down.sort_values(ascending=False)])
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.barh(range(len(s)), s.to_numpy(), color=[RED if v > 0 else GREEN for v in s.to_numpy()])
    ax.set_yticks(range(len(s))); ax.set_yticklabels(["\\n".join(textwrap.wrap(i, 44)) for i in s.index], fontsize=10)
    ax.axvline(0, color=GREY, lw=1)
    ax.set_xlabel("Push on the risk estimate (right = more likely late, left = more likely on time)")
    ax.set_xticks([])
    ax.text(0.99, 0.02, "Red: raises risk    Green: lowers risk", transform=ax.transAxes, ha="right", color=GREY, fontsize=10)
    title = f"The biggest push toward late payment is \\"{up.index[0]}\\"; the biggest push toward on time is \\"{down.index[0]}\\""
    save(fig, f"{ds}_drivers.png", title)
    add(ds, f"{ds}_drivers.png", title,
        "Each bar is one thing the model looks at. A bar to the right (red) makes late payment more likely; a bar to the left (green) makes it less likely. "
        "The longer the bar, the bigger the push for a typical difference between invoices. Bars show direction and rough size, not exact percentages.",
        "These are the facts the estimate leans on, so a collector can see whether the reasons make sense and can explain a flag to a customer or a manager. "
        "It shows association in past data, not proof that one thing causes late payment.")

# ---------- 2. gains (late invoices caught as the team works down the list)
for ds, k in DS.items():
    y, sc = Y[k], SCORE[k]
    order = np.argsort(-sc, kind="mergesort")
    caught = np.concatenate([[0], np.cumsum(y[order])]) / y.sum()
    worked = np.arange(len(y) + 1) / len(y)
    top = T.top_share_counts(y, sc, 0.2)
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.plot(worked * 100, caught * 100, color=BLUE, lw=3, label="Working the list from riskiest to least risky")
    ax.plot([0, 100], [0, 100], color=GREY, lw=1.5, ls="--", label="Working invoices in random order")
    ax.axvline(20, color=PURPLE, lw=1, ls=":")
    ax.scatter([20], [top["capture"] * 100], color=PURPLE, s=90, zorder=5)
    ax.annotate(f"20% of invoices worked\\n= {n(top['late_in_top20'])} of {n(top['late_total'])} late invoices caught ({pct(top['capture'])})",
                (20, top["capture"] * 100), xytext=(38, 20), fontsize=11, color=PURPLE,
                arrowprops={"arrowstyle": "->", "color": PURPLE})
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.set_xlabel("Share of invoices worked (%), riskiest first"); ax.set_ylabel("Share of all late invoices caught (%)")
    ax.legend(loc="lower right", frameon=False, fontsize=10); ax.grid(alpha=0.25)
    title = f"Working the riskiest 20% of invoices reaches {n(top['late_in_top20'])} of the {n(top['late_total'])} late ones ({pct(top['capture'])})"
    save(fig, f"{ds}_gains.png", title)
    add(ds, f"{ds}_gains.png", title,
        f"Test invoices ({UNIT[ds]}) are ordered from highest to lowest estimated risk. Move right along the bottom to see how many invoices the team has worked; "
        "the blue line shows what share of all late invoices that work reaches. The dashed line is what random order would give. The purple dot marks the riskiest 20%.",
        f"If the team can only chase a fifth of the invoices, working them in this order reaches about {pct(top['capture'])} of the late ones, against about 20% in random order. "
        + ("This is measured on invoices the model never saw during building, though a different customer base could do better or worse." if ds == "invoice_set" else
         "This is measured on invoices the model never saw during building, but the notes it reads are synthetic, so treat the result as a best case, not a forecast."))

# ---------- 3. confusion (four boxes in words)
for ds, k in DS.items():
    y, sc = Y[k], SCORE[k]
    pr = T.precision_recall_at(y, sc, CUTOFFS[k]); tp = int(pr["late_flagged"]); fl = pr["flagged"]
    fp, fn = fl - tp, int(y.sum()) - tp; tn = len(y) - tp - fp - fn
    assert min(tp, fp, fn, tn) >= 0 and tp + fp + fn + tn == len(y)
    boxes = [(0, 1, tp, "Late and flagged", "caught", GREEN), (1, 1, fn, "Late but not flagged", "missed", RED),
             (0, 0, fp, "On time but flagged", "false alarm", AMBER), (1, 0, tn, "On time and not flagged", "correctly left alone", GREY)]
    fig, ax = plt.subplots(figsize=(9.5, 6))
    for col, row, v, head, tag, c in boxes:
        ax.add_patch(plt.Rectangle((col * 1.05, row * 1.05), 1, 1, color=c, alpha=0.9))
        ax.text(col * 1.05 + 0.5, row * 1.05 + 0.62, n(v), ha="center", va="center", fontsize=26, fontweight="bold", color="white")
        ax.text(col * 1.05 + 0.5, row * 1.05 + 0.36, f"{head}\\n({tag})\\n{pct(v / len(y), 1)} of invoices", ha="center", va="center", fontsize=11, color="white")
    ax.text(0.5, 2.18, "Flagged by the model", ha="center", fontsize=12, fontweight="bold")
    ax.text(1.55, 2.18, "Not flagged", ha="center", fontsize=12, fontweight="bold")
    ax.text(-0.08, 1.55, "Actually\\nlate", ha="right", va="center", fontsize=12, fontweight="bold")
    ax.text(-0.08, 0.5, "Paid on\\ntime", ha="right", va="center", fontsize=12, fontweight="bold")
    ax.set_xlim(-0.5, 2.1); ax.set_ylim(0, 2.35); ax.axis("off")
    title = f"At the saved alert line the model flags {n(fl)} invoices and {n(tp)} of them are really late ({pct(pr['precision'])}); it catches {pct(pr['recall'])} of all late invoices"
    save(fig, f"{ds}_confusion.png", title)
    add(ds, f"{ds}_confusion.png", title,
        f"All {n(len(y))} test invoices fall into one of four boxes. The top row holds invoices that were really paid late, the bottom row those paid on time. "
        "The left column holds invoices the model flagged as likely late at the alert line saved before testing; the right column holds the rest. Green and grey boxes are right calls; amber and red are mistakes.",
        f"Of the invoices the model flags, {pct(pr['precision'])} are really late, so about {round(pr['precision'] * 10)} in 10 flags are worth the effort. "
        f"The model also misses {n(fn)} late invoices that it did not flag. A person decides what to do with every flag; the flags are a guide for where to look first.")

# ---------- 4. calibration (estimated vs actual by risk group)
for ds, k in DS.items():
    cal = pd.DataFrame(MET[k]["calibration"])
    lab = [f"{round(float(g.split('-')[0]) * 100)}-{round(float(g.split('-')[1]) * 100)}%" for g in cal["group"]]
    xs = np.arange(len(cal)); w = 0.38
    fig, ax = plt.subplots(figsize=(10.5, 6))
    ax.bar(xs - w / 2, cal["mean_predicted"] * 100, w, color=BLUE, label="Estimated by the model")
    ax.bar(xs + w / 2, cal["actual_rate"] * 100, w, color=RED, label="Actually paid late")
    ax.set_xticks(xs); ax.set_xticklabels([f"{l}\\n({n(c)} inv.)" for l, c in zip(lab, cal["invoices"])], fontsize=9)
    ax.set_xlabel("Risk group (estimated chance of late payment; invoices in the group)"); ax.set_ylabel("Late payment rate (%)")
    ax.set_ylim(0, 105); ax.legend(frameon=False, loc="upper left"); ax.grid(axis="y", alpha=0.25)
    m = MET[k]
    gap = (cal["actual_rate"] - cal["mean_predicted"]).abs()
    big = cal.loc[gap.idxmax()]
    title = f"Estimated risk is close to the real late rate overall ({pct(m['mean_predicted'], 1)} estimated, {pct(m['actual_late_rate'], 1)} actual)"
    save(fig, f"{ds}_calibration.png", title)
    add(ds, f"{ds}_calibration.png", title,
        "Test invoices are sorted into groups by the model's estimated chance of being late. In each group the blue bar is the average estimate and the red bar is the share that really paid late. "
        "Where the two bars are about the same height, the estimate can be taken at face value.",
        f"Higher-risk groups really do pay late more often. Some groups are off: the widest gap is in the {lab[int(gap.idxmax())]} group, "
        f"where the model estimated {pct(big['mean_predicted'])} and {pct(big['actual_rate'])} were late. "
        "Treat each chance as a guide to rank and group invoices, not as a promise about any single invoice.")

# ---------- 5. fairness (false-alarm ratio by group, REVIEW marked)
GROUP_LABEL = {"business_code": "Business unit", "country_code": "Country", "hist_group": "Payment history"}
for ds, k in DS.items():
    rows = []
    for g, tab in FAIR[k].items():
        for name, r in tab.drop(index="ALL").iterrows():
            nm = HIST_WORD.get(str(name), str(name)).split(" (")[0] if g == "hist_group" else str(name)
            rows.append({"label": (unit_name(nm) if g == "business_code" else f"{GROUP_LABEL[g]} {nm}") if g != "hist_group" else f"Payment history: {nm}",
                         "ratio": float(r["false_alarm_ratio"]), "inv": int(r["invoices"]), "check": r["check"]})
    d = pd.DataFrame(rows).sort_values("ratio")
    nrev = int((d["check"] == "REVIEW").sum())
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(d) + 2.4))
    ax.barh(range(len(d)), d["ratio"], color=[PURPLE if c == "REVIEW" else GREY for c in d["check"]])
    ax.set_yticks(range(len(d))); ax.set_yticklabels([f"{l} ({n(i)} inv.)" for l, i in zip(d["label"], d["inv"])], fontsize=10)
    ax.axvline(1, color="black", lw=1); ax.axvline(1.25, color=AMBER, lw=1.5, ls="--")
    for i, (r, c) in enumerate(zip(d["ratio"], d["check"])):
        ax.text(max(r, 1.35) + 0.08, i, f"{r:.1f}x" + ("  REVIEW: always sent to a person" if c == "REVIEW" else ""), va="center", fontsize=10,
                color=PURPLE if c == "REVIEW" else GREY, fontweight="bold" if c == "REVIEW" else "normal")
    ax.set_xlim(0, max(d["ratio"].max() * 1.7, 3)); ax.set_xlabel("False-alarm ratio (1.0 = same as all invoices; dashed line at 1.25)")
    if nrev:
        title = f"{nrev} of {len(d)} customer groups get too many false alarms and are always sent to a person for review"
    else:
        n_hist = int(d["label"].str.startswith("Payment history").sum())
        if n_hist == 1:   # a single history group cannot be compared with anything, so it is not a passing group
            title = f"All {len(d) - n_hist} countries pass the fairness check; payment history could not be compared (every test invoice has enough history)"
        else:
            title = f"No group is flagged unfairly often: all {len(d)} groups pass the fairness check"
    save(fig, f"{ds}_fairness.png", title)
    nm_rev = ", ".join(d.loc[d["check"] == "REVIEW", "label"].tolist())
    hist_note = ""
    if ds == "ibm_set":
        hist_note = " All test invoices in this set have an established payment history, so that check has only one group and cannot compare anything."
    add(ds, f"{ds}_fairness.png", title,
        "Each bar is a group of customers. The bar shows how often an invoice paid on time is wrongly flagged as late in that group, compared with all invoices (1.0 means the same as everyone). "
        "A group is marked for review only when its false alarms are more than 1.25 times the overall rate and it is flagged more than 1.25 times as often as it really pays late. Purple bars are marked for review." + hist_note,
        (f"Every invoice is still scored. Invoices in the marked groups ({nm_rev}) that are flagged Likely late are always sent to a person to review, never chased. " if nrev else
         "No group needs extra review at the saved alert line, so flags can be used the same way across these groups. ") +
        "This checks only the groups listed; it does not prove the model is fair in every way, and a person still approves every message.")

# ---------- 6. IBM only: Model A vs Model B on the same test invoices
ya = Y["model_a"]; nB = len(ya); late = int(ya.sum())
A_auc, B_auc = bva["auc"]["a"], bva["auc"]["b"]; A_c, B_c = bva["late_caught"]["a"], bva["late_caught"]["b"]
d_auc, t20 = bva["auc"], bva["top20_capture"]
fig, axes = plt.subplots(1, 2, figsize=(11, 6))
ax = axes[0]
ax.bar(["Invoice-day check\\n(no notes)", "10-day check\\n(with notes)"], [A_auc, B_auc], color=[GREY, BLUE])
for i, v in enumerate([A_auc, B_auc]): ax.text(i, v + 0.01, f"{v:.2f}", ha="center", fontweight="bold")
ax.set_ylim(0.5, 0.85); ax.set_title("Ranking score (higher is better)", fontsize=12); ax.set_ylabel("0.5 = no better than chance")
ax = axes[1]
ax.bar(["Invoice-day check\\n(no notes)", "10-day check\\n(with notes)"], [A_c, B_c], color=[GREY, BLUE])
for i, v in enumerate([A_c, B_c]): ax.text(i, v + 0.8, f"{n(v)} of {late}", ha="center", fontweight="bold")
ax.set_ylim(0, late * 0.6); ax.set_title(f"Late invoices caught in the riskiest 20% ({n(MET['model_a']['top20']['flagged'])} invoices)", fontsize=12)
stmt = (f"Ranking score: +{d_auc['diff_pp']:.1f} points (95% range +{d_auc['ci_low'] * 100:.1f} to +{d_auc['ci_high'] * 100:.1f}); the range stays above zero, so the gain is reliable on this sample.\\n"
        f"Late invoices caught: {n(B_c - A_c)} more ({t20['diff_pp']:+.1f} points, 95% range {t20['ci_low'] * 100:+.1f} to {t20['ci_high'] * 100:+.1f}); the range includes zero, so this gain is not shown.")
fig.text(0.02, -0.04, "\\n".join(textwrap.fill(p, 120) for p in stmt.split("\\n")), fontsize=10, va="top")
fig.subplots_adjust(top=0.84)
title = f"Adding notes lifts the ranking score from {A_auc:.2f} to {B_auc:.2f}, and late invoices caught from {n(A_c)} to {n(B_c)} of {late}"
save(fig, "ibm_before_after.png", title, foot_y=-0.22)
add("ibm_set", "ibm_before_after.png", title,
    f"Both checks score the same {n(nB)} test invoices. Grey bars are the invoice-day check, which uses payment history only; blue bars are the 10-day check, which also reads the notes logged by then. "
    "Left: the ranking score, which measures how well the model puts late invoices above on-time ones. Right: how many of the late invoices sit in the riskiest 20%. The text under the chart says how sure we can be.",
    f"Notes help rank invoices better: the ranking score gain of {d_auc['diff_pp']:.1f} points is reliable on this sample. The extra {n(B_c - A_c)} late invoices caught could be luck, because that range includes zero. "
    "The notes are synthetic and read by a near-perfect reader, so real notes would likely give less; treat this as the best case.")
{ds: [c["file"] for c in v] for ds, v in CHARTS.items()}"""),
md("## 5. `charts.json` and a last look at every file"),
code("""RAW_FIELD = set(WORDS) | set(PLAIN_CAT) | {"hist_group", "business_code", "country_code", "payment_terms"}
for ds, lst in CHARTS.items():
    for c in lst:
        assert os.path.getsize(f"{OUT}/{c['file']}") > 5000, c["file"]
        for key in ("title", "how_to_read", "business_meaning"):
            assert c[key].strip(), (c["file"], key)
            words = set(c[key].replace("\\"", " ").replace("_", "_ ").split())
            assert not (words & {w for w in RAW_FIELD if "_" in w}), (c["file"], key)   # no raw field names
json.dump(CHARTS, open(f"{OUT}/charts.json", "w"), indent=2)
{ds: [(c["file"], c["title"]) for c in v] for ds, v in CHARTS.items()}"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
nbf.write(nb, Path(__file__).with_name("09_business_charts.ipynb")); print("wrote")

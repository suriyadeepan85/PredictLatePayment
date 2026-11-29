"""Builds notebooks/07_stage2_models.ipynb. Run: python notebooks/build_stage2_notebook.py"""
import nbformat as nbf
from pathlib import Path
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# 07 · Stage 2 on IBM: what could the notes add?

Three models on the **same IBM invoices**, scored 10 days before the due date, **only for invoices still unpaid on that day** (D-103):

| Model | Inputs | Use |
|---|---|---|
| **Model A** | Amount, paperless, country, payment history (frozen at the invoice date) | Yardstick: no notes (D-071) |
| **Model B (Stage 2)** | Model A inputs + note signals S1 to S7 | The app (D-064) |
| **Ceiling** | Model A inputs + the real Disputed flag | Evaluation only (D-073) |

**Why a curve, not one number (D-104).** The notes are synthetic, so how much they help depends on an assumption: what share of disputes is already written down by the Stage 2 day. Section 3 varies that share from 0% to 100% and shows Model B's result at each. The app uses 70% (A-008).

**What the curve measures, honestly (review 2026-11-28, S2-02, S2-03):** the value of *knowing early that a dispute was logged*, read by a near-perfect reader. Most of the gain comes from a dispute note existing at all; the rules-based reader was written by the same hand as the templates. How well real note reading does is a separate question that the Claude Haiku reader on Bedrock will answer.

**Folds:** fold 1 trains on very few invoices and every model, the ceiling included, scores near chance there (a cold start). Headline figures use folds 2 to 4; all-fold averages are shown too. Model B figures are averaged over 5 note generations (seeds), because the dataset is small.

Training period only (before July 1, 2013); the test set is kept for the Evaluator. Needs the raw IBM file; notebook 05 is not required."""),
code("""import sys, warnings; sys.path.insert(0, ".."); warnings.filterwarnings("ignore", message="Using the public demo salt")
import json, joblib, os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import mlflow
from src.data.load import load_b, CUT_B, SHA_B
from src.data.notes_generate import generate_notes
from src.data.masking import load_rules, mask_notes
from src.features.notes import extract, aggregate
from src.model import train as T
from src.model import tracking

b = load_b("../data/raw/ibm_ar.csv")
CFG = load_rules("../config/masking.yaml")
INPUTS = T.ibm_inputs()

def build(noted_share, seed=42):
    raw, contacts = generate_notes(b, seed=seed, late_noted_share=1 - noted_share)
    masked = mask_notes(raw, contacts, CFG)
    feats = aggregate(masked, extract(masked), b)
    d = T.stage2_population(T.ibm_frame(b, feats))
    return d[d["set"] == "train"]

SEEDS = [42, 7, 123, 2024, 99]
train = build(0.7)   # seed 42: used for Model A, the ceiling (no notes) and the final saved models
print(f"Stage 2 training population (unpaid on the Stage 2 date): {len(train):,} invoices, late rate {train['late'].mean():.3f}")

def validate(tr, name, kinds):
    num, cat = INPUTS[name]
    return T.rolling_validation(tr, n_splits=4, kinds=kinds, numeric=num, categorical=cat, label=name)

def summarise(r):
    cols = ["auc", "pr_auc", "top20_capture", "mean_pred", "actual_rate"]
    return pd.concat({"folds 2-4": r[r["fold"] > 1].groupby(["inputs", "model"])[cols].mean(),
                      "all folds": r.groupby(["inputs", "model"])[cols].mean()}, axis=1).round(3)"""),
md("## 1. Rolling validation at the default assumption (70% of disputes noted by the Stage 2 day)"),
code("""parts, lasts = [], []
for name, kinds in [("model_a", ("baseline", "logistic", "xgboost")), ("ceiling", ("logistic", "xgboost"))]:
    r, last = validate(train, name, kinds); parts.append(r)
    lasts.append(last if not lasts else last[[c for c in last.columns if c.startswith(name + "_")]])
for seed in SEEDS:                                  # Model B depends on the note generation: average over seeds
    r, last = validate(train if seed == 42 else build(0.7, seed), "model_b", ("logistic", "xgboost"))
    parts.append(r.assign(seed=seed))
    if seed == 42:
        lasts.append(last[[c for c in last.columns if c.startswith("model_b_")]])
results = pd.concat(parts)
last_valid = pd.concat(lasts, axis=1)
summarise(results)"""),
code("""lr = results[(results["model"] == "logistic") & (results["fold"] > 1)].groupby("inputs")["auc"].mean()
lr_all = results[results["model"] == "logistic"].groupby("inputs")["auc"].mean()
share = lambda v: (v["model_b"] - v["model_a"]) / (v["ceiling"] - v["model_a"])
print(f"Folds 2-4, logistic regression AUC: Model A {lr['model_a']:.3f}, Model B {lr['model_b']:.3f} (5 note generations), ceiling {lr['ceiling']:.3f}")
print(f"At 70% noted, knowing about logged disputes recovers {share(lr):.0%} of the ceiling's gain (all folds: {share(lr_all):.0%})")"""),
md("## 2. Fairness, Model B, last fold (D-102): country code and history group"),
code("""def fairness(group):
    return T.fairness_table(last_valid, "model_b_logistic", group)   # same D-102 code as notebook 06

fair = {g: fairness(g) for g in ["country_code", "hist_group"]}
fair["country_code"].round(3)"""),
code("""fair["hist_group"].round(3)"""),
code("""# The app reads these tables (D-102)
os.makedirs("../models", exist_ok=True)
report = T.fairness_report(fair, model="model_b_logistic",
                           fold="4 (last rolling-validation fold, training period; note generation seed 42, 70% noted)")
json.dump(report, open("../models/stage2_fairness.json", "w"), indent=2)
print("wrote ../models/stage2_fairness.json")"""),
md("## 2b. Fairness, Model A, same fold and invoices (D-102; spec app.md 2.1)"),
code("""fair_a = {g: T.fairness_table(last_valid, "model_a_logistic", g) for g in ["country_code", "hist_group"]}
report_a = T.fairness_report(fair_a, model="model_a_logistic",
                             fold="4 (last rolling-validation fold, training period; same invoices as Model B)")
json.dump(report_a, open("../models/stage2a_fairness.json", "w"), indent=2)
print("wrote ../models/stage2a_fairness.json")
pd.concat(fair_a).round(3)"""),
md("""**Note on the rule:** about 43% of these invoices are late but only 20% are flagged, so a group's flag rate rarely exceeds 1.25 times its own late rate. The second condition of D-102 therefore almost never triggers here (open item Q-020)."""),
md("""## 3. The what-if curve: gain from notes against the share of disputes noted by the Stage 2 day

For each share, the notes are regenerated with the same seed, masked, read, and Model B is re-validated. Model A and the ceiling don't use notes, so they stay flat."""),
code("""rows = []
for share in [0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.0]:
    for seed in SEEDS:
        tr = build(share, seed=seed)
        num, cat = INPUTS["model_b"]
        r, _ = T.rolling_validation(tr, n_splits=4, kinds=("logistic",), numeric=num, categorical=cat, label="model_b")
        r = r[r["fold"] > 1]
        rows.append({"noted_share": share, "seed": seed, "model_b_auc": r["auc"].mean(), "model_b_pr_auc": r["pr_auc"].mean()})
runs_curve = pd.DataFrame(rows)
curve = runs_curve.groupby("noted_share")[["model_b_auc", "model_b_pr_auc"]].mean().reset_index()
curve["auc_min"] = runs_curve.groupby("noted_share")["model_b_auc"].min().values
curve["auc_max"] = runs_curve.groupby("noted_share")["model_b_auc"].max().values
curve["share_of_ceiling_gain"] = (curve["model_b_auc"] - lr["model_a"]) / (lr["ceiling"] - lr["model_a"])   # folds 2-4
curve.round(3)"""),
md("## 4. Chart"),
code("""sns.set_theme(style="white", font_scale=0.95)
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6), dpi=150)
x = curve["noted_share"] * 100
ax[0].fill_between(x, curve["auc_min"], curve["auc_max"], color="#2a6fdb", alpha=0.15, lw=0, label="Range over 5 note generations")
ax[0].plot(x, curve["model_b_auc"], marker="o", color="#2a6fdb", lw=2.5, label="Model B (with notes), average")
ax[0].axhline(lr["model_a"], color="#9aa3ad", lw=2, ls="--", label=f"Model A, no notes ({lr['model_a']:.2f})")
ax[0].axhline(lr["ceiling"], color="#1b2a4a", lw=2, ls="--", label=f"Ceiling, true dispute flag ({lr['ceiling']:.2f})")
ax[0].set_ylim(lr["model_a"] - 0.03, lr["ceiling"] + 0.05)
ax[0].axvline(70, color="k", lw=1, ls=":"); ax[0].text(71, lr["model_a"] - 0.025, "app default (70%)", fontsize=8)
ax[0].set_xlabel("Disputes logged by the Stage 2 day (%)"); ax[0].set_ylabel("AUC (rolling validation, folds 2-4)")
ax[0].set_title("1. Knowing about disputes early: value vs how early they're logged", loc="left", fontweight="bold")
ax[0].legend(frameon=False, loc="upper left", fontsize=8.5)
y = last_valid["late"].to_numpy()
COL = {"model_a": "#9aa3ad", "model_b": "#2a6fdb", "ceiling": "#1b2a4a"}
NAME = {"model_a": "Model A (no notes)", "model_b": "Model B (notes, 70% noted)", "ceiling": "Ceiling (true dispute flag)"}
for m in ["model_a", "model_b", "ceiling"]:
    order = np.argsort(-last_valid[f"{m}_logistic"].to_numpy(), kind="stable")
    ax[1].plot(np.arange(1, len(y) + 1) / len(y) * 100, np.cumsum(y[order]) / y.sum() * 100, color=COL[m], lw=2, label=NAME[m])
ax[1].plot([0, 100], [0, 100], ls=":", c="k", lw=1, label="Random")
ax[1].set_title("2. Late invoices caught vs invoices worked (fold 4)", loc="left", fontweight="bold")
ax[1].set_xlabel("Share of invoices worked, riskiest first (%)"); ax[1].set_ylabel("Share of late invoices caught (%)")
ax[1].legend(frameon=False, loc="lower right", fontsize=9)
fig.text(0.01, 0.005, "Logistic regression; IBM invoices still unpaid on the Stage 2 date, training period. Synthetic notes read by a near-perfect rules-based stand-in: an upper bound on note reading.", fontsize=9)
sns.despine(fig); fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("../docs/img/stage2_notes_curve.png"); plt.show()"""),
md("## 5. Train final models at the default assumption, save, log to MLflow"),
code("""tracking.setup(root=".."); mlflow.set_experiment("late-payment-stage2-ibm")
known = T.known_by(train, CUT_B)
print(f"Usable training invoices (paid before Jul 1, 2013): {len(known):,} of {len(train):,}")
os.makedirs("../models", exist_ok=True)
runs = {}
for name, (num, cat) in INPUTS.items():
    for kind in ["logistic", "xgboost"]:
        model, _, extra = T.fit_predict(kind, known, known.head(1), num, cat)
        path = f"../models/{name}_{kind}.joblib"
        joblib.dump({"model": model, "numeric": num, "categorical": cat, **extra}, path)
        sel = results[(results["inputs"] == name) & (results["model"] == kind) & (results["fold"] > 1)]
        m = sel[["auc", "pr_auc", "top20_capture"]].mean()
        card = {"model": f"{name}_{kind}", "data_sha256": SHA_B, "rows": len(known), "inputs": num + cat,
                "population": "invoices unpaid on the Stage 2 date (D-103)",
                "use": {"model_a": "yardstick", "model_b": "app (Stage 2)", "ceiling": "evaluation only"}[name],
                "notes": "synthetic, 70% of disputes noted by the Stage 2 day, rules-based reader; trained on note generation seed 42",
                "validation_folds": "2-4 (fold 1 is a cold start); model_b averaged over 5 note generations",
                "validation": {k: round(float(v), 4) for k, v in m.items()}, "test_set": "not used"}
        json.dump(card, open(path.replace(".joblib", ".json"), "w"), indent=2)
        runs[f"{name}_{kind}"] = tracking.log_run(f"{name}_{kind}", {"rows": len(known), "noted_share": 0.7},
                                                  {f"cv_{k}": v for k, v in m.items()}, artifacts=[path], card=card)
pd.Series(runs, name="mlflow_run_id")"""),
md("""## 6. Evidence figures for the app (`models/validation_metrics.json`, spec app.md 2.2)

Model A and Model B (logistic regression, the two models the app scores) on the **same** fold-4 invoices (note generation seed 42, 70% noted): counts, precision and recall at each model's default high cut-off (D-105), calibration groups, and the Model A vs Model B differences with a paired bootstrap interval (1,000 resamples of the same invoices, seed 42). Stage 1 entries are written by notebook 06; this cell adds the Stage 2 entries. The test set is not used."""),
code("""from src.model.predict import file_sha256
FOLD2 = "4 (last rolling-validation fold, training period; note generation seed 42, 70% noted)"
y4 = last_valid["late"].to_numpy()
evidence, integrity = {}, {}
for name in ["model_a", "model_b"]:
    card = json.load(open(f"../models/{name}_logistic.json"))
    e = T.evidence_metrics(y4, last_valid[f"{name}_logistic"], FOLD2, card["validation"])
    evidence[name] = e
    lim = [f"Probabilities run low: mean predicted {e['mean_predicted']:.3f} against an actual late rate of {e['actual_late_rate']:.3f} on this fold (D-100, D-112)",
           f"Small fold: {e['invoices']:,} invoices; validation on the training period only, test-set figures come from the Evaluator",
           "The IBM set is a different set of invoices from Stage 1; figures are not compared across stages"]
    if name == "model_b":
        lim = ["Notes are synthetic, anchored to real dispute events, with 70% of disputes noted by the Stage 2 day (A-008)",
               "Notes are read by a near-perfect rules-based stand-in, so the gain from notes is an upper bound on real note reading (D-111)",
               "Figures are for the note generation (seed 42) the app's model was trained on; the card's fold-averaged figures average 5 generations (D-112)"] + lim
    integrity[name] = {
        "evaluation_period": f"Invoice dates {last_valid['invoice_date'].min():%Y-%m-%d} to {last_valid['invoice_date'].max():%Y-%m-%d} (fold 4)",
        "data_cutoff": (f"Fold 4 model trained on invoices paid before {last_valid['invoice_date'].min():%Y-%m-%d}; "
                        f"the saved model on invoices dated and paid before {CUT_B:%Y-%m-%d}"),
        "outcome_definition": "paid more than 3 days after the due date",
        "model_version": {"model": f"{name}_logistic", "bundle_sha256": file_sha256(f"../models/{name}_logistic.joblib"),
                          "data_sha256": card["data_sha256"]},
        "population": (f"The IBM set (public data), training period, invoices still unpaid on their Stage 2 date (D-103); "
                       f"last validation fold: {e['invoices']:,} invoices, {e['late']:,} late"),
        "method": "time-based rolling validation, last fold",
        "test_set_status": "not yet evaluated",
        "limitations": lim,
    }
cmp = T.b_vs_a(y4, last_valid["model_a_logistic"], last_valid["model_b_logistic"], resamples=1000, seed=42)
T.merge_json("../models/validation_metrics.json", {**evidence, "b_vs_a": cmp, "integrity": integrity})
for name, e in evidence.items():
    t = e["top20"]
    print(f"{name}: AUC {e['auc']:.3f}, PR-AUC {e['pr_auc']:.3f}; high cut-off {e['high_cutoff']:.4f}: precision {e['precision_high']:.3f}, recall {e['recall_high']:.3f}; "
          f"top 20%: {t['late_in_top20']} of {t['late_total']} late = {t['capture']:.1%}")
pd.DataFrame({k: v for k, v in cmp.items() if k in T.EVIDENCE_METRICS}).T"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
nbf.write(nb, Path(__file__).with_name("07_stage2_models.ipynb")); print("wrote")

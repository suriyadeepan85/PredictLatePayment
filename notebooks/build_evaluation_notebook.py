"""Builds notebooks/08_evaluation.ipynb (T-027). Run: python notebooks/build_evaluation_notebook.py
then: jupyter nbconvert --to notebook --execute --inplace notebooks/08_evaluation.ipynb"""
import nbformat as nbf
from pathlib import Path
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# 08 · One-time test-set evaluation (G3)

The Evaluator scores the **frozen, saved models** once on their held-out test sets (`specs/agents/evaluator.md`). Nothing is trained or tuned here.

| Set | Test population (data contract section 9) | Models |
|---|---|---|
| Invoice set (Kaggle) | `set == "test"`: paid invoices posted Oct 1, 2019 onward | "Late last time" baseline, Stage 1 logistic (the app), Stage 1 XGBoost (comparison) |
| IBM set | Invoice date Jul 1, 2013 onward, still unpaid on the Stage 2 date (due date minus 10 days, D-103) | Baseline, Model A (no notes), Model B (notes; the app), ceiling (Disputed flag; evaluation only) |

- High cut-offs come from `models/validation_metrics.json` (validation folds), never from the test set. The baseline and the ceiling have no saved cut-off, so they get no precision or recall at the high cut-off.
- Model B reads the committed masked notes `data/synthetic/notes_masked.csv` (note generation seed 42, 70% of disputes noted by the Stage 2 day, A-008). The notes are synthetic, anchored to real dispute events, and read by a near-perfect rules-based reader, so the Stage 2 gain is an upper bound on real note reading (D-111).
- Model versions are the SHA-256 of each saved bundle.
- The pass rules for M1 to M5 were fixed before any score was computed; they are in the docstring of `src/model/evaluate.py`.

Needs the raw files in `data/raw/` (checked by SHA-256). Writes `reports/evaluation/metrics.json`."""),
code("""import sys, json, os, warnings; sys.path.insert(0, ".."); warnings.filterwarnings("ignore")
import joblib
import numpy as np
import pandas as pd
from src.data.load import SHA_A, SHA_B
from src.model import train as T
from src.model import evaluate as E
from src.model.predict import clear_cache

ROOT = ".."
NOTES = f"{ROOT}/data/synthetic/notes_masked.csv"
NOTES_SHA = "611be44851c8b925e739ec9f52eac006862fcd1cccc541736a2c0d602fa69223"
VAL = json.load(open(f"{ROOT}/models/validation_metrics.json"))
BUNDLES = {"stage1": "stage1_logistic", "stage1_xgboost": "stage1_xgboost",
           "model_a": "model_a_logistic", "model_b": "model_b_logistic", "ceiling": "ceiling_logistic"}
CUTOFFS = {k: VAL[k]["high_cutoff"] for k in ("stage1", "stage1_xgboost", "model_a", "model_b")}
VERSIONS = {k: {"model": f, "bundle_sha256": E.sha256_of(f"{ROOT}/models/{f}.joblib"),
                "data_sha256": SHA_B if k in ("model_a", "model_b", "ceiling") else SHA_A} for k, f in BUNDLES.items()}
VERSIONS["model_b"]["notes_sha256"] = NOTES_SHA
VERSIONS["stage1_baseline"] = {"model": "late last time (rule)", "bundle_sha256": None, "data_sha256": SHA_A}
VERSIONS["ibm_baseline"] = {"model": "late last time (rule)", "bundle_sha256": None, "data_sha256": SHA_B}
# The saved bundles must be the versions validated in validation_metrics.json
for k in ("stage1", "stage1_xgboost", "model_a", "model_b"):
    assert VERSIONS[k]["bundle_sha256"] == VAL["integrity"][k]["model_version"]["bundle_sha256"], k
pd.DataFrame(VERSIONS).T"""),
md("## 1. Test populations (built and checked before any scoring)"),
code("""P = E.build_populations(ROOT, NOTES, NOTES_SHA)
a, b = P["a_test"], P["b_test"]
# Contract section 9 counts
assert len(a) == 12526 and int(a["late"].sum()) == 1690 and a["late"].notna().all()
assert len(b) == 320 and int(b["late"].sum()) == 115 and int(b["disputed"].sum()) == 102
assert (b["clear_date"] > b["stage2_date"]).all() and (b["invoice_date"] >= pd.Timestamp("2013-07-01")).all()
assert P["a_train_n"] == 24634 and P["b_train_n"] == 1278      # training rows of the saved models (model cards)
pd.DataFrame({"invoice set": [len(a), int(a.late.sum()), a.late.mean(), f"{a.invoice_date.min():%Y-%m-%d} to {a.invoice_date.max():%Y-%m-%d}", P["fills"]["stage1"]],
              "IBM Stage 2": [len(b), int(b.late.sum()), b.late.mean(), f"{b.invoice_date.min():%Y-%m-%d} to {b.invoice_date.max():%Y-%m-%d}", P["fills"]["ibm"]]},
             index=["invoices", "late", "late rate", "invoice dates", "baseline fill (training late rate)"])"""),
md("## 2. Score each model once"),
code("""def score_all(P):
    a, b = P["a_test"], P["b_test"]
    S = {"stage1_baseline": T.baseline_score(a, P["fills"]["stage1"]),
         "ibm_baseline": T.baseline_score(b, P["fills"]["ibm"])}
    for k, f in BUNDLES.items():
        bundle = joblib.load(f"{ROOT}/models/{f}.joblib")
        S[k] = E.score_bundle(bundle, a if k.startswith("stage1") else b)
    return S

def evaluate(P, S):
    a, b = P["a_test"], P["b_test"]
    ya, yb = a["late"].to_numpy(), b["late"].to_numpy()
    lab_a = "test (invoice set, posted 2019-10-01 onward)"
    lab_b = "test (IBM set, invoice date 2013-07-01 onward, unpaid on the Stage 2 date; note generation seed 42, 70% noted)"
    M = {"split": "test"}
    for k in ("stage1", "stage1_xgboost", "stage1_baseline"):
        M[k] = E.split_metrics(ya, S[k], CUTOFFS.get(k), lab_a, VERSIONS[k])
        M[k]["card_validation"] = VAL[k]["card_validation"] if k in VAL else None
    for k in ("model_a", "model_b", "ceiling", "ibm_baseline"):
        M[k] = E.split_metrics(yb, S[k], CUTOFFS.get(k), lab_b, VERSIONS[k])
        M[k]["card_validation"] = VAL[k]["card_validation"] if k in VAL else None
    M["b_vs_a"] = T.b_vs_a(yb, S["model_a"], S["model_b"], resamples=1000, seed=42)
    M["stage1_vs_baseline"] = T.b_vs_a(ya, S["stage1_baseline"], S["stage1"], resamples=1000, seed=42)
    M["ceiling_recovery"] = {m: T._num(E.ceiling_recovery(M["model_a"][m], M["model_b"][m], M["ceiling"][m]))
                             if E.ceiling_recovery(M["model_a"][m], M["model_b"][m], M["ceiling"][m]) is not None else None
                             for m in ("auc", "pr_auc")}
    rc = E.ceiling_recovery(M["model_a"]["top20"]["capture"], M["model_b"]["top20"]["capture"], M["ceiling"]["top20"]["capture"])
    M["ceiling_recovery"]["top20_capture"] = T._num(rc) if rc is not None else None
    # Fairness (D-102): flagged at the saved validation cut-off; top-20%-of-test view for information
    fair, fair_top = {}, {}
    for k, df, groups in (("stage1", a, E.STAGE1_FAIRNESS_GROUPS), ("model_a", b, E.STAGE2_FAIRNESS_GROUPS),
                          ("model_b", b, E.STAGE2_FAIRNESS_GROUPS)):
        d = df.assign(score=S[k])
        tabs = {g: T.fairness_check(E.rates_at_cutoff(d, "score", g, CUTOFFS[k])) for g in groups}
        tops = {g: T.fairness_table(d, "score", g) for g in groups}
        fair[k] = {**T.fairness_report(tabs, VERSIONS[k]["model"], "test", flag_share=None),
                   "flag_rule": f"score >= saved validation high cut-off {CUTOFFS[k]}", "review": E.any_review(tabs)}
        fair_top[k] = {**T.fairness_report(tops, VERSIONS[k]["model"], "test"), "flag_rule": "top 20% of test scores",
                       "review": E.any_review(tops)}
    M["fairness"] = fair
    M["fairness_top20_view"] = fair_top
    return M

S = score_all(P)
M = evaluate(P, S)
rows = []
for k in ("stage1_baseline", "stage1", "stage1_xgboost", "ibm_baseline", "model_a", "model_b", "ceiling"):
    e = M[k]; t = e["top20"]
    rows.append({"model": k, "invoices": e["invoices"], "late": e["late"], "AUC": e["auc"], "PR-AUC": e["pr_auc"],
                 "top-20% late caught": f"{t['late_in_top20']} of {t['late_total']}", "top-20% capture": t["capture"],
                 "cut-off": e["high_cutoff"], "flagged": e["high_counts"]["flagged"], "late flagged": e["high_counts"]["late_flagged"],
                 "precision": e["precision_high"], "recall": e["recall_high"],
                 "mean predicted": e["mean_predicted"], "actual late rate": e["actual_late_rate"]})
pd.DataFrame(rows).set_index("model")"""),
md("## 3. Calibration groups (predicted vs actual late rate)"),
code("""pd.concat({k: pd.DataFrame(M[k]["calibration"]).set_index("group") for k in ("stage1", "stage1_xgboost", "model_a", "model_b", "ceiling")}, axis=1)"""),
md("## 4. Model B minus Model A (paired bootstrap, 1,000 resamples, seed 42) and the ceiling"),
code("""cmp = pd.DataFrame({k: v for k, v in M["b_vs_a"].items() if k in T.EVIDENCE_METRICS}).T
print("Late invoices caught in the top 20%:", M["b_vs_a"]["late_caught"], "B minus A:", M["b_vs_a"]["late_caught_diff"])
print("Share of the ceiling's gain over Model A that Model B recovers:", M["ceiling_recovery"])
print("Stage 1 minus baseline:", {k: (round(v['diff'], 4), round(v['ci_low'], 4), round(v['ci_high'], 4))
                                   for k, v in M["stage1_vs_baseline"].items() if k in T.EVIDENCE_METRICS})
cmp"""),
md("## 5. Fairness (D-102) by group"),
code("""def ftable(block):
    return pd.concat({gt: pd.DataFrame(g).T for gt, g in block["groups"].items()})
for k in M["fairness"]:
    print(f"== {k}: flagged at {M['fairness'][k]['flag_rule']}; REVIEW groups: {M['fairness'][k]['review'] or 'none'}")
    display(ftable(M["fairness"][k]))
for k in M["fairness_top20_view"]:
    print(f"(information) {k}, top 20% of test scores flagged; REVIEW groups: {M['fairness_top20_view'][k]['review'] or 'none'}")"""),
md("## 6. M5: an independent second run gives the same metrics"),
code("""clear_cache()
P2 = E.build_populations(ROOT, NOTES, NOTES_SHA)
M2 = evaluate(P2, score_all(P2))
same = json.dumps(E.strip_versions(M), sort_keys=True, default=str) == json.dumps(E.strip_versions(M2), sort_keys=True, default=str)
print("identical metrics on rerun:", same)"""),
md("## 7. Criteria M1 to M5 and verdict (rules fixed in advance, `src/model/evaluate.py`)"),
code("""m1 = M["stage1"]["auc"] > M["stage1_baseline"]["auc"] and M["stage1"]["top20"]["capture"] > M["stage1_baseline"]["top20"]["capture"]
auc_cmp = M["b_vs_a"]["auc"]
m2 = E.m2_status(auc_cmp["diff"], auc_cmp["ci_low"], auc_cmp["ci_high"])
alarm = E.leakage_alarm(M["model_b"]["auc"], M["ceiling"]["auc"])
review = {k: M["fairness"][k]["review"] for k in ("stage1", "model_b")}
m4 = not any(review.values())
crit = {
  "M1": {"status": "pass" if m1 else "fail",
         "evidence": f"Stage 1 AUC {M['stage1']['auc']} vs baseline {M['stage1_baseline']['auc']}; top-20% capture {M['stage1']['top20']['capture']} vs {M['stage1_baseline']['top20']['capture']} ({M['stage1']['invoices']} invoices, {M['stage1']['late']} late)"},
  "M2": {"status": m2, "evidence": f"AUC B minus A {auc_cmp['diff']:+.4f} (95% {auc_cmp['ci_low']:+.4f} to {auc_cmp['ci_high']:+.4f}); 320 IBM test invoices, 115 late"},
  "M3": {"status": "fail" if alarm else "pass", "evidence": f"Model B AUC {M['model_b']['auc']} (alarm at {E.LEAKAGE_AUC} or above the ceiling's {M['ceiling']['auc']})"},
  "M4": {"status": "pass" if m4 else "fail", "evidence": f"D-102 REVIEW groups at the saved cut-off: {review}"},
  "M5": {"status": "pass" if same else "fail", "evidence": "second independent run (bundles reloaded, populations rebuilt) identical" if same else "rerun differs"},
}
failed = [k for k, v in crit.items() if v["status"] != "pass"]
M["verdict"] = {"criteria": crit, "failed": failed,
                "g3": "PASS" if not failed else "NOT PASSED: " + ", ".join(f"{k} {crit[k]['status']}" for k in failed),
                "decided_by": "Evaluator (fresh session, T-027), 2026-11-29; thresholds are PROPOSED and need owner approval at G3",
                "test_set_use": "first and only use of the test sets for these model versions"}
M["integrity"] = {"outcome_definition": "paid more than 3 days after the due date",
                  "invoice_set_population": "set == 'test': paid invoices posted 2019-10-01 onward (12,526; 1,690 late)",
                  "ibm_population": "invoice date 2013-07-01 onward, unpaid on the Stage 2 date (D-103) (320; 115 late; 102 disputed)",
                  "cutoffs": "saved validation high cut-offs from models/validation_metrics.json; never set on the test set",
                  "notes": "data/synthetic/notes_masked.csv, SHA-256 " + NOTES_SHA + "; synthetic, seed 42, 70% of disputes noted by the Stage 2 day; rules-based reader (upper bound)"}
os.makedirs(f"{ROOT}/reports/evaluation", exist_ok=True)
with open(f"{ROOT}/reports/evaluation/metrics.json", "w") as f:
    json.dump(M, f, indent=2, default=str)
pd.DataFrame(crit).T"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
nbf.write(nb, Path(__file__).with_name("08_evaluation.ipynb")); print("wrote")

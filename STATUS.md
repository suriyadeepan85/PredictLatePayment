# Status

**Last checkpoint:** November 28, 2026, 8 pm ET · **Due:** November 30, 2026 (owner aims to finish November 29)

## Start here (new session)
1. Read `CLAUDE.md`, this file, `OPEN_ITEMS.md`, the latest entry in `docs/session_log.md`, then `specs/README.md`.
2. **Raw data is not in git.** Ask the owner to attach `customer_invoices.csv` (Kaggle "Customer Invoices", 50k rows). The masked notes are in git (`data/synthetic/`, D-125); notebook 05 recreates everything else in about 16 seconds. The IBM file was never uploaded by the owner; an exact copy (SHA-256 verified Nov 28) is at `https://raw.githubusercontent.com/pthiagu2/DataMining/master/WA_Fn-UseC_-Accounts-Receivable.csv` (other GitHub copies differ). Notebook execution needs `pip install ipykernel` and `python3 -m ipykernel install --user --name python3`. Save them as `data/raw/customer_invoices.csv` and `data/raw/ibm_ar.csv`; `src/data/load.py` checks their SHA-256 values (contract section 1).
3. `pip install -r requirements.txt --break-system-packages`, then `python3 -m pytest -q tests` (expect 38 passed with raw data; without it, 32 passed and 6 skipped).
4. Models and MLflow runs are not in git: running notebooks 05, 06 and 07 recreates them in `models/` and `mlflow.db`.
5. Working mode (D-096): the coordinator runs the work and brings the owner only decisions.

## Where things stand
| Area | State |
|---|---|
| G1 data contract | Closed; contract v1.6 (`docs/data_contract.md`) |
| G2 features | Approved (D-080, D-099) |
| G3 models and fairness | Stage 1 and Stage 2 validated on the training period; two independent reviews done (`reports/`). Waiting: the Evaluator's test-set pass |
| Stage 1 (50k data) | Logistic regression 0.82, XGBoost 0.83 AUC (validation); calibrated (D-100). Fairness under D-102 (D-114, D-116): CA02, U013, U002 and customers with limited or no history show as "review" |
| Stage 2 (IBM) | Only invoices unpaid on the Stage 2 date (D-103). What-if curve: Model B 0.78 to 0.85 AUC as disputes logged by day −10 go from 0% to 100%; Model A 0.79, ceiling 0.87 (D-112). Upper bound: rules-based reader |
| App | Owner decisions D-117 to D-125 (voice, Nov 28): Stage 2 side by side, exposure in USD with three labels, Stage 1 logistic regression, live in-app scoring, build order, role split, new working flow. `specs/app.md` v0.4 being written on a branch; then the Stage 1 build |
| Infrastructure | Spec written (`specs/infrastructure.md`); nothing created in AWS |
| Deck | Not started |

## Next (in order)
1. `specs/app.md` v0.4 with D-117 to D-121 and `docs/business_requirements.md` folded in; owner check (D-124 step 3).
2. Stage 1 build on a branch: ML Engineer (scoring function, precompute, D-120), then App Engineer (screens); QA, review, merge.
3. Model evidence page, then Stage 2 side by side, then drafts (D-121). Drop first if short of time: capacity box, calibration chart.
4. Update `specs/infrastructure.md` (no SageMaker endpoint for the demo, model copy in S3, scoring hook) and bring it to the owner, in parallel with the build.
5. Evaluator pass on both test sets (`specs/agents/evaluator.md`), then hosting, demo script and deck.

**Time risk:** with about a day left, protect a working, hosted Stage 1 demo first (build order D-052). If hosting isn't approved in time, fall back to a local run and say so in the deck.

## Waiting for the owner
0. Confirm or reject the contract v1.6.1 edit (D-115); Q-020; the updated infrastructure spec (coming)
1. Approve `specs/infrastructure.md` and do owner steps 2, 3 and 5 to 9 (section 3)
2. Q-001: owner proceeds and accepts the risk (Nov 28); organizers' reply still welcome
3. Approve the coordinator spec (human-owned, `specs/agents/coordinator.md`)
4. D-109 (routine notes on every invoice) and Q-020 (fairness rule at high late rates; confirmed on rebuild: country 406 at 3.2 times the false-alarm rate passes, D-116)
5. Q-014: copy the system spec into the repo (recommended)
6. **Decisions still PROPOSED** (only the owner can approve, reject or supersede; a new session should not treat these as settled). Grouped for batch approval:
   - **Business definitions you have stated but not formally approved:** D-003 (no client data), D-005 (no unfair flagging), D-010 (datasets), D-011 (raw data not in git), D-012 (late = more than 3 days; "change the grace period to 3 days"), D-013 (split at October 1, 2019), D-015 (drop 131 invoices), D-016 (terms from the baseline date), D-017 (mask names), D-050 to D-052 (notes in scope, two predictions, build order)
   - **Ways of working:** D-006, D-008, D-009, D-018, D-053 to D-055, D-060, D-076 to D-078 (methodology and rebuild goal), D-097 (change control), D-098 (three-point review), D-106 to D-108 (session log, reviewer spec, context packaging)
   - **Technical, within approved specs:** D-021, D-031, D-089, D-092, D-111
   - **Need an explicit call:** D-109 (routine notes on every invoice); and possibly superseded, owner to confirm: D-014 by D-063, D-020 by D-084, D-030 in part by D-082

## Done (summary)
Profiling (notebooks 01 to 03); features (04); notes generation, masking and reader (05); Stage 1 (06); Stage 2 with what-if curve (07); 36 tests; data contract v1.6; feature, note-feature and infrastructure specs; coordinator and role specs including reviewer; change control and review process; good versions in `docs/good_versions.md`.

## Done (Dec 10 to 11)
- Merged `genai-drafts` to main (a0d3821): AI reminder draft and call brief on Invoice detail, through the Anthropic API with masked fields only, template fallback, code checks, session cap (spec section 14; D-165 to D-168; T-043 to T-046). 410 tests pass; QA Major fixed in round 1, review Major fixed in round 2. Copy icon kept (QA m3).
- Deploy package v3.2 built from main and smoke-tested in a clean environment (all pages, both datasets, both views, drafts with no key, 0 exceptions).

## Waiting for the owner
- Upload deploy package v3.2 to the private `late-payment-risk-app` repo; add Streamlit secrets `ANTHROPIC_API_KEY` (and optional `AI_MODEL`); set a monthly spend limit on the key.
- Check the live app with the real key: model ID works, draft and brief quality, how often the checks block.

## Done (Nov 30, evening)
- Merged `ui-dual-lens` to main (1c81f21): dual-lens view (IT default), High/Medium/Low risk labels, IBM score switch, status strip, goal line, Actions page with simulated send (T-039 to T-042; D-155 to D-162). 335 tests pass; QA and review: no Major findings.
- Deploy package rebuilt from main and smoke-tested in a clean environment (all pages, both datasets, both views, 0 exceptions); owner uploads it to the private `late-payment-risk-app` repo.

## Done (Dec 1, early)
- Known limits accepted as A-011 to A-013; reviewer role file updated (D-164).
- Decks (`docs/presentation/`) and the proposal doc use High, Medium and Low risk, the two views, the Actions page and simulated send; deck screenshots retaken from the new app.

## Start here (new session)
1. Read `CLAUDE.md`, this file, `OPEN_ITEMS.md`, the latest entry in `docs/session_log.md`, then `specs/README.md`.
2. **Raw data is not in git.** Ask the owner to attach `customer_invoices.csv` (Kaggle "Customer Invoices", 50k rows). The masked notes are in git (`data/synthetic/`, D-125); notebook 05 recreates everything else in about 16 seconds. The IBM file was never uploaded by the owner; an exact copy (SHA-256 verified Nov 28) is at `https://raw.githubusercontent.com/pthiagu2/DataMining/master/WA_Fn-UseC_-Accounts-Receivable.csv` (other GitHub copies differ). Notebook execution needs `pip install ipykernel` and `python3 -m ipykernel install --user --name python3`. Save them as `data/raw/customer_invoices.csv` and `data/raw/ibm_ar.csv`; `src/data/load.py` checks their SHA-256 values (contract section 1).
3. `pip install -r requirements.txt --break-system-packages`, then `python3 -m pytest -q tests` (expect 204 passed and 1 xfailed with raw data and models; tests needing them skip otherwise). Then `python3 -m app.precompute` writes `app/data/`; run the app with `APP_PASSWORD=... streamlit run app/streamlit_app.py`.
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
| App | **First UX cut merged** (Nov 29, D-149 to D-153): dataset lock, go-live replay (today's date, display-only date shift), Run today's batch, one-screen invoices, beginner walkthrough, 11 business charts with explanations (notebook 09, test figures), trust and limits, plain words. Evidence page leads with test figures (T-028). QA T-032, reviews T-035, T-038 passed. 281 tests |
| Infrastructure | Spec written (`specs/infrastructure.md`); nothing created in AWS |
| Deck | Not started |

## Next (in order)
1. Second merge (D-149), only on the owner's instruction: worklist, lead time, dollar value caught, simulated send (needs a D-031 decision), calculator (needs Q-004).
2. Judges' link (D-148): Streamlit Community Cloud app from a separate private GitHub repo holding the deploy package (code, 3 models, masked app data); main repo unchanged. Refresh that repo after each change. AWS Lightsail after the hackathon.
3. Evaluator pass on both test sets (`specs/agents/evaluator.md`; fresh session, test sets touched once), then the evidence page switches to test figures.
4. Hosting: owner AWS steps (`specs/infrastructure.md` section 3), then DevOps Engineer writes the Dockerfile, Makefile and Terraform; review; owner runs plan, apply, deploy.
5. D-128 decision point: after hosting and the Evaluator, ask the owner about the SageMaker pipeline and endpoint.
6. Demo script and deck; update the Claude Doc "Late Payment Prototype v2".

**Time risk:** due November 30. Hosting depends on the owner's AWS steps.

## Waiting for the owner
0. AWS owner steps in `specs/infrastructure.md` section 3 (blocks hosting)
1. Allow aggregate charts under `docs/img/` (QA m4, recommended) or remove them; Model A caption wording on the evidence page (review T-025 n2); Q-022 (security scanners now); D-115 (contract v1.6.1 edit); Q-020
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

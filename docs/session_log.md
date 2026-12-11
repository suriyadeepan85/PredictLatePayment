# Session log

A short, dated summary of each working session (D-106). It gives a fresh session the story behind the records. **The records are the authority:** decisions are in `DECISIONS.md`, questions and assumptions in `OPEN_ITEMS.md`, the current state in `STATUS.md`. This log only gives context, and it isn't a transcript.

## Before November 26: planning (voice and text)
- **Idea:** predict late invoice payments so receivables teams can act before the due date. Today's dunning only starts after it. The hackathon is due November 30, 2026; the deliverables are a deck and a working application; the judges are delivery leaders and AI practice heads.
- **Data:** no client data. Public data only: Customer Invoices (50k, Kaggle) and the IBM accounts-receivable sample. Customer names are masked.
- **Ways of working:** a light, spec-driven build. Claude builds, the owner approves at gates G1, G2, G3 and G6. Product spec v2 lives in a Claude Doc; build specs live in the repo (D-001 to D-009, D-007 methodology).
- **Profiling:** Customer Invoices profiled, grace period set at 3 days (D-012). The data contract was drafted.

## November 26
- **Scope (voice):** note features back in scope; two predictions, at the invoice date and 10 days before the due date; nothing dropped; build order set (D-050 to D-052).
- **Data contract:** v1.2 to v1.4. Two models, Stage 1 on the 50k data and Stage 2 on IBM (D-059). History groups 0 / 1-4 / 5+ (D-061). Notes linked by customer, with the generation mix (D-064 to D-067). IBM split (D-068). G1 closed (D-075).
- **Comparison models:** Model A without notes (D-071) and a ceiling model with the dispute flag (D-073). Seven note signals (D-074).
- **Methodology:** the owner's methodology attached; adopted as the target (D-076 to D-078); role specs written as decisions are made (D-079).
- **Features:** G2 spec and notebook 04 built.

## November 27
- **Approvals (voice):** G2 approved (D-080).
- **Hosting:** the app must be hosted, and judges use it on their own (D-082). Lightsail plus a SageMaker serverless endpoint, with a fallback model (D-083); App Runner closed to new customers.
- **Training process:** SageMaker Pipeline plus open-source MLflow (D-084). Adjustable risk bands (D-085).
- **Infrastructure:** Terraform with S3 native locking (D-086). Owner and agent security split (D-087). Fake personal details in the notes plus rules-based one-way masking (D-088). Infrastructure spec written.
- **Built:** Stage 1 trained (notebook 06); notes generated, masked and read (notebook 05); IBM models (notebook 07).
- **Process:** the coordinator runs the work and asks only for decisions (D-096). Change control (D-097) and three-point review (D-098) written.
- **Independent review:** 1 blocker (the Stage 2 claim was circular) and 8 major findings. Technical fixes applied and approved (D-099).
- **Owner decisions (text):** tightened fairness rule (D-102); Stage 2 scores only invoices still unpaid (D-103); honest notes plus a what-if curve (D-104); default risk bands (D-105); D-001 and D-004 superseded.
- **Open:** Q-001 (organizers' approval of the personal account), Q-003 (Bedrock credits), approval of `specs/infrastructure.md`, the coordinator spec, Q-014 (system spec in the repo).
- **Next:** rebuild Stage 2 under D-103 and D-104; the Streamlit app; the evaluator pass; deployment.

## November 28 (after midnight)
- Owner asked how the reviewer runs per task and how context is handled; written as D-108 (task briefs, handoff reports, risk-based review frequency; `tasks/TEMPLATE.md`).
- Stage 2 rebuilt: only invoices unpaid on the Stage 2 date; varied note wording; 30% of disputes noted late; routine notes on every invoice (found and removed an artifact, D-109); what-if curve averaged over 3 note generations (D-110).
- Waiting: D-109 approval (contract section 6 wording), infrastructure spec, coordinator spec, Q-001.
- Second review (Stage 2 only): R-01 and R-02 confirmed fixed; note count still hinted at disputes, cold-start fold dragged averages, specs lagged code. Fixed in D-111; results D-112. New question Q-020 on the fairness rule.

## November 28, 4 pm: handoff to a new session
- The owner asked to continue in a new conversation. `STATUS.md` was rewritten with a "Start here" section (raw data must be re-attached; models are recreated by notebooks 05 to 07).
- Next: `specs/app.md`, then the Streamlit app; then the evaluator pass; deployment only after the infrastructure spec and Q-001 are approved.
- Owner asked to verify the STATUS rewrite lost nothing needed. A line-by-line diff showed three removals: the day plan (kept out: stale and superseded by the ordered Next list), history in Done (kept out: lives in DECISIONS.md and this log), and the reminder about PROPOSED records (restored, grouped; 37 decisions still await formal approval).


## November 28, evening: new coordinator session
- Consistency check: tests 30 passed, 6 skipped (raw data not attached). Found: contract v1.6.1 edited without recorded owner approval (D-115); `specs/README.md` stale (contract v1.4, features "waiting"); notebook 06 still on the superseded D-022 fairness rule (fixed, D-114); Q-003 to Q-007 open but not in STATUS.
- Raw data files were not received; notebooks 05 to 07 not re-run.
- Tasks T-001 to T-006 under D-108 (builder and reviewer sub-agents, briefs in `tasks/`, reports in `reports/`): `specs/app.md` drafted, reviewed (1 blocker: Model A scoring in the app against D-071; 7 major), revised, re-reviewed (0 blocker, 4 major), revised to v0.3. Fairness code shared and saved to files; 32 passed, 6 skipped.
- Coordinator settlements recorded as D-113. New question Q-021 (9-hour estimate, cut line at 6.25 hours).
- Waiting: approval of `specs/app.md` v0.3 and Q-021, D-115, raw data, plus earlier items.
- Raw data: owner attached the Kaggle invoices file (SHA-256 match). The owner had never uploaded the IBM file; an exact SHA-256 copy was found on GitHub (source in `STATUS.md`). 38 tests pass. Notebooks 05 to 07 re-run (ipykernel installed); figures reproduce; D-102 fairness results recorded as D-116.
- Voice sessions with the owner (Nov 28, about 5 to 7:30 pm): walked through the app spec and the business-level agent's requirements (`docs/business_requirements.md`). Owner approved D-117 (Stage 2 "History only" vs "History plus notes", amends D-071), D-118 (exposure in USD, three labels, amends D-085 wording), D-119 (Stage 1 logistic regression), D-120 (live in-app scoring with a hook for SageMaker later), D-121 (build order; resolves Q-021), D-122 (App Engineer role), D-123 (Reviewer as its own role), D-124 (working flow: branch, owner check, QA, review, one merge), D-125 (masked notes in git; contract v1.7). Q-001: owner proceeds and accepts the risk. Recorded default cut-offs and the currency gap (D-126). Task files T-001 to T-006 marked COMPLETED.
- Voice, about 8 pm: owner approved D-127 (app spec v0.4 go; template draft from the start, drafts never dropped), A-009 (0.75 USD per CAD), D-128 (D-084 option C), D-129 (D-083 in-app model main path), D-130 (infrastructure spec v0.3 plus Bedrock steps), D-131 (token rules, coordinator section 17), D-132 (five full-build drafts in `specs/full_build/`, future items logged). App spec merged to main. New question Q-022 (security scanners now?). Next: infrastructure review and merge; Stage 1 build.

## November 29: Stage 1, evidence page and Stage 2 built and merged
- Resumed after a usage limit: Stage 1 work had been left uncommitted overnight; committed and pushed first thing (nothing lost).
- Built on stacked branches (`stage1-build` → `evidence-metrics` → `stage2-build`) under D-124: T-010 scoring and precompute, T-011 screens, T-012 template drafts, T-016 validation metrics and Model A fairness, T-017 evidence page, T-018 Stage 2 live scoring (live = notebook to 1e-6), T-019 Stage 2 screen, T-020 wording fixes.
- Owner decisions: D-135 to D-141 (combined QA and review, customer_key, 320 unseen invoices, keep labels with exact split 861 review / 328 chase, infrastructure spec v0.4.1 approved and merged, calibration sentence, go with three wording fixes).
- Findings: D-134 (Stage 2 gain not statistically reliable on fold 4; Stage 1 last-fold AUC 0.852, 451 of 676 late in top 20%).
- QA T-021 passed (7 minors); review T-022 ready to merge (1 major: Stage 2 synthetic/upper-bound tag not visible on the evidence page); fixes T-023, T-024; recheck T-025 ready to merge. Merged `stage2-build` into main. 204 tests pass, 1 strict xfail (QA m4, charts in git) left for the owner.
- A safety check refused the coordinator relaxing that QA test itself; left for the owner to decide.

## November 29 (afternoon and evening): evaluation, hosting route, first UX cut
- T-027 one-time test-set evaluation (D-143); G3 accepted with condition (D-146); charts allowed (D-144); Model B cut-off kept (D-145). Evidence page leads with test figures (T-028).
- Hosting: Hugging Face now needs a paid plan for Docker and Protected; owner chose Streamlit Community Cloud from a separate private repo (D-148); owner uploaded the package and reviewed the live app.
- Owner review (voice) produced the first UX cut (D-149; spec section 11): T-029 and T-031/T-034/T-037 business charts notebook 09 (figures equal the Evaluator's file), T-030/T-033/T-036 screens. D-150 (no calendar inputs; 75 due-on-receipt invoices), D-153 (split 262 chase / 857 review / 70 monitor).
- QA T-032 (1 major: jargon outside technical details), review T-035 (2 majors: reliability sentence read validation not test; IBM charts lacked the synthetic caveat), recheck T-038 ready. Merged `ux-first-cut` into main. 281 tests.
- Owner approved the spec caption wording and the stricter chart-title tests (D-154). Open: second merge items on instruction.
- Demo script `docs/demo_script.md` written (5 minutes, click by click); Claude Doc "Late Payment Prototype v2" got a "Final results and status" section at the top (Nov 29).

## Nov 30 to Dec 1, 2026
- Presentations: 13-slide business deck and 32-slide consolidated deck (`docs/presentation/`), with label mapping, app link and password; proposal report written as a Claude Doc in the owner's template.
- Voice and text: voluntary book only for ROI and pilot scope; involuntary business out of scope.
- UI build (agents resumed): spec v0.6 and v0.6.1 (sections 12, 13), D-155 to D-162; T-039 and T-040 built, T-041 QA (0 Major), T-042 review (0 Major); fixes for QA m3, m4 and review R-m2; merged to main; deploy package rebuilt and smoke-tested in a clean environment.
- D-163 chart text "High risk"; D-164 reviewer role file and accepted limits A-011 to A-013; decks and proposal updated to the new labels.
- Next: owner uploads deploy package v3.1 and checks the live app.

## Dec 10 to 11, 2026
- Generative AI features (owner request Dec 10): spec v0.7 section 14; D-165, D-166, Q-024 approved; D-167 follow-ups approved; T-043 build, T-044 QA (M1 fixed in T-045), T-046 review (R1 and minors fixed by the coordinator, D-168 approved Dec 11).
- GitHub push restored Dec 11; branch pushed, merged `--no-ff` to main; deploy package v3.2 rebuilt and smoke-tested.
- Next: owner uploads v3.2, adds the API key secret and a spend limit, checks AI drafts on the live app.

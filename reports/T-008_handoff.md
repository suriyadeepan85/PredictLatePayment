# T-008 handoff: `specs/infrastructure.md` for live in-app scoring (D-120)

**Agent:** DevOps Engineer · **Date:** November 28, 2026 · **Branch:** `infra-spec-update` (not committed, per instructions) · **Risk:** high (infrastructure)
**Files changed:** `specs/infrastructure.md` (rewritten in place); `reports/T-008_handoff.md` (new). No other file touched. No AWS call made.
**Read:** `specs/infrastructure.md`, `specs/agents/devops_engineer.md`, `DECISIONS.md` D-082, D-083, D-084, D-086, D-087, D-120, D-122, D-124, D-125, `OPEN_ITEMS.md` Q-001, Q-003, `specs/agents/ml_engineer.md` section 12. Also `.gitignore`, only to confirm `models/` and `app/data/` are already ignored.

## Acceptance criteria
- [x] No hackathon resource or test depends on a SageMaker endpoint. The endpoint, endpoint config, model, registry and invoke permission are gone from sections 1, 4, 5, 9 and 10. The deployer role now denies them, and I1 checks the plan has none.
- [x] Each owner step is still needed and says who does it. Section 3 has "Who, signed in as" and "Needed when" columns, and conditional steps are marked "only if Q-003 = yes".
- [x] The D-084 question is set out for the owner, not decided (section 12, three options).

## Change list by section
| Section | Change |
|---|---|
| Header | Version 0.3 (see open question 1), dated Nov 28. Status now cites D-120. Blocker line updated to Q-001's Nov 28 state. Points to section 12 |
| 1 Objective, picture | Lightsail container holds the app, 3 model files (Stage 1 logistic regression, Model A, Model B) and masked precomputed inputs, and scores at runtime through `score()`. No endpoint. Bedrock is optional (Q-003). Shows the image going to Lightsail's registry and the model copy going to S3 `models/`, and that GitHub never holds either |
| 2 Inputs | Adds D-120, D-122, D-124, D-125 and the ml_engineer section 12 interface |
| 3 Owner checklist | Renumbered to 16 steps with who and when. Bedrock access, runtime key and Budgets action are now "only if Q-003 = yes". Added: laptop tooling (`lightsailctl`), plan/apply, app password, `models-push` + `deploy-app`. Endpoint reason for the runtime key removed |
| 4 Deployer role | SageMaker endpoint, model and endpoint config moved to Denied. ECR moved to Denied. SageMaker pipeline, jobs and registry plus `lpp-sagemaker-exec` are allowed only if the owner keeps the D-084 pipeline. Boundary has no endpoint invoke. Note that Lightsail ARNs use generated IDs, so the policy may need tag-based limits (unverified, to confirm when the policy is written) |
| 5 Resources | Hackathon Terraform creates: data bucket (`models/` prefix), Lightsail `lpp-app`, and only if Q-003 = yes the runtime user + unattached deny policy (variable `enable_bedrock`, default false). Endpoint, registry and ECR are listed as not created. Pipeline items are conditional on section 12 |
| 5.1 (new) | Images and models never in GitHub. Registry is Lightsail's own, chosen because it's simpler (no ECR repo, pull role or lifecycle policy, and images are deleted with the service). Image is built where the models exist. `.dockerignore` rules. S3 `models/<date>-<sha>/` copy with SHA-256 `manifest.json`; `make models-push` / `models-pull`. Notebooks are the fallback (about 8 minutes) |
| 6 Terraform rules | Unchanged except step-number reference |
| 7 Recovery | Added: lost local models (`models-pull`), bad deployment (redeploy previous). `make rebuild` now ends with `make deploy-app` |
| 8 Teardown | Lightsail service and its images. Runtime user only if created. Pipeline items only if kept. `models/` survives in the data bucket |
| 9 Cost | Endpoint line removed. Scoring costs nothing extra. Bedrock and pipeline are conditional. Lightsail Small figure widened to $0.50 to $1 a day and marked "to confirm" (v0.1's $0.50 was not verified, and I did not check the price under this brief). Total $10 to $25 |
| 10 Tests | I1 adds "no endpoint/model/ECR in plan". I4 is now live scoring with no AWS credentials, matching notebook reference scores. I5 and I9 are conditional on Q-003. New I10 (no models/images in git, no raw data/.env in image) and I11 (rebuild from S3 copy, hashes match) |
| 11 Full build | SageMaker serverless endpoint through the `score()` hook, with a visible switch only once it exists, plus registry. Live training/pipeline. ECR with ECS/EKS |
| 12 (new) | D-084 options for the owner, side by side |
| Change log | v0.3 line |

All security rules kept: D-087 owner/agent split, owner-only key creation, deployer denials, permission boundary, state bucket outside `lpp-*`, no secrets in repo/state, `.env` git-ignored, per-session limits, budget alerts, and teardown.

## Owner steps: before (v0.1/v0.2) and after (v0.3)
| Before | After | Why |
|---|---|---|
| 1 Root MFA (done) | 1, same | Still needed |
| 2 Billing access for IAM | 2, same | Admin needs Billing for steps 4, 5, 15 |
| 3 Identity Center admin | 3, same | Still needed |
| 4 Budget $50 (done) | 4, same (alert levels stated) | Still needed |
| 5 Cost Anomaly Detection | 5, same | Still needed |
| 6 Bedrock model access | 13, **only if Q-003 = yes** | Only outreach drafts use Bedrock; templates are the default |
| 7 State bucket | 6, same | Still needed |
| 8 Boundary + deployer role | 7, same step with smaller contents | Still needed |
| 9 CLI profile `lpp` | 8, also used for deploy-app and models-push | Still needed |
| (implicit) | 9 new: Docker, AWS CLI, `lightsailctl` on laptop | Needed to push to Lightsail's registry |
| (in section 6 only) | 10: read plan, then apply | Made explicit as an owner step |
| 10 Runtime access key + app password in `.env` | Split. 11: app password (always). 14: runtime key, **only if Q-003 = yes** | The key existed to call the endpoints and Haiku. Without an endpoint, it's only needed for Haiku |
| (none) | 12 new: `make models-push`, then `make deploy-app` | The agent has no credentials, so the owner pushes images and the model copy |
| (I9 said "owner-created", but it wasn't in the list) | 15: Budgets action attaches deny policy, **only if Q-003 = yes** | Fixes a gap: I9 needed an owner step |
| 11 Delete key, teardown | 16, key deletion only if created | Still needed |

Net effect: with Q-003 = no, the owner has no Bedrock, access-key or Budgets-action steps, and the app makes no AWS calls. No step is endpoint-related.

## D-084 options (for the owner; not decided)
| | H: hackathon path | P: D-084 as approved | C: notebooks feed the demo, pipeline after |
|---|---|---|---|
| What | Notebook training (done) + MLflow, models copied to S3 `models/`. Pipeline and live training move to full build | SageMaker Pipeline (features, train, evaluate, register if pass). Image built from registered models | Demo as H. Pipeline built later if time allows, and the demo never depends on it |
| Build time (estimate) | 1 to 2 hours | 1 to 1.5 days | H now, P later |
| Extra owner steps | None | Upload raw data to `raw/`, larger plan, run pipeline, approve models | P's, later |
| Risk | Low. Less AWS ML tooling on show | Medium to high against the deadline. More IAM surface. Pipeline vs notebook metric mismatch possible | Low for the demo. Record inconsistent until built |
| Record change | Amend or supersede D-084 training part | None | Note in D-084 |

## Open questions
1. **Version number.** The brief says "bump to v0.2", but the change log already had a "v0.2" line (Nov 27 review, R-09) while the header still read 0.1. I used **v0.3** so two different documents don't both carry the v0.2 label. If you want v0.2 literally, that's a two-character edit.
2. **D-083 vs D-120.** D-083 (APPROVED) still says "the model on a SageMaker serverless endpoint; the same model packaged inside the app as a fallback". D-120 says "No SageMaker endpoint for the demo", but it only names D-113 as replaced. The spec follows D-120. The owner may want to amend or supersede the endpoint part of D-083 so the records agree. `specs/agents/devops_engineer.md` section 1 (deployment row: "Lightsail container plus a SageMaker serverless endpoint") and its `pipeline` Makefile target are also out of date, but they were outside this task's write scope.
3. **D-084 option** (section 12): owner to choose H, P or C.
4. **Q-003** decides steps 13 to 15, the runtime user (`enable_bedrock`), and I5/I9 in their full form.
5. **Rebuilding from a Claude session.** `make models-pull` needs AWS credentials, which build sessions don't have. So in practice, a rebuild from the S3 copy happens on the owner's laptop. A credential-less Claude session falls back to the notebooks (about 8 minutes). Is that acceptable, or should the owner hand over a read-only key for `models/` (not proposed here)?
6. **Unverified items to confirm before apply:** Lightsail Small daily price and whether registry image storage is included. Whether Lightsail IAM actions can be limited by name or need the project tag.
7. **Follow-ups for other roles (not done here, outside scope):** `Makefile` targets `models-push`, `models-pull`, `deploy-app`; `Dockerfile` and `.dockerignore` as in section 5.1; a reference-scores file from the notebooks for I4/I11 (ML Engineer, D-122).

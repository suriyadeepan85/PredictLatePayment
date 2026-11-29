# Component Spec: Infrastructure and Security

**Version:** 0.3 · **Date:** November 28, 2026 · **Owner:** Suriyadeepan Narayanasamy · **Builder role:** DevOps Engineer
**Status:** Hosting on Lightsail, Terraform and the security split are APPROVED (D-083, D-086, D-087). Live scoring in the app with no SageMaker endpoint for the demo is APPROVED (D-120). The exact resources, permissions and owner steps below are PROPOSED. **Nothing is created in AWS until the owner approves this spec and reviews the first `terraform plan`.**
**Blocker:** Q-001 (organizers' approval of the personal AWS account) is still open; the owner proceeds and accepts the risk (Nov 28). **Open for the owner:** section 12 (D-084 training path).

## 1. Objective and scope
Host the demo app online for judges (D-082), with the models scoring inside the app (D-120). Keep it secure, cheap and easy to tear down. Training stays in the notebooks unless the owner chooses otherwise in section 12. A SageMaker endpoint is a full build item (section 11).

```
Judge's browser ──password──▶ Lightsail container service lpp-app
                               (Streamlit app + 3 model files + masked precomputed inputs;
                                scores at runtime through score(), D-120)
                                   │  only if Q-003 = yes: narrow access key, invoke Haiku
                                   └──▶ Bedrock, Claude Haiku 4.5 (outreach drafts; templates by default)

Owner's laptop (where the models exist): notebooks, MLflow UI, Terraform, docker build
   ├── make deploy-app ──▶ Lightsail's own private container registry (attached to lpp-app)
   └── make models-push ──▶ S3 lpp-data-<account-id>/models/  (copy for rebuilds)
GitHub: code, specs, masked notes only. Never images, model files or precompute outputs.
```

## 2. Inputs and dependencies
Approved: D-082 (judge-facing app), D-083 (Lightsail hosting), D-084 (training, MLflow; see section 12), D-086 (Terraform), D-087 (security split), D-120 (live in-app scoring, no endpoint for the demo), D-122 (ML Engineer owns `score()` and precompute), D-124 (working flow), D-125 (masked notes in git). Interface: `specs/agents/ml_engineer.md` section 12 (`src/model/predict.py`, `app/precompute.py`, `score()`). Depends on: Q-001 (account approval), Q-003 (Bedrock credits; decides the optional parts marked "only if Q-003 = yes").

## 3. Owner-only checklist
The agent never does these steps: it has no AWS credentials. Do them in this order. Root is used only for steps 1 and 2. Steps marked "only if Q-003 = yes" are skipped when outreach drafts use templates.

| # | Step | Who, signed in as | Needed when | How to check |
|---|---|---|---|---|
| 1 | Root: MFA on, no root access keys | Owner, root | Always | Done (owner, Nov 27). IAM → Security credentials shows MFA assigned and no access keys |
| 2 | Account → "IAM user and role access to Billing information" → Activate | Owner, root | Always | Admin user can open Billing |
| 3 | Turn on IAM Identity Center in us-east-1; create your user; give it the AdministratorAccess permission set; register MFA; sign out of root | Owner, root then admin user | Always | Sign-in through the Identity Center portal works with MFA |
| 4 | Budget alert at $50 (alerts at 50%, 80%, 100%) | Owner, admin | Always | Done (owner, Nov 27). Billing → Budgets lists it |
| 5 | Cost Anomaly Detection: a monitor for AWS services with an email alert | Owner, admin | Always | Billing → Cost Anomaly Detection lists the monitor |
| 6 | Create the Terraform state bucket `tfstate-lpp-<account-id>` (deliberately not `lpp-*`, so the deployer role cannot touch it): block all public access, versioning on, default encryption on | Owner, admin | Always | S3 → bucket → Properties shows versioning enabled |
| 7 | Create the permission boundary policy `lpp-boundary` and the deployer role `lpp-deployer` from section 4 (JSON files in `infra/bootstrap/`, written by the agent, read by the owner before creating) | Owner, admin | Always | IAM → Roles shows `lpp-deployer` with `lpp-boundary` attached |
| 8 | Add an AWS CLI profile `lpp` that assumes `lpp-deployer`; Terraform, `make deploy-app` and `make models-push` always run with this profile | Owner, admin, on laptop | Always | `aws sts get-caller-identity --profile lpp` shows the `lpp-deployer` role |
| 9 | On the laptop: Docker, AWS CLI v2 and the Lightsail container plugin (`lightsailctl`) installed | Owner, laptop | Always | `aws lightsail push-container-image help` runs |
| 10 | Read the plan from `make plan`, then `make apply` | Owner, `lpp` profile | Every infrastructure change | Plan shows only the resources in section 5 (test I1) |
| 11 | Put the app password in the local `.env` file (`.env` is git-ignored) | Owner, laptop | Always | `git check-ignore .env` prints `.env` |
| 12 | After the models pass G3: `make models-push` (copies model files and precompute outputs to `models/` in the data bucket), then `make deploy-app` (builds the image, pushes it to Lightsail's registry, deploys) | Owner, `lpp` profile | Each new model or app version | The app URL asks for the password, then scores (tests I2, I4); `models/<version>/manifest.json` exists in S3 |
| 13 | Bedrock → Model catalog: open Claude Haiku 4.5 in us-east-1 and submit Anthropic's first-use form if asked | Owner, admin | Only if Q-003 = yes | The Bedrock playground answers a test prompt |
| 14 | After the apply that creates `lpp-app-runtime`: create its one access key, put it only in `.env`, re-run `make deploy-app` | Owner, admin | Only if Q-003 = yes | The outreach page shows an AI draft, not a template |
| 15 | Budgets action: at 100% of the $50 budget, attach the deny policy `lpp-runtime-deny` (from `infra/bootstrap/`) to `lpp-app-runtime` | Owner, admin | Only if Q-003 = yes | Billing → Budgets → the budget lists the action (test I9) |
| 16 | After judging: delete the runtime access key (if step 14 was done), then run the teardown (section 8) | Owner, admin then `lpp` profile | Always | No `lpp-` resources left except the data and state buckets |

Removed from v0.1: the endpoint-related parts of the old step 10 (the runtime key existed to call the endpoints). Without Bedrock the app makes no AWS calls, so no runtime key is created at all.

## 4. The deployer role (limits for the infrastructure agent's work)
Terraform is written by the agent and run by the owner with the `lpp` profile, so even a wrong plan can only touch what this role allows.

| Allowed | Denied |
|---|---|
| S3 on buckets named `lpp-*`; Lightsail container services named `lpp-*`, including image push to the service's registry and deployments; IAM user `lpp-app-runtime` and policy `lpp-runtime-*` (only used if Q-003 = yes); CloudWatch Logs `/lpp/*`; Bedrock model list and read. **Only if the owner keeps the D-084 pipeline (section 12):** SageMaker pipelines, model package groups and processing/training jobs named `lpp-*`, IAM role `lpp-sagemaker-exec`, CloudWatch Logs `/aws/sagemaker/*` | Anything outside us-east-1 (except Bedrock's US inference profile regions); any SageMaker model, endpoint config or endpoint (none in the hackathon); ECR (not used, section 5); `iam:CreateAccessKey`, `iam:CreateLoginProfile` and `iam:UpdateLoginProfile` on any user (keys are made only by the owner); the state bucket `tfstate-lpp-*` (the owner's profile runs the backend); IAM users or roles not named `lpp-*`; creating any role or user without the `lpp-boundary` boundary; changing `lpp-boundary` or `lpp-deployer` themselves; Organizations, account, billing, IAM Identity Center; deleting the state bucket |

`lpp-boundary` caps every role or user Terraform creates at: Bedrock invoke on Claude Haiku 4.5 only, and logs; plus, only if the D-084 pipeline is kept, read and write on `lpp-*` buckets and SageMaker job actions on `lpp-*` resources. Nothing Terraform creates can have more power than that. No SageMaker invoke-endpoint permission is granted anywhere.

Note for the author of `infra/bootstrap/`: Lightsail resource ARNs carry a generated ID, not the name. Where a name-based ARN is not possible, limit Lightsail actions with the tag `Project=late-payment-prediction` and say so in the policy file (to be confirmed when the policy is written).

## 5. Resources Terraform creates (all tagged `Project=late-payment-prediction`)
| Resource | Settings |
|---|---|
| S3 `lpp-data-<account-id>` | Public access blocked, encryption on, versioning on, `prevent_destroy`. Prefixes: `models/` (model files and precompute outputs, see section 5.1). Only if the D-084 pipeline is kept: `raw/` (restricted), `generated/notes_raw/` (restricted, contains fake personal details), `generated/notes_masked/`, `pipeline-runs/` |
| Lightsail container service `lpp-app` | Power Small, scale 1, HTTPS only. Holds the Streamlit app, the three model files (Stage 1 logistic regression, Model A, Model B) and the masked precomputed inputs; scores at runtime through `score()` (D-120). The deployment and its environment variables are pushed by `make deploy-app` from the owner's local `.env`, so secrets stay out of Terraform state and git. Lightsail shows container environment variables in plain text to anyone with Lightsail read access in the account; acceptable because only the owner has console access, and the only secrets are the app password and (if Q-003 = yes) a key that can do nothing but invoke Haiku. Deleted after judging (step 16) |
| IAM user `lpp-app-runtime` and deny policy `lpp-runtime-deny` | **Only if Q-003 = yes** (Terraform variable `enable_bedrock`, default `false`). No console access. May only invoke Claude Haiku 4.5. Its access key is created by the owner (step 14), so it never appears in Terraform state. The deny policy is created unattached; the owner's Budgets action attaches it (step 15) |

Not in the hackathon Terraform: any SageMaker endpoint, endpoint config, model or model registry; ECR. Only if the owner keeps the D-084 pipeline (section 12): IAM role `lpp-sagemaker-exec` (read `raw/` and `generated/`, write `models/` and `pipeline-runs/`, logs; Bedrock invoke on Haiku only if Q-003 = yes) and model package groups `lpp-stage1`, `lpp-stage2`. The pipeline definition itself would be created with the SageMaker Python SDK (`make pipeline`), not Terraform.

### 5.1 Images and model files (never in GitHub)
1. **Registry: Lightsail's own container registry**, through `make deploy-app` (`aws lightsail push-container-image`, then `create-container-service-deployment`). Chosen over ECR because it is simpler for Lightsail: images are pushed straight to the service and are private to it; there is no ECR repository, pull role or lifecycle policy to write, secure and tear down; the images are deleted with the service in `make destroy`. ECR comes back in the full build, where ECS or EKS need it (section 11).
2. **Where the image is built:** on the machine where the models exist (normally the owner's laptop, after the notebooks or `make models-pull`). The `Dockerfile` copies in the git-ignored `models/` folder (model files) and `app/data/` folder (precompute outputs from `app/precompute.py`). `.dockerignore` excludes `data/raw/`, raw notes, `.env*`, `mlruns/` and `.git`. The agent may build the image locally for tests but never pushes (it has no credentials).
3. **Copy for rebuilds:** `make models-push` uploads the model files and precompute outputs to `s3://lpp-data-<account-id>/models/<YYYYMMDD>-<git short SHA>/` with a `manifest.json` (file names, SHA-256, git commit, notebook and reader used). `make models-pull VERSION=...` downloads and checks the hashes, so a new session on the owner's laptop can rebuild the image without re-running notebooks. Fallback: re-run the notebooks (about 8 minutes).
4. Precompute outputs are masked (customers shown as "Customer 0001" and so on) but still derived from the datasets, so they stay out of git like the models (`models/` and `app/data/` are already in `.gitignore`).

## 6. Terraform rules
1. Backend: S3 bucket from step 6, key `lpp/terraform.tfstate`, `encrypt = true`, `use_lockfile = true` (S3 native locking; needs Terraform 1.11 or later; no DynamoDB table).
2. Every run uses `-lock-timeout=5m`, so a second run waits for the first instead of failing.
3. One infrastructure run at a time (coordinator spec, section 8).
4. Every change goes through `make plan`; the owner reads the plan; only then `make apply`.
5. After each successful apply, the commit is tagged `infra-good-YYYYMMDD-N`.
6. No secrets in `.tf` files, variables files or state.

## 7. Recovery
| Situation | One command |
|---|---|
| Something is broken or was changed by hand | `make restore TAG=infra-good-...`: checks out that tag's `infra/` folder and runs `terraform apply`, putting everything back as the code says |
| Everything is tangled | `make rebuild`: destroy, then apply, then `make deploy-app`. The state bucket (created outside Terraform) and the data bucket (`prevent_destroy`, versioned, holds the `models/` copy) survive |
| The local model files are lost (new laptop session) | `make models-pull VERSION=...`, then `make deploy-app`. Fallback: re-run the notebooks (about 8 minutes) |
| A bad app or model version was deployed | `make deploy-app` again from the previous good git tag and `models/` version (Lightsail keeps earlier deployments, which can also be redeployed) |
| A run crashed and left a lock | Confirm nothing is running, then `terraform force-unlock <LOCK_ID>` (the ID is in the error message) |
| A file in S3 was overwritten | Restore the previous version from S3 versioning. Terraform restores infrastructure, not file contents |

## 8. Teardown after judging
`make destroy` removes the Lightsail service (with its stored images) and, if created, the runtime IAM user and deny policy (and, if the D-084 pipeline was kept, the SageMaker role, model package groups and pipeline). The owner first deletes the runtime access key if one exists (step 16). The data bucket (including `models/`) and the state bucket are kept until the owner deletes them by hand.

## 9. Cost estimate (to be checked against the AWS bill)
| Item | Estimate |
|---|---|
| Lightsail container service, Small, billed by the hour; image storage in its registry | About $0.50 to $1 a day (to confirm on the Lightsail pricing page before apply) |
| Scoring | No extra cost: runs inside the container |
| S3 (`models/` copy, a few MB) | Pennies |
| Bedrock Haiku, capped outreach drafts | Only if Q-003 = yes: low single-digit dollars in total |
| SageMaker Pipeline runs | Only if the D-084 pipeline is kept: cents per run |
| **Weekend build plus a week of judging** | **Roughly $10 to $25**, within the $50 budget alert |

## 10. Testing requirements and acceptance criteria
| # | Check |
|---|---|
| I1 | `terraform plan` shows only `lpp-` resources in us-east-1, and no SageMaker endpoint, endpoint config, model or ECR repository |
| I2 | A request to the app without the password is refused |
| I3 | The S3 buckets reject public access (S3 console shows "Bucket and objects not public") |
| I4 | Live scoring with no AWS access: the container started with no AWS credentials scores Stage 1 and Stage 2 (Model A and Model B) through `score()`; the status bar names the in-app model; scores for a fixed sample of invoices match the reference scores from the notebooks |
| I5 | Only if Q-003 = yes: `lpp-app-runtime` is refused if it tries anything except invoking Claude Haiku 4.5. If Q-003 = no: the Terraform state holds no IAM user and `.env` holds no AWS key |
| I6 | No secret found in the repo (`git grep` for key patterns, and CI) |
| I7 | `make destroy` leaves no billable `lpp-` resources |
| I8 | The app limits each session: at most 5 outreach drafts and 200 scoring requests per session, and a lockout after 5 wrong passwords from one session; Bedrock calls (if any) stop when a daily cap is reached |
| I9 | Budget protection: the $50 budget sends alerts at 50%, 80% and 100%. Only if Q-003 = yes: at 100% the Budgets action attaches `lpp-runtime-deny` to `lpp-app-runtime`, stopping Bedrock calls; the app then uses template drafts and still scores |
| I10 | Nothing private in GitHub or the image: `git ls-files` lists no model files, precompute outputs or Docker images; the built image contains no `data/raw/`, raw notes, `.env` or `mlruns/` (checked by listing the image's files) |
| I11 | Rebuild from the S3 copy: `make models-pull` on a clean checkout, then a local image build, gives files whose SHA-256 match `manifest.json` and passes I4 |

## 11. Full build (not in the hackathon)
- **SageMaker serverless endpoint**, reached through the `score()` hook (`specs/agents/ml_engineer.md` section 12); the visible in-app switch is added only once the endpoint exists. Brings back the model registry (approved models only), the endpoint and endpoint config, and an invoke permission for the runtime identity.
- Live training and a SageMaker Pipeline (owner's direction, Nov 28; see section 12 for the open D-084 question).
- GitHub Actions deploys through a short-lived OIDC role instead of the owner's laptop; images in ECR; separate dev and demo environments; the app runs on ECS or EKS in the client's account from the same container image.

## 12. Training path (decided: D-128, option C)
For the demo, training stays in the notebooks with MLflow, and the model files are copied to `s3://lpp-data-<account-id>/models/` (section 5.1). The SageMaker Pipeline and endpoint (section 11) are built only if time is left. Decision point (D-128): once the app is hosted with Stage 1, the evidence page and Stage 2 live, and the Evaluator's pass is done, the coordinator asks the owner; otherwise it is the first question of the full build. D-083 is amended by D-129: the in-app model is the main path.

## 13. Switching on Bedrock later (D-130)
Bedrock is only for features inside the app (Claude writing reminder drafts or reading notes). The coordinator and builder agents do not need it.
1. **What the owner says:** "Switch on Bedrock for the reminder drafts" (or "for the note reader"). Precondition: Q-003 confirms the credits cover Bedrock.
2. **Owner, in the AWS console (admin):** Bedrock → Model catalog → open Claude Haiku 4.5 in us-east-1; submit Anthropic's first-use form if asked (step 13).
3. **Coordinator:** a task brief for the DevOps Engineer: set `enable_bedrock = true`, which creates `lpp-app-runtime` with permission to invoke only Claude Haiku 4.5, and the deny policy `lpp-runtime-deny`.
4. **Owner:** read `make plan`, run `make apply`; create the one access key for `lpp-app-runtime` and put it only in `.env` (step 14); add the Budgets action that attaches the deny policy at 100% of the budget (step 15); run `make deploy-app`.
5. **LLM Engineer:** swaps the template inside `draft(...)` (or `extract(..., reader="llm")`) for Claude Haiku, with the JSON schema check and per-session cap; the screen does not change.
6. **Checks:** I5 (the runtime user is refused anything except Haiku) and I9 (the budget action) pass; the status line reads "Drafts: Claude Haiku".
To switch off: set `enable_bedrock = false`, apply, and the owner deletes the access key.

## Change log
| Date | Change |
|---|---|
| Nov 27, 2026 | v0.1: first draft from the owner's voice decisions |
| Nov 27, 2026 | v0.2 after the independent review (R-09): state bucket renamed outside `lpp-*`; deployer denied access-key creation; `.env` git-ignored; plain-text Lightsail variables noted; per-session limits and a budget action added |
| Nov 28, 2026 | v0.3 (T-008) for D-120: models and masked precomputed inputs inside the Lightsail container, scoring at runtime; SageMaker endpoint, endpoint permissions and registry moved to the full build; images pushed to Lightsail's own registry, never GitHub; model copy in S3 `models/` with a manifest; Bedrock and the runtime IAM user only if Q-003 = yes; owner steps renumbered and made conditional; tests I1, I4, I5, I9 changed, I10 and I11 added; D-084 options set out for the owner (section 12) |
| Nov 28, 2026 | v0.3 approved by the owner (D-130). Section 12 records the training decision (D-128, option C; D-083 amended by D-129); new section 13, switching on Bedrock later |

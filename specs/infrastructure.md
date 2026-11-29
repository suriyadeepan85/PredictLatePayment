# Component Spec: Infrastructure and Security

**Version:** 0.4.1 · **Date:** November 28, 2026 · **Owner:** Suriyadeepan Narayanasamy · **Builder role:** DevOps Engineer
**Status:** v0.3 APPROVED (D-130); v0.4 holds the review fixes from T-009 and is PROPOSED until the owner approves it. Training path decided by D-128; D-083 amended by D-129 (the in-app model is the main path). Hosting on Lightsail, Terraform and the security split are APPROVED (D-083, D-086, D-087); live scoring in the app with no SageMaker endpoint for the demo is APPROVED (D-120). **Nothing is created in AWS until the owner approves this spec and reviews the first `terraform plan`.**
**Blocker:** Q-001 (organizers' approval of the personal AWS account) is still open; the owner proceeds and accepts the risk (Nov 28).

## 1. Objective and scope
Host the demo app online for judges (D-082), with the models scoring inside the app (D-120, D-129). Keep it secure, cheap and easy to tear down. Training stays in the notebooks (D-128). A SageMaker Pipeline and endpoint are built only under D-128 if time is left, otherwise in the full build (section 11).

```
Judge's browser ──password──▶ Lightsail container service lpp-app
                               (Streamlit app + 3 model files + masked precomputed inputs;
                                scores at runtime through score(), D-120)
                                   │  only if Q-003 = yes: narrow access key, invoke Haiku
                                   └──▶ Bedrock, Claude Haiku 4.5 (outreach drafts; templates by default)

Owner's laptop (where the models exist): notebooks, MLflow UI, Terraform, docker build
   ├── make deploy-app ──▶ Lightsail's own private container registry (attached to lpp-app)
   └── make models-push ──▶ S3 lpp-data-<account-id>/models/  (copy for rebuilds; bucket created by the owner, not Terraform)
GitHub: code, specs, masked notes only. Never images, model files or precompute outputs.
```

## 2. Inputs and dependencies
Approved: D-082 (judge-facing app), D-083 (Lightsail hosting; amended by D-129), D-084 (training, MLflow; training path set by D-128), D-086 (Terraform), D-087 (security split), D-120 (live in-app scoring, no endpoint for the demo), D-122 (ML Engineer owns `score()` and precompute), D-124 (working flow), D-125 (masked notes in git), D-128 (training stays in notebooks; pipeline and endpoint only if time is left), D-129 (in-app model is the main path), D-130 (v0.3 and section 13 approved). Interface: `specs/agents/ml_engineer.md` section 12 (`src/model/predict.py`, `app/precompute.py`, `score()`). Depends on: Q-001 (account approval), Q-003 (Bedrock credits; decides the optional parts marked "only if Q-003 = yes").

## 3. Owner-only checklist
The agent never does these steps: it has no AWS credentials. Do them in this order. Root is used only for steps 1 to 3. Steps marked "only if Q-003 = yes" are skipped when outreach drafts use templates.

| # | Step | Who, signed in as | Needed when | How to check |
|---|---|---|---|---|
| 1 | Root: MFA on, no root access keys | Owner, root | Always | Done (owner, Nov 27). IAM → Security credentials shows MFA assigned and no access keys |
| 2 | Account → "IAM user and role access to Billing information" → Activate | Owner, root | Always | Admin user can open Billing |
| 3 | Turn on IAM Identity Center in us-east-1; create your user; give it the AdministratorAccess permission set; register MFA; sign out of root | Owner, root then admin user | Always | Sign-in through the Identity Center portal works with MFA |
| 4 | Budget alert at $50 (alerts at 50%, 80%, 100%) | Owner, admin | Always | Done (owner, Nov 27). Billing → Budgets lists it |
| 5 | Cost Anomaly Detection: a monitor for AWS services with an email alert | Owner, admin | Always | Billing → Cost Anomaly Detection lists the monitor |
| 6 | Create both buckets outside Terraform, so `terraform destroy` never touches them. (a) State bucket `tfstate-lpp-<account-id>` (deliberately not `lpp-*`, so no `lpp-*` grant can ever cover it). (b) Data bucket `lpp-data-<account-id>`, tag `Project=late-payment-prediction`. Both: block all public access, versioning on, default encryption on, and the TLS-only bucket policy from `infra/bootstrap/` (denies any request where `aws:SecureTransport` is false). Bucket policy, ACL, public access block and deletion stay owner-only (section 4) | Owner, admin | Always | S3 → each bucket → Properties shows versioning enabled; Permissions shows "Block all public access: On" and the TLS policy |
| 7 | Create, from the JSON files in `infra/bootstrap/` (written by the agent, read by the owner before creating): the permissions boundary policy `lpp-boundary`; the deployer policy `lpp-deployer-policy`; the deployer role `lpp-deployer` with `lpp-deployer-policy` attached and no boundary of its own (section 4) | Owner, admin | Always | IAM → Roles → `lpp-deployer` exists with `lpp-deployer-policy` attached; that policy requires `lpp-boundary` on any user or role it creates, and denies removing or swapping it |
| 8 | Add an AWS CLI profile `lpp` that assumes `lpp-deployer`. Every Makefile target that touches AWS (`plan`, `apply`, `restore`, `rebuild`, `destroy`, `deploy-app`, `models-push`, `models-pull`) runs with this profile, and so does the Terraform S3 backend (section 6 rule 1). The admin profile is never used for Terraform | Owner, admin, on laptop | Always | `aws sts get-caller-identity --profile lpp` shows the `lpp-deployer` role |
| 9 | On the laptop: Docker, AWS CLI v2 and the Lightsail container plugin (`lightsailctl`) installed | Owner, laptop | Always | `lightsailctl --help` prints the usage text |
| 10 | Read the plan from `make plan`, then `make apply` | Owner, `lpp` profile | Every infrastructure change | Plan shows only the resources in section 5 (test I1) |
| 11 | Put the app password in the local `.env` file (`.env` is git-ignored) | Owner, laptop | Always | `git check-ignore .env` prints `.env` |
| 12 | After the models pass G3: `make models-push` (copies model files and precompute outputs to `models/` in the data bucket), then `make deploy-app` (builds the image, pushes it to Lightsail's registry, deploys) | Owner, `lpp` profile | Each new model or app version | The app URL asks for the password, then scores (tests I2, I4); `models/<version>/manifest.json` exists in S3 |
| 13 | Bedrock → Model catalog: open Claude Haiku 4.5 in us-east-1 and submit Anthropic's first-use form if asked | Owner, admin | Only if Q-003 = yes | The Bedrock playground answers a test prompt |
| 14 | After the apply that creates `lpp-app-runtime`: create its one access key, put it only in `.env`, re-run `make deploy-app` | Owner, admin | Only if Q-003 = yes | The outreach page shows an AI draft, not a template |
| 15 | Budgets action. (a) Create the execution role `budgets-action-lpp` from `infra/bootstrap/` (named outside `lpp-*`, so the deployer cannot change it): trusted only by `budgets.amazonaws.com` for this account (`aws:SourceAccount`), allowed only `iam:AttachUserPolicy` and `iam:DetachUserPolicy` on user `lpp-app-runtime` with the condition `iam:PolicyARN` = the `lpp-runtime-deny` ARN. (b) On the $50 budget, add an action at 100% that uses this role to attach `lpp-runtime-deny` (created by Terraform, section 5) to `lpp-app-runtime` | Owner, admin | Only if Q-003 = yes, after the apply that creates `lpp-runtime-deny` | IAM → Roles shows `budgets-action-lpp`; Billing → Budgets → the budget lists the action (test I9) |
| 16 | After judging, in this order: delete the runtime access key (if step 14 was done); delete the Budgets action (if step 15 was done) and detach `lpp-runtime-deny` if the action had attached it; then run the teardown (section 8) | Owner, admin then `lpp` profile | Always | Test I7: no billable `lpp-` resources; only the data and state buckets remain from the project |
| 17 | Remove the bootstrap identities and settings when the project ends: role `budgets-action-lpp` (if made), role `lpp-deployer`, policies `lpp-deployer-policy` and `lpp-boundary`, the `lpp` CLI profile; then empty and delete the data bucket and the state bucket. Until then they are kept on purpose (rebuilds need them). The budget and the Cost Anomaly monitor stay as account-wide protection | Owner, admin | When the owner closes the project | IAM shows no `lpp-` or `budgets-action-lpp` identities or policies; S3 shows neither bucket |

Removed from v0.1: the endpoint-related parts of the old step 10 (the runtime key existed to call the endpoints). Without Bedrock the app makes no AWS calls, so no runtime key is created at all.

## 4. The deployer role (limits for the infrastructure agent's work)
Terraform is written by the agent and run by the owner with the `lpp` profile, so even a wrong plan can only touch what this role allows. The role has its own narrow policy, `lpp-deployer-policy` (owner-created, step 7). Everything not listed under Allowed is refused by default; the Denied column lists explicit denies that hold even if an Allowed line is written too widely.

| Allowed | Denied |
|---|---|
| **Terraform state:** `s3:ListBucket` on `tfstate-lpp-<account-id>` with `s3:prefix` limited to `lpp/`; `s3:GetObject` and `s3:PutObject` on exactly `tfstate-lpp-<account-id>/lpp/terraform.tfstate`; `s3:GetObject`, `s3:PutObject` and `s3:DeleteObject` on exactly `tfstate-lpp-<account-id>/lpp/terraform.tfstate.tflock` (the lock file). Nothing else in that bucket. **Data bucket objects:** `s3:ListBucket` on `lpp-data-<account-id>` with `s3:prefix` limited to `models/`; `s3:GetObject` and `s3:PutObject` on `lpp-data-<account-id>/models/*` (for `make models-push` and `make models-pull`). **Lightsail:** container services named `lpp-*` (or tagged, see the note below), including image push to the service's registry and deployments. **IAM (only used if Q-003 = yes):** user `lpp-app-runtime` and policies named `lpp-runtime-*`; `iam:CreateUser` and `iam:PutUserPermissionsBoundary` only with the condition `iam:PermissionsBoundary` = the `lpp-boundary` ARN. **Bedrock:** model and inference profile list and read | Anything outside us-east-1 (except Bedrock read in the US inference profile regions); any SageMaker action (the first bootstrap holds no SageMaker permissions, see section 12); ECR (not used, section 5); `iam:CreateAccessKey`, `iam:CreateLoginProfile` and `iam:UpdateLoginProfile` on any user (keys are made only by the owner); `iam:DeleteUserPermissionsBoundary` and `iam:DeleteRolePermissionsBoundary` on any user or role; `iam:PutUserPermissionsBoundary` and `iam:PutRolePermissionsBoundary` unless the value is the `lpp-boundary` ARN; creating any user or role without the `lpp-boundary` boundary; IAM users or roles not named `lpp-*`, including `iam:UpdateAssumeRolePolicy` on them; any change to `lpp-boundary`, `lpp-deployer-policy`, `lpp-deployer` and `budgets-action-lpp` (policy versions, attachments, trust, deletion); in the state bucket, every action and object not listed under Allowed, including deleting `lpp/terraform.tfstate` or any object version; on the data bucket: `s3:PutBucketPolicy`, `s3:DeleteBucketPolicy`, `s3:PutBucketAcl`, `s3:PutObjectAcl`, `s3:PutBucketPublicAccessBlock` (also covers deleting it), `s3:PutBucketVersioning`, `s3:PutEncryptionConfiguration`, `s3:DeleteBucket`, `s3:DeleteObject` and `s3:DeleteObjectVersion` (owner-only); `s3:CreateBucket` and `s3:DeleteBucket` on any bucket; Organizations, account, billing, Budgets, IAM Identity Center |

`lpp-boundary` applies only to the identities Terraform creates; the deployer itself is not bound by it (its limits are `lpp-deployer-policy` above). The boundary caps every user or role Terraform creates at: `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` on Claude Haiku 4.5 only, meaning the US cross-region inference profile and the foundation-model ARNs it routes to (listed below). Nothing Terraform creates can have more power than that. No SageMaker invoke-endpoint permission is granted anywhere.

Haiku 4.5 resources, for the author of `infra/bootstrap/` and of the runtime policy: inference profile `arn:aws:bedrock:us-east-1:<account-id>:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0`, plus `arn:aws:bedrock:<region>::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0` for each region the US profile routes to (expected us-east-1, us-east-2, us-west-2). The profile ID and the region list are unverified here: confirm both in the Bedrock console (Cross-region inference page) when writing the policy, and limit the foundation-model statement with the condition `bedrock:InferenceProfileArn` = the profile ARN, so the model can be reached only through the profile.

Note for the author of `infra/bootstrap/`: Lightsail resource ARNs carry a generated ID, not the name. Where a name-based ARN is not possible, limit Lightsail actions with the tag `Project=late-payment-prediction` and say so in the policy file. This is a check to finish when the policy is written (still unverified).

## 5. Resources Terraform creates (all tagged `Project=late-payment-prediction`)
| Resource | Settings |
|---|---|
| Lightsail container service `lpp-app` | Power Small, scale 1, HTTPS only. Holds the Streamlit app, the three model files (Stage 1 logistic regression, Model A, Model B) and the masked precomputed inputs; scores at runtime through `score()` (D-120). The deployment and its environment variables are pushed by `make deploy-app` from the owner's local `.env`, so secrets stay out of Terraform state and git. Lightsail shows container environment variables in plain text to anyone with Lightsail read access in the account; acceptable because only the owner has console access, and the only secrets are the app password and (if Q-003 = yes) a key that can do nothing but invoke Haiku. Deleted after judging (step 16) |
| IAM user `lpp-app-runtime` and deny policy `lpp-runtime-deny` | **Only if Q-003 = yes** (Terraform variable `enable_bedrock`, default `false`). No console access. Boundary `lpp-boundary`. May only invoke Claude Haiku 4.5 (resources in section 4). Its access key is created by the owner (step 14), so it never appears in Terraform state. Terraform is the one source of `lpp-runtime-deny`: it is created unattached, and the owner's Budgets action attaches it (step 15) |

Not managed by Terraform (owner-created in step 6, so `make destroy` and `make rebuild` never touch them): the state bucket `tfstate-lpp-<account-id>` and the data bucket `lpp-data-<account-id>`. The data bucket holds the `models/` prefix (model files and precompute outputs, section 5.1); it never goes public. Any other prefix (for example for a pipeline under D-128) needs a spec amendment first.

Not in the hackathon Terraform: any SageMaker endpoint, endpoint config, model, model registry or pipeline; ECR. If the owner says yes at the D-128 decision point (section 12), this spec is amended first (resources, deployer policy and boundary), and the owner then re-runs step 7 with the amended policy files before any plan that uses them.

### 5.1 Images and model files (never in GitHub)
1. **Registry: Lightsail's own container registry**, through `make deploy-app` (`aws lightsail push-container-image`, then `create-container-service-deployment`). Chosen over ECR because it is simpler for Lightsail: images are pushed straight to the service and are private to it; there is no ECR repository, pull role or lifecycle policy to write, secure and tear down; the images are deleted with the service in `make destroy`. ECR comes back in the full build, where ECS or EKS need it (section 11).
2. **Where the image is built:** on the machine where the models exist (normally the owner's laptop, after the notebooks or `make models-pull`). The `Dockerfile` copies an allowlist only, one `COPY` per path: `requirements.txt`, `app/` (which includes the git-ignored `app/data/` precompute outputs from `app/precompute.py`), `src/`, `config/` and `models/` (the git-ignored model files). Nothing else enters the image. `.dockerignore` repeats only the secret and tooling entries of `.gitignore` listed here, as a second guard (`.env`, `.env.*`, `*.pem`, `*.key`, `terraform.tfvars`, `.terraform/`, `*.tfstate*`, `mlruns/`, `mlflow.db`, `logs/`, `__pycache__/`, `.ipynb_checkpoints/`) and also excludes `.git/`, `data/` (the raw datasets in `data/raw/` and the raw notes in `data/synthetic/`, that is every file there except `notes_masked.csv`), `notebooks/` (cell outputs), `infra/`, `tests/`, `reports/`, `tasks/` and `docs/`. It must NOT exclude `models/` or `app/data/` (the image needs both, although `.gitignore` lists them), and must not carry the `.gitignore` pattern `*.csv` as `**/*.csv`, because the precompute outputs in `app/data/` may be CSV. The agent may build the image locally for tests but never pushes (it has no credentials).
3. **Copy for rebuilds:** `make models-push` uploads the model files and precompute outputs to `s3://lpp-data-<account-id>/models/<YYYYMMDD>-<git short SHA>/` with a `manifest.json` (file names, SHA-256, git commit, notebook and reader used). `make models-pull VERSION=...` downloads and checks the hashes, so a new session on the owner's laptop can rebuild the image without re-running notebooks. Both run with the `lpp` profile. A build session without AWS credentials falls back to re-running the notebooks (about 8 minutes).
4. Precompute outputs are masked (customers shown as "Customer 0001" and so on) but still derived from the datasets, so they stay out of git like the models (`models/` and `app/data/` are already in `.gitignore`).

## 6. Terraform rules
1. Backend: S3 bucket `tfstate-lpp-<account-id>` from step 6, key `lpp/terraform.tfstate`, `encrypt = true`, `use_lockfile = true` (S3 native locking, lock file `lpp/terraform.tfstate.tflock`; needs Terraform 1.11 or later; no DynamoDB table). The backend and the provider both authenticate with the `lpp` profile (`lpp-deployer`), which may read and write only the state file and its lock file (section 4). Why this choice over running Terraform with the owner's admin profile: a wrong plan stays inside the deployer's limits, one profile serves every Makefile target, and admin credentials are never used by tooling the agent wrote. A bad state write can be undone from the state bucket's versioning, and the deployer cannot delete the state file or its versions.
2. Every run uses `-lock-timeout=5m`, so a second run waits for the first instead of failing.
3. One infrastructure run at a time (coordinator spec, section 8).
4. Every change goes through `make plan`; the owner reads the plan; only then `make apply`.
5. After each successful apply, the commit is tagged `infra-good-YYYYMMDD-N`.
6. No secrets in `.tf` files, variables files or state.
7. First `make plan` check (author of `infra/bootstrap/`): confirm that state access works with `s3:ListBucket` limited to prefix `lpp/` (section 4). Terraform may also list the workspace prefix `env:/` during `init`. Only if the first `init` or `plan` fails with AccessDenied, widen the listing to that prefix (or set `workspace_key_prefix` under `lpp/`). Any widening stays read-only listing and is shown to the owner.

## 7. Recovery
| Situation | One command |
|---|---|
| Something is broken or was changed by hand | `make restore TAG=infra-good-...`: checks out that tag's `infra/` folder and runs `terraform apply`, putting everything back as the code says |
| Everything is tangled | `make rebuild`: `terraform destroy`, then apply, then `make deploy-app`. Both buckets are created outside Terraform (step 6), so destroy does not reach them: the state and the `models/` copy survive |
| The local model files are lost (new laptop session) | `make models-pull VERSION=...`, then `make deploy-app`. Fallback: re-run the notebooks (about 8 minutes) |
| A bad app or model version was deployed | `make deploy-app` again from the previous good git tag and `models/` version (Lightsail keeps earlier deployments, which can also be redeployed) |
| A run crashed and left a lock | Confirm nothing is running, then `terraform force-unlock <LOCK_ID>` (the ID is in the error message) |
| A file in S3 was overwritten | Restore the previous version from S3 versioning (owner, admin). Terraform restores infrastructure, not file contents |

## 8. Teardown after judging
The owner first deletes the runtime access key and the Budgets action, and detaches `lpp-runtime-deny` if it was attached (step 16). Then `make destroy` (plain `terraform destroy`) removes everything Terraform manages: the Lightsail service (with its stored images) and, if created, the runtime IAM user and deny policy. The data bucket (including `models/`) and the state bucket are outside Terraform and stay until the owner deletes them in step 17, together with the bootstrap identities.

## 9. Cost estimate (to be checked against the AWS bill)
| Item | Estimate |
|---|---|
| Lightsail container service, Small, billed by the hour; image storage in its registry | About $0.50 to $1 a day (to confirm on the Lightsail pricing page before apply) |
| Scoring | No extra cost: runs inside the container |
| S3 (`models/` copy, a few MB) | Pennies |
| Bedrock Haiku, capped outreach drafts | Only if Q-003 = yes: low single-digit dollars in total |
| SageMaker Pipeline runs | Only if built under D-128: cents per run |
| **Weekend build plus a week of judging** | **Roughly $10 to $25**, within the $50 budget alert |

## 10. Testing requirements and acceptance criteria
| # | Check |
|---|---|
| I1 | `terraform plan` shows only `lpp-` resources in us-east-1, and no S3 bucket, SageMaker endpoint, endpoint config, model or ECR repository |
| I2 | A request to the app without the password is refused |
| I3 | The S3 buckets reject public access (S3 console shows "Bucket and objects not public") and refuse requests over plain HTTP (TLS-only bucket policy) |
| I4 | Live scoring with no AWS access: the container started with no AWS credentials scores Stage 1 and Stage 2 (Model A and Model B) through `score()`; the status bar names the in-app model; scores for a fixed sample of invoices match the reference scores from the notebooks |
| I5 | Only if Q-003 = yes: `lpp-app-runtime` is refused if it tries anything except invoking Claude Haiku 4.5. If Q-003 = no: the Terraform state holds no IAM user and `.env` holds no AWS key |
| I6 | No secret found in the repo: gitleaks runs in `.github/workflows/tests.yml` on every push and over the full history, plus a local `git grep` for key patterns |
| I7 | After `make destroy`: `aws lightsail get-container-services --profile lpp` lists no `lpp-` service, and the Resource Groups Tagging API (`aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=late-payment-prediction`) lists only the data bucket; no `lpp-app-runtime` user exists (`aws iam get-user --user-name lpp-app-runtime` returns NoSuchEntity). The tagging lookup and the IAM check run under the owner's admin profile, not `lpp`: the deployer has no `tag:GetResources` or IAM read, and none is added. The Lightsail check runs with `--profile lpp` |
| I8 | The app limits each session: at most 5 outreach drafts and 200 scoring requests per session, and a lockout after 5 wrong passwords from one session; Bedrock calls (if any) stop when a daily cap is reached |
| I9 | Budget protection: the $50 budget sends alerts at 50%, 80% and 100%. Only if Q-003 = yes: at 100% the Budgets action, through `budgets-action-lpp`, attaches `lpp-runtime-deny` to `lpp-app-runtime`, stopping Bedrock calls; the app then uses template drafts and still scores |
| I10 | Nothing private in GitHub or the image: `git ls-files` and `git log --all --name-only` list no `models/`, `app/data/`, `*.pkl`, `*.joblib` or model-artifact `*.json` files and no Docker images; the application directory in the built image (the `WORKDIR`; the base image's OS and Python packages are not checked) contains only the allowlisted paths from section 5.1 item 2 (so no `data/`, `.env`, `mlruns/`, `notebooks/` or `infra/`) |
| I11 | Rebuild from the S3 copy: `make models-pull` on a clean checkout, then a local image build, gives files whose SHA-256 match `manifest.json` and passes I4 |
| I12 | The built image contains both git-ignored folders the app needs: `models/` (the three model files) and `app/data/` (the precompute outputs) exist in the `WORKDIR` and are not empty. A `.dockerignore` that drops either one fails this test |

## 11. Full build (or under D-128 if time is left)
- **SageMaker serverless endpoint**, reached through the `score()` hook (`specs/agents/ml_engineer.md` section 12); the visible in-app switch is added only once the endpoint exists. Brings back the model registry (approved models only), the endpoint and endpoint config, and an invoke permission for the runtime identity.
- Live training and a SageMaker Pipeline (owner's direction, Nov 28; D-128).
- Under D-128, either item may be built in the hackathon only if the owner says yes at the decision point (section 12), after this spec, the deployer policy and the boundary are amended and the owner re-runs step 7.
- GitHub Actions deploys through a short-lived OIDC role instead of the owner's laptop; images in ECR; separate dev and demo environments; the app runs on ECS or EKS in the client's account from the same container image.

## 12. Training path (decided: D-128, option C)
For the demo, training stays in the notebooks with MLflow, and the model files are copied to `s3://lpp-data-<account-id>/models/` (section 5.1). The SageMaker Pipeline and endpoint (section 11) are built only if time is left. Decision point (D-128): once the app is hosted with Stage 1, the evidence page and Stage 2 live, and the Evaluator's pass is done, the coordinator asks the owner; otherwise it is the first question of the full build. D-083 is amended by D-129: the in-app model is the main path. The first bootstrap (step 7) holds no SageMaker permissions; a yes at the decision point means a spec amendment first, then the owner re-runs step 7.

## 13. Switching on Bedrock later (D-130)
Bedrock is only for features inside the app (Claude writing reminder drafts or reading notes). The coordinator and builder agents do not need it.
1. **What the owner says:** "Switch on Bedrock for the reminder drafts" (or "for the note reader"). Precondition: Q-003 confirms the credits cover Bedrock.
2. **Owner, in the AWS console (admin):** Bedrock → Model catalog → open Claude Haiku 4.5 in us-east-1; submit Anthropic's first-use form if asked (step 13).
3. **Coordinator:** a task brief for the DevOps Engineer: set `enable_bedrock = true`, which creates `lpp-app-runtime` with permission to invoke only Claude Haiku 4.5, and the deny policy `lpp-runtime-deny` (Terraform is its only source).
4. **Owner:** read `make plan`, run `make apply`; create the one access key for `lpp-app-runtime` and put it only in `.env` (step 14); create the execution role `budgets-action-lpp` and add the Budgets action that uses it to attach the deny policy at 100% of the budget (step 15); run `make deploy-app`.
5. **LLM Engineer:** swaps the template inside `draft(...)` (or `extract(..., reader="llm")`) for Claude Haiku, with the JSON schema check and per-session cap; the screen does not change.
6. **Checks:** I5 (the runtime user is refused anything except Haiku) and I9 (the budget action) pass; the status line reads "Drafts: Claude Haiku".
To switch off, in this order: the owner deletes the access key, deletes the Budgets action and detaches `lpp-runtime-deny` if it was attached; then set `enable_bedrock = false`, `make plan`, `make apply`. The role `budgets-action-lpp` may stay until step 17.

## Change log
| Date | Change |
|---|---|
| Nov 27, 2026 | v0.1: first draft from the owner's voice decisions |
| Nov 27, 2026 | v0.2 after the independent review (R-09): state bucket renamed outside `lpp-*`; deployer denied access-key creation; `.env` git-ignored; plain-text Lightsail variables noted; per-session limits and a budget action added |
| Nov 28, 2026 | v0.3 (T-008) for D-120: models and masked precomputed inputs inside the Lightsail container, scoring at runtime; SageMaker endpoint, endpoint permissions and registry moved to the full build; images pushed to Lightsail's own registry, never GitHub; model copy in S3 `models/` with a manifest; Bedrock and the runtime IAM user only if Q-003 = yes; owner steps renumbered and made conditional; tests I1, I4, I5, I9 changed, I10 and I11 added; D-084 options set out for the owner (section 12) |
| Nov 28, 2026 | v0.3 approved by the owner (D-130). Section 12 records the training decision (D-128, option C; D-083 amended by D-129); new section 13, switching on Bedrock later |
| Nov 28, 2026 | v0.4 (T-013) fixes for review T-009 (`reports/T-009_review.md`), PROPOSED: deployer has its own policy `lpp-deployer-policy` and `lpp-boundary` binds only Terraform-created identities (M-01); deployer reads and writes only the state file and its lock file, one `lpp` profile for backend and provider (M-02); data bucket created by the owner outside Terraform so destroy and rebuild work (M-03); denies on boundary removal or swap, trust changes, and data bucket policy, ACL, public access block and deletion (M-04); Budgets execution role `budgets-action-lpp` added, Terraform the one source of `lpp-runtime-deny` (M-05); header, section 2, D-128 wording, SageMaker out of the first bootstrap (m-01, m-02); Dockerfile allowlist and full `.dockerignore` (m-03); I3, I6, I7, I10 sharpened (m-04, m-05); root steps 1 to 3, `lightsailctl --version`, final cleanup step 17 (m-06 to m-08); Bedrock switch-off order (m-09); Haiku inference profile and regions named (m-10); CloudWatch Logs `/lpp/*` dropped (m-11) |
| Nov 28, 2026 | v0.4.1: fixes from recheck T-014 (`reports/T-014_recheck.md`), PROPOSED: `.dockerignore` repeats only the listed secret and tooling entries and must not exclude `models/` or `app/data/`, new test I12 (N-01); first-`make plan` check of the state listing prefix (N-02); I7 tagging and IAM checks run under the admin profile (N-03); `iam:CreateRole` dropped from the first bootstrap, to return with a D-128 amendment if needed (N-04); I10 limited to the `WORKDIR` (N-05); step 9 check is `lightsailctl --help` (m-07) |

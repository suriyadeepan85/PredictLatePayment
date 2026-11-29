# Infrastructure / DevOps Engineer Specification

**Version:** 0.2 · **Date:** November 28, 2026 · **Methodology:** sections 7.4 and 8 · **Status:** PROPOSED (D-079); v0.2.1 applies the T-014 recheck fixes (T-015); v0.2 aligns with D-120, D-128 and D-129 (T-013, from review T-009 finding M-06)

## 1. Objective and scope
Make the prototype easy to run and, if the owner approves, deploy it.

| Item | Hackathon | Full build |
|---|---|---|
| Local run | Must: `requirements.txt`, `make data`, `make train`, `make app` | Same |
| Tests in CI | Should: GitHub Actions runs `pytest` on each push (no data needed; tests use small fixtures) | Must |
| AWS deployment | Must (D-082): one Lightsail container with the in-app models, scoring through `score()` (D-120, D-129); no SageMaker endpoint in the hackathon. Training stays in the notebooks; a SageMaker Pipeline and endpoint only if the owner says yes at the D-128 decision point. In Terraform, as `specs/infrastructure.md` says. Nothing is applied before the owner approves that spec and reviews the plan | ECS or EKS from the same image, deployed by GitHub Actions through OIDC; SageMaker Pipeline (`make pipeline`) and serverless endpoint |
| Bedrock access | Depends on Q-001 and Q-003 | IAM role with Bedrock invoke only |

## 2. Permissions (methodology section 8)
| Action | Who decides |
|---|---|
| Recommend resources, write infrastructure code | DevOps agent |
| Create any AWS resource, spend money, open network access | Owner |
| Store credentials | Never in git; environment variables or AWS Secrets Manager |

## 3. Deliverables
`requirements.txt`, `Dockerfile` (copies an allowlist only: `requirements.txt`, `app/`, `src/`, `config/`, `models/`), `.dockerignore` (repeats only the secret and tooling entries listed in `specs/infrastructure.md` section 5.1, plus `.git/`, `data/`, `notebooks/`, `infra/` and the other paths listed there; it must NOT exclude `models/` or `app/data/`, which the image needs, test I12), `Makefile` (`data`, `train` (re-runs the notebooks only, D-128), `app`, `plan`, `apply`, `restore`, `deploy-app`, `models-push`, `models-pull`, `rebuild`, `destroy`; every AWS target uses the `lpp` profile), `.github/workflows/tests.yml` (with gitleaks), Terraform in `infra/`, the bootstrap policies in `infra/bootstrap/`. `make pipeline` moves to the full build (or D-128, if the owner says yes).

## 4. Acceptance criteria
- A fresh clone, plus the two raw files, runs `make data train app` without manual steps.
- CI passes on `main`.
- No secret appears in the repo.
- Any AWS deployment has a recorded owner approval and a cost estimate first.

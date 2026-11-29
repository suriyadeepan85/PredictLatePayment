# T-014 recheck: T-013 fixes for review T-009 (`specs/infrastructure.md` v0.4)

**Role:** Reviewer, independent, read-only · **Date:** November 28, 2026 · **Branch:** `infra-spec-update` (worktree `/home/claude/plp-infra`, head `c8c9071`) · **Risk:** high (infrastructure)
**Read:** `tasks/T-014.md`, `reports/T-009_review.md`, `tasks/T-013.md`, `reports/T-013_handoff.md`, `git diff HEAD~1 -- specs/infrastructure.md specs/agents/devops_engineer.md`. Surrounding lines only: `specs/agents/devops_engineer.md` (whole file, 29 lines), `.gitignore` lines 2, 5, 16 (to check N-01), `DECISIONS.md` rows D-087 and D-120. D-128 and D-129 text taken from `tasks/T-013.md` and spec section 12 (they exist only on `main`). No AWS call. No file changed except this report.

## Verdict
**Not ready to merge yet. One short text fix is needed first (N-01). After that, it is ready to merge, subject to the owner approving v0.4 and the role spec v0.2.** All six majors and all twelve minors from T-009 are fixed, with m-12 handed back to the coordinator as the brief allowed. The fixes add one new major: the role spec and section 5.1 say `.dockerignore` "mirrors `.gitignore`", and that would exclude `models/` and `app/data/`, which the Dockerfile must copy. The other new points are minor and can be handled while `infra/bootstrap/` and the Makefile are written. No full re-review is needed: recheck only the N-01 lines.

Counts: **0 blocker, 1 major (new), 4 minor (new).** All T-009 findings are fixed.

## T-009 findings
Line numbers refer to `specs/infrastructure.md` v0.4 unless another file is named.

| ID | Status | Evidence and note |
|---|---|---|
| M-01 | Fixed | The deployer has its own `lpp-deployer-policy` and no boundary (lines 37, 54). `lpp-boundary` binds only identities Terraform creates (line 58). Creating a user or role, and putting a boundary, are allowed only with `iam:PermissionsBoundary` = `lpp-boundary` (line 56). The step 7 check now matches. See N-04 (unneeded `CreateRole`) |
| M-02 | Fixed | The deployer may list the `lpp/` prefix, Get and Put the state key, and Get, Put and Delete the `.tflock`. Everything else in the bucket is denied, including deleting the state or any of its versions (line 56). Step 8 (line 38) and section 6 rule 1 (line 81) use one `lpp` profile and give the reason. This reverses part of the v0.2 rule that the deployer cannot touch the state bucket (R-09). The reversal is within the coordinator's option and is recorded in the handoff, but the owner should accept it knowingly when approving v0.4. See N-02 (ListBucket prefix) |
| M-03 | Fixed | The owner creates the data bucket in step 6 (line 36). Section 5 lists both buckets as not managed by Terraform. `prevent_destroy` is gone everywhere (no match in the file). `make rebuild` (section 7) and `make destroy` (section 8) are plain `terraform destroy`. I1 forbids any S3 bucket in the plan and I7 expects only the data bucket |
| M-04 | Fixed | The Denied column (line 56) adds deleting a boundary, putting any boundary except `lpp-boundary`, `UpdateAssumeRolePolicy` on non-`lpp-*` roles, and any change to the four bootstrap identities and policies. On the data bucket it denies policy, ACL, public access block (correctly noted as also covering deletion), versioning, encryption, `DeleteBucket`, `DeleteObject` and `DeleteObjectVersion`. `CreateBucket` and `DeleteBucket` are denied on any bucket. The TLS-only policy goes on both buckets (step 6) and I3 checks it |
| M-05 | Fixed | Step 15(a) (line 45) adds `budgets-action-lpp`: trusted only by `budgets.amazonaws.com` with `aws:SourceAccount`, allowed only to attach or detach `lpp-runtime-deny` on `lpp-app-runtime`, with an `iam:PolicyARN` condition. It is named outside `lpp-*` and denied to the deployer. Terraform is the one source of `lpp-runtime-deny` (section 5, section 13 item 3). Section 13 item 4 and I9 mirror the change |
| M-06 | Fixed, with N-01 | `devops_engineer.md` is v0.2. Line 12 has Lightsail with in-app models and no endpoint, with pipeline and endpoint only under D-128. Line 23 lists the eight Makefile targets on the `lpp` profile, the allowlist Dockerfile, `.dockerignore`, gitleaks, and `pipeline` moved to the full build. The target list matches step 8 exactly. Keeping `restore` (open point 4) is correct, because section 7 uses it |
| m-01 | Fixed | Header lines 4 and 5 and line 8 are updated. Section 2 lists D-128, D-129 and D-130 |
| m-02 | Fixed | "D-084 pipeline" has no match in the file. The first bootstrap denies every SageMaker action. Sections 5, 11 and 12 describe the path for a yes under D-128 (amend the spec first, then re-run step 7) |
| m-03 | Fixed, but introduces N-01 | Allowlist COPY (one per path), the raw notes path named, and I10 checks the allowlist |
| m-04 | Fixed | I10 adds `git log --all --name-only` |
| m-05 | Fixed | I6 names gitleaks in `tests.yml`. I7 names both commands. See N-03 |
| m-06 | Fixed | Line 27, "steps 1 to 3" |
| m-07 | Fixed | Step 9 uses `lightsailctl --version`. I did not verify that the flag exists. If it does not, `lightsailctl --help` is an equivalent check |
| m-08 | Fixed | New step 17. The step 16 check points to I7 |
| m-09 | Fixed | Key first, then the Budgets action and detaching the policy, then apply (step 16, section 8, section 13). The reason is correct: an attached policy outside Terraform would also block deleting the user |
| m-10 | Fixed (unverified, as marked) | Section 4 names the profile ARN, the foundation-model ARN pattern, the three regions and the `bedrock:InferenceProfileArn` condition. The spec flags these as unverified and asks the bootstrap author to confirm them in the console |
| m-11 | Fixed | `/lpp/*` and "and logs" are gone. The Lightsail tag note is kept as an open check |
| m-12 | Handed back | Not recordable within T-013's file scope. Coordinator action: the handoff's not-fixed item 1 (see below) |

## New issues from the fixes

| ID | Severity | Finding | Evidence | Suggested fix |
|---|---|---|---|---|
| N-01 | major | "`.dockerignore` mirrors `.gitignore`" conflicts with the allowlist COPY. `.gitignore` ignores `models/` (line 5) and `app/data/` (line 16), and the Dockerfile must copy both. If the builder mirrors `.gitignore` literally, as `devops_engineer.md` line 23 says without qualification, the files leave the build context. Then `COPY models/` fails, or the image ships without models and precompute outputs, and I4 and I11 fail. Section 5.1 item 2 lists its mirrored entries without these two, but it still uses the word "mirrors". The same risk applies to `*.csv` (`.gitignore` line 2) if it is written as `**/*.csv`, because the precompute outputs in `app/data/` may be CSV | `devops_engineer.md` line 23; `infrastructure.md` line 76; `.gitignore` lines 2, 5, 16 | In both files, change the wording to: "`.dockerignore` repeats the secret and tooling entries of `.gitignore` listed in section 5.1, and must not exclude `models/`, `app/data/` or the precompute outputs, which the image needs." Add to I10 or I4: the built image contains `models/` and `app/data/` |
| N-02 | minor | The state `ListBucket` is limited by `s3:prefix` = `lpp/`. Terraform's S3 backend can also list the workspace prefix (`env:/` by default), for example during `terraform init` or `workspace list`. A narrow prefix condition may then give AccessDenied on the first init. I did not verify this here (no AWS) | line 56; section 6 rule 1 | When writing `infra/bootstrap/`, confirm on the first `make plan`. If it fails, also allow prefix `env:/` or set `workspace_key_prefix` under `lpp/`. Any widening stays read-only listing |
| N-03 | minor | Profiles in I7: the tagging-API command has no profile, and the deployer has no `tag:GetResources` (default deny), so with `--profile lpp` it would be refused. The "no `lpp-app-runtime` user exists" check needs IAM read, which is also not granted | line 120 | Say that I7's tagging and IAM checks run under the owner's admin profile, or add read-only `tag:GetResources` and `iam:GetUser` on `lpp-*` to the deployer |
| N-04 | minor | Least privilege: `iam:CreateRole` is allowed (with the boundary condition), but no resource in v0.4 creates a role. `lpp-sagemaker-exec` is gone and only `lpp-app-runtime`, a user, remains. The boundary caps any such role, so the risk is small | line 56 | Drop `iam:CreateRole` from the first bootstrap and add it back with the D-128 amendment if needed |
| N-05 | minor | I10 says listing the image's files "shows only the allowlisted paths". The base image's OS and Python packages would fail this as written | line 123 | "The application directory in the image (the `WORKDIR`) contains only the allowlisted paths" |

## Conflicts with decisions
- **D-087** (security split): kept. Agents still have no AWS credentials, and the owner creates the state bucket, the data bucket, the deployer and every key. The deployer's new state access is within its limited role, and the owner still reviews every plan. No conflict.
- **D-120** (live in-app scoring, no endpoint for the demo): kept. There are no SageMaker resources, all SageMaker actions are denied, and I1 and I4 are unchanged in substance.
- **D-128** (training in notebooks; pipeline and endpoint only if time is left): kept. Sections 11 and 12 and the role spec route a yes through a spec amendment and a re-run of step 7. No conflict.
- **D-129** (in-app model is the main path): stated in the header, section 1, section 12 and role spec line 12. No conflict.
- **Steps, Makefile targets and tests:** consistent apart from N-01 and N-03. Step 8, role spec line 23 and sections 7 and 8 name the same eight targets. I1, I7 and I11 match the new bucket ownership. The teardown order is the same in step 16, section 8 and section 13.

## Builder's open points 2 to 5
2. **Haiku profile ID and regions unverified:** accepted. The spec marks them clearly, and the bootstrap author confirms them in the console. No change needed before merge.
3. **Lightsail tag limits and the Small price unverified:** carried over from T-009 and still open. Resolve when writing `infra/bootstrap/` and before the cost line goes to the owner.
4. **`make restore` kept:** agreed. Section 7 depends on it, and both files now match.
5. **`make data train app` row not touched:** not a conflict with D-128 if `make train` only re-runs the notebooks. It is still a gap: the Makefile deliverables (role spec line 23) do not list `data`, `train` or `app`, but line 10 and the acceptance line 26 require them. Add them to line 23 in the next role-spec pass. This can be done with N-01.

Coordinator follow-up (handoff item 1, m-12): add a PROPOSED observation to `DECISIONS.md`, "rebuilds from the S3 copy run on the owner's laptop; Claude sessions have no AWS key and fall back to the notebooks".

## Governance
v0.4 and role spec v0.2 are marked PROPOSED. Both change an approved spec, so they need the owner's explicit approval before merge. The M-02 trade-off (the deployer may now write the state file) should be named when the owner approves.

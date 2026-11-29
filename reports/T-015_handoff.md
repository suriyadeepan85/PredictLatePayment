# T-015 handoff: fixes from recheck T-014 (round 2 of 2)

Files changed: `specs/infrastructure.md` (v0.4.1), `specs/agents/devops_engineer.md` (v0.2.1). Status stays PROPOSED. No AWS calls.

| Item | Fix |
|---|---|
| N-01 | Both specs: `.dockerignore` repeats only the listed secret and tooling entries; must not exclude `models/` or `app/data/`; no `**/*.csv`. New test I12: image `WORKDIR` contains both, non-empty |
| N-02 | New Terraform rule 7: check state listing with the `lpp/` prefix on the first `make plan`; widen (read-only) only if it fails |
| N-03 | I7: tagging and IAM checks run under the owner's admin profile; Lightsail check uses `--profile lpp` |
| N-04 | `iam:CreateRole` removed from the deployer's Allowed list |
| N-05 | I10 limited to the `WORKDIR` in the image |
| m-07 | Step 9 check is `lightsailctl --help` |
| Open point 5 | Role spec Makefile list now has `data`, `train` (notebooks only, D-128), `app` |
| Change log | "v0.4.1: fixes from recheck T-014" added |

Not fixed or still open: Haiku profile ID and regions, Lightsail tag limits and Small price (unverified, for the bootstrap author). Coordinator follow-up m-12 (PROPOSED observation in `DECISIONS.md`) is outside my files. The role spec has no change log, so its version note is in the header only. The owner must approve both specs before merge.

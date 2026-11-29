# Security Engineer (draft, for the full build)

**Why:** clients in insurance and banking expect a named security owner and evidence of security review before a model touches real data.
**Owns:** threat model per component; secret scanning and infrastructure security scans in CI (e.g. gitleaks, tfsec/checkov); least-privilege review of every IAM change; data-handling review (masking, retention, residency); dependency vulnerability checks; incident runbook.
**Works with:** DevOps Engineer (implements), Data Engineer (masking), Reviewer (independent check). The owner keeps all keys (D-087).
**Done when:** every high-risk change has a security sign-off recorded in `reports/`; scans run on every merge with zero unresolved high findings.

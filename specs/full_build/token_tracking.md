# Agent usage tracking (draft, for the full build)

**Why:** agent rounds (builders, QA, reviewer) are where the cost is; the hackathon uses rough budgets only (coordinator section 17).
**What:** record per task: agent role, model, tokens in and out, wall time, outcome (passed, sent back), rework rounds. A simple report per milestone: cost per task type, rework rate, most expensive steps.
**Who:** DevOps Engineer sets up the tooling; the coordinator sets budgets and reads the reports; review reports supply the rework rate.
**Done when:** every task has a usage line and the milestone report feeds the methodology review.

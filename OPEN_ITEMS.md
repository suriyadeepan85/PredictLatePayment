# Open questions and assumptions

Format and rules: `specs/methodology.md`. Seeded November 26, 2026.

## Questions

| ID | Question | Status | Owner | Blocks |
|---|---|---|---|---|
| Q-001 | Do the organizers accept the dataset licences (CC BY-NC, and IBM with no stated licence) and use of personal AWS and Claude accounts? | OPEN; owner proceeds and accepts the risk (Nov 28, voice: "That should be fine. And I don't have any other option.") | Owner (email sent?) | Presenting |
| Q-002 | Must the working application be hosted, or can it run on the owner's laptop? | RESOLVED (D-082: hosted) | Owner | Whether AWS becomes a must |
| Q-003 | Do the AWS credits cover Claude on Bedrock? | OPEN | Owner | Outreach draft only |
| Q-004 | What business-case figure can be shared (share of invoices paid late, cost per account in collections)? | OPEN | Owner | Deck |
| Q-005 | Add results at 0, 5 and 7 days of grace to the evaluation? | OPEN | Owner | G3 |
| Q-006 | Update spec v2 to the 3-day grace period and the cleaned counts? | OPEN | Owner | Pitch narrative |
| Q-007 | Does a separate Development Methodology Specification exist anywhere? | OPEN | Owner | None |
| Q-008 | Note features: run on IBM only (real dispute events behind the notes), or on the 50,000-row data as illustrative (no real events behind them)? | RESOLVED (D-059) | Owner | Note features spec |
| Q-009 | Is the 3-day grace period counted in calendar days or business days? | RESOLVED (D-056) | Owner | G1 |
| Q-010 | Minimum number of prior paid invoices for "sufficient" history; to be set from profiling | RESOLVED (D-061) | Claude to profile, owner to approve | G1 / G2 |
| Q-011 | Data contract v1.1 (owner's draft): adopt it, and extend it for notes and the 10-day scoring time? | RESOLVED (D-057) | Owner | G1 |
| Q-012 | Also train a Stage-1-style model on IBM (no notes), so the Stage 2 gain from notes is measured on the same data? Claude recommends yes: without it, Stage 2 versus Stage 1 compares two different datasets | RESOLVED (D-071) | Owner | G1 |
| Q-013 | Use countryCode as the IBM fairness group (5 codes, 387 to 616 invoices each, late rates 18% to 36%)? Proposed by Claude | RESOLVED (D-072) | Owner | G1 |
| Q-014 | Move the system spec (Claude Doc "Late Payment Prototype v2") into the repo as `SYSTEM_SPEC.md`, so the repo is the single source for a rebuild? The Doc can remain the pitch narrative. Claude recommends yes | OPEN | Owner | G2 |
| Q-015 | G3: is D-022's exception ("unless the group really is late more often") acceptable when it lets CA02 and new customers be flagged 6 to 7 times more often by false alarm (D-091)? Claude recommends tightening it: compare false alarms to each group's own late rate, and show these groups in the app as "review" rather than "chase" | RESOLVED (D-102) | Owner | G3 |
| Q-016 | G3: pass thresholds for M1 to M5 and default risk bands (proposed: high = top 20%, medium = next 30%) | RESOLVED (D-105) | Owner | G3 |
| Q-017 | Decision A: Stage 2 scores only invoices still unpaid on the Stage 2 date (review R-02)? Changes approved contract section 4. Claude recommends yes | RESOLVED (D-103) | Owner | G3 |
| Q-018 | Decision B: make the Stage 2 claim honest (review R-01): varied note wording with no fixed reason line, a share of disputes noted only after the Stage 2 date, and report a curve of the notes' gain against the share of disputes noted by day −10 instead of one number? Amends approved D-066. Claude recommends yes | RESOLVED (D-104) | Owner | G3 |
| Q-019 | Mark D-001 and D-004 SUPERSEDED by D-050 and D-051 (review R-12)? Only the owner can | RESOLVED (D-001, D-004 superseded) | Owner | Governance |
| Q-020 | D-102's second condition (flag rate above 1.25 times the group's own late rate) almost never triggers when the late rate is high and only 20% are flagged (IBM Stage 2: 43% late), so country 406 at 3.2 times the overall false-alarm rate passes. Keep as is, or compare the group's share of flags with its share of late invoices instead? Claude recommends the share comparison | OPEN | Owner | G3 |
| Q-021 | App spec v0.3 estimates 9.0 hours against an 8-hour budget. Accept 9 hours, with the build stopping at the cut line (minimum hosted Stage 1 demo, 6.25 hours) if time runs out? Claude recommends yes | RESOLVED (D-121) | Owner | App build |
| Q-022 | Add a secret scan and a Terraform security check (DevOps Engineer) now, for the hackathon? Minutes to add, no tokens. Claude recommends yes | OPEN | Owner | Hosting |
| Q-023 | G3 verdict (D-143): M4 fails under D-102 for five Stage 1 groups; `ml_engineer.md` M4 still words the old D-022 rule (under which it would pass). Accept G3 with the documented mitigation (those groups always go to "review", already built), or hold? Claude recommends: keep D-102, record "M4 not met; mitigated by review routing", accept G3 with that condition, and correct M4's wording to D-102 | RESOLVED (D-146) | Owner | Evidence page, deck |

## Assumptions

| ID | Assumption | Status | Evidence |
|---|---|---|---|
| A-001 | Duplicate rows are copies, not repeat invoices | RESOLVED | Every repeated doc_id is an exact copy (D-040) |
| A-002 | The 131 invoices due before their invoice date are data errors, not prepayment invoices | OPEN | Unverifiable from the data; dropping 0.3% is low-risk |
| A-003 | The meaning of payment-term codes (for example NAA8) | OPEN | Undocumented |
| A-004 | A public invoice dataset is close enough to the client's billing data to be credible | OPEN | Spec v2, A4 |
| A-005 | The approach transfers to the client; the trained model does not and is retrained there | OPEN | Spec v2, section 20 |
| A-006 | IBM disputes are raised before the Stage 2 scoring date (due date minus 10 days), so dispute notes dated before then are realistic | OPEN | The data has no dispute date |
| A-007 | The baseline date is entered on the invoice when it is posted (SAP's baseline date for payment, which can be future-dated, e.g. to delivery), so the due date and payment terms are known at Stage 1 scoring. 3,198 invoices have a baseline after posting (median 2 days, max 43); 97% are business unit CA02 with term CA10 | OPEN | Review R-05; checked Nov 27: due date = baseline + 10 days for 95% of them |
| A-008 | Default share of disputes noted only after the Stage 2 date is 30% (D-104); the deck shows the full range 0 to 100% | OPEN | No real data on when disputes are logged |
| A-009 | CAD amounts are converted to USD at a fixed 0.75 USD per CAD (approximate 2019–2020 average) for exposure in the invoice set (D-118); the rate is shown on screen | RESOLVED (owner, Nov 28, voice: "Yeah, approved") | The invoice set has no USD-converted amount (D-126) |
| A-010 | The IBM set states no currency; its amounts are shown as "currency not stated" and not converted | OPEN (coordinator, Nov 28) | `data/raw/ibm_ar.csv` header has no currency column |
| A-011 | Business View hover help covers Today's run only; Evidence and Trust pages explain terms inline instead (QA T-041 m2) | ACCEPTED for the demo, fix in the pilot (owner, Dec 1 (text, 2:35 am): "accept limits, approve reviewer file, go decks") | `reports/T-041_qa.md` |
| A-012 | The note and draft name check catches hashed keys and company-suffix names, not a plain person's name or names written with "&" (QA m5, review R-m3); the app data holds no names to leak | ACCEPTED for the demo, fix in the pilot (owner, Dec 1 (text, 2:35 am): "accept limits, approve reviewer file, go decks") | `reports/T-041_qa.md`, `reports/T-042_review.md` |
| A-013 | A draft abandoned without Approve or Reject (new draft elsewhere, dataset switch, re-run) is not written to the draft log but uses a session draft (review R-m1); nothing is sent | ACCEPTED for the demo, fix in the pilot (owner, Dec 1 (text, 2:35 am): "accept limits, approve reviewer file, go decks") | `reports/T-042_review.md` |
| Q-024 | Is a personal Anthropic API account allowed for the hackathon app under company rules (masked public and synthetic data only)? Owner to confirm, as with Q-001 | RESOLVED: owner confirms (Owner, Dec 10 (text, 7:15 am): "approve" (to: approve D-165 and D-166, confirm Q-024, start the build)) | `specs/app.md` 14.2 |

# Demo script: Late Payment Risk (5 minutes, live app)

Before you start: open the Streamlit link, enter the password, keep the sidebar visible. Figures are from the one-time test-set evaluation (D-143) unless marked otherwise. Prepared answers for questions: `docs/demo_script_notes.md`.

## 0:00 to 0:30 · The problem (no clicks)
"Billing teams find out an invoice is late after the due date, when dunning starts. By then the cash is already late. We predict which invoices will be paid late, explain why, and tell the team who to contact first, on the day the invoice is created and again ten days before it is due."

## 0:30 to 1:00 · Lock a dataset (sidebar)
Click **Invoice-day check: the invoice set**, then **Lock**.
"Everything you see now comes from one dataset: 50,000 public invoices. The model learned from invoices paid before October 2019. These open invoices are new to it." Point at the banner "Showing: the invoice set" and the timeline on Start here.

## 1:00 to 2:00 · Today's run
Go to **Today's run**. Read the replay banner in one line: "We replay the open invoices as if they were created today; the scores are exactly what the model gave on their real dates."
Click **Run today's batch**. Point at the run log: "9,654 invoices scored, 1,189 Likely late."
Point at the cards: "Likely late carries about 18.8 million dollars of estimated exposure, which is amount times chance, not a loss."

## 2:00 to 3:00 · Invoices and one invoice
Go to **Invoices**. "One list, riskiest first, with a recommended action."
Click a **chase** row. Show the chance ("about 7 in 10"), the **Why this invoice** bars ("paid late on most recent invoices"), and the template reminder: "A person edits and approves it. Nothing is ever sent."
Click a **review** row: "This customer group gets too many false alarms from the model, so a person checks first instead of chasing. That is our fairness rule working."

## 3:00 to 4:00 · Does it work? (Evidence and charts)
Go to **Evidence and charts**. Show the chart "Working the riskiest 20% of invoices reaches 1,078 of the 1,690 late ones (64%)."
"Tested once on 12,526 invoices it never saw: working the top 20% catches 64% of late payments, three times better than random. Estimated and actual late rates match closely: 12.7% against 13.5%."

## 4:00 to 4:40 · The 10-day check (switch dataset)
Click **Switch dataset** to the IBM set, **Run today's batch**, open **Invoices**.
"Ten days before the due date, new information arrives in collector notes: disputes, promises, escalations. Here each invoice shows its invoice-day score next to today's score." Open one invoice and show the notes timeline and signals.
"On 320 unseen invoices, notes raised the ranking score from 0.75 to 0.79. The notes are synthetic, anchored to real disputes, so this is an upper bound; real notes at a client are the real test."

## 4:40 to 5:00 · Trust and close
Go to **Trust and limits**. "Tested once on unseen data, fairness checked with review routing, a person approves every message, and we say plainly what it cannot do yet."
Close: "With client data, the next steps are retraining on their invoices, real collector notes, and fixing the fairness gaps per group."

## Backup slide (only if asked "how would a client adopt this?")
Open the Claude Doc "Late Payment Prototype v2", section 10.5, and show the two diagrams. Say: "Their ERP data replaces the invoice set and builds Dataset A. Their real collector notes replace our synthetic notes and build Dataset B. B goes live only if it beats A on their own data."

## If something goes wrong
- App asleep or slow: Streamlit apps sleep when idle; open the link 10 minutes before and click through once.
- No time for the IBM part: skip 4:00 to 4:40 and say one line about the 10-day check from the Start here page.

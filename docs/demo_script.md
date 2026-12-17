# Demo script: Late Payment Risk (4 minutes, deck plus live app)

Slot: 4 minutes presenting, then 2 minutes of questions. Present the frozen deck exactly as uploaded to the portal (`docs/presentation/late_payment_full.pptx`, Dec 1); the AI drafts and call brief were added after it was frozen and are shown live only, but show only slides 3, 4, 12, 5 and 33. Every other slide is a backup for questions. Numbers below were checked in the app on Dec 16, 2026.

## Before the slot (15 minutes ahead)
1. Open the live app, enter the password, then in the sidebar pick **10-day check: the IBM set** and click **Lock**.
2. Go to **Today's run** and click **Run today's batch**. Then go to **Invoices** and open invoice **8401420623** once, so everything is warm. Leave this tab open.
3. Set browser zoom to 80 to 90% so the invoice detail fits the screen. Keep IT View.
4. Open the deck in a second window. Share the whole screen, not a single window, so you can switch between deck and app without re-sharing.
5. Have the backup recording ready to play if the app does not load.

## 0:00 to 0:40 · Slide 3, the problem
"Billing teams find out an invoice is late only after the due date, when collections start. By then the cash is already late, and the reason, often a dispute or a missing PO, is found too late to fix."

## 0:40 to 1:10 · Slide 4, the solution
"We predict which invoices will be paid late, on the invoice day and again ten days before the due date. We explain why in plain words, and we turn it into action: a ranked worklist, plus a reminder or call brief written by AI that a person approves."

## 1:10 to 1:15 · Slide 12, switch to the app
"Let me show one invoice end to end."

## 1:15 to 3:15 · Live demo (2 minutes)
1. **Today's run** (15 seconds). Point at the High, Medium and Low cards. "Every open invoice is scored each night and put into High, Medium or Low risk."
2. **Invoices** (15 seconds). "One list, riskiest first, with a suggested action." Point at the top row, invoice 8401420623.
3. **Open invoice 8401420623** (40 seconds).
   - "On the invoice day this was 48%, Medium risk. Today, ten days before the due date, it is 83%, High risk."
   - Point at **What moved the score**: "The collector notes show an open dispute: the customer thinks they were billed twice. That one note moved it."
   - Point at the note in the timeline. "The model never reads this text. A note reader turns it into signals, and the model scores the signals."
4. **The notice "Open dispute: no reminder"** (30 seconds). "The app will not send a payment reminder while the invoice is disputed. Instead, the collector gets a call brief." Click **Write call brief** and scroll to it. "It says why the invoice is High risk, the open issue, and what to ask on the call. Only masked fields go to the AI, and code checks block anything the AI adds that it was not given."
5. **Actions** (20 seconds). "Everything a person approves, sends or updates is logged here. Sending is simulated: nothing ever leaves the app."

## 3:15 to 3:45 · Slide 5, does it work?
"Tested once on 12,526 invoices it never saw: the riskiest 20% of the list holds 64% of all late invoices. A simple rule, 'late last time', catches 49%."

## 3:45 to 4:00 · Slide 33, close
"Public and synthetic data only, with no client data. The next step is a pilot with one team, on their own invoices and real collector notes, measuring cash and effort saved."

## Backup slides for questions
| Question | Slide |
|---|---|
| What changes for a real client? | 25 (and 24) |
| How did you estimate ROI without client numbers? | 30, Appendix C (35) |
| How does the model decide, and why these reasons? | 19, 20, 21 |
| Full test results, including false alarms | 22 |
| Architecture and where AI is used | 15 |
| Security and data protection | 28 |
| Limits and risks | 32 |

## Short answers for likely questions
- **Where is AI used?** Two places. Machine learning (logistic regression) predicts the chance of a late payment. Generative AI (Claude) writes the reminder draft and the call brief from masked fields only. A person approves every message.
- **Is the reason the customer's real problem?** "Why it is High risk" shows what pushed the score up. The actual problem, such as "billed twice", comes from the collector notes.
- **Are the notes real?** No. They are synthetic, built around real dispute events in the IBM data, so the note gain is an upper bound. Real notes at a client are the real test.
- **Fairness?** Customer groups where the model raises too many false alarms are routed to "review" instead of "chase", so a person checks before anyone contacts them.

## If something goes wrong
- **App slow or asleep:** say "it's waking up", stay on slide 5, and come back to the app.
- **App does not load:** play the backup recording.
- **AI brief does not appear:** the app shows the template brief instead. Say "without the AI service it falls back to a template, so the collector always gets a brief."

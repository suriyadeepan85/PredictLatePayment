# Demo script notes: prepared answers (owner-requested, Nov 29)

Short answers the owner can give judges. Figures are from the one-time test-set evaluation (`reports/evaluation_2026-11-29.md`, D-143) unless marked validation.

## "Your model is not fair. Why should it win?"
"You're right: the model alone is not fair for five groups, and our own test caught that. That is the point. We built a system that measures fairness, admits where it falls short, and routes those invoices to a person instead of chasing the customer. Most models hide this; ours shows it on screen. The fix is known: separate cut-offs per group, or retraining with fairness limits, then re-testing on fresh data. With client data, that is the first step." (D-102, D-146)
Facts behind it: CA02, U002, U013 and customers with limited or no history are flagged far more often than they pay late (in CA02, 468 of 493 on-time test invoices were flagged). All of them show "review", never "chase".

## "Do the notes (Stage 2) actually help?"
"A little, under ideal conditions. On 320 unseen IBM invoices, adding notes raised AUC from 0.750 to 0.787; the gain is statistically reliable on AUC only (95% range +0.4 to +7.3 points). On the business measure, it caught 3 more late invoices in the riskiest 20%, which is within noise. The notes are synthetic, anchored to real disputes, and read by a near-perfect reader, so this is an upper bound. Real collector notes at a client are the real test." (D-111, D-143)

## "How is the Stage 2 date chosen, and which invoices are scored?"
"The Stage 2 date is each invoice's due date minus 10 calendar days. Only invoices still unpaid on that date are re-checked, because paid ones need no action (D-103). The model may use payment history as of the invoice date plus only notes dated on or before that day; later notes are invisible to it. On screen we show only the 320 invoices from the later test period, which the models never trained on (D-137)."

## "Why only 12% 'Likely late', not 20%?"
"The line is drawn on past invoices so that the riskiest 20% sit above it. Open invoices simply score lower. A manager can slide the line to match the team's capacity; probabilities never change." (D-138)

## "Why does Stage 2 flag only 8% of invoices?"
"Model B's line was set on a period where 45% of invoices were late, so it is high. We did not move it after seeing test results, because that would be tuning on the test set. At a client, lines are set on recent data." (D-145)

## Stage 1 in one line
"On 12,526 unseen invoices, the riskiest 20% held 1,078 of the 1,690 that were paid late (64%), three times better than picking at random; predicted and actual late rates were 12.7% and 13.5%."

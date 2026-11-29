Late Payment Risk — Business Application Requirements

1. Product objective

Build a Streamlit application that helps an Accounts Receivable (AR) or Billing team identify invoices at risk of late payment, understand why they are at risk, prioritize follow-up activities, and evaluate whether the predictive models provide measurable business value.

The application must serve two audiences:

1. Business users: Billing managers, AR analysts, and collections teams who need actionable information without understanding machine learning.
2. Technical evaluators: Project reviewers who need evidence that the predictive models are effective, reliable, explainable, and meaningfully different from one another.

Do not sacrifice technical evidence to simplify the business interface. Explain technical information in plain language while retaining the underlying metrics.

2. Business definition of late payment

Use the following initial business definition:

An invoice is considered late if payment is received more than 3 days after its contractual due date.

The application must clearly display this definition.

The prediction must be made before the contractual due date, using only information available at the prediction time.

The 3-day grace period defines the outcome being predicted. It must not be confused with the prediction date.

Keep the grace-period definition configurable for experimentation, but do not silently change the approved business definition.

3. Shared application navigation

Every screen must have a consistent sidebar containing:

* Application name: Late Payment Risk
* Demo date picker
* +1 day, +7 days, Reset controls
* Stage 2 assessment date
* Scoring status
* Drafts remaining
* Start here
* Dashboard
* Invoice detail
* Stage 2 re-check
* Model evidence

The demo date must control the historical information available to the application. Moving the date forward must simulate how the business situation changes.

The interface must distinguish actual historical information from synthetic demonstration information.

Customer identities must always be masked.

4. Screen 1 — Start here

Purpose: Explain the business problem and guide a first-time user.

Display:

* What the application predicts.
* What constitutes late payment.
* When predictions are made.
* What Stage 1 and Stage 2 mean.
* How to interpret risk probabilities.
* What business actions can be taken.
* How to interpret model evidence.

Include a five-step guided navigation with links to the relevant screens.

Explain that a prediction is an estimate, not a guarantee of late payment.

5. Screen 2 — Risk dashboard

Purpose: Give the billing manager a complete picture of the current invoice risk.

A. Portfolio summary

Display:

* High-risk invoice count and total invoice value.
* Medium-risk invoice count and total invoice value.
* Low-risk invoice count and total invoice value.
* Total outstanding invoice value.
* Estimated late-payment exposure.
* Number of invoices requiring follow-up.

Clearly distinguish total invoice value from probability-weighted exposure.

Do not label total invoice value as cash at risk.

If probability-weighted exposure is displayed, explain how it is calculated.

B. Risk thresholds

Provide adjustable Medium and High cut-offs.

Show the current threshold values and update the risk classifications consistently across the dashboard and invoice detail.

Provide a reset-to-default option.

Changing thresholds must not retrain the model or change its underlying prediction probabilities.

C. Invoice prioritization table

Display:

* Customer
* Invoice ID
* Invoice amount
* Posting date
* Contractual due date
* Predicted probability of late payment
* Risk category
* Recommended action
* Days until due date or days overdue
* Dispute status, where available

Sort invoices by business priority, not just alphabetically.

Make invoice records clickable.

Recommended actions must be explained:

* Chase: Consider a proactive payment reminder or customer follow-up.
* Review: Investigate the invoice before deciding on a collection action.
* Monitor: No immediate intervention is required.

Do not automatically chase customers simply because their probability is high.

D. Operational capacity

Allow the user to understand how many invoices need attention.

Where possible, show the highest-priority invoices that fit a selected daily follow-up capacity.

6. Screen 3 — Invoice detail and reminder draft

Purpose: Help an AR employee understand an individual invoice and decide what to do.

Display:

Invoice information

* Masked customer identifier.
* Invoice ID.
* Invoice amount.
* Posting date.
* Contractual due date.
* Outstanding/payment status.
* Payment history.

Model assessment

* Predicted probability.
* Risk category.
* Recommended action.
* Model/stage that generated the score.
* Date and time of the assessment.

Explanation of risk

Show three to five understandable reasons supported by the available data.

Examples:

* Paid late on 4 of the last 5 invoices.
* Average 9 days late over the last year.
* Invoice amount is unusually large for this customer.

Distinguish historical evidence from current invoice circumstances.

Operational context

Where data is available, display:

* Existing customer communications.
* Open disputes.
* Missing purchase orders.
* Payment promises.
* Previous reminders.
* Payment received or dispute resolved status.

Reminder draft

Generate a polite, editable reminder based on the invoice context.

The application must:

* Clearly indicate that the reminder is only a draft.
* Never send automatically.
* Require human approval.
* Allow editing, approval, and discard.
* Avoid inappropriate reminders when a dispute or other customer issue is unresolved.

7. Screen 4 — Stage 2 re-check

Purpose: Demonstrate how new information can change an invoice’s predicted risk.

Explain the two-stage process prominently.

Stage 1 — Historical behavior assessment

Uses invoice characteristics and historical payment behavior to estimate late-payment risk.

Stage 2 — Updated assessment

Uses the Stage 1 information together with eligible new information, such as disputes, missing purchase orders, payment promises, and escalation information, available at the second assessment point.

The exact assessment dates must be clearly displayed.

A. Re-check queue

Show invoices due for reassessment, their original Stage 1 probabilities, and their current status.

B. New information timeline

Display dated, masked customer notes.

Identify whether information is:

* A real historical event.
* Synthetic demonstration content.
* A generated summary of an underlying event.

C. Extracted business signals

Display understandable yes/no or unavailable indicators:

* Open dispute.
* Missing PO.
* Promise to pay.
* Escalation.

Do not treat missing information as an automatic No.

D. Updated assessment

Show side by side:

Item	Stage 1	Stage 2
Prediction probability	Original score	Updated score
Risk category	Original band	Updated band
Recommended action	Original action	Updated action

Explain what caused the assessment to change, where the evidence supports that explanation.

A Stage 2 assessment must be allowed to increase or decrease risk. It must not automatically make every invoice riskier.

E. What-if analysis

Retain the dispute-information availability chart.

Explain its meaning in business language: How does the amount of dispute information available by the reassessment date affect the model’s predictions?

Display:

* Baseline without additional notes.
* Updated model result.
* Scenario assumptions.
* Evaluation-only reference or ceiling, where applicable.
* Uncertainty range, where statistically supported.

Clearly label hypothetical scenarios as what-if analysis, not actual operational performance.

Do not present a training-period result as independent validation or test evidence.

8. Screen 5 — Model evidence

Purpose: Demonstrate whether the models work and whether the second stage provides additional value.

This screen is mandatory. Do not remove technical evaluation information.

A. Evaluation progression

Show:

* Training.
* Validation.
* Test set.
* Open invoice forecasting.

Clearly distinguish completed evaluation from future or pending evaluation.

Open invoices must not be presented as ground-truth accuracy results because their eventual payment outcomes are not yet known.

B. Model comparison

Display Stage 1 and Stage 2 side by side.

Explain their purpose:

* Stage 1: Prediction based on historical invoice and payment information.
* Stage 2: Updated prediction using additional eligible dispute and operational information.

Include the following metrics for both stages:

1. AUC.
2. PR-AUC.
3. Precision.
4. Recall.
5. Top 20% capture of actual late invoices.
6. Predicted versus actual late-payment rate.
7. Number of invoices evaluated.

Include a comparison of:

* Absolute improvement or deterioration.
* Percentage-point differences where applicable.
* Whether the difference is statistically reliable.
* Whether the difference has practical business significance.

Ensure both models are evaluated on appropriately comparable populations and clearly disclose any differences in evaluation coverage.

C. Business interpretation

Add a plain-language explanation beside every metric.

For example:

“If the team investigates the highest-risk 20% of invoices, the model identifies 63% of all invoices that eventually become late.”

Do not imply that 63% of all chased invoices will be late. These are two different measures.

D. Calibration

Show predicted versus actual late-payment rates in meaningful probability groups.

Explain whether a prediction of 70% corresponds approximately to a 70% observed late-payment rate in comparable evaluated invoices.

E. Fairness and segment checks

Retain the fairness table.

Show:

* Customer group or segment.
* Number of invoices.
* False-alarm ratio.
* Comparison with the overall population.
* Status: OK or REVIEW.

Explain why a group has been flagged and whether the sample size is sufficient for interpretation.

F. Evaluation integrity

Display:

* Evaluation period.
* Data cutoff date.
* Outcome definition.
* Model version.
* Evaluation population.
* Training and validation methodology.
* Test-set status.
* Known limitations.

Clearly distinguish training, validation, and independent test results.

9. Data and demonstration requirements

The project currently contains 48,839 deduplicated invoices:

* 39,158 historical paid invoices.
* 9,681 open invoices.

Historical paid invoices can support retrospective evaluation, subject to the agreed data eligibility and time-based split.

Open invoices are used for forecasting and operational demonstration, not for claiming prediction accuracy without known outcomes.

Use a time-based evaluation approach:

* Older eligible invoices for training.
* More recent eligible paid invoices for testing.
* Open invoices for forecasting.

Prevent data leakage: a model must never use information that would not have been available at the time of its prediction.

Synthetic dispute notes must be visibly identified. They must not be represented as actual customer communications.

10. Overall design principles

1. Business language first, technical detail available alongside it.
2. Consistent risk scores, cut-offs, and classifications throughout the application.
3. Every recommended action must have a clear business reason.
4. Never confuse invoice value, expected late-payment exposure, and actual financial loss.
5. Never represent predictions as confirmed future outcomes.
6. Preserve model evaluation metrics and comparisons.
7. Clearly distinguish actual, synthetic, and hypothetical information.
8. No automatic customer communication or collection action.
9. All screens must use the same masked customer and invoice identifiers.
10. The application must be useful to a billing manager who has never studied machine learning.

11. Acceptance criteria

The application is acceptable only when a business user can answer these questions without assistance:

* How many invoices are currently at risk?
* What is their total outstanding value?
* Which invoices should be investigated first?
* Why is a particular invoice considered risky?
* What has changed between the first and second assessment?
* What action should the billing team consider?
* How effective is Stage 1?
* Does Stage 2 add measurable value?
* Can I trust the evaluation results?
* What are the limitations of the predictions?

The technical reviewer must also be able to inspect the underlying evaluation metrics, model comparisons, evaluation populations, and fairness checks.

Final objective: Build an application that demonstrates both business usefulness and genuine predictive-model effectiveness, without making the business user understand the internal machine learning implementation.
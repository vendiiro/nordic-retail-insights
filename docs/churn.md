# Churn models

Question: among known customers, who is less likely to place another order, and do models beat a
simple recency rule? All figures are model estimates for screening, not certainties.

## Definition
Non-contractual retail has no cancellation date, so churn is defined by silence: a customer is
"churned" at cut-off c if they place no order in the 90 days after c. Only customers with at least
one order on or before c are scored. Customers without a customer ID are not in this analysis.

## Method
- Features at cut-off c use only orders on or before c: recency, order count, log total spend,
  tenure, average gap between orders, orders and log spend in the last 90 days, average order value.
- Training rows are customer snapshots at cut-offs 30 days apart, the first 180 days after the first
  order in the data, whose 90-day window ends before the test cut-off. The test cut-off is the latest
  one with a fully observed window (last order date - 90 days). No random split, no look-ahead
  (`tests/test_churn.py`).
- Models: `recency_baseline` (longer silence = higher risk; a rule, no learning), `logistic`,
  `gradient_boosting`, `mlp` (scikit-learn, seed 42).
- Metrics on the test cut-off: ROC AUC, average precision, Brier score (learned models), top-decile lift,
  and a calibration table (mean estimate vs observed rate per decile).
- Candidate list: customers who ordered in the last 365 days, scored at the last day of the data with
  the best model by AUC fitted on all labelled snapshots, ranked by estimate x last-year sales (`value_at_risk`).

## Limits
- One test cut-off. The test window (Sep-Dec 2011) follows the autumn peak, so its base rate is not
  typical of other times of the year; metrics from one window carry noise.
- The same customers appear in training and test snapshots at different dates; that is realistic for
  a time split but means the test is not on unseen customers.
- Wholesale-like customers order irregularly; a long gap can be normal for them, so a high estimate is
  a reason to look, not to act.
- Features are order-level only; no product, price or marketing data.

## Commands
`uv run build-marts; uv run export-churn` -> `data/export/churn/` (metrics, calibration, candidates).

## Results
Real-file results: pending a run on the owner's PC (to be filled in here, including negative results).
On the synthetic sample (pipeline check only) the learned models beat the recency rule on AUC by
a small margin.

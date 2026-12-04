# Customers: RFM, Pareto and cohorts (report pages 3-4)

Built on known customers only (owner decision 2026-12-03): lines without a customer ID stay in
sales but never reach these tables. Run: `uv run build-marts`, then `uv run export-customers`
(CSVs in `data/export/customers/`) or `uv run export-powerbi` (everything Power BI needs).

## Definitions

| Item | Definition |
|---|---|
| Order | A non-cancelled invoice with sales lines and a positive total (`customer_orders`) |
| Recency | Days from the customer's last order to the day after the last date in the data |
| Frequency | Number of orders; score by thresholds 1, 2, 3-4, 5-9, 10+ -> 1..5 |
| Monetary | Net sales of the customer (orders minus cancellations), GBP |
| R and M scores | Quintiles (5 = most recent / highest value); ties broken by customer_id |
| Segment | Champions (R>=4, F>=4), Potential loyalists (R>=4, F 2-3), New customers (R>=4, F=1), Loyal customers (R=3, F>=4), Needs attention (R=3), At risk (R<=2, F>=3), Hibernating (R<=2, F<=2) |
| Pareto decile | Customers with net sales > 0 ranked by net sales; decile 1 = top 10 % |
| Cohort | Month of the first order; retention = share of the cohort with an order in month n |

Customers who only appear with cancellations (no own order in the data) are not scored. That is
the gap between known customers (5,942 in `dim_customer`) and buying customers.
Segments, shares and retention describe the past; they are not predictions.

## Queries

`dbt/models/marts/customer_orders.sql`, `customer_rfm.sql` (tested: unique, scores 1-5, accepted
segments) and `sql/customer_{rfm,segments,pareto,cohorts}.sql`. Tests: `tests/test_customers.py`
(hand-counted three-customer fixture for scores, segments, Pareto and cohorts; sample invariants).

## Real-file results

Recorded after the run on the owner's PC.

## Results (real file, run 2026-12-03 on the owner's PC)
- Customers scored: 5,852. Repeat customer rate 72.35 %.
- Segment Champions: 1,390 customers (23.8 %) with 69.6 % of net sales.
- Pareto: the top decile of customers carries 63.2 % of net sales, the top 20 % carry 76.7 %.

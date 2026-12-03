# Spec: task 5, customers (RFM, Pareto, cohorts)

Status: implemented (task 5 PR). Definitions and queries: `docs/customers.md`.
- dbt marts `customer_orders` and `customer_rfm` (tested); four reviewed SQL result queries; `export-customers`.
- Power BI: tables customer_rfm, customer_segments, customer_pareto, customer_cohorts (disconnected result tables),
  page 3 Customers (KPIs, segment treemap and bar, Pareto, customer table) and page 4 Retention (cohort matrix, curve).
- New reference values: Customers Scored, Repeat Customer Rate, Top 20 Percent Share.
- `dim_date.date_key` is now a real date (it was a timestamp); date arithmetic needs it.
Acceptance: hand-counted fixture, invariants on the sample, real-file figures recorded after the owner's run.

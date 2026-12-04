# Changelog

## 2026-12-03 (task 2)
- dbt staging and star schema (`stg_sales_lines`, `fct_sales_line`, `dim_*`), `build-marts` command, tests reconciled with the profile, CI step.

## 2026-12-03 (later)
- Real UCI file downloaded and profiled on Windows; figures and cleaning decisions in `docs/data-source.md`.

## 2026-12-03
- Task 1: UCI Online Retail II download and conversion with manifest, seeded synthetic offline
  sample, DuckDB data-quality profile, tests, CI (Ubuntu + Windows), project rules, ADR-001.

## 2026-12-03 (fix)
- Profile counts repeat lines across the overlapping sheets; cancellation test limited to product lines; sample reproduces the overlap.

## 2026-12-03 (task 3)
- EDA queries in sql/, `export-eda`, docs/eda.md, tests, CI step.

## 2026-12-03 (task 4)
- Power BI project as code (`export-powerbi`, `build-powerbi`), pages 1-2, measures doc, reference values, tests; `eda_largest_orders` gets `reversed_share`; real EDA results in docs/eda.md.

## 2026-12-03 (task 5)
- customer_orders and customer_rfm marts, RFM segments, Pareto, cohorts, `export-customers`, Power BI pages 3-4, dim_date.date_key is a date.

## 2026-12-03 (task 6)
- Weekly demand forecast backtest (`export-forecast`), rolling origin over the last 26 full weeks, horizons 1 and 4, three baselines and three learned models; Power BI page 5; scikit-learn and numpy dependencies.

## 2026-12-03 (task 7)
- Churn models with 90-day label and time cut-off (`export-churn`), calibration table, candidate list, Power BI page 6.

## 2026-12-03 (task 8)
- ABC classification and basket pairs (`export-products`), Power BI products page.

## 2026-12-03 (task 9)
- What-if page with parameter tables, scenario measures and SQL reference values for the default selection.

## 2026-12-03 (task 10 prep)
- Real-file results in docs, publishing guide (docs/publish.md), README headline results.
## 2026-12-03 (Desktop fix)
- Measures renamed so no measure shares a name with a column of its table (Power BI Desktop error on first open); test added.

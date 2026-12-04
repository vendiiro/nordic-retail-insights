# Publishing the report (task 10)

The report is a Power BI project as code (`uv run build-powerbi` writes `powerbi\nordic_retail.pbip`).
Steps that need Power BI Desktop and the owner's account:

1. `uv run export-powerbi; uv run build-powerbi`, open `powerbi\nordic_retail.pbip` in Power BI Desktop,
   set the `ExportFolder` parameter to the full path of `data\export\powerbi` if asked, then Refresh.
2. Check: the cards on page 1 match `data\export\powerbi\reference_values.json`. On the What-if page select
   price +5 %, elasticity -1.2, cancelled value kept 25 %: the cards match `scenario_net_sales` and
   `cancel_scenario_net_sales`. Note any visual that renders wrongly (line chart, matrix, treemap) and the refresh time.
3. Save as `nordic_retail.pbix` locally (the `.pbix` is not committed; it contains the local path).
4. Publish to Power BI Service (My workspace). Publish to web may be blocked in the university tenant; if
   it is, use the fallback: one screenshot per page in `docs/img/`, a PDF export, and a short screen recording.
5. Never publish with row-level secrets: the data is public (CC BY 4.0) and contains no personal data beyond
   anonymous customer numbers, but keep the repo public only with the data folder git-ignored.

## Reference values from the real file
Net sales 18,926,266.18. What-if defaults (price +5 %, elasticity -1.2, 25 % of cancelled value kept):
`scenario_net_sales` 18,680,224.72 and `cancel_scenario_net_sales` 19,105,372.67. These are what the
What-if cards must show after Refresh with those selections.

## Portfolio text (draft, edit freely)
- CV line: "Built an end-to-end retail analytics project on open data: dbt/DuckDB star schema, SQL EDA, an
  8-page Power BI report (PBIP as code), demand forecast and churn models with honest time-based evaluation
  (baselines vs Ridge, gradient boosting and a neural network), tested in CI on Windows and Linux."
- Demo outline (2 minutes): data quality page, customers and retention, forecast vs baselines (including the
  result where simple models win, if so), churn calibration, what-if page.

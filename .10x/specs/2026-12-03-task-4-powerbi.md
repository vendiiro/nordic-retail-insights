# Spec: task 4, Power BI project as code (pages 1-2)

Status: implemented (task 4 PR); Desktop refresh to be checked on Windows.

- `uv run export-powerbi`: model CSVs (`fct_sales_line` 11 columns, `dim_date`, `dim_country`) and the
  four EDA tables to `data/export/powerbi/`, plus `reference_values.json` from
  `sql/powerbi_reference_values.sql`. Headers are checked against the model.
- `uv run build-powerbi`: TMDL model (import mode, `ExportFolder` parameter, en-US) and PBIR report
  with two pages: Executive summary (year and country slicers, 5 KPI cards, net sales vs previous year
  by month, net sales by country) and EDA and data quality (checks, order value histogram,
  cancelled value by month, weekday-hour matrix, largest orders). Adapted from the generator in
  `nordic-data-platform` that Desktop opened and refreshed.
- Measures: Net Sales, Gross Sales, Cancelled Value, Orders, Average Order Value, Buying Customers,
  Cancellation Rate, Net Sales PY, Net Sales Share (docs/powerbi/measures.md, generated from code).
- Tests: hand-counted reference values, every DAX reference and visual field resolves, CSV headers
  match the model, relationships/sort columns exist, docs in sync.
- Not covered by tests: rendering in Desktop and Service. No Python visuals (Publish to web).

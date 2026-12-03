# EDA and data quality (report page 2)

Six reviewed queries in `sql/`, run by `uv run export-eda` against the star schema
(`uv run build-marts` first). Each writes a CSV to `data/export/eda/` that Power BI reads.
All figures are GBP, after cleaning (repeat lines counted once, non-product lines, zero prices and
adjustments excluded), as defined in `docs/data-source.md`.

| Query / CSV | Visual on page 2 | Question for management |
|---|---|---|
| `eda_quality_summary` | bar of checks with share of lines | Can the numbers be trusted? What was cleaned? |
| `eda_monthly_sales` | line + columns (net sales, orders, cancelled value) | How does sales move over time, how seasonal is it? |
| `eda_order_value_distribution` | histogram on a log axis | Typical versus very large orders |
| `eda_weekday_hour` | heat map | When do orders arrive? |
| `eda_country_sales` | map and bar | Where does the money come from? |
| `eda_largest_orders` | table | Outliers to check before modelling |

Tests (`tests/test_eda.py`): a hand-counted 7-line fixture for every query, and a reconciliation
on the sample (monthly and country net sales equal the fact table, weekday-hour orders equal distinct
invoices). Real-file figures are recorded below after the run on the owner's PC.

## Real-file results

Not yet recorded.

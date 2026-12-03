# Data source: UCI Online Retail II

- Page: https://archive.ics.uci.edu/dataset/502/online+retail+ii
- Download used by `uv run download-data`: `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
- Licence: CC BY 4.0. Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine
  Learning Repository. https://doi.org/10.24432/C5CG6D
- Content: all transactions of a UK-based, registered non-store online retailer (mostly
  giftware, many wholesale customers), 01/12/2009 to 09/12/2011. One Excel workbook with two
  sheets, `Year 2009-2010` and `Year 2010-2011`.

## Columns (workbook -> CSV)

| Workbook | CSV | Notes |
|---|---|---|
| Invoice | invoice | Prefix `C` = cancellation |
| StockCode | stock_code | Product code; some codes are not products (POST, M, BANK CHARGES, ...) |
| Description | description | Trimmed |
| Quantity | quantity | Negative on cancellations and some adjustments |
| InvoiceDate | invoice_ts | `YYYY-MM-DD HH:MM:SS`, local UK time |
| Price | unit_price | GBP per unit |
| Customer ID | customer_id | Empty when unknown; float `12346.0` becomes `12346` |
| Country | country | Customer's country |
| (sheet name) | source_sheet | Which workbook sheet the row came from |

## Reproducibility

`download-data` writes `data/raw/manifest.json` with the zip's SHA-256, row counts per sheet and
the conversion time. Later runs can pass `--expect-sha256 <value>` to make sure they use the same file.
Verified run 2026-12-03 on the owner's Windows PC (PowerShell 7, Python 3.11.9, duckdb 2.0.1):
zip SHA-256 `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`
(zip 45.6 MB, CSV 110 MB, download and conversion 3 min 51 s). To pin it:
`uv run download-data --expect-sha256 572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`.

| Sheet | Rows |
|---|---|
| Year 2009-2010 | 525,461 |
| Year 2010-2011 | 541,910 |
| Total | 1,067,371 |

## First profile of the real file (`uv run profile-data`, 2026-12-03)

| Measure | Value | Note |
|---|---|---|
| Invoices | 53,628 | |
| Customers | 5,942 | distinct non-empty customer IDs |
| Products | 5,242 | distinct non-non-product stock codes |
| Countries | 43 | |
| First / last line | 2009-12-01 07:45 / 2011-12-09 12:50 | |
| Cancellation lines | 19,494 | 1.8 % of lines |
| Lines without customer ID | 243,007 | 22.8 % of lines |
| Non-product lines | 6,093 | postage, manual, bank charges, ... |
| Lines with price <= 0 | 6,207 | |
| Negative quantity, not a cancellation | 3,457 | adjustments and write-offs, not sales |
| Exact repeat lines, within a sheet | 12,133 | |
| Exact repeat lines, across the two sheets | 22,202 | the sheets overlap on 2010-12-01 to 2010-12-09 |
| Exact repeat lines, total | 34,335 | all but the first copy |
| Net sales (product lines, GBP), repeat lines counted twice | 19,382,476.01 | first run of task 1, before the overlap was found |
| Net sales (product lines, GBP), repeat lines once | 18,926,266.18 | the figure used from task 2 on |

Cleaning decisions for the staging layer (task 2) follow from this: rows without a customer ID
count towards revenue but are excluded from customer-level analyses (RFM, cohorts, churn); exact
exact repeat lines are dropped from the fact table and counted (the sheet overlap is a certain duplicate; within-sheet repeats may be genuine repeated scans, so the count stays visible in the profile); non-product
codes and non-positive prices are kept in a separate flag, not silently deleted; negative quantities
without a cancellation invoice are treated as adjustments. The synthetic sample mimics the types of
quirks but not these shares (for example it has no negative quantities outside cancellations), so
its numbers are never quoted as real.

## Profile definitions

See the module docstring of `src/retail/profile.py` (cancellation line, non-product line, sales
line, net sales).

## Star schema (task 2)

`uv run build-marts` (real file) or `uv run build-marts --sample` runs dbt staging and marts in
`data/warehouse/retail.duckdb`. Rules and model list: `.10x/specs/2026-12-03-task-2-star-schema.md`.

## Findings from the first real build (2026-12-03, owner's PC)

- `fct_sales_line` has 1,033,036 rows (1,067,371 minus 34,335 repeat lines); `dim_customer` 5,942,
  `dim_product` 5,304 stock codes, `dim_country` 43, `dim_date` 739 days. Net sales 18,926,266.18.
- The first expectation (1,055,238 fact rows) only removed repeats within a sheet. The workbook's
  sheets overlap: "Year 2009-2010" runs to 2010-12-09 and "Year 2010-2011" starts on 2010-12-01, so
  those days appear twice (22,202 lines). They are counted once. `profile-data` now reports
  repeats within sheets, across sheets and in total.
- One real cancellation invoice with a positive quantity exists (C496350, code M "Manual", 373.57).
  The dbt test on cancellation quantities covers product lines only.

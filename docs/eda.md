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

## Real-file results (owner's PC, 2026-12-03)

All numbers GBP, after cleaning, from `uv run export-eda` on the full file.

- **Trust:** of 1,067,371 raw lines, 3.2 % are repeat copies (34,335), 1.8 % cancellations,
  0.3 % adjustments, 0.6 % non-product, 22.8 % have no customer ID and 0.6 % a price <= 0.
  1,021,128 lines (95.7 %) count as sales.
- **Sales over time:** monthly net sales run from 0.48M (April 2011) to 1.43M (November 2011).
  September to November are the peak months in both years (Nov 2010 1.39M, Nov 2011 1.43M).
  December 2011 is partial (data ends 9 December), so its 0.44M is not a decline.
- **Cancelled value** is usually 1-5 % of gross, with spikes: January 2011 (91,525) and
  December 2011 (174,091). Both spikes come from the two largest "orders" below, which were
  cancelled.
- **Where:** United Kingdom 85.4 % of net sales (16.17M), then EIRE 3.2 %, Netherlands 2.9 %,
  Germany 2.0 %, France 1.6 %. EIRE and the Netherlands have 3 and 22 buying customers: a few
  wholesale accounts, not a broad market.
- **Order value:** 24 log buckets from 0.18 to 177,828. Most orders fall between 100 and 1,000;
  the long tail above 10,000 has 86 orders.
- **Outliers:** the two largest invoices, 581483 (168,469.60, 80,995 units, customer 16446) and
  541431 (77,183.60, 74,215 units, customer 12346), are single-line orders that were cancelled
  later. They stay in gross sales and the distribution; `reversed_share` in
  `eda_largest_orders` shows how much of a top order the same customer cancelled. Orders without a
  customer ID cannot be matched, so their reversed share reads 0 even if cancelled.
- **Decision:** keep these orders in the data and flag them rather than deleting them. Models
  in later tasks use known customers only and treat very large orders with caution (e.g. log or
  winsorised order value).

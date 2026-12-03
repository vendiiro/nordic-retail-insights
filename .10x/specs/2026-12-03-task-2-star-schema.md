# Spec: task 2, dbt staging and star schema

Status: implemented (task 2 PR). Decision by the owner on 2026-12-03: lines without a customer ID
count in sales but are left out of customer-level models.

## Layers
- `stg_sales_lines` (view): every raw line, typed, never deleted. Flags: `is_cancellation`
  (invoice starts with C), `is_adjustment` (negative quantity, not a cancellation), `is_non_product`
  (postage, manual, bank charges, ...), `has_customer`, `is_repeat_line` (2nd and later exact copy),
  `counts_as_sales` (product line, price > 0, sale or cancellation). `line_amount = quantity * price`.
- `fct_sales_line`: staging minus repeat lines. Net sales = `sum(line_amount) where counts_as_sales`.
- `dim_customer`: known customers only (first/last order, orders, cancelled invoices, main country).
- `dim_product`: one row per stock code, most frequent description, `is_product`, median price.
- `dim_date`: gapless daily spine over the data range with ISO week and weekday fields.
- `dim_country`: with a domestic flag.

## Tests
dbt: unique, not null, relationships (customer relationship tested only where customer_id is set),
cancellations never have positive quantity. pytest: a hand-counted 7-line fixture, a gapless date
spine and a reconciliation of the star schema with the independent DuckDB profile (row counts,
duplicates removed, net sales, missing-customer lines, cancellations, customers) on the sample.
Run on the real file with `uv run build-marts` (owner's PC).

## Open
Repeat lines may be genuine double scans; they are removed from the fact table and counted
(34,335 in the real file: 12,133 within a sheet and 22,202 across the overlapping sheets). Revisit if the net-sales gap against the profile matters to a page.

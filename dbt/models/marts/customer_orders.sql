-- One row per known customer and invoice that is a real order: not a cancellation, sales lines only,
-- positive invoice value. Customer-level models (RFM, cohorts) start here; lines without a
-- customer ID never reach it (owner decision 2026-12-03).
select
    customer_id,
    invoice,
    min(invoice_ts) as order_ts,
    cast(min(invoice_ts) as date) as order_date,
    sum(line_amount) as order_value
from {{ ref('fct_sales_line') }}
where customer_id is not null and counts_as_sales and not is_cancellation
group by customer_id, invoice
having sum(line_amount) > 0

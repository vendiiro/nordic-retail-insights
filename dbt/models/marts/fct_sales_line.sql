-- Fact: one row per invoice line, exact repeat lines removed (first occurrence kept).
-- The removed count is reported by `profile-data` (duplicate_lines) and tested in tests/.
select
    line_id,
    invoice,
    stock_code,
    customer_id,
    country,
    cast(invoice_ts as date) as date_key,
    invoice_ts,
    quantity,
    unit_price,
    line_amount,
    is_cancellation,
    is_adjustment,
    is_non_product,
    has_customer,
    counts_as_sales
from {{ ref('stg_sales_lines') }}
where not is_repeat_line

-- One row per stock code; description = most frequent non-empty description.
select
    stock_code,
    mode(description) filter (where description is not null) as description,
    bool_or(not is_non_product) as is_product,
    min(invoice_ts) as first_sold_ts,
    median(unit_price) filter (where unit_price > 0) as median_unit_price
from {{ ref('stg_sales_lines') }}
where not is_repeat_line
group by stock_code

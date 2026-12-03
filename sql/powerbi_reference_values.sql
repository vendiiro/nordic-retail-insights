-- SQL twins of the report-page measures (docs/powerbi/measures.md). The values are written to
-- reference_values.json by `uv run export-powerbi`; DAX in Power BI must show the same numbers.
with sales as (
    select * from fct_sales_line where counts_as_sales
)
select
    round(sum(line_amount), 2) as net_sales,
    round(sum(line_amount) filter (where not is_cancellation), 2) as gross_sales,
    round(-sum(line_amount) filter (where is_cancellation), 2) as cancelled_value,
    count(distinct invoice) filter (where not is_cancellation) as orders,
    round(
        sum(line_amount) filter (where not is_cancellation)
        / count(distinct invoice) filter (where not is_cancellation), 2
    ) as average_order_value,
    count(distinct customer_id) filter (where not is_cancellation) as buying_customers,
    round(
        -sum(line_amount) filter (where is_cancellation)
        / sum(line_amount) filter (where not is_cancellation), 4
    ) as cancellation_rate
from sales

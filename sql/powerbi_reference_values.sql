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
    ) as cancellation_rate,
    -- What-if reference: price +5 %, elasticity -1.2, 25 % of cancelled value kept.
    round(sum(line_amount) * 1.05 * (1 + (-1.2) * 0.05), 2) as scenario_net_sales,
    round(sum(line_amount) + (-sum(line_amount) filter (where is_cancellation)) * 0.25, 2)
        as cancel_scenario_net_sales,
    (select count(*) from customer_rfm) as customers_scored,
    (select round(count(*) filter (where frequency > 1) * 1.0 / count(*), 4) from customer_rfm)
        as repeat_customer_rate,
    (
        select round(sum(net_sales) filter (where decile <= 2) / sum(net_sales), 4)
        from (
            select net_sales, ntile(10) over (order by net_sales desc, customer_id) as decile
            from customer_rfm where net_sales > 0
        )
    ) as top_20_percent_share
from sales

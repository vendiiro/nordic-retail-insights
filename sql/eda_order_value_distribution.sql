-- Distribution of order value (non-cancelled invoices with a positive sales total) in quarter-decade
-- log10 buckets, so the long right tail is readable on a log axis.
with orders as (
    select invoice, sum(line_amount) as order_value
    from fct_sales_line
    where counts_as_sales and not is_cancellation
    group by invoice
    having sum(line_amount) > 0
), bucketed as (
    select floor(log10(order_value) * 4) / 4 as log10_bucket, order_value from orders
)
select
    concat(round(power(10, log10_bucket), 2), ' - ', round(power(10, log10_bucket + 0.25), 2))
        as bucket_label,
    round(power(10, log10_bucket), 2) as bucket_from,
    round(power(10, log10_bucket + 0.25), 2) as bucket_to,
    count(*) as orders,
    round(sum(order_value), 2) as order_value_total
from bucketed
group by log10_bucket
order by log10_bucket

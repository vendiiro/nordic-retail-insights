-- Orders by ISO weekday and hour (heat map). One row per non-cancelled invoice, placed at its first line.
with orders as (
    select invoice, min(invoice_ts) as first_ts, sum(line_amount) as order_value
    from fct_sales_line
    where counts_as_sales and not is_cancellation
    group by invoice
)
select
    isodow(first_ts) as iso_weekday,
    dayname(first_ts) as weekday_name,
    hour(first_ts) as hour_of_day,
    count(*) as orders,
    round(sum(order_value), 2) as order_value_total
from orders
group by 1, 2, 3
order by 1, 3

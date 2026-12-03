-- Monthly net sales, orders, buying customers and cancelled value (GBP) from the fact table.
select
    d.year_month,
    round(sum(f.line_amount) filter (where f.counts_as_sales), 2) as net_sales,
    count(distinct f.invoice) filter (where f.counts_as_sales and not f.is_cancellation) as orders,
    count(distinct f.customer_id) filter (where f.counts_as_sales and not f.is_cancellation)
        as buying_customers,
    round(coalesce(-sum(f.line_amount) filter (where f.counts_as_sales and f.is_cancellation), 0), 2)
        as cancelled_value
from fct_sales_line f
join dim_date d using (date_key)
group by d.year_month
order by d.year_month

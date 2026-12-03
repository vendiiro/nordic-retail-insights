-- Net sales by country with share of total (GBP, after cleaning).
with by_country as (
    select
        country,
        sum(line_amount) filter (where counts_as_sales) as net_sales,
        count(distinct invoice) filter (where counts_as_sales and not is_cancellation) as orders,
        count(distinct customer_id) filter (where counts_as_sales and not is_cancellation)
            as buying_customers
    from fct_sales_line
    group by country
)
select
    country,
    round(net_sales, 2) as net_sales,
    round(net_sales / sum(net_sales) over (), 4) as share_of_net_sales,
    orders,
    buying_customers
from by_country
where net_sales is not null
order by net_sales desc

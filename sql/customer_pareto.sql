-- Pareto by customer decile: customers ranked by net sales (customers with net sales > 0 only).
-- decile 1 = the top 10 % of customers.
with ranked as (
    select customer_id, net_sales, ntile(10) over (order by net_sales desc, customer_id) as decile
    from customer_rfm
    where net_sales > 0
), by_decile as (
    select decile, count(*) as customers, sum(net_sales) as net_sales from ranked group by decile
)
select
    decile,
    customers,
    round(net_sales, 2) as net_sales,
    round(net_sales / sum(net_sales) over (), 4) as share_of_net_sales,
    round(sum(net_sales) over (order by decile) / sum(net_sales) over (), 4) as cumulative_share
from by_decile
order by decile

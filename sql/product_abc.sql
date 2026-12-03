-- ABC classification: products ranked by net sales (GBP, sales lines, products with net sales > 0).
-- Class A = products up to 80 % of cumulative net sales (the product that crosses 80 % is included),
-- B = up to 95 %, C = the rest.
with p as (
    select f.stock_code, d.description, sum(f.line_amount) as net_sales, sum(f.quantity) as units
    from fct_sales_line f
    join dim_product d using (stock_code)
    where f.counts_as_sales
    group by f.stock_code, d.description
    having sum(f.line_amount) > 0
), ranked as (
    select *,
        row_number() over (order by net_sales desc, stock_code) as sales_rank,
        sum(net_sales) over (order by net_sales desc, stock_code) as running,
        sum(net_sales) over () as total
    from p
)
select
    stock_code,
    description,
    sales_rank,
    round(net_sales, 2) as net_sales,
    units,
    round(net_sales / total, 5) as share_of_net_sales,
    round(running / total, 5) as cumulative_share,
    case
        when (running - net_sales) / total < 0.80 then 'A'
        when (running - net_sales) / total < 0.95 then 'B'
        else 'C'
    end as abc_class
from ranked
order by sales_rank

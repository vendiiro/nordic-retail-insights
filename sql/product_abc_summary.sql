-- ABC classes in one row each: how few products carry most of the sales.
with abc as (
    select * from (
        select
            net_sales,
            case
                when (sum(net_sales) over (order by net_sales desc, stock_code) - net_sales)
                     / sum(net_sales) over () < 0.80 then 'A'
                when (sum(net_sales) over (order by net_sales desc, stock_code) - net_sales)
                     / sum(net_sales) over () < 0.95 then 'B'
                else 'C'
            end as abc_class
        from (
            select f.stock_code, sum(f.line_amount) as net_sales
            from fct_sales_line f
            where f.counts_as_sales
            group by f.stock_code
            having sum(f.line_amount) > 0
        )
    )
)
select
    abc_class,
    count(*) as products,
    round(count(*) * 1.0 / sum(count(*)) over (), 4) as share_of_products,
    round(sum(net_sales), 2) as net_sales,
    round(sum(net_sales) / sum(sum(net_sales)) over (), 4) as share_of_net_sales
from abc
group by abc_class
order by abc_class

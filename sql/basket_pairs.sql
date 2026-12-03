-- Market-basket pairs: products bought together in the same order (invoice).
-- Only the 500 products in most orders; pairs seen in at least 20 orders; top 100 by lift.
-- support = pair orders / all orders; confidence A->B = pair orders / orders with A;
-- lift = support / (support A * support B); lift > 1 means they co-occur more than by chance.
with items as (
    select distinct invoice, stock_code
    from fct_sales_line
    where counts_as_sales and not is_cancellation
), totals as (select count(distinct invoice) as n from items),
item_orders as (
    select stock_code, count(*) as orders from items group by stock_code
), top_items as (
    select stock_code, orders from item_orders order by orders desc, stock_code limit 500
), basket as (
    select i.invoice, i.stock_code from items i join top_items t using (stock_code)
), pairs as (
    select a.stock_code as a_code, b.stock_code as b_code, count(*) as pair_orders
    from basket a
    join basket b on a.invoice = b.invoice and a.stock_code < b.stock_code
    group by a.stock_code, b.stock_code
    having count(*) >= 20
)
select
    p.a_code,
    da.description as a_description,
    p.b_code,
    db.description as b_description,
    p.pair_orders,
    round(p.pair_orders * 1.0 / t.n, 5) as support,
    round(p.pair_orders * 1.0 / oa.orders, 4) as confidence_a_to_b,
    round(p.pair_orders * 1.0 / ob.orders, 4) as confidence_b_to_a,
    round(p.pair_orders * 1.0 * t.n / (oa.orders * ob.orders), 3) as lift
from pairs p
cross join totals t
join item_orders oa on oa.stock_code = p.a_code
join item_orders ob on ob.stock_code = p.b_code
join dim_product da on da.stock_code = p.a_code
join dim_product db on db.stock_code = p.b_code
order by lift desc, pair_orders desc, a_code, b_code
limit 100

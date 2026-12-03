-- The 20 largest non-cancelled invoices: outlier check before any model sees the data.
-- reversed_share: units of the order that the same customer later or elsewhere cancelled for the
-- same stock code (0 when the order has no customer ID, so that case is not detected).
-- Cancelled units are matched per customer and stock code and may be used by more than one line.
with top as (
    select
        invoice,
        min(invoice_ts) as invoice_ts,
        any_value(country) as country,
        any_value(customer_id) as customer_id,
        count(*) as lines,
        sum(quantity) as units,
        round(sum(line_amount), 2) as order_value
    from fct_sales_line
    where counts_as_sales and not is_cancellation
    group by invoice
    order by order_value desc, invoice
    limit 20
), cancelled as (
    select customer_id, stock_code, sum(-quantity) as cancelled_units
    from fct_sales_line
    where is_cancellation and counts_as_sales and customer_id is not null
    group by customer_id, stock_code
), reversed as (
    select l.invoice, sum(least(l.quantity, coalesce(c.cancelled_units, 0))) as reversed_units
    from fct_sales_line l
    join top t using (invoice)
    left join cancelled c on c.customer_id = l.customer_id and c.stock_code = l.stock_code
    where l.counts_as_sales and not l.is_cancellation
    group by l.invoice
)
select
    t.invoice, t.invoice_ts, t.country, t.customer_id, t.lines, t.units, t.order_value,
    round(coalesce(r.reversed_units, 0) * 1.0 / t.units, 4) as reversed_share
from top t
left join reversed r using (invoice)
order by t.order_value desc, t.invoice

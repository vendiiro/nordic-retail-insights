-- The 20 largest non-cancelled invoices: outlier check before any model sees the data.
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

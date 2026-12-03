-- Known customers only (customer_id present). Lines without an ID stay in the fact table.
with lines as (
    select * from {{ ref('fct_sales_line') }} where customer_id is not null
), country as (
    select customer_id, mode(country) as country from lines group by customer_id
)
select
    l.customer_id,
    c.country,
    min(l.invoice_ts) as first_ts,
    max(l.invoice_ts) as last_ts,
    count(distinct l.invoice) filter (where not l.is_cancellation) as orders,
    count(distinct l.invoice) filter (where l.is_cancellation) as cancelled_invoices
from lines l
join country c using (customer_id)
group by l.customer_id, c.country

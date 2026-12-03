-- One row per real order of a known customer: input for the churn models.
select customer_id, order_date, round(order_value, 2) as order_value
from customer_orders
order by customer_id, order_date, invoice

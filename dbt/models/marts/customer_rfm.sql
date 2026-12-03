-- One row per known customer with at least one order: recency, frequency, monetary, scores, segment.
-- Recency is measured to the day after the last day in the data, so it is reproducible.
-- R and M scores are quintiles (5 = best; ties broken by customer_id); F uses fixed thresholds
-- because most customers have few orders: 1, 2, 3-4, 5-9, 10+ orders -> 1..5.
with as_of as (select max(date_key) + 1 as as_of_date from {{ ref('dim_date') }}),
orders as (
    select
        customer_id,
        count(*) as frequency,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date
    from {{ ref('customer_orders') }}
    group by customer_id
), money as (
    -- Net of cancellations: monetary value is what the customer kept.
    select customer_id, sum(line_amount) as net_sales
    from {{ ref('fct_sales_line') }}
    where customer_id is not null and counts_as_sales
    group by customer_id
), base as (
    select
        o.customer_id, o.first_order_date, o.last_order_date, o.frequency,
        date_diff('day', o.last_order_date, a.as_of_date) as recency_days,
        round(m.net_sales, 2) as net_sales
    from orders o
    join money m using (customer_id)
    cross join as_of a
), scored as (
    select
        *,
        6 - ntile(5) over (order by recency_days, customer_id) as r_score,
        case when frequency = 1 then 1 when frequency = 2 then 2 when frequency <= 4 then 3
             when frequency <= 9 then 4 else 5 end as f_score,
        ntile(5) over (order by net_sales, customer_id) as m_score
    from base
)
select
    customer_id, first_order_date, last_order_date, recency_days, frequency, net_sales,
    r_score, f_score, m_score,
    case
        when r_score >= 4 and f_score >= 4 then 'Champions'
        when r_score >= 4 and f_score >= 2 then 'Potential loyalists'
        when r_score >= 4 then 'New customers'
        when r_score = 3 and f_score >= 4 then 'Loyal customers'
        when r_score = 3 then 'Needs attention'
        when f_score >= 3 then 'At risk'
        else 'Hibernating'
    end as segment
from scored

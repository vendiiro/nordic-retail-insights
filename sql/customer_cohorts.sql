-- Cohort retention: customers grouped by the month of their first order; share of each cohort that
-- ordered again in month n after it (month 0 = 100 %). Known customers with an order only.
with first_orders as (
    select customer_id, date_trunc('month', first_order_date) as cohort_start
    from customer_rfm
), active as (
    select distinct customer_id, date_trunc('month', order_date) as active_month
    from customer_orders
), joined as (
    select
        f.cohort_start,
        date_diff('month', f.cohort_start, a.active_month) as months_since,
        count(distinct a.customer_id) as customers_active
    from first_orders f
    join active a using (customer_id)
    group by f.cohort_start, months_since
), sizes as (
    select cohort_start, count(*) as cohort_size from first_orders group by cohort_start
)
select
    strftime(j.cohort_start, '%Y-%m') as cohort_month,
    j.months_since,
    s.cohort_size,
    j.customers_active,
    round(j.customers_active * 1.0 / s.cohort_size, 4) as retention
from joined j
join sizes s using (cohort_start)
order by j.cohort_start, j.months_since

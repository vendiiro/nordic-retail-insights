-- Weekly net sales (GBP, ISO weeks starting Monday) for the demand forecast backtest.
-- Only complete weeks inside the data range are kept: the first week (1 Dec 2009 is a Tuesday)
-- and the last (data ends Fri 9 Dec 2011) are partial and would look like false drops.
-- Weeks without any sale (holiday closure) stay in the series as 0, so it has no gaps.
with bounds as (
    select min(date_key) as first_day, max(date_key) as last_day from dim_date
),
weeks as (
    select distinct date_trunc('week', date_key)::date as week_start from dim_date
),
weekly as (
    select
        date_trunc('week', f.date_key)::date as week_start,
        sum(f.line_amount) as net_sales,
        count(distinct f.invoice) filter (where not f.is_cancellation) as orders
    from fct_sales_line f
    where f.counts_as_sales
    group by 1
)
select
    k.week_start,
    round(coalesce(w.net_sales, 0), 2) as net_sales,
    coalesce(w.orders, 0) as orders
from weeks k
cross join bounds b
left join weekly w using (week_start)
where k.week_start >= b.first_day
  and k.week_start + 6 <= b.last_day
order by k.week_start

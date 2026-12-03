with bounds as (
    select min(cast(invoice_ts as date)) as d0, max(cast(invoice_ts as date)) as d1
    from {{ ref('stg_sales_lines') }}
)
select
    cast(d as date) as date_key,
    year(d) as year,
    quarter(d) as quarter,
    month(d) as month,
    strftime(d, '%Y-%m') as year_month,
    monthname(d) as month_name,
    isoyear(d) as iso_year,
    weekofyear(d) as iso_week,
    isodow(d) as iso_weekday,
    dayname(d) as weekday_name,
    isodow(d) >= 6 as is_weekend
from bounds, unnest(generate_series(d0, d1, interval 1 day)) as t(d)

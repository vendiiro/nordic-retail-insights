-- Data-quality summary for report page 2: one row per check, with its share of all raw lines.
-- Source: stg_sales_lines (every raw line, flagged; nothing deleted).
with t as (select count(*) as n from stg_sales_lines)
select check_name, lines, round(lines * 1.0 / n, 4) as share_of_lines
from (
    select 'raw lines' as check_name, count(*) as lines, 1 as ord from stg_sales_lines
    union all select 'repeat lines (exact copies, also across the overlapping sheets)',
        count(*) filter (where is_repeat_line), 2 from stg_sales_lines
    union all select 'cancellation lines', count(*) filter (where is_cancellation), 3
        from stg_sales_lines
    union all select 'adjustments (negative quantity, not a cancellation)',
        count(*) filter (where is_adjustment), 4 from stg_sales_lines
    union all select 'non-product lines (postage, manual, bank charges, ...)',
        count(*) filter (where is_non_product), 5 from stg_sales_lines
    union all select 'lines without customer ID', count(*) filter (where not has_customer), 6
        from stg_sales_lines
    union all select 'lines with price <= 0', count(*) filter (where unit_price <= 0), 7
        from stg_sales_lines
    union all select 'lines that count as sales (after cleaning)',
        count(*) filter (where counts_as_sales and not is_repeat_line), 8 from stg_sales_lines
), t
order by ord

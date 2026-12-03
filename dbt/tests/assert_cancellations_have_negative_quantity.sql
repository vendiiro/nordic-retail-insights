select * from {{ ref('stg_sales_lines') }}
where is_cancellation and quantity > 0

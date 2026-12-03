-- Product cancellations never have a positive quantity. Non-product lines are excluded: the real
-- file has one "Manual" line (C496350) on a cancellation invoice with quantity +1.
select * from {{ ref('stg_sales_lines') }}
where is_cancellation and not is_non_product and quantity > 0

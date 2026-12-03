select country, country = 'United Kingdom' as is_domestic
from (select distinct country from {{ ref('fct_sales_line') }})

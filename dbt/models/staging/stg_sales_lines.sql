-- One row per raw line, typed, with quality flags. Nothing is deleted here.
-- Rules (docs/data-source.md): a cancellation has an invoice starting with "C"; an adjustment is a
-- negative quantity outside a cancellation; non-product codes are postage, manual, bank charges, ...
with src as (
    select * from read_csv('{{ var("raw_csv") }}', header = true, all_varchar = true)
), typed as (
    select
        invoice,
        stock_code,
        nullif(description, '') as description,
        try_cast(quantity as integer) as quantity,
        try_cast(invoice_ts as timestamp) as invoice_ts,
        try_cast(unit_price as double) as unit_price,
        try_cast(nullif(customer_id, '') as bigint) as customer_id,
        country,
        source_sheet
    from src
), flagged as (
    select
        *,
        row_number() over (
            partition by invoice, stock_code, description, quantity, invoice_ts, unit_price,
                         customer_id, country
            order by source_sheet
        ) as occurrence,
        starts_with(invoice, 'C') as is_cancellation,
        (not regexp_matches(stock_code, '^[0-9]')
            or upper(stock_code) in ('POST', 'DOT', 'M', 'D', 'C2', 'BANK CHARGES', 'AMAZONFEE',
                                     'CRUK', 'S', 'B')) as is_non_product,
        customer_id is not null as has_customer
    from typed
)
select
    row_number() over (order by invoice_ts, invoice, stock_code, occurrence) as line_id,
    invoice, stock_code, description, quantity, invoice_ts, unit_price, customer_id, country,
    source_sheet,
    is_cancellation,
    (quantity < 0 and not is_cancellation) as is_adjustment,
    is_non_product,
    has_customer,
    (occurrence > 1) as is_repeat_line,
    round(quantity * unit_price, 2) as line_amount,
    -- Counts towards net sales: product line, positive price, a sale or a cancellation.
    (not is_non_product and unit_price > 0 and (is_cancellation or quantity > 0)) as counts_as_sales
from flagged

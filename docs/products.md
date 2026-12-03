# Products: ABC classification and basket pairs

Wording: leads to check, not causes or advice. Queries: `sql/product_abc.sql`,
`sql/product_abc_summary.sql`, `sql/basket_pairs.sql`; run with `uv run export-products`.

## ABC
Products with net sales above zero (sales lines only: postage, adjustments and zero prices are not
products) are ranked by net sales in GBP. Cumulative share is computed in rank order. A product is
class **A** if the cumulative share before it is under 80 %, **B** if under 95 %, otherwise **C**.
The product that crosses the 80 % line is therefore in A. `product_abc_summary` gives products and
net sales per class; a test checks it against the product table.

## Basket pairs
Basket = one invoice that is not a cancellation, distinct products. Only the 500 products found in
the most orders are paired (keeps the pair count manageable), and only pairs seen in at least 20
orders are kept; the 100 with the highest lift are exported.
- support = pair orders / all orders
- confidence A to B = pair orders / orders with A
- lift = support / (support A x support B). Above 1: bought together more often than if the two were
  independent.

## Limits
- High lift on rare products can come from a few wholesale orders; read it with pair orders.
- Orders are invoices, not customers; one customer's bulk order counts once, which is the point.
- Pairs show co-occurrence only. Whether bundling would raise sales cannot be read from this data.

## Results
Real-file results: pending a run on the owner's PC (to be filled in here).

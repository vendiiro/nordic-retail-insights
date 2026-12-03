# Spec: task 8, products (ABC and basket pairs)

Status: implemented (task 8 PR). Definitions and limits: `docs/products.md`.
- ABC by cumulative net sales (A to 80 %, B to 95 %, C rest), summary per class.
- Basket pairs from invoices: top 500 products by orders, pairs with at least 20 orders, top 100 by lift.
- `export-products`; Power BI products page (class shares, cumulative curve, product table, pair table).
Acceptance: hand-counted fixture for classes and for support, confidence and lift; summary equals the product table; real-file results recorded after the owner's run.

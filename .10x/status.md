# Status

2026-12-03: Task 1 merged (PR #1) and verified on the real UCI file on the owner's Windows PC:
1,067,371 rows, 9 tests pass, profile recorded in `docs/data-source.md`.
Next: task 2 (dbt staging + star schema) using the documented cleaning decisions.

2026-12-03: Task 2 implemented (PR open): dbt staging + star schema, reconciled with the profile in pytest (12 tests). Real-file run on the owner's PC pending.

2026-12-03: Real-file build found the sheet overlap (22,202 repeats across sheets) and one product-less cancellation with positive quantity; fixed in `fix-sheet-overlap`. Real figures: fact 1,033,036 rows, net sales 18,926,266.18, 5,942 customers.

2026-12-03: Task 3 implemented (PR open): six EDA queries, `export-eda`, 5 tests. Real-file run pending.

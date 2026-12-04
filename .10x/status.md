# Status

2026-12-03: Task 1 merged (PR #1) and verified on the real UCI file on the owner's Windows PC:
1,067,371 rows, 9 tests pass, profile recorded in `docs/data-source.md`.
Next: task 2 (dbt staging + star schema) using the documented cleaning decisions.

2026-12-03: Task 2 implemented (PR open): dbt staging + star schema, reconciled with the profile in pytest (12 tests). Real-file run on the owner's PC pending.

2026-12-03: Real-file build found the sheet overlap (22,202 repeats across sheets) and one product-less cancellation with positive quantity; fixed in `fix-sheet-overlap`. Real figures: fact 1,033,036 rows, net sales 18,926,266.18, 5,942 customers.

2026-12-03: Task 3 implemented (PR open): six EDA queries, `export-eda`, 5 tests. Real-file run pending.

2026-12-03: Task 3 merged (PR #5) and run on the real file (results in `docs/eda.md`). Task 4 implemented (PR open): PBIP generator, 2 report pages, measures + reference values, 26 tests. Desktop refresh pending.

2026-12-03: PR #6 merged; build-marts/export-powerbi/build-powerbi ran on the owner's PC (fact 1,033,036 rows, net sales 18,926,266.18, 7 reference values). Task 5 implemented (PR open): customer marts, RFM, Pareto, cohorts, report pages 3-4, 30 tests. Desktop check of the report still pending.

2026-12-03: PR #7 merged. Task 6 implemented (PR open): weekly demand forecast backtest (naive, seasonal naive, level-adjusted seasonal naive, Ridge, gradient boosting, MLP), `export-forecast`, report page 5, 38 tests. Real-file results pending.

2026-12-03: PR #8 merged. Task 7 implemented (PR open): churn models (recency baseline, logistic, gradient boosting, MLP), 90-day label, time cut-off, calibration, candidate list, `export-churn`, report page 6. Real-file results pending.

2026-12-03: Task 8 implemented (PR open, branch stacked on task 7 until PR #9 merges): ABC classification, basket pairs (support, confidence, lift), `export-products`, report page 7. Real-file results pending.

2026-12-03: PR #9 merged. Task 8 PR #10 open. Task 9 implemented (PR to open after #10): what-if page (price change, assumed elasticity, cancelled value kept), scenario measures with SQL reference twins.

2026-12-03: PR #10 merged (tasks 8-9). Real-file run of the whole pipeline on the owner's PC: 52 tests pass, all exports ok. Results recorded in docs (negative forecast result, churn calibration too high). Task 10 (publish) needs the owner's Power BI Desktop.

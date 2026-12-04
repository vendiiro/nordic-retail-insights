# Handoff

Latest first. Each entry lets another agent or person continue without the chat.

## 2026-12-03 (final) — all code tasks merged, publishing left

- PRs #1-#10 merged. Real-file run (main 69430de): 52 tests pass, build-marts 28 s, export-forecast 96 s, export-churn 33 s,
  export-powerbi 141 s. Results in docs/{customers,forecast,churn,products}.md; details in `data\real_results.txt` (local, ignored).
- Findings: forecast negative result (seasonal naive wins); churn AUC 0.79-0.80 vs 0.76 recency rule, poorly calibrated; Champions 23.8 % of customers, 69.6 % of sales.
- Open: owner opens `powerbi\nordic_retail.pbip` in Desktop, refreshes, compares cards with reference_values.json (incl. What-if defaults), sends screenshots; then task 10 per `docs/publish.md` (Publish to web may be blocked in the LUT tenant; fallback screenshots/PDF/video).
- Decisions open: none blocking. Possible follow-ups: forecast with more history or a hybrid seasonal-naive + model; calibration (isotonic) for churn.

## 2026-12-03 (Desktop fix) — measure names

- First open in Power BI Desktop failed: "Retention cannot be created because a column with the same name exists".
  Power BI refuses a measure named like a column of its table (case-insensitive). Renamed Retention -> Retention Rate,
  Elasticity -> Price Elasticity, WAPE -> Forecast WAPE, MAE -> Forecast MAE; test `test_measure_names_do_not_clash_with_columns`.
- Opened in Desktop on the owner's PC after the fix: no errors, 23 tables refreshed, 8 pages. Cards: Net Sales 18,926,266.18 and Orders 39,516 match; Buying Customers showed 5,853 vs 5,852: DAX DISTINCTCOUNT counts the blank customer_id; fixed with DISTINCTCOUNTNOBLANK (test added).
- Desktop is the only real validator of the generated TMDL/PBIR; expect further small errors and fix them one by one (error text from "Copy details").

## 2026-12-03 (task 9) — what-if page

- Branch `task-9-whatif` (stacked on `task-8-products` until PR #10 merges; then merge main into it): parameter tables
  `whatif_*`, measures `Scenario Net Sales`, `Scenario Change`, `Cancel Scenario Net Sales`, new reference keys
  `scenario_net_sales` and `cancel_scenario_net_sales`. Desktop check: select +5 %, -1.2, 25 % and compare the cards with `reference_values.json`.
- Next: task 10 (publish to Power BI Service, screenshots, demo video, CV line) needs the owner's Desktop and tenant.

## 2026-12-03 (task 8) — products

- Branch `task-8-products` (stacked on `task-7-churn` until PR #9 merges; then merge main into it): `sql/product_abc*.sql`,
  `sql/basket_pairs.sql`, `uv run export-products`, Power BI products page. Definitions: `docs/products.md`.
- Still pending on the owner's PC: real-file results for customers, forecast, churn, products.
- Next: task 9 (what-if page, DAX reference values checked against SQL), then 10 (publish, screenshots).

## 2026-12-03 (task 7) — churn models

- Branch `task-7-churn`: `sql/churn_orders.sql`, `src/retail/churn.py`, `uv run export-churn`, Power BI page 6
  (AUC bar, metrics table, calibration line, candidate table). Method and limits: `docs/churn.md`.
- PR #8 (task 6) is merged. Still pending on the owner's PC: real-file results for customers, forecast and churn
  (`git pull; uv sync; uv run build-marts; uv run export-customers; uv run export-forecast; uv run export-churn; uv run export-powerbi; uv run build-powerbi`),
  then fill the "Results" sections of `docs/customers.md`, `docs/forecast.md`, `docs/churn.md`.
- Next: task 8 (basket analysis with lift, ABC + products page), then 9 (what-if page), 10 (publish).

## 2026-12-03 (task 6) — weekly demand forecast

- Branch `task-6-forecast`: `sql/forecast_weekly.sql`, `src/retail/forecast.py`, `uv run export-forecast`,
  Power BI page 5 (backtest lines per model, actuals, WAPE bar, metrics table), 38 tests. Method and limits: `docs/forecast.md`.
- PR #7 (task 5) is merged. Real-file customer results (`docs/customers.md`) and real forecast results
  (`docs/forecast.md`) still need a run on the owner's PC: `git pull; uv sync; uv run build-marts; uv run export-customers; uv run export-forecast; uv run export-powerbi; uv run build-powerbi`.
- Sample results are synthetic and say nothing about the real retailer.
- Next: task 7 (churn models: logistic, tree ensemble, MLP; time cut-off, 90-day label, calibration, candidate list + page 6).

## 2026-12-03 (task 5) — customers

- Branch `task-5-customers`: dbt `customer_orders`, `customer_rfm`; SQL `customer_*`; `uv run export-customers`;
  Power BI pages 3 (Customers) and 4 (Retention); 30 tests. Definitions in `docs/customers.md`.
- Real run of PR #6 on the owner's PC: reference values net sales 18,926,266.18, orders 39,516,
  average order 497.08, buying customers 5,852, cancellation rate 3.65 %. 90 known customers appear
  only with cancellations (5,942 - 5,852).
- Not verified: the report in Power BI Desktop (owner to open `powerbi\nordic_retail.pbip`), real-file customer results.
- Next: task 6 (weekly demand forecast backtest: seasonal naive, Ridge, gradient boosting, MLP + page 5).

## 2026-12-03 (task 4) — Power BI project, pages 1-2

- Branch `task-4-powerbi-project`. `uv run export-powerbi` + `uv run build-powerbi` produce
  `powerbi/nordic_retail.pbip` (git-ignored, contains the local CSV path). 26 tests, CI step.
- Real EDA results are in `docs/eda.md` (two largest "orders" were cancelled: flagged with
  `reversed_share`, not deleted).
- Not verified: opening/refreshing in Power BI Desktop, visual rendering, refresh time with 1.03M
  rows. Ask the owner to open the file (card) and then compare the cards with `reference_values.json`.
- Next: task 5 (RFM, cohorts, Pareto in SQL + page 3).

## 2026-12-03 (task 3) — EDA and data quality

- Branch `task-3-eda-data-quality`. Six queries in `sql/eda_*.sql`, `uv run export-eda` writes CSVs
  to `data/export/eda/`, 5 new tests (19 total), CI step. Mapping to page 2 in `docs/eda.md`.
- Real run on the owner's PC pending: `uv run build-marts; uv run export-eda`, then fill
  "Real-file results" in `docs/eda.md`.
- Next: task 4, Power BI project as code (PBIP generator), pages 1-2, DAX measures.

## 2026-12-03 (task 2) — dbt star schema

- Branch `task-2-dbt-star-schema` (includes the docs PR #2 content). Owner decision: lines without
  customer ID stay in sales, are excluded from customer models.
- Done: `dbt/` project (duckdb), staging view with quality flags, `fct_sales_line` (exact repeat lines
  removed), `dim_customer/product/date/country`, `uv run build-marts [--sample]`, 12 pytest tests
  incl. reconciliation with the profile, CI step. All pass in the cloud; Windows via CI.
- Not yet run on the real 1.07M-row file: run `uv run build-marts` on the PC and compare fct rows
  (expected 1,067,371 - 12,133 = 1,055,238) and customers (5,942).
- Next: task 3, EDA and data-quality SQL for report page 2.
- 2026-12-03 (real run, fix branch `fix-sheet-overlap`): the first run on the real file found the
  workbook sheets overlap on 2010-12-01..09 (22,202 cross-sheet repeats) and one product-less
  cancellation with positive quantity. Fixed: profile counts repeats across sheets, dbt test
  restricted to product lines, sample reproduces the overlap. Real figures: fct 1,033,036 rows,
  net sales 18,926,266.18 (see `docs/data-source.md`).

## 2026-12-03 (later) — Task 1 verified on the real file

- PR #1 merged. On the owner's PC the real download worked: 1,067,371 rows (525,461 + 541,910),
  zip SHA-256 `572e3627...e67bfb` (full value in `docs/data-source.md`), 9 tests pass on Windows.
- Real profile: 53,628 invoices, 5,942 customers, 22.8 % lines without customer ID, 19,494
  cancellation lines, 12,133 duplicate lines, 3,457 negative quantities outside cancellations, net
  sales GBP 19.38M. Table and cleaning decisions in `docs/data-source.md`.
- The owner allowed Claude to run things on his PC (Remote Control) within safety limits and to ask
  input with multiple-choice cards.
- Next: task 2, dbt staging + star schema, using the cleaning decisions above.

## 2026-12-03 — Task 1: data foundation

- Repo: `vendiiro/nordic-retail-insights` (created by the owner 2026-12-03; decision card chose
  "new public repo, open data"). `main` holds an initial commit; task 1 is on branch
  `task-1-data-foundation` with its PR (see PR list).
- Done: `download-data` (UCI zip -> one CSV + manifest with SHA-256), `make-sample` and `demo`
  (seeded synthetic sample, offline), `profile-data` (DuckDB data-quality profile), 9 pytest
  tests, ruff clean, CI matrix Ubuntu + Windows (pwsh).
- Tested: pytest, ruff check/format, `uv run --offline demo` in the cloud (Linux). Windows via CI.
- Not tested: download of the real UCI file (cloud network blocks archive.ics.uci.edu). The owner
  runs `uv run download-data` and `uv run profile-data` in `C:\dev\nordic-retail-insights` and the
  figures go into `docs/data-source.md`.
- Open decisions: none blocking. Later: Publish to web in the LUT tenant (fallback screenshots/PDF/video).
- Next: task 2, dbt staging + star schema (see `docs/PLAN.md`).
- Plan doc: https://claude.ai/artifact/KmScCDa3Uj736Dnpsg7WZq

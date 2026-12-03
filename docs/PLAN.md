# Plan

Full plan (Finnish, with page-by-page rationale): https://claude.ai/artifact/KmScCDa3Uj736Dnpsg7WZq

Decision 2026-12-03: new public repo with open data (owner's choice on the decision card),
separate from `nordic-data-platform`, whose ERP/cloud plan continues unchanged.

| # | Task (half a day or less, one PR each) | State |
|---|---|---|
| 1 | Repo, UCI download + conversion with manifest, synthetic offline sample, first data-quality profile, CI (Ubuntu + Windows) | Done (PR #1), verified on real data |
| 2 | dbt staging + star schema: `fct_sales_line`, `dim_customer`, `dim_product`, `dim_date`, `dim_country` + tests | Done (PR #3, #4), verified on real data |
| 3 | EDA and data quality: reviewed SQL, CSV exports and tested numbers for report page 2 | Done (PR #5), verified on real data |
| 4 | Power BI project as code (PBIP generator), pages 1-2, DAX measures in `docs/powerbi/measures.md` | Done (PR #6); Desktop check pending |
| 5 | RFM, cohorts and Pareto (dbt + SQL) + report pages 3-4 | Done (PR #7) |
| 6 | Weekly demand forecast backtest: seasonal naive, Ridge, gradient boosting, MLP + page 5 | Done (PR #8) |
| 7 | Churn models (logistic, tree ensemble, MLP), time cut-off, 90-day label, calibration, candidate list + page 6 | Done (PR #9) |
| 8 | Basket analysis (lift) and ABC + products page | Done (PR #10) |
| 9 | What-if page, DAX reference values checked against SQL | PR open |
| 10 | Publish to Power BI Service, README screenshots, demo video, CV line | |

Open: Publish to web may be blocked in the LUT tenant (fallback: screenshots, PDF, video);
MLP in scikit-learn by default, PyTorch optional.

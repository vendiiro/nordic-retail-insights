# Nordic Retail Insights

Executive Power BI analytics, EDA and machine learning (including a neural network) on open
retail data. A portfolio project: it shows SQL, data quality work, honest model evaluation and
decision-oriented reporting in one pipeline. Educational use only; nothing here is business advice.

Status: tasks 1-9 of 10 done (data, star schema, EDA, customers, demand forecast, churn, products,
what-if; 8 report pages). Task 10 (publishing) needs the owner's Power BI Desktop and tenant.
See [the plan](docs/PLAN.md) and [status](.10x/status.md).

## Headline results (real file)
- Net sales GBP 18.9 M; UK 85 % of sales; top 20 % of customers carry 76.7 %; 72 % of customers order again.
- Forecast: no learned model (Ridge, gradient boosting, MLP) beat "same week last year" over 26 test weeks. A negative result, reported as is ([docs/forecast.md](docs/forecast.md)).
- Churn: learned models reach ROC AUC 0.79-0.80 against 0.76 for a simple recency rule; estimates are too high (poor calibration) ([docs/churn.md](docs/churn.md)).

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): every
transaction of a UK-based online retailer from 1 Dec 2009 to 9 Dec 2011, about 1.07 million lines.
Licensed CC BY 4.0. Details and cleaning rules: [docs/data-source.md](docs/data-source.md).

> Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
> https://doi.org/10.24432/C5CG6D

## Quick start (Windows, PowerShell 7)

Keep the repo in a path without non-ASCII characters, for example `C:\dev\nordic-retail-insights`.

```powershell
cd C:\dev
git clone https://github.com/vendiiro/nordic-retail-insights
cd nordic-retail-insights
uv sync
uv run demo            # offline: synthetic sample -> data-quality profile
uv run download-data   # once, ~45 MB from UCI -> data/raw/online_retail_ii.csv
uv run profile-data    # profile of the real file
uv run build-marts     # dbt star schema + tests (add --sample to use the synthetic sample)
uv run export-eda      # EDA CSVs -> data/export/eda/
uv run export-customers  # RFM, Pareto, cohorts -> data/export/customers/
uv run export-forecast   # weekly demand forecast backtest -> data/export/forecast/
uv run export-churn      # churn models, calibration, candidate list -> data/export/churn/
uv run export-products   # ABC classes and basket pairs -> data/export/products/
uv run export-powerbi  # CSVs for the Power BI model -> data/export/powerbi/
uv run build-powerbi   # writes powerbi/nordic_retail.pbip (open in Power BI Desktop)
uv run pytest
```

`uv run demo` needs no network and no account. Its sample is synthetic and seeded; its numbers
say nothing about the real retailer.

## Planned report (Power BI Desktop + Service)

1. Executive summary: KPIs vs prior year, trend with a forecast band, revenue bridge
2. EDA and data quality
3. Customers: RFM segments, cohort retention, Pareto, customer value
4. Products: ABC, basket pairs by lift
5. Demand forecast: naive, Ridge, gradient boosting and an MLP compared in a rolling-origin backtest
6. Churn: logistic regression, tree ensemble and MLP, time-based cut-off, calibration, lift
7. What-if: retention scenarios as model estimates

Models run in Python; Power BI shows their result tables with native visuals.

## Licence

Code: MIT. Data: CC BY 4.0 (UCI), not redistributed in this repo.

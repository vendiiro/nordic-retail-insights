# Spec: task 6, weekly demand forecast backtest

Status: implemented (task 6 PR). Method, metrics and limits: `docs/forecast.md`.
- `sql/forecast_weekly.sql`: weekly net sales, complete ISO weeks only, empty weeks kept as 0.
- `retail.forecast`: rolling-origin backtest over the last 26 weeks, horizons 1 and 4 weeks.
  Baselines: naive, seasonal naive, level-adjusted seasonal naive. Learned: Ridge, gradient boosting, MLP.
- `export-forecast` writes forecast_weekly, forecast_backtest, forecast_metrics CSVs; Power BI page 5.
Acceptance: hand-counted baselines and metrics, a test that changing future values does not change
features or learned forecasts (no look-ahead), seeded and reproducible, real-file results recorded
after the owner's run, negative results reported.

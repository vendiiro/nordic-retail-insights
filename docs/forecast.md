# Weekly demand forecast backtest

Question: does a learned model forecast weekly net sales better than a simple baseline?
Wording: all figures are model estimates for learning, not advice.

## Method
- Series: weekly net sales in GBP (`sql/forecast_weekly.sql`). Only complete ISO weeks (Mon-Sun) inside
  the data range; the first (1 Dec 2009 is a Tuesday) and the last (data ends 9 Dec 2011) are partial
  and dropped. Weeks with no sales stay as 0. 104 weeks on the real file.
- Test window: the last 26 target weeks, in time order. Horizons: 1 and 4 weeks ahead.
- Rolling origin: for every test week the learned models are refitted using only target weeks known at
  the forecast origin. Scaling is fitted inside the training window. No random splits, no look-ahead
  (`tests/test_forecast.py` changes future values and checks that nothing changes).
- Baselines: `naive` (last week), `seasonal_naive` (same week a year earlier), `seasonal_naive_level`
  (seasonal naive scaled by the last 8 weeks against the same 8 weeks a year earlier).
- Learned (log target, same seven features: last three weeks, 4- and 13-week means, week-of-year sin and cos):
  `ridge`, `gradient_boosting` (histogram, depth 3), `mlp` (scikit-learn, 16-8 hidden units, seed 42).
- Metrics: MAE (GBP), WAPE (sum of absolute errors / sum of actuals), bias, and skill against
  seasonal naive (1 - MAE / MAE of seasonal naive), on weeks every model could forecast.

## Limits
- About two years of weekly data: learned models see roughly 40-70 training rows and no full second
  year, so they cannot learn the Christmas peak from the data alone.
- The retailer is a single series with a December closure and a partial last month; results do not
  describe other businesses.
- The MLP is included to show a neural network next to simpler models; with this little data it is
  expected to lose to simple baselines. If it does, that is the result.

## Commands
`uv run build-marts; uv run export-forecast` -> `data/export/forecast/`. Power BI page 5 reads the same
files through `uv run export-powerbi`.

## Results
Real-file results: pending a run on the owner's PC (to be filled in here, including negative results).
Run on the synthetic sample (not the real retailer; shown only to prove the pipeline): all learned
models beat seasonal naive at 1 week except the MLP, which was worse than every baseline.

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

## Results (real file, run 2026-12-03 on the owner's PC)
Test window: last 26 complete weeks, 104 weekly points, 312 backtest forecasts.

| Horizon | Model | MAE (GBP) | Note |
|---|---|---|---|
| 1 week | seasonal_naive | 31,753 | WAPE 14.6 %, the best model |
| 1 week | seasonal_naive_level | 32,017 | skill vs seasonal naive -0.008 |
| 1 week | gradient_boosting | n/a | skill -0.78 |
| 1 week | ridge | n/a | skill -1.50 |
| 1 week | mlp | n/a | skill -4.25 |
| 4 weeks | seasonal_naive | 31,753 | all other models worse; MLP WAPE 56.5 % |

**Negative result: no learned model beat seasonal naive.** With about two years of weekly data the models
cannot learn the Christmas-peak shape that one-year-ago values give for free, and the MLP is the worst.
Reading: for this series a forecast of "same week last year" is the benchmark to beat; more history
(or yearly-seasonality features learned from several years) would be needed before a learned model
is worth showing as better. Full tables: `data\real_results.txt` on the owner's PC (not committed).

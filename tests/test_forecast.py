"""Forecast backtest: no look-ahead, hand-checked baselines and metrics, sample smoke test."""

import csv

import numpy as np
import pytest

from retail import forecast
from retail.build import run_dbt
from retail.forecast import (
    BASELINES,
    HORIZONS,
    MODELS,
    backtest,
    baseline_forecast,
    export_forecast,
    features,
    metrics,
)
from retail.sample import generate, write_csv


def weekly_dates(n):
    from datetime import date, timedelta

    start = date(2010, 1, 4)  # a Monday
    return [(start + timedelta(weeks=i)).isoformat() for i in range(n)]


def test_naive_and_seasonal_naive_hand_counted():
    y = np.arange(100, dtype=float)  # 0, 1, 2, ...
    assert baseline_forecast("naive", y, 70, 1) == 70.0
    assert baseline_forecast("seasonal_naive", y, 70, 1) == 70 + 1 - 52  # same week last year
    assert baseline_forecast("seasonal_naive", y, 70, 4) == 70 + 4 - 52
    assert baseline_forecast("seasonal_naive", y, 40, 1) is None  # under a year of history
    # Level-adjusted: last year's value scaled by (last 8 weeks) / (same 8 weeks a year earlier).
    now = y[63:71].sum()
    then = y[63 - 52 + 1 : 71 - 52 + 1].sum()
    assert baseline_forecast("seasonal_naive_level", y, 70, 1) == pytest.approx(y[19] * now / then)


def test_features_use_only_past_values():
    """Changing any value after the origin must not change the features (no look-ahead)."""
    rng = np.random.default_rng(1)
    y = rng.uniform(1000, 2000, 90)
    weeks = weekly_dates(90)
    t, h = 60, 4
    before = features(y, weeks, t, h)
    changed = y.copy()
    changed[t + 1 :] = 999999.0
    assert features(changed, weeks, t, h) == before


def test_learned_models_ignore_the_future():
    rng = np.random.default_rng(2)
    y = rng.uniform(1000, 2000, 90)
    weeks = weekly_dates(90)
    t, h = 70, 1
    changed = y.copy()
    changed[t + h :] = 1e7  # the target week and everything after it
    for name in forecast.LEARNED:
        a = forecast.learned_forecast(name, y, weeks, t, h)
        b = forecast.learned_forecast(name, changed, weeks, t, h)
        assert a == pytest.approx(b), name


def test_metrics_hand_counted():
    results = []
    for h in HORIZONS:
        for i, (actual, naive) in enumerate([(100.0, 110.0), (200.0, 180.0)]):
            week = f"2011-01-{3 + 7 * i:02d}"
            for name in MODELS:
                f = naive if name == "naive" else actual if name != "seasonal_naive" else 150.0
                results.append(
                    {"week_start": week, "horizon_weeks": h, "model": name,
                     "actual": actual, "forecast": f}
                )  # fmt: skip
    rows = {(m["horizon_weeks"], m["model"]): m for m in metrics(results)}
    naive = rows[(1, "naive")]
    assert naive["mae"] == 15.0  # (10 + 20) / 2
    assert naive["wape"] == pytest.approx(30 / 300, abs=1e-4)
    assert naive["bias"] == pytest.approx(-10 / 300, abs=1e-4)  # (+10 - 20) / 300
    sn = rows[(1, "seasonal_naive")]
    assert sn["mae"] == 50.0 and sn["skill_vs_seasonal_naive"] == 0.0
    assert rows[(1, "ridge")]["skill_vs_seasonal_naive"] == 1.0  # perfect forecast, MAE 0


@pytest.fixture(scope="module")
def sample_wh(tmp_path_factory):
    d = tmp_path_factory.mktemp("forecast")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(generate(seed=42, invoices=3000), d / "in.csv"), wh)
    return wh


def test_weekly_series_is_gapless_and_full_weeks(sample_wh):
    weeks, y = forecast.load_weekly(sample_wh)
    assert weeks[0] == "2009-12-07"  # 1 Dec 2009 is a Tuesday: the first week is partial
    assert weeks[-1] == "2011-11-28"  # data ends Fri 9 Dec 2011: the last full week
    from datetime import date

    days = [
        (date.fromisoformat(b) - date.fromisoformat(a)).days
        for a, b in zip(weeks, weeks[1:], strict=False)
    ]
    assert set(days) == {7}
    assert len(weeks) == len(y) == 104


def test_backtest_covers_test_window_in_time_order(sample_wh, tmp_path):
    out = export_forecast(sample_wh, tmp_path, test_weeks=10)
    assert out["weeks"] == 104
    with (tmp_path / "forecast_backtest.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    weeks = sorted({r["week_start"] for r in rows})
    assert len(weeks) == 10 and weeks[-1] == "2011-11-28"
    assert {r["model"] for r in rows} == set(MODELS)
    assert {int(r["horizon_weeks"]) for r in rows} == set(HORIZONS)
    with (tmp_path / "forecast_metrics.csv").open(encoding="utf-8") as f:
        metric_rows = list(csv.DictReader(f))
    assert {m["kind"] for m in metric_rows} == {"baseline", "learned"}
    assert {m["model"] for m in metric_rows if m["kind"] == "baseline"} == set(BASELINES)
    assert all(float(m["mae"]) > 0 for m in metric_rows)


def test_backtest_is_reproducible(sample_wh):
    weeks, y = forecast.load_weekly(sample_wh)
    a = backtest(weeks, y, test_weeks=3)
    b = backtest(weeks, y, test_weeks=3)
    assert a == b


def test_short_series_writes_header_only(tmp_path):
    wh = tmp_path / "wh" / "retail.duckdb"
    rows = [["1001", "85048", "BALL", "10", "2010-01-04 10:00:00", "2.0", "12001", "France", "s1"]]
    run_dbt(write_csv(rows, tmp_path / "in.csv"), wh)
    out = export_forecast(wh, tmp_path / "out")
    assert out["forecasts"] == 0
    header = (tmp_path / "out" / "forecast_backtest.csv").read_text(encoding="utf-8").strip()
    assert header == "week_start,horizon_weeks,model,actual,forecast"

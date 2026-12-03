"""Weekly demand forecast backtest: simple baselines against Ridge, gradient boosting and an MLP.

`uv run export-forecast` reads data/warehouse/retail.duckdb (after `uv run build-marts`) and writes
three CSVs to data/export/forecast/: the weekly series, every backtest forecast and the metrics.

Honest evaluation rules (see docs/forecast.md):
- Rolling origin: for each test week the models are refitted using only weeks up to the forecast
  origin. Nothing after the origin is used (no look-ahead), including scaling and feature windows.
- The test window is the last TEST_WEEKS target weeks, in time order. No random splits.
- Every model is compared with naive and seasonal-naive baselines. Negative results are reported.
- The series is short (about two years), so the learned models have little to learn from.
"""

from __future__ import annotations

import argparse
import csv
import math
import warnings
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from retail.eda import SQL_DIR

TEST_WEEKS = 26
HORIZONS = (1, 4)  # weeks ahead
SEASON = 52
MIN_TRAIN_ROWS = 12
SEED = 42

BASELINES = ("naive", "seasonal_naive", "seasonal_naive_level")
LEARNED = ("ridge", "gradient_boosting", "mlp")
MODELS = BASELINES + LEARNED


def load_weekly(warehouse: Path) -> tuple[list[str], np.ndarray]:
    sql = (SQL_DIR / "forecast_weekly.sql").read_text(encoding="utf-8")
    with duckdb.connect(str(warehouse), read_only=True) as conn:
        rows = conn.execute(sql).fetchall()
    return [str(r[0]) for r in rows], np.array([float(r[1]) for r in rows])


def _week_of_year(iso_date: str) -> int:
    from datetime import date

    return date.fromisoformat(iso_date).isocalendar()[1]


def features(y: np.ndarray, weeks: list[str], t: int, h: int) -> list[float]:
    """Features known at the end of week t for the target week t + h (uses y[: t + 1] only)."""
    target_week = _week_of_year(weeks[t + h])
    angle = 2 * math.pi * target_week / 52
    recent = y[max(0, t - 3) : t + 1]
    return [
        y[t],
        y[t - 1],
        y[t - 2],
        float(np.mean(recent)),
        float(np.mean(y[max(0, t - 12) : t + 1])),
        math.sin(angle),
        math.cos(angle),
    ]


def baseline_forecast(name: str, y: np.ndarray, t: int, h: int) -> float | None:
    """Forecast for week t + h made at the end of week t. None if history is too short."""
    if name == "naive":
        return float(y[t])
    last_year = t + h - SEASON
    if last_year < 0:
        return None
    if name == "seasonal_naive":
        return float(y[last_year])
    # Seasonal naive scaled by how the last 8 weeks compare with the same weeks a year earlier.
    now = y[t - 7 : t + 1]
    then = y[t - 7 - SEASON + h : t + 1 - SEASON + h] if t - 7 - SEASON + h >= 0 else None
    if then is None or then.sum() <= 0:
        return None
    return float(y[last_year] * now.sum() / then.sum())


def make_model(name: str):
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    if name == "gradient_boosting":
        return HistGradientBoostingRegressor(
            max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=5, random_state=SEED
        )
    if name == "mlp":
        return make_pipeline(
            StandardScaler(),
            MLPRegressor(
                hidden_layer_sizes=(16, 8),
                alpha=1e-2,
                max_iter=2000,
                early_stopping=False,
                random_state=SEED,
            ),
        )
    raise ValueError(name)


def learned_forecast(name: str, y: np.ndarray, weeks: list[str], t: int, h: int) -> float | None:
    """Fit on rows whose target is known at the origin (s + h <= t); predict week t + h."""
    start = 12  # features need 12 weeks of history
    origins = [s for s in range(start, t - h + 1)]
    if len(origins) < MIN_TRAIN_ROWS:
        return None
    x = np.array([features(y, weeks, s, h) for s in origins])
    target = np.log1p(np.maximum(np.array([y[s + h] for s in origins]), 0.0))
    model = make_model(name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # MLP convergence notes: reported through the metrics
        model.fit(x, target)
        pred = model.predict(np.array([features(y, weeks, t, h)]))[0]
    return float(np.expm1(pred))


def backtest(weeks: list[str], y: np.ndarray, test_weeks: int = TEST_WEEKS) -> list[dict]:
    """Forecast each of the last `test_weeks` target weeks for every horizon and model."""
    n = len(y)
    results: list[dict] = []
    for h in HORIZONS:
        for target_idx in range(n - test_weeks, n):
            t = target_idx - h
            for name in MODELS:
                if name in BASELINES:
                    forecast = baseline_forecast(name, y, t, h)
                else:
                    forecast = learned_forecast(name, y, weeks, t, h)
                if forecast is None:
                    continue
                results.append(
                    {
                        "week_start": weeks[target_idx],
                        "horizon_weeks": h,
                        "model": name,
                        "actual": round(float(y[target_idx]), 2),
                        "forecast": round(forecast, 2),
                    }
                )
    return results


def metrics(results: list[dict]) -> list[dict]:
    """MAE, WAPE, bias per model and horizon, on weeks that every model could forecast."""
    out: list[dict] = []
    for h in HORIZONS:
        rows = [r for r in results if r["horizon_weeks"] == h]
        common = None
        for name in MODELS:
            weeks_of = {r["week_start"] for r in rows if r["model"] == name}
            common = weeks_of if common is None else common & weeks_of
        common = common or set()
        base_mae = None
        per_model = {}
        for name in MODELS:
            sel = [r for r in rows if r["model"] == name and r["week_start"] in common]
            if not sel:
                continue
            err = np.array([r["forecast"] - r["actual"] for r in sel])
            act = np.array([r["actual"] for r in sel])
            per_model[name] = (
                float(np.mean(np.abs(err))),
                float(err.sum() / act.sum()),
                float(np.abs(err).sum() / act.sum()),
                len(sel),
            )
        base_mae = per_model.get("seasonal_naive", (None,))[0]
        for name, (mae, bias, wape, n) in per_model.items():
            out.append(
                {
                    "horizon_weeks": h,
                    "model": name,
                    "kind": "baseline" if name in BASELINES else "learned",
                    "weeks_tested": n,
                    "mae": round(mae, 2),
                    "wape": round(wape, 4),
                    "bias": round(bias, 4),
                    "skill_vs_seasonal_naive": round(1 - mae / base_mae, 4) if base_mae else "",
                }
            )
    return out


FIELDS = {
    "forecast_weekly": ["week_start", "net_sales"],
    "forecast_backtest": ["week_start", "horizon_weeks", "model", "actual", "forecast"],
    "forecast_metrics": [
        "horizon_weeks", "model", "kind", "weeks_tested", "mae", "wape", "bias",
        "skill_vs_seasonal_naive",
    ],
}  # fmt: skip
MIN_WEEKS = SEASON + TEST_WEEKS  # a year of history for the seasonal baseline, then the test


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS[path.stem])
        writer.writeheader()
        writer.writerows(rows)


def export_forecast(warehouse: Path, out_dir: Path, test_weeks: int = TEST_WEEKS) -> dict:
    weeks, y = load_weekly(warehouse)
    if len(weeks) < SEASON + test_weeks:
        # Too short for a seasonal baseline plus a test window: header-only files, no forecasts.
        weeks_rows = [{"week_start": w, "net_sales": v} for w, v in zip(weeks, y, strict=True)]
        _write(out_dir / "forecast_weekly.csv", weeks_rows)
        _write(out_dir / "forecast_backtest.csv", [])
        _write(out_dir / "forecast_metrics.csv", [])
        return {"weeks": len(weeks), "forecasts": 0, "metrics": []}
    results = backtest(weeks, y, test_weeks)
    scores = metrics(results)
    _write(
        out_dir / "forecast_weekly.csv",
        [{"week_start": w, "net_sales": v} for w, v in zip(weeks, y, strict=True)],
    )
    _write(out_dir / "forecast_backtest.csv", results)
    _write(out_dir / "forecast_metrics.csv", scores)
    return {"weeks": len(weeks), "forecasts": len(results), "metrics": scores}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/export/forecast"))
    args = parser.parse_args(argv)
    if not args.warehouse.exists():
        raise SystemExit(f"{args.warehouse} not found. Run `uv run build-marts` first.")
    result = export_forecast(args.warehouse, args.out_dir)
    print(f"{result['weeks']} weekly points, {result['forecasts']} forecasts -> {args.out_dir}")
    for m in result["metrics"]:
        print(
            f"h={m['horizon_weeks']} {m['model']:<22} MAE {m['mae']:>10,.0f}  "
            f"WAPE {m['wape']:.1%}  skill vs seasonal naive {m['skill_vs_seasonal_naive']}"
        )


if __name__ == "__main__":
    main()

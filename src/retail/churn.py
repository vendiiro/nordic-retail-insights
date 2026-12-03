"""Churn models: who stops buying? Logistic regression, gradient boosting and an MLP against a
recency baseline, with a time cut-off, calibration check and a candidate list.

`uv run export-churn` reads data/warehouse/retail.duckdb (after `uv run build-marts`) and writes
three CSVs to data/export/churn/. Method and limits: docs/churn.md.

Definition (non-contractual retail): a customer is "churned" at cut-off c if they place no order in
the 90 days after c. Features use only orders on or before c. Training rows are customer snapshots
at cut-offs whose 90-day window ends before the test cut-off; the test cut-off is the latest one
whose window is fully observed. Time-based: no random split, no look-ahead.
"""

from __future__ import annotations

import argparse
import csv
import warnings
from bisect import bisect_right
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from retail.eda import SQL_DIR

HORIZON = 90  # days without an order = churned
STEP = 30  # days between training cut-offs
WARMUP = 180  # first cut-off this many days after the first order in the data
CANDIDATES = 50
SEED = 42
FEATURES = (
    "recency_days", "frequency", "log_monetary", "tenure_days", "avg_gap_days",
    "orders_last_90d", "log_sales_last_90d", "avg_order_value",
)  # fmt: skip
BASELINE, LEARNED = "recency_baseline", ("logistic", "gradient_boosting", "mlp")
MODELS = (BASELINE, *LEARNED)

FIELDS = {
    "churn_metrics": [
        "model", "kind", "train_rows", "test_rows", "base_rate", "roc_auc", "avg_precision",
        "brier", "top_decile_lift",
    ],
    "churn_calibration": [
        "model", "decile", "customers", "mean_estimate", "observed_rate",
    ],
    "churn_candidates": [
        "customer_id", "churn_estimate", "recency_days", "frequency", "net_sales_365d",
        "value_at_risk",
    ],
}  # fmt: skip


def load_orders(warehouse: Path) -> dict[int, tuple[list[int], list[float]]]:
    sql = (SQL_DIR / "churn_orders.sql").read_text(encoding="utf-8")
    with duckdb.connect(str(warehouse), read_only=True) as conn:
        rows = conn.execute(sql).fetchall()
    orders: dict[int, tuple[list[int], list[float]]] = {}
    for customer, day, value in rows:
        days, values = orders.setdefault(int(customer), ([], []))
        days.append(day.toordinal())
        values.append(float(value))
    return orders


def snapshot(days: list[int], values: list[float], cutoff: int) -> list[float] | None:
    """Features at `cutoff` (ordinal day) from orders on or before it; None if no order yet."""
    n = bisect_right(days, cutoff)
    if n == 0:
        return None
    past, spent = days[:n], values[:n]
    tenure = cutoff - past[0]
    recent = [v for d, v in zip(past, spent, strict=True) if d > cutoff - 90]
    return [
        cutoff - past[-1],
        n,
        float(np.log1p(sum(spent))),
        tenure,
        (past[-1] - past[0]) / (n - 1) if n > 1 else tenure,
        len(recent),
        float(np.log1p(sum(recent))),
        sum(spent) / n,
    ]


def churned(days: list[int], cutoff: int) -> int:
    """1 if the customer places no order in the HORIZON days after cutoff."""
    i = bisect_right(days, cutoff)
    return int(not (i < len(days) and days[i] <= cutoff + HORIZON))


def build_rows(orders, cutoffs: list[int], with_label: bool = True):
    ids, x, y = [], [], []
    for cutoff in cutoffs:
        for customer, (days, values) in orders.items():
            feats = snapshot(days, values, cutoff)
            if feats is None:
                continue
            ids.append(customer)
            x.append(feats)
            if with_label:
                y.append(churned(days, cutoff))
    return ids, np.array(x, dtype=float), np.array(y, dtype=int)


def cutoffs_for(orders) -> tuple[list[int], int]:
    """Training cut-offs and the test cut-off (latest one with a fully observed 90-day window)."""
    first = min(d[0] for d, _ in orders.values())
    last = max(d[-1] for d, _ in orders.values())
    test = last - HORIZON
    train = list(range(first + WARMUP, test - HORIZON + 1, STEP))  # window ends before test
    return train, test


def make_model(name: str):
    if name == "logistic":
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=1.0))
    if name == "gradient_boosting":
        return HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40, random_state=SEED
        )
    if name == "mlp":
        return make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(16, 8), alpha=1e-2, max_iter=300, random_state=SEED),
        )
    raise ValueError(name)


def fit_predict(name: str, x_train, y_train, x_test) -> np.ndarray:
    model = make_model(name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model.fit(x_train, y_train)
    return model.predict_proba(x_test)[:, 1]


def top_decile_lift(y: np.ndarray, score: np.ndarray) -> float:
    k = max(1, len(y) // 10)
    top = np.argsort(-score, kind="stable")[:k]
    return float(y[top].mean() / y.mean()) if y.mean() > 0 else float("nan")


def calibration(model: str, y: np.ndarray, p: np.ndarray) -> list[dict]:
    order = np.argsort(p, kind="stable")
    rows = []
    for d, idx in enumerate(np.array_split(order, 10), start=1):
        rows.append(
            {
                "model": model, "decile": d, "customers": len(idx),
                "mean_estimate": round(float(p[idx].mean()), 4),
                "observed_rate": round(float(y[idx].mean()), 4),
            }
        )  # fmt: skip
    return rows


def evaluate(orders) -> tuple[list[dict], list[dict], str]:
    train_cuts, test_cut = cutoffs_for(orders)
    _, x_train, y_train = build_rows(orders, train_cuts)
    _, x_test, y_test = build_rows(orders, [test_cut])
    if len(y_train) < 200 or len(set(y_train)) < 2 or len(set(y_test)) < 2:
        return [], [], ""
    metrics, calib = [], []
    scores = {BASELINE: x_test[:, FEATURES.index("recency_days")]}  # longer silence = riskier
    for name in LEARNED:
        scores[name] = fit_predict(name, x_train, y_train, x_test)
    for name, s in scores.items():
        is_prob = name != BASELINE
        metrics.append(
            {
                "model": name, "kind": "baseline" if not is_prob else "learned",
                "train_rows": len(y_train) if is_prob else 0, "test_rows": len(y_test),
                "base_rate": round(float(y_test.mean()), 4),
                "roc_auc": round(float(roc_auc_score(y_test, s)), 4),
                "avg_precision": round(float(average_precision_score(y_test, s)), 4),
                "brier": round(float(brier_score_loss(y_test, s)), 4) if is_prob else "",
                "top_decile_lift": round(top_decile_lift(y_test, s), 3),
            }
        )  # fmt: skip
        if is_prob:
            calib += calibration(name, y_test, s)
    best = max((m for m in metrics if m["kind"] == "learned"), key=lambda m: m["roc_auc"])
    return metrics, calib, best["model"]


def candidates(orders, model_name: str, limit: int = CANDIDATES) -> list[dict]:
    """Score customers at the last day of data with a model fitted on every labelled snapshot."""
    train_cuts, test_cut = cutoffs_for(orders)
    _, x, y = build_rows(orders, [*train_cuts, test_cut])
    last = max(d[-1] for d, _ in orders.values())
    ids, x_now, _ = build_rows(orders, [last], with_label=False)
    p = fit_predict(model_name, x, y, x_now)
    rows = []
    for customer, feats, prob in zip(ids, x_now, p, strict=True):
        days, values = orders[customer]
        if last - days[-1] > 365:
            continue  # no order in the last year: already lost, not a candidate
        sales_365 = sum(v for d, v in zip(days, values, strict=True) if d > last - 365)
        rows.append(
            {
                "customer_id": customer, "churn_estimate": round(float(prob), 4),
                "recency_days": int(feats[0]), "frequency": int(feats[1]),
                "net_sales_365d": round(sales_365, 2),
                "value_at_risk": round(float(prob) * sales_365, 2),
            }
        )  # fmt: skip
    rows.sort(key=lambda r: (-r["value_at_risk"], r["customer_id"]))
    return rows[:limit]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS[path.stem])
        writer.writeheader()
        writer.writerows(rows)


def export_churn(warehouse: Path, out_dir: Path) -> dict:
    orders = load_orders(warehouse)
    metrics, calib, best = evaluate(orders) if orders else ([], [], "")
    cands = candidates(orders, best) if best else []
    _write(out_dir / "churn_metrics.csv", metrics)
    _write(out_dir / "churn_calibration.csv", calib)
    _write(out_dir / "churn_candidates.csv", cands)
    return {"metrics": metrics, "best_model": best, "candidates": len(cands)}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/export/churn"))
    args = parser.parse_args(argv)
    if not args.warehouse.exists():
        raise SystemExit(f"{args.warehouse} not found. Run `uv run build-marts` first.")
    result = export_churn(args.warehouse, args.out_dir)
    for m in result["metrics"]:
        print(
            f"{m['model']:<18} AUC {m['roc_auc']:.3f}  AP {m['avg_precision']:.3f}  "
            f"lift@10% {m['top_decile_lift']:.2f}  base rate {m['base_rate']:.1%}"
        )
    print(f"candidates: {result['candidates']} -> {args.out_dir}")


if __name__ == "__main__":
    main()

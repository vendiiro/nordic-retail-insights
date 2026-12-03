"""Churn models: hand-counted snapshot and label, no look-ahead, time split, sample smoke test."""

import csv
from datetime import date

import numpy as np
import pytest

from retail import churn
from retail.build import run_dbt
from retail.sample import generate, write_csv


def d(s: str) -> int:
    return date.fromisoformat(s).toordinal()


DAYS = [d("2010-01-10"), d("2010-02-10"), d("2010-06-01")]
VALUES = [100.0, 50.0, 25.0]


def test_snapshot_hand_counted():
    cutoff = d("2010-02-20")
    feats = dict(zip(churn.FEATURES, churn.snapshot(DAYS, VALUES, cutoff), strict=True))
    assert feats["recency_days"] == 10  # last order 2010-02-10
    assert feats["frequency"] == 2  # the June order is after the cut-off
    assert feats["log_monetary"] == pytest.approx(np.log1p(150.0))
    assert feats["tenure_days"] == 41
    assert feats["avg_gap_days"] == 31  # one gap, 2010-01-10 -> 2010-02-10
    assert feats["orders_last_90d"] == 2 and feats["avg_order_value"] == 75.0
    assert churn.snapshot(DAYS, VALUES, d("2010-01-01")) is None  # not a customer yet


def test_label_hand_counted():
    assert churn.churned(DAYS, d("2010-02-20")) == 1  # next order is 101 days later
    assert churn.churned(DAYS, d("2010-03-15")) == 0  # 2010-06-01 is 78 days later
    assert churn.churned(DAYS, d("2010-06-01")) == 1  # nothing after


def test_features_ignore_orders_after_cutoff():
    cutoff = d("2010-03-01")
    before = churn.snapshot(DAYS, VALUES, cutoff)
    after = churn.snapshot([*DAYS, d("2010-09-01")], [*VALUES, 9999.0], cutoff)
    assert before == after


def test_training_windows_end_before_test_cutoff():
    orders = {1: ([d("2010-01-01"), d("2011-12-01")], [10.0, 10.0])}
    train, test = churn.cutoffs_for(orders)
    assert test == d("2011-12-01") - churn.HORIZON
    assert train and max(train) + churn.HORIZON <= test  # every training label is observed
    assert min(train) == d("2010-01-01") + churn.WARMUP


@pytest.fixture(scope="module")
def sample_wh(tmp_path_factory):
    d_ = tmp_path_factory.mktemp("churn")
    wh = d_ / "wh" / "retail.duckdb"
    run_dbt(write_csv(generate(seed=42, invoices=4000), d_ / "in.csv"), wh)
    return wh


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_export_on_sample(sample_wh, tmp_path):
    out = churn.export_churn(sample_wh, tmp_path)
    metrics = read(tmp_path / "churn_metrics.csv")
    assert {m["model"] for m in metrics} == set(churn.MODELS)
    assert all(0.0 <= float(m["roc_auc"]) <= 1.0 for m in metrics)
    assert len({m["base_rate"] for m in metrics}) == 1  # same test set for every model
    calib = read(tmp_path / "churn_calibration.csv")
    assert len(calib) == 10 * len(churn.LEARNED)
    assert sum(int(r["customers"]) for r in calib if r["model"] == "logistic") == int(
        metrics[0]["test_rows"]
    )
    cands = read(tmp_path / "churn_candidates.csv")
    assert 0 < len(cands) <= churn.CANDIDATES == out["candidates"]
    value = [float(c["value_at_risk"]) for c in cands]
    assert value == sorted(value, reverse=True)
    assert all(0.0 <= float(c["churn_estimate"]) <= 1.0 for c in cands)


def test_reproducible(sample_wh):
    orders = churn.load_orders(sample_wh)
    assert churn.evaluate(orders) == churn.evaluate(orders)


def test_short_history_writes_header_only(tmp_path):
    wh = tmp_path / "wh" / "retail.duckdb"
    rows = [["1001", "85048", "BALL", "10", "2010-01-04 10:00:00", "2.0", "12001", "France", "s1"]]
    run_dbt(write_csv(rows, tmp_path / "in.csv"), wh)
    out = churn.export_churn(wh, tmp_path / "out")
    assert out["candidates"] == 0 and out["metrics"] == []
    header = (tmp_path / "out" / "churn_metrics.csv").read_text(encoding="utf-8").splitlines()[0]
    assert header.startswith("model,kind,train_rows")

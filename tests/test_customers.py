"""RFM, Pareto and cohorts: hand-counted fixture and invariants on the sample."""

from datetime import date

import duckdb
import pytest

from retail.build import run_dbt
from retail.customers import QUERIES, export_customers
from retail.eda import run_query
from retail.sample import generate, write_csv

# customer, invoice, date, qty, price, stock
ROWS = [
    # A (12001): orders on 2010-01-04 (20) and 2010-02-10 (20), a cancellation on 2010-02-12 (-4)
    ["1001", "85048", "BALL", "10", "2010-01-04 10:00:00", "2.0", "12001", "United Kingdom", "s1"],
    ["1002", "85048", "BALL", "5", "2010-02-10 10:00:00", "4.0", "12001", "United Kingdom", "s1"],
    ["C1003", "85048", "BALL", "-1", "2010-02-12 10:00:00", "4.0", "12001", "United Kingdom", "s1"],
    # B (12002): one order on 2010-01-20 (30)
    ["1004", "22087", "BUNTING", "3", "2010-01-20 11:00:00", "10.0", "12002", "France", "s1"],
    # C (12003): one order on 2011-12-05 (5); the last day in the data
    ["1005", "22087", "BUNTING", "1", "2011-12-05 09:00:00", "5.0", "12003", "France", "s2"],
    # No customer ID: counts in sales, never in customer models
    ["1006", "22087", "BUNTING", "7", "2010-03-01 09:00:00", "2.0", "", "France", "s1"],
]


@pytest.fixture(scope="module")
def fixture_wh(tmp_path_factory):
    d = tmp_path_factory.mktemp("cust")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(ROWS, d / "in.csv"), wh)
    return wh


@pytest.fixture(scope="module")
def sample_wh(tmp_path_factory):
    d = tmp_path_factory.mktemp("cust_sample")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(generate(seed=42, invoices=1500), d / "in.csv"), wh)
    return wh


def rows_of(wh, name):
    with duckdb.connect(str(wh), read_only=True) as conn:
        columns, rows = run_query(conn, name)
    return [dict(zip(columns, r, strict=True)) for r in rows]


def test_rfm_hand_counted(fixture_wh):
    rfm = {r["customer_id"]: r for r in rows_of(fixture_wh, "customer_rfm")}
    assert set(rfm) == {12001, 12002, 12003}  # the line without customer ID is not scored
    as_of = date(2011, 12, 6)  # day after the last date in the data
    a, b, c = rfm[12001], rfm[12002], rfm[12003]
    assert a["frequency"] == 2 and a["net_sales"] == 36.0  # 20 + 20 - 4
    assert a["recency_days"] == (as_of - date(2010, 2, 10)).days
    assert b["net_sales"] == 30.0 and b["frequency"] == 1
    assert c["recency_days"] == 1 and c["net_sales"] == 5.0
    assert (c["r_score"], a["r_score"], b["r_score"]) == (5, 4, 3)  # most recent first
    assert (a["m_score"], b["m_score"], c["m_score"]) == (3, 2, 1)
    assert (a["f_score"], b["f_score"], c["f_score"]) == (2, 1, 1)
    assert (a["segment"], b["segment"], c["segment"]) == (
        "Potential loyalists",
        "Needs attention",
        "New customers",
    )


def test_segments_pareto_and_cohorts_hand_counted(fixture_wh):
    seg = {r["segment"]: r for r in rows_of(fixture_wh, "customer_segments")}
    assert sum(r["customers"] for r in seg.values()) == 3
    assert seg["Potential loyalists"]["net_sales"] == 36.0
    assert seg["Potential loyalists"]["share_of_net_sales"] == round(36 / 71, 4)
    pareto = rows_of(fixture_wh, "customer_pareto")
    assert [r["decile"] for r in pareto] == [1, 2, 3]  # three customers, three deciles
    assert [r["cumulative_share"] for r in pareto] == [round(36 / 71, 4), round(66 / 71, 4), 1.0]
    cohorts = {
        (r["cohort_month"], r["months_since"]): r for r in rows_of(fixture_wh, "customer_cohorts")
    }
    assert (
        cohorts[("2010-01", 0)]["cohort_size"] == 2 and cohorts[("2010-01", 0)]["retention"] == 1.0
    )
    assert (
        cohorts[("2010-01", 1)]["customers_active"] == 1
        and cohorts[("2010-01", 1)]["retention"] == 0.5
    )
    assert cohorts[("2011-12", 0)]["cohort_size"] == 1
    assert len(cohorts) == 3


def test_sample_invariants(sample_wh):
    rfm = rows_of(sample_wh, "customer_rfm")
    with duckdb.connect(str(sample_wh), read_only=True) as conn:
        (net,) = conn.execute(
            "select round(sum(line_amount), 2) from fct_sales_line where counts_as_sales and "
            "customer_id in (select customer_id from customer_orders)"
        ).fetchone()
        (known,) = conn.execute(
            "select count(distinct customer_id) from fct_sales_line "
            "where customer_id is not null and counts_as_sales"
        ).fetchone()
    # Customers who only cancelled (no order of their own in the data) are not scored.
    assert len({r["customer_id"] for r in rfm}) <= known
    assert abs(round(sum(r["net_sales"] for r in rfm), 2) - net) < 0.5
    seg = rows_of(sample_wh, "customer_segments")
    assert sum(r["customers"] for r in seg) == len(rfm)
    assert abs(sum(r["share_of_customers"] for r in seg) - 1) < 0.01
    assert abs(sum(r["share_of_net_sales"] for r in seg) - 1) < 0.01
    pareto = rows_of(sample_wh, "customer_pareto")
    assert pareto[-1]["cumulative_share"] == 1.0
    assert pareto[0]["share_of_net_sales"] >= pareto[-1]["share_of_net_sales"]  # top decile biggest
    cohorts = rows_of(sample_wh, "customer_cohorts")
    assert all(r["retention"] == 1.0 for r in cohorts if r["months_since"] == 0)
    assert all(0 < r["retention"] <= 1 for r in cohorts)


def test_export_writes_one_csv_per_query(sample_wh, tmp_path):
    counts = export_customers(sample_wh, tmp_path / "c")
    assert set(counts) == set(QUERIES) and all(n > 0 for n in counts.values())

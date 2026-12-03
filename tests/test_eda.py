"""EDA queries: hand-counted fixture and reconciliation with the fact table."""

import duckdb
import pytest

from retail.build import run_dbt
from retail.eda import QUERIES, export_eda, run_query
from retail.sample import generate, write_csv

ROWS = [
    ["1001", "85048", "BALL", "12", "2009-12-01 07:45:00", "2.0", "13085", "United Kingdom", "s1"],
    ["1001", "85048", "BALL", "12", "2009-12-01 07:45:00", "2.0", "13085", "United Kingdom", "s1"],
    [
        "1001",
        "POST",
        "POSTAGE",
        "1",
        "2009-12-01 07:45:00",
        "18.0",
        "13085",
        "United Kingdom",
        "s1",
    ],
    ["1002", "22087", "BUNTING", "4", "2010-01-05 10:00:00", "3.0", "", "France", "s1"],
    ["C1003", "85048", "BALL", "-2", "2010-02-01 09:00:00", "2.0", "13085", "United Kingdom", "s1"],
    ["1004", "22087", "BUNTING", "5", "2011-12-09 12:50:00", "0.0", "12583", "France", "s2"],
    ["1005", "22087", "BUNTING", "-3", "2011-12-09 12:55:00", "3.0", "12583", "France", "s2"],
]


def build(tmp_path_factory, rows, name):
    d = tmp_path_factory.mktemp(name)
    csv_path = write_csv(rows, d / "in.csv")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(csv_path, wh)
    return wh


@pytest.fixture(scope="module")
def fixture_wh(tmp_path_factory):
    return build(tmp_path_factory, ROWS, "fixture")


@pytest.fixture(scope="module")
def sample_wh(tmp_path_factory):
    return build(tmp_path_factory, generate(seed=42, invoices=1500), "sample")


def rows_of(wh, name):
    with duckdb.connect(str(wh), read_only=True) as conn:
        columns, rows = run_query(conn, name)
    return [dict(zip(columns, r, strict=True)) for r in rows]


def test_quality_summary_hand_counted(fixture_wh):
    got = {r["check_name"]: r["lines"] for r in rows_of(fixture_wh, "eda_quality_summary")}
    assert got["raw lines"] == 7
    assert got["repeat lines (exact copies, also across the overlapping sheets)"] == 1
    assert got["cancellation lines"] == 1
    assert got["adjustments (negative quantity, not a cancellation)"] == 1
    assert got["non-product lines (postage, manual, bank charges, ...)"] == 1
    assert got["lines without customer ID"] == 1
    assert got["lines with price <= 0"] == 1
    assert got["lines that count as sales (after cleaning)"] == 3


def test_monthly_sales_hand_counted(fixture_wh):
    got = {r["year_month"]: r for r in rows_of(fixture_wh, "eda_monthly_sales")}
    assert got["2009-12"]["net_sales"] == 24.0 and got["2009-12"]["orders"] == 1
    assert got["2009-12"]["buying_customers"] == 1
    assert got["2010-01"]["net_sales"] == 12.0 and got["2010-01"]["buying_customers"] == 0
    assert got["2010-02"]["net_sales"] == -4.0 and got["2010-02"]["cancelled_value"] == 4.0
    assert got["2010-02"]["orders"] == 0
    assert got["2011-12"]["net_sales"] is None  # only a zero-price line and an adjustment


def test_distribution_country_and_largest_hand_counted(fixture_wh):
    dist = rows_of(fixture_wh, "eda_order_value_distribution")
    assert [(r["bucket_from"], r["bucket_to"], r["orders"]) for r in dist] == [
        (10.0, 17.78, 1),  # order 1002, value 12
        (17.78, 31.62, 1),  # order 1001, value 24
    ]
    country = {r["country"]: r for r in rows_of(fixture_wh, "eda_country_sales")}
    assert country["United Kingdom"]["net_sales"] == 20.0
    assert country["United Kingdom"]["share_of_net_sales"] == 0.625
    assert country["France"]["net_sales"] == 12.0
    largest = rows_of(fixture_wh, "eda_largest_orders")
    assert [(r["invoice"], r["order_value"]) for r in largest] == [("1001", 24.0), ("1002", 12.0)]
    # Order 1001 (12 units): 2 units cancelled by the same customer (C1003). 1002 has no customer.
    assert [r["reversed_share"] for r in largest] == [0.1667, 0.0]
    heat = {
        (r["iso_weekday"], r["hour_of_day"]): r["orders"]
        for r in rows_of(fixture_wh, "eda_weekday_hour")
    }
    assert heat == {(2, 7): 1, (2, 10): 1}  # both orders fall on a Tuesday


def test_reconciles_with_fact_table(sample_wh):
    with duckdb.connect(str(sample_wh), read_only=True) as conn:
        net = conn.execute(
            "select round(sum(line_amount), 2) from fct_sales_line where counts_as_sales"
        ).fetchone()[0]
        orders = conn.execute(
            "select count(distinct invoice) from fct_sales_line "
            "where counts_as_sales and not is_cancellation"
        ).fetchone()[0]
    monthly = rows_of(sample_wh, "eda_monthly_sales")
    assert round(sum(r["net_sales"] or 0 for r in monthly), 2) == net
    assert sum(r["orders"] for r in monthly) >= orders  # an invoice can span months only by error
    assert sum(r["orders"] for r in rows_of(sample_wh, "eda_weekday_hour")) == orders
    countries = rows_of(sample_wh, "eda_country_sales")
    assert round(sum(r["net_sales"] for r in countries), 2) == net
    assert abs(sum(r["share_of_net_sales"] for r in countries) - 1) < 0.01
    dist = rows_of(sample_wh, "eda_order_value_distribution")
    assert sum(r["orders"] for r in dist) <= orders  # orders with a total <= 0 are left out


def test_export_writes_one_csv_per_query(sample_wh, tmp_path):
    counts = export_eda(sample_wh, tmp_path / "eda")
    assert set(counts) == set(QUERIES)
    assert all(n > 0 for n in counts.values())
    assert all((tmp_path / "eda" / f"{q}.csv").exists() for q in QUERIES)

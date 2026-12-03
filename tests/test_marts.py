"""dbt star schema reconciled with the independent DuckDB profile (task 1)."""

import duckdb
import pytest

from retail.build import run_dbt
from retail.profile import profile
from retail.sample import generate, write_csv

HERE_ROWS = [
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


@pytest.fixture(scope="module")
def sample_run(tmp_path_factory):
    d = tmp_path_factory.mktemp("sample")
    csv_path = write_csv(generate(seed=42, invoices=1500), d / "s.csv")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(csv_path, wh)
    return csv_path, wh


@pytest.fixture(scope="module")
def fixture_run(tmp_path_factory):
    d = tmp_path_factory.mktemp("fixture")
    csv_path = write_csv(HERE_ROWS, d / "f.csv")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(csv_path, wh)
    return csv_path, wh


def q(wh, sql):
    with duckdb.connect(str(wh), read_only=True) as conn:
        return conn.execute(sql).fetchall()


def test_hand_counted_fixture(fixture_run):
    _, wh = fixture_run
    assert q(wh, "select count(*) from stg_sales_lines") == [(7,)]
    assert q(wh, "select count(*) from fct_sales_line") == [(6,)]  # one exact repeat dropped
    # 12*2 (first copy) + 4*3 - 2*2 = 32; the repeat is dropped, postage and the zero price
    # line are not sales, the adjustment (-3) is not a sale.
    assert q(wh, "select sum(line_amount) from fct_sales_line where counts_as_sales") == [(32.0,)]
    assert q(wh, "select count(*) from fct_sales_line where is_adjustment") == [(1,)]
    assert q(wh, "select count(*) from dim_customer") == [(2,)]  # blank customer excluded
    assert q(
        wh, "select orders, cancelled_invoices from dim_customer where customer_id = 13085"
    ) == [(1, 1)]
    assert q(wh, "select count(*) from dim_country") == [(2,)]


def test_dim_date_is_a_gapless_spine(sample_run):
    _, wh = sample_run
    n, d0, d1 = q(wh, "select count(*), min(date_key), max(date_key) from dim_date")[0]
    assert n == (d1 - d0).days + 1


def test_reconciles_with_profile(sample_run):
    csv_path, wh = sample_run
    p = profile(csv_path)
    assert q(wh, "select count(*) from stg_sales_lines") == [(p["rows_total"],)]
    assert q(wh, "select count(*) from fct_sales_line") == [
        (p["rows_total"] - p["duplicate_lines"],)
    ]
    # Profile and fact both count a repeated line (also across the overlapping sheets) once.
    (net_fct,) = q(wh, "select sum(line_amount) from fct_sales_line where counts_as_sales")[0]
    assert round(net_fct, 2) == p["net_sales"]
    assert p["duplicate_lines_across_sheets"] > 0
    assert q(wh, "select count(*) from stg_sales_lines where not has_customer") == [
        (p["missing_customer_lines"],)
    ]
    assert q(wh, "select count(*) from stg_sales_lines where is_cancellation") == [
        (p["cancellation_lines"],)
    ]
    assert q(wh, "select count(*) from dim_customer") == [(p["customers"],)]


def test_non_product_cancellation_with_positive_quantity_is_tolerated(tmp_path):
    """Real file: invoice C496350, code M ("Manual"), quantity +1. dbt tests must still pass."""
    rows = [
        ["C1001", "M", "Manual", "1", "2010-02-01 08:24:00", "373.57", "", "United Kingdom", "s1"],
        ["C1002", "85048", "BALL", "-1", "2010-02-02 08:24:00", "2.0", "13085", "France", "s1"],
    ]
    csv_path = write_csv(rows, tmp_path / "m.csv")
    run_dbt(csv_path, tmp_path / "wh" / "retail.duckdb")

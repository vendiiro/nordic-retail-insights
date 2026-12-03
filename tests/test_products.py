"""ABC classification and basket pairs: hand-counted fixture and invariants on the sample."""

import duckdb
import pytest

from retail.build import run_dbt
from retail.eda import run_query
from retail.products import QUERIES, export_products
from retail.sample import generate, write_csv


def line(invoice, code, qty, price, day="2010-03-01"):
    return [
        invoice,
        code,
        f"ITEM {code}",
        str(qty),
        f"{day} 10:00:00",
        str(price),
        "12001",
        "France",
        "s1",
    ]


def fixture_rows():
    rows = []
    # 30 orders with both 85001 and 85002; 10 orders with only 85001; 20 with only 85003.
    for i in range(30):
        rows += [line(f"2{i:03d}", "85001", 1, 10.0), line(f"2{i:03d}", "85002", 1, 5.0)]
    for i in range(10):
        rows.append(line(f"3{i:03d}", "85001", 1, 10.0))
    for i in range(20):
        rows.append(line(f"4{i:03d}", "85003", 1, 2.0))
    # A cancellation and a postage line: neither is a basket item or product sales.
    rows.append(line("C5000", "85001", -1, 10.0))
    rows.append(line("2000", "POST", 1, 3.0))
    return rows


@pytest.fixture(scope="module")
def fixture_wh(tmp_path_factory):
    d = tmp_path_factory.mktemp("prod")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(fixture_rows(), d / "in.csv"), wh)
    return wh


@pytest.fixture(scope="module")
def sample_wh(tmp_path_factory):
    d = tmp_path_factory.mktemp("prod_sample")
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(generate(seed=42, invoices=3000), d / "in.csv"), wh)
    return wh


def rows_of(wh, name):
    with duckdb.connect(str(wh), read_only=True) as conn:
        columns, rows = run_query(conn, name)
    return [dict(zip(columns, r, strict=True)) for r in rows]


def test_abc_hand_counted(fixture_wh):
    abc = {r["stock_code"]: r for r in rows_of(fixture_wh, "product_abc")}
    assert set(abc) == {"85001", "85002", "85003"}  # postage is not a product
    assert abc["85001"]["net_sales"] == 390.0  # 40 orders x 10 - 1 cancelled x 10
    assert abc["85002"]["net_sales"] == 150.0 and abc["85003"]["net_sales"] == 40.0
    total = 390 + 150 + 40
    assert abc["85001"]["share_of_net_sales"] == pytest.approx(390 / total, abs=1e-5)
    assert [abc[c]["abc_class"] for c in ("85001", "85002", "85003")] == ["A", "A", "B"]
    # Share before each product: 0 % -> A, 67.2 % -> A (crosses 80 % inside it), 93.1 % -> B.
    assert abc["85003"]["cumulative_share"] == 1.0


def test_abc_summary_matches_product_table(sample_wh):
    abc = rows_of(sample_wh, "product_abc")
    summary = {r["abc_class"]: r for r in rows_of(sample_wh, "product_abc_summary")}
    for cls, row in summary.items():
        members = [a for a in abc if a["abc_class"] == cls]
        assert row["products"] == len(members)
        assert row["net_sales"] == pytest.approx(sum(a["net_sales"] for a in members), abs=1.0)
    assert sum(r["share_of_net_sales"] for r in summary.values()) == pytest.approx(1.0, abs=1e-3)
    assert abc[0]["sales_rank"] == 1 and abc[0]["abc_class"] == "A"
    cum = [a["cumulative_share"] for a in abc]
    assert cum == sorted(cum)


def test_basket_pairs_hand_counted(fixture_wh):
    pairs = rows_of(fixture_wh, "basket_pairs")
    assert len(pairs) == 1  # 85001+85003 and 85002+85003 never occur together
    p = pairs[0]
    assert (p["a_code"], p["b_code"]) == ("85001", "85002")
    orders = 60  # 30 + 10 + 20 real orders; the cancellation and the postage line add none
    assert p["pair_orders"] == 30
    assert p["support"] == pytest.approx(30 / orders, abs=1e-5)
    assert p["confidence_a_to_b"] == pytest.approx(30 / 40, abs=1e-4)  # 40 orders with 85001
    assert p["confidence_b_to_a"] == 1.0
    assert p["lift"] == pytest.approx((30 / 60) / ((40 / 60) * (30 / 60)), abs=1e-3)


def test_basket_pairs_invariants_on_sample(sample_wh):
    pairs = rows_of(sample_wh, "basket_pairs")
    assert 0 < len(pairs) <= 100
    lifts = [p["lift"] for p in pairs]
    assert lifts == sorted(lifts, reverse=True)
    assert all(p["pair_orders"] >= 20 and p["a_code"] < p["b_code"] for p in pairs)


def test_export_writes_every_query(sample_wh, tmp_path):
    counts = export_products(sample_wh, tmp_path)
    assert set(counts) == set(QUERIES) and all(n > 0 for n in counts.values())

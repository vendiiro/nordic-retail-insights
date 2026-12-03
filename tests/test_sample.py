from retail.profile import profile
from retail.sample import generate, write_csv
from retail.schema import CSV_COLUMNS


def test_sample_is_reproducible():
    assert generate(seed=7, invoices=50) == generate(seed=7, invoices=50)
    assert generate(seed=7, invoices=50) != generate(seed=8, invoices=50)


def test_sample_has_the_real_file_quirks(tmp_path):
    rows = generate(seed=42, invoices=1500)
    assert all(len(r) == len(CSV_COLUMNS) for r in rows)
    p = profile(write_csv(rows, tmp_path / "s.csv"))
    assert p["invoices"] == 1500
    assert 0.1 < p["missing_customer_share"] < 0.3
    assert p["cancellation_lines"] > 0
    assert p["non_product_lines"] > 0
    assert p["duplicate_lines"] > 0
    assert p["negative_qty_not_cancelled"] == 0
    assert str(p["first_ts"]) >= "2009-12-01" and str(p["last_ts"]) <= "2011-12-09 23:59:59"


def test_no_saturday_orders():
    from datetime import datetime

    rows = generate(seed=1, invoices=500)
    assert all(datetime.fromisoformat(r[4]).weekday() != 5 for r in rows)

"""Profile numbers checked against a hand-counted fixture."""

from retail.profile import profile
from retail.sample import write_csv

ROWS = [
    # invoice, stock, desc, qty, ts, price, customer, country, sheet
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
]


def test_profile_counts(tmp_path):
    csv_path = write_csv(ROWS, tmp_path / "fixture.csv")
    p = profile(csv_path)
    assert p["rows_total"] == 6
    assert p["invoices"] == 4
    assert p["cancellation_lines"] == 1
    assert p["missing_customer_lines"] == 1
    assert p["missing_customer_share"] == round(1 / 6, 4)
    assert p["non_product_lines"] == 1
    assert p["non_positive_price_lines"] == 1
    assert p["duplicate_lines"] == 1
    assert p["customers"] == 2
    assert p["products"] == 2
    assert p["countries"] == 2
    assert str(p["first_ts"]) == "2009-12-01 07:45:00"
    assert str(p["last_ts"]) == "2011-12-09 12:50:00"
    # 12*2 + 12*2 + 4*3 - 2*2 = 56 (postage and the zero-price line are excluded)
    assert p["net_sales"] == 56.0

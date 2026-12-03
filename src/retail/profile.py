"""First data-quality profile of the converted CSV (real or sample), computed in DuckDB.

The numbers feed the "EDA and data quality" report page later. Definitions:
- cancellation line: invoice starts with "C"
- non-product line: stock code is not a product (postage, manual, bank charges, ...),
  i.e. it does not start with a digit, or it is in NON_PRODUCT_CODES
- sales line: not a cancellation, quantity > 0, price > 0, product code
- net sales: sum(quantity * price) over sales lines minus cancellation lines (product codes)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

NON_PRODUCT_CODES = ("POST", "DOT", "M", "D", "C2", "BANK CHARGES", "AMAZONFEE", "CRUK", "S", "B")

PROFILE_SQL = """
with src as (
    select * from read_csv(?, header = true, all_varchar = true)
), typed as (
    select
        invoice,
        stock_code,
        try_cast(quantity as integer) as quantity,
        try_cast(invoice_ts as timestamp) as invoice_ts,
        try_cast(unit_price as double) as unit_price,
        nullif(customer_id, '') as customer_id,
        country,
        starts_with(invoice, 'C') as is_cancellation,
        (not regexp_matches(stock_code, '^[0-9]') or upper(stock_code) in ?) as is_non_product
    from src
)
select
    count(*) as rows_total,
    count(distinct invoice) as invoices,
    count(*) filter (where is_cancellation) as cancellation_lines,
    count(*) filter (where customer_id is null) as missing_customer_lines,
    count(*) filter (where is_non_product) as non_product_lines,
    count(*) filter (where unit_price <= 0) as non_positive_price_lines,
    count(*) filter (where quantity < 0 and not is_cancellation) as negative_qty_not_cancelled,
    count(distinct customer_id) as customers,
    count(distinct stock_code) filter (where not is_non_product) as products,
    count(distinct country) as countries,
    min(invoice_ts) as first_ts,
    max(invoice_ts) as last_ts,
    round(coalesce(sum(quantity * unit_price) filter (
        where not is_non_product and unit_price > 0
          and ((not is_cancellation and quantity > 0) or is_cancellation)
    ), 0), 2) as net_sales
from typed
"""

DUPLICATE_SQL = """
select coalesce(sum(n - 1), 0) from (
    select count(*) as n from read_csv(?, header = true, all_varchar = true)
    group by all_columns_placeholder
) where n > 1
"""


def profile(csv_path: Path) -> dict[str, object]:
    with duckdb.connect() as conn:
        cur = conn.execute(PROFILE_SQL, [str(csv_path), list(NON_PRODUCT_CODES)])
        names = [d[0] for d in cur.description]
        result = dict(zip(names, cur.fetchone(), strict=True))
        cols = [r[0] for r in conn.execute(
            "select column_name from (describe select * from read_csv(?, header = true, "
            "all_varchar = true))", [str(csv_path)]
        ).fetchall()]  # fmt: skip
        group_by = ", ".join(f'"{c}"' for c in cols)
        dup_sql = DUPLICATE_SQL.replace("all_columns_placeholder", group_by)
        result["duplicate_lines"] = conn.execute(dup_sql, [str(csv_path)]).fetchone()[0]
    rows = result["rows_total"] or 1
    result["missing_customer_share"] = round(result["missing_customer_lines"] / rows, 4)
    return result


def format_profile(result: dict[str, object]) -> str:
    return "\n".join(f"{k:>28}: {v}" for k, v in result.items())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Profile the converted retail CSV.")
    parser.add_argument("csv", type=Path, nargs="?", default=Path("data/raw/online_retail_ii.csv"))
    args = parser.parse_args(argv)
    if not args.csv.exists():
        raise SystemExit(f"{args.csv} not found. Run `uv run download-data` or `uv run demo`.")
    print(format_profile(profile(args.csv)))


if __name__ == "__main__":
    main()

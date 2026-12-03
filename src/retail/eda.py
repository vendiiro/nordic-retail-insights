"""Run the reviewed EDA queries in sql/ against the star schema and write CSVs for Power BI.

`uv run export-eda` reads data/warehouse/retail.duckdb (built by `uv run build-marts`) and writes
one CSV per query to data/export/eda/. Every figure on report page 2 comes from these files.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"
QUERIES = (
    "eda_quality_summary",
    "eda_monthly_sales",
    "eda_order_value_distribution",
    "eda_weekday_hour",
    "eda_country_sales",
    "eda_largest_orders",
)


def run_query(conn: duckdb.DuckDBPyConnection, name: str):
    sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    cur = conn.execute(sql)
    columns = [d[0] for d in cur.description]
    return columns, cur.fetchall()


def export_queries(warehouse: Path, out_dir: Path, names: tuple[str, ...]) -> dict[str, int]:
    """Run sql/<name>.sql for each name; write <name>.csv; return the row counts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect(str(warehouse), read_only=True) as conn:
        for name in names:
            sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8").strip().rstrip(";")
            target = (out_dir / f"{name}.csv").as_posix()
            conn.execute(f"copy ({sql}) to '{target}' (header, delimiter ',')")
            counts[name] = conn.execute(f"select count(*) from read_csv('{target}')").fetchone()[0]
    return counts


def export_eda(warehouse: Path, out_dir: Path) -> dict[str, int]:
    return export_queries(warehouse, out_dir, QUERIES)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/export/eda"))
    args = parser.parse_args(argv)
    if not args.warehouse.exists():
        raise SystemExit(f"{args.warehouse} not found. Run `uv run build-marts` first.")
    for name, n in export_eda(args.warehouse, args.out_dir).items():
        print(f"{name}: {n} rows -> {args.out_dir / (name + '.csv')}")


if __name__ == "__main__":
    main()

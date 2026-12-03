"""Product analysis: ABC classification and market-basket pairs (support, confidence, lift).

`uv run export-products` reads data/warehouse/retail.duckdb (after `uv run build-marts`) and writes
one CSV per query to data/export/products/. Definitions: docs/products.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from retail.eda import export_queries

QUERIES = ("product_abc", "product_abc_summary", "basket_pairs")


def export_products(warehouse: Path, out_dir: Path) -> dict[str, int]:
    return export_queries(warehouse, out_dir, QUERIES)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/export/products"))
    args = parser.parse_args(argv)
    if not args.warehouse.exists():
        raise SystemExit(f"{args.warehouse} not found. Run `uv run build-marts` first.")
    for name, n in export_products(args.warehouse, args.out_dir).items():
        print(f"{name}: {n:,} rows -> {args.out_dir / (name + '.csv')}")


if __name__ == "__main__":
    main()

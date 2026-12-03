"""Offline demo: seeded synthetic sample -> DuckDB data-quality profile.

Needs no account and no network: `uv run demo`. Later tasks extend it with dbt marts,
models and the Power BI export. The sample is synthetic; its numbers say nothing about
the real retailer.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from retail.profile import format_profile, profile
from retail.sample import generate, write_csv


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--data-dir", type=Path, default=Path("data/sample"))
    args = parser.parse_args(argv)
    csv_path = write_csv(generate(args.seed), args.data_dir / "online_retail_sample.csv")
    print(f"Synthetic sample (seed {args.seed}): {csv_path}")
    print(format_profile(profile(csv_path)))


if __name__ == "__main__":
    main()

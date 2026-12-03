"""Build the star schema with dbt (staging -> marts) and run its tests.

`uv run build-marts` uses data/raw/online_retail_ii.csv; `--sample` uses the synthetic sample
(written first if missing). The warehouse is a local DuckDB file, git-ignored.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_CSV = Path("data/sample/online_retail_sample.csv")
RAW_CSV = Path("data/raw/online_retail_ii.csv")


def run_dbt(csv_path: Path, warehouse: Path, command: str = "build") -> None:
    """Run dbt in its own process so DuckDB releases the file when it ends."""
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "RETAIL_WAREHOUSE": str(warehouse)}
    args = [
        sys.executable, "-m", "dbt.cli.main", command,
        "--project-dir", str(ROOT / "dbt"),
        "--profiles-dir", str(ROOT / "dbt"),
        "--target-path", str(warehouse.parent / "target"),
        "--log-path", str(warehouse.parent / "logs"),
        "--vars", f"{{raw_csv: '{csv_path.resolve().as_posix()}'}}",
        "--no-send-anonymous-usage-stats", "--quiet",
    ]  # fmt: skip
    result = subprocess.run(args, env=env, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        print(result.stdout[-4000:])
        raise SystemExit("dbt failed (output above).")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", action="store_true", help="use the synthetic sample")
    parser.add_argument("--csv", type=Path, help="override the input CSV")
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    args = parser.parse_args(argv)
    csv_path = args.csv or (SAMPLE_CSV if args.sample else RAW_CSV)
    if args.sample and not csv_path.exists():
        from retail.sample import generate, write_csv

        write_csv(generate(), csv_path)
    if not csv_path.exists():
        raise SystemExit(f"{csv_path} not found. Run `uv run download-data` or use --sample.")
    run_dbt(csv_path, args.warehouse)
    print(f"Built and tested the star schema in {args.warehouse}")


if __name__ == "__main__":
    main()

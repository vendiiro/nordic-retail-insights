"""Download UCI Online Retail II and convert the workbook to one CSV.

Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0).
The workbook has two sheets ("Year 2009-2010", "Year 2010-2011"). Both are streamed
row by row (openpyxl read-only) into data/raw/online_retail_ii.csv, and a manifest
records the SHA-256 of the zip, row counts per sheet and the download time, so later
runs can check that they use the same file.

Run: `uv run download-data` (needs network once; everything after works offline).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import urllib.request
import zipfile
from collections.abc import Iterable, Iterator
from datetime import UTC, date, datetime
from pathlib import Path

from openpyxl import load_workbook

from retail.schema import CSV_COLUMNS, RAW_COLUMNS

UCI_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
ATTRIBUTION = (
    "Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. "
    "https://doi.org/10.24432/C5CG6D. Licensed under CC BY 4.0."
)
CSV_NAME = "online_retail_ii.csv"
MANIFEST_NAME = "manifest.json"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, dest: Path) -> Path:
    """Download url to dest (streamed). Skips the download when dest already exists."""
    if dest.exists():
        print(f"Using cached {dest}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "nordic-retail-insights"})
    with urllib.request.urlopen(request, timeout=120) as response, tmp.open("wb") as out:
        shutil.copyfileobj(response, out)
    tmp.replace(dest)
    return dest


def find_workbook(zip_path: Path, out_dir: Path) -> Path:
    """Extract the single .xlsx inside the UCI zip and return its path."""
    with zipfile.ZipFile(zip_path) as archive:
        names = [n for n in archive.namelist() if n.lower().endswith(".xlsx")]
        if len(names) != 1:
            raise SystemExit(f"Expected one .xlsx in {zip_path.name}, found {names}")
        target = out_dir / Path(names[0]).name
        if not target.exists():
            with archive.open(names[0]) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
    return target


def _fmt_ts(value: object) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d 00:00:00")
    return "" if value is None else str(value)


def _fmt_customer(value: object) -> str:
    """Customer IDs come as floats (12346.0) or blanks; keep the integer text."""
    if value is None or value == "":
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def normalise_row(row: tuple, sheet: str) -> list[str]:
    invoice, stock, desc, qty, ts, price, customer, country = row[:8]
    return [
        "" if invoice is None else str(invoice).strip(),
        "" if stock is None else str(stock).strip(),
        "" if desc is None else str(desc).strip(),
        "" if qty is None else str(int(qty)),
        _fmt_ts(ts),
        "" if price is None else repr(float(price)),
        _fmt_customer(customer),
        "" if country is None else str(country).strip(),
        sheet,
    ]


def iter_sheet_rows(workbook_path: Path) -> Iterator[tuple[str, Iterable[tuple]]]:
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    try:
        for sheet in workbook.worksheets:
            rows = sheet.iter_rows(values_only=True)
            header = tuple(next(rows))
            if tuple(str(h).strip() for h in header[:8]) != RAW_COLUMNS:
                raise SystemExit(f"Unexpected header in sheet {sheet.title!r}: {header}")
            yield sheet.title, rows
    finally:
        workbook.close()


def workbook_to_csv(workbook_path: Path, csv_path: Path) -> dict[str, int]:
    """Write every data row of every sheet to one CSV; return row counts per sheet."""
    counts: dict[str, int] = {}
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        for title, rows in iter_sheet_rows(workbook_path):
            n = 0
            for row in rows:
                if row is None or all(v is None for v in row[:8]):
                    continue
                writer.writerow(normalise_row(row, title))
                n += 1
            counts[title] = n
    return counts


def build(zip_path: Path, raw_dir: Path, source_url: str = UCI_URL) -> dict:
    workbook = find_workbook(zip_path, raw_dir)
    counts = workbook_to_csv(workbook, raw_dir / CSV_NAME)
    manifest = {
        "source_url": source_url,
        "attribution": ATTRIBUTION,
        "zip_sha256": sha256_of(zip_path),
        "workbook": workbook.name,
        "rows_per_sheet": counts,
        "rows_total": sum(counts.values()),
        "converted_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (raw_dir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--url", default=UCI_URL)
    parser.add_argument(
        "--expect-sha256", help="Fail if the zip's SHA-256 differs (copy from manifest.json)."
    )
    args = parser.parse_args(argv)
    zip_path = fetch(args.url, args.data_dir / "online_retail_ii.zip")
    if args.expect_sha256 and sha256_of(zip_path) != args.expect_sha256:
        raise SystemExit("SHA-256 mismatch: the downloaded file differs from the expected one.")
    manifest = build(zip_path, args.data_dir, args.url)
    print(f"Wrote {manifest['rows_total']:,} rows to {args.data_dir / CSV_NAME}")
    for sheet, n in manifest["rows_per_sheet"].items():
        print(f"  {sheet}: {n:,}")
    print(f"zip SHA-256 {manifest['zip_sha256']}")


if __name__ == "__main__":
    main()

"""Seeded synthetic sample in the same layout as the converted UCI CSV.

It exists so that `uv run demo`, the tests and CI work offline without the 45 MB
download. It is synthetic: no figure from it describes the real retailer. It copies the
quirks the real file is known for, so the cleaning rules are exercised:
cancellations (invoice prefix "C", negative quantity), lines without a customer ID,
non-product codes (postage, manual adjustments, bank charges), zero prices and exact
duplicate lines.
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

from retail.schema import CSV_COLUMNS

START = datetime(2009, 12, 1, 7, 0)
END = datetime(2011, 12, 9, 20, 0)
COUNTRIES = (
    ("United Kingdom", 0.86),
    ("Germany", 0.03),
    ("France", 0.03),
    ("EIRE", 0.02),
    ("Netherlands", 0.02),
    ("Spain", 0.01),
    ("Finland", 0.01),
    ("Sweden", 0.01),
    ("Norway", 0.01),
)
NON_PRODUCT = (
    ("POST", "POSTAGE", 18.0),
    ("M", "Manual", 5.0),
    ("BANK CHARGES", "Bank Charges", 15.0),
)
WORDS = ("HEART", "LANTERN", "MUG", "CANDLE", "BAG", "CARD", "TIN", "CUSHION", "CLOCK", "GARLAND")
COLOURS = ("RED", "WHITE", "PINK", "BLUE", "VINTAGE", "RETRO", "GREEN", "IVORY")


def _season_weight(ts: datetime) -> float:
    """More orders in Sep-Nov (Christmas stock), fewer on Saturdays (shop closed)."""
    month_w = {9: 1.4, 10: 1.6, 11: 1.8, 12: 1.1, 1: 0.7, 2: 0.8}.get(ts.month, 1.0)
    return 0.0 if ts.weekday() == 5 else month_w


def generate(seed: int = 42, invoices: int = 4000, customers: int = 600, products: int = 300):
    rng = random.Random(seed)
    catalog = []
    for i in range(products):
        code = f"{20000 + i * 7}{rng.choice(['', '', 'A', 'B'])}"
        name = f"{rng.choice(COLOURS)} {rng.choice(WORDS)} {rng.choice(WORDS)}"
        price = round(rng.lognormvariate(0.8, 0.7), 2)
        catalog.append((code, name, price, rng.paretovariate(1.2)))  # last = popularity
    weights = [p[3] for p in catalog]
    cust_ids = [str(12346 + i * 3) for i in range(customers)]
    cust_country = {
        c: rng.choices([x for x, _ in COUNTRIES], [w for _, w in COUNTRIES])[0] for c in cust_ids
    }
    cust_weight = [rng.paretovariate(1.1) for _ in cust_ids]

    span = (END - START).total_seconds()
    rows: list[list[str]] = []
    made = 0
    invoice_no = 489434
    while made < invoices:
        ts = START + timedelta(seconds=rng.random() * span)
        if not 7 <= ts.hour <= 20 or rng.random() > _season_weight(ts) / 1.8:
            continue
        made += 1
        invoice_no += 1
        guest = rng.random() < 0.2  # ~20 % of lines have no customer ID in the real file
        customer = "" if guest else rng.choices(cust_ids, cust_weight)[0]
        country = cust_country.get(customer, "United Kingdom")
        sheet = "Year 2009-2010" if ts < datetime(2010, 12, 1) else "Year 2010-2011"
        cancelled = rng.random() < 0.02
        invoice = f"C{invoice_no}" if cancelled else str(invoice_no)
        stamp = ts.replace(second=0).strftime("%Y-%m-%d %H:%M:%S")
        for _ in range(max(1, int(rng.expovariate(1 / 12)))):
            code, name, price, _pop = rng.choices(catalog, weights)[0]
            qty = rng.choice((1, 2, 3, 4, 6, 12, 12, 24, 48))
            if rng.random() < 0.003:
                price = 0.0
            line = [invoice, code, name, str(-qty if cancelled else qty), stamp,
                    repr(float(price)), customer, country, sheet]  # fmt: skip
            rows.append(line)
            if datetime(2010, 12, 1) <= ts < datetime(2010, 12, 10):
                # The real workbook lists 2010-12-01..09 in both sheets.
                rows.append([*line[:-1], "Year 2009-2010"])
            if rng.random() < 0.01:
                rows.append(list(line))  # exact duplicate, as in the real file
        if rng.random() < 0.05:
            code, name, price = rng.choice(NON_PRODUCT)
            rows.append([invoice, code, name, "-1" if cancelled else "1", stamp,
                         repr(price), customer, country, sheet])  # fmt: skip
    return rows


def write_csv(rows: list[list[str]], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        writer.writerows(rows)
    return path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Write the seeded synthetic sample CSV.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--invoices", type=int, default=4000)
    parser.add_argument("--out", type=Path, default=Path("data/sample/online_retail_sample.csv"))
    args = parser.parse_args(argv)
    path = write_csv(generate(args.seed, args.invoices), args.out)
    print(f"Wrote synthetic sample to {path}")


if __name__ == "__main__":
    main()

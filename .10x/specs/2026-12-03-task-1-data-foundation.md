# Spec: task 1, data foundation

Status: implemented (PR for task 1).

Goal: a reproducible way to get UCI Online Retail II onto the owner's Windows machine as one
CSV, and an offline path for CI and demos.

- `download-data`: fetch the UCI zip once (cached), extract the single `.xlsx`, stream both sheets
  with openpyxl read-only into `data/raw/online_retail_ii.csv` with normalised column names, and
  write `manifest.json` (SHA-256, rows per sheet, attribution). Fails on an unexpected header or a
  SHA-256 mismatch when `--expect-sha256` is given.
- `make-sample` / `demo`: seeded synthetic sample in the same layout, with the real file's quirks
  (cancellations, missing customers, non-product codes, zero prices, duplicates, no Saturdays,
  autumn peak). Synthetic only.
- `profile-data`: DuckDB data-quality profile (counts, shares, date range, net sales) with the
  definitions in `src/retail/profile.py`.

Acceptance: tests on a hand-built workbook and a hand-counted CSV; CI on Ubuntu and Windows;
`uv run --offline demo` works. Real-file figures recorded in `docs/data-source.md` after the
owner's first download.

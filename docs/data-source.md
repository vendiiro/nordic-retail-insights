# Data source: UCI Online Retail II

- Page: https://archive.ics.uci.edu/dataset/502/online+retail+ii
- Download used by `uv run download-data`: `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
- Licence: CC BY 4.0. Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine
  Learning Repository. https://doi.org/10.24432/C5CG6D
- Content: all transactions of a UK-based, registered non-store online retailer (mostly
  giftware, many wholesale customers), 01/12/2009 to 09/12/2011. One Excel workbook with two
  sheets, `Year 2009-2010` and `Year 2010-2011`.

## Columns (workbook -> CSV)

| Workbook | CSV | Notes |
|---|---|---|
| Invoice | invoice | Prefix `C` = cancellation |
| StockCode | stock_code | Product code; some codes are not products (POST, M, BANK CHARGES, ...) |
| Description | description | Trimmed |
| Quantity | quantity | Negative on cancellations and some adjustments |
| InvoiceDate | invoice_ts | `YYYY-MM-DD HH:MM:SS`, local UK time |
| Price | unit_price | GBP per unit |
| Customer ID | customer_id | Empty when unknown; float `12346.0` becomes `12346` |
| Country | country | Customer's country |
| (sheet name) | source_sheet | Which workbook sheet the row came from |

## Reproducibility

`download-data` writes `data/raw/manifest.json` with the zip's SHA-256, row counts per sheet and
the conversion time. Later runs can pass `--expect-sha256 <value>` to make sure they use the same file.
The real figures (rows, missing-customer share, cancellations) are filled in below after the
first download on the owner's machine; they are not guessed here.

## First profile of the real file

Not yet run (the cloud build environment cannot reach archive.ics.uci.edu). Run
`uv run download-data` and `uv run profile-data`, then record the output here.

## Profile definitions

See the module docstring of `src/retail/profile.py` (cancellation line, non-product line, sales
line, net sales).

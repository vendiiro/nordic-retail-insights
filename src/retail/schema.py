"""The raw column layout shared by the real UCI file and the offline sample."""

from __future__ import annotations

# Column names exactly as in the UCI workbook (note the space in "Customer ID").
RAW_COLUMNS: tuple[str, ...] = (
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
)

# Normalised names used in the CSV this project writes and in SQL.
CSV_COLUMNS: tuple[str, ...] = (
    "invoice",
    "stock_code",
    "description",
    "quantity",
    "invoice_ts",
    "unit_price",
    "customer_id",
    "country",
    "source_sheet",
)

CANCELLATION_PREFIX = "C"

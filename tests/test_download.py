"""Offline tests for the UCI conversion: a tiny workbook with the real layout."""

import json
import zipfile
from datetime import datetime

import pytest
from openpyxl import Workbook

from retail import download
from retail.schema import CSV_COLUMNS, RAW_COLUMNS


def make_zip(tmp_path, header=RAW_COLUMNS):
    wb = Workbook()
    first = wb.active
    first.title = "Year 2009-2010"
    first.append(list(header))
    first.append(["489434", "85048", "15CM CHRISTMAS GLASS BALL ", 12,
                  datetime(2009, 12, 1, 7, 45), 6.95, 13085.0, "United Kingdom"])  # fmt: skip
    first.append(["C489449", "22087", "PAPER BUNTING", -12,
                  datetime(2009, 12, 1, 10, 33), 2.95, None, "Australia"])  # fmt: skip
    first.append([None] * 8)  # blank trailing row, as Excel sometimes leaves
    second = wb.create_sheet("Year 2010-2011")
    second.append(list(header))
    second.append(["536365", "POST", "POSTAGE", 1, datetime(2010, 12, 1, 8, 26), 18.0,
                   12583.0, "France"])  # fmt: skip
    xlsx = tmp_path / "online_retail_II.xlsx"
    wb.save(xlsx)
    zpath = tmp_path / "online_retail_ii.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.write(xlsx, "online_retail_II.xlsx")
    xlsx.unlink()
    return zpath


def test_build_writes_csv_and_manifest(tmp_path):
    zpath = make_zip(tmp_path)
    raw = tmp_path / "raw"
    raw.mkdir()
    manifest = download.build(zpath, raw, "file://test")

    assert manifest["rows_per_sheet"] == {"Year 2009-2010": 2, "Year 2010-2011": 1}
    assert manifest["rows_total"] == 3
    assert manifest["zip_sha256"] == download.sha256_of(zpath)
    assert "CC BY 4.0" in manifest["attribution"]
    assert json.loads((raw / "manifest.json").read_text(encoding="utf-8")) == manifest

    lines = (raw / download.CSV_NAME).read_text(encoding="utf-8").splitlines()
    assert lines[0] == ",".join(CSV_COLUMNS)
    assert lines[1] == (
        "489434,85048,15CM CHRISTMAS GLASS BALL,12,2009-12-01 07:45:00,6.95,13085,"
        "United Kingdom,Year 2009-2010"
    )
    # Missing customer stays empty; cancellations keep their negative quantity.
    assert (
        lines[2]
        == "C489449,22087,PAPER BUNTING,-12,2009-12-01 10:33:00,2.95,,Australia,Year 2009-2010"
    )
    assert lines[3].endswith(",12583,France,Year 2010-2011")


def test_unexpected_header_fails_loudly(tmp_path):
    zpath = make_zip(
        tmp_path, header=("Invoice", "Code", "Desc", "Qty", "Date", "Price", "Cust", "Country")
    )
    raw = tmp_path / "raw"
    raw.mkdir()
    with pytest.raises(SystemExit, match="Unexpected header"):
        download.build(zpath, raw)


def test_fetch_uses_cache_without_network(tmp_path, monkeypatch):
    cached = tmp_path / "online_retail_ii.zip"
    cached.write_bytes(b"cached")

    def no_network(*_args, **_kwargs):
        raise AssertionError("network used")

    monkeypatch.setattr(download.urllib.request, "urlopen", no_network)
    assert download.fetch("https://example.invalid/x.zip", cached) == cached


def test_sha_mismatch_stops(tmp_path):
    zpath = make_zip(tmp_path)
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "online_retail_ii.zip").write_bytes(zpath.read_bytes())
    with pytest.raises(SystemExit, match="SHA-256 mismatch"):
        download.main(["--data-dir", str(raw), "--expect-sha256", "0" * 64])

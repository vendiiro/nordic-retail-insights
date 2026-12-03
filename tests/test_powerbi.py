"""The generated Power BI project is consistent with the model, the CSVs and the docs."""

import json
import re

import pytest

from retail import powerbi
from retail.build import run_dbt
from retail.sample import generate, write_csv

ROWS = [
    ["1001", "85048", "BALL", "12", "2009-12-01 07:45:00", "2.0", "13085", "United Kingdom", "s1"],
    ["1001", "85048", "BALL", "12", "2009-12-01 07:45:00", "2.0", "13085", "United Kingdom", "s1"],
    [
        "1001",
        "POST",
        "POSTAGE",
        "1",
        "2009-12-01 07:45:00",
        "18.0",
        "13085",
        "United Kingdom",
        "s1",
    ],
    ["1002", "22087", "BUNTING", "4", "2010-01-05 10:00:00", "3.0", "", "France", "s1"],
    ["C1003", "85048", "BALL", "-2", "2010-02-01 09:00:00", "2.0", "13085", "United Kingdom", "s1"],
    ["1004", "22087", "BUNTING", "5", "2011-12-09 12:50:00", "0.0", "12583", "France", "s2"],
    ["1005", "22087", "BUNTING", "-3", "2011-12-09 12:55:00", "3.0", "12583", "France", "s2"],
]


def exported(tmp_path_factory, rows, name):
    d = tmp_path_factory.mktemp(name)
    wh = d / "wh" / "retail.duckdb"
    run_dbt(write_csv(rows, d / "in.csv"), wh)
    out = d / "export"
    powerbi.export_powerbi(wh, out)
    return out


@pytest.fixture(scope="module")
def fixture_export(tmp_path_factory):
    return exported(tmp_path_factory, ROWS, "fixture")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    export = exported(tmp_path_factory, generate(seed=42, invoices=800), "sample")
    out = tmp_path_factory.mktemp("pbip")
    powerbi.build_project(out, export)
    return out, export


def test_reference_values_hand_counted(fixture_export):
    ref = json.loads((fixture_export / "reference_values.json").read_text(encoding="utf-8"))
    assert ref == {
        "net_sales": 32.0,  # 12*2 + 4*3 - 2*2; repeat line once, postage/zero price/adjustment out
        "gross_sales": 36.0,
        "cancelled_value": 4.0,
        "orders": 2,
        "average_order_value": 18.0,
        "buying_customers": 1,  # invoice 1002 has no customer ID
        "cancellation_rate": 0.1111,
        "customers_scored": 1,  # only customer 13085 has an order of their own
        "repeat_customer_rate": 0.0,
        "top_20_percent_share": 1.0,
    }


def test_every_measure_has_a_reference_value():
    sql_keys = {"net_sales", "gross_sales", "cancelled_value", "orders", "average_order_value",
                "buying_customers", "cancellation_rate", "customers_scored", "repeat_customer_rate",
                "top_20_percent_share"}  # fmt: skip
    assert set(powerbi.REFERENCE.values()) == sql_keys
    names = {n for items in powerbi.MEASURES.values() for n, _, _ in items}
    assert set(powerbi.REFERENCE) <= names


def test_csv_headers_match_the_model(fixture_export):
    powerbi.check_exports(fixture_export)  # raises SystemExit on a mismatch
    assert not (fixture_export / "eda_monthly_sales.csv").exists()


def test_dax_references_resolve():
    columns = {t: {c for c, _ in cols} for t, cols in powerbi.TABLES.items()}
    measures = {n for items in powerbi.MEASURES.values() for n, _, _ in items}
    assert len(measures) == sum(len(v) for v in powerbi.MEASURES.values())  # names are unique
    for items in powerbi.MEASURES.values():
        for name, dax, _ in items:
            for table, col in re.findall(r"(\w+)\[(\w+)\]", dax):
                assert col in columns[table], (name, table, col)
            for ref in re.findall(r"(?<![\w'])\[([^\]]+)\]", dax):
                assert ref in measures, (name, ref)
    for ft, fc, tt, tc, _ in powerbi.RELATIONSHIPS:
        assert fc in columns[ft] and tc in columns[tt]
    for (table, col), by in powerbi.SORT_BY.items():
        assert col in columns[table] and by in columns[table]


def test_report_visuals_use_existing_fields(project):
    out, _ = project
    columns = {t: {c for c, _ in cols} for t, cols in powerbi.TABLES.items()}
    measures = {(t, n) for t, items in powerbi.MEASURES.items() for n, _, _ in items}
    files = list((out / "nordic_retail.Report" / "definition" / "pages").rglob("visual.json"))
    assert len(files) >= 14
    for path in files:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)  # valid JSON
        field_re = (
            r'"(Column|Measure)": \{\s*"Expression": \{\s*"SourceRef": \{\s*"Entity": "([^"]+)"'
            r'\s*\}\s*\},\s*"Property": "([^"]+)"'
        )
        for m in re.finditer(field_re, text):
            kind, table, prop = m.groups()
            if kind == "Column":
                assert prop in columns[table], (path.parent.name, table, prop)
            else:
                assert (table, prop) in measures, (path.parent.name, table, prop)
        assert data["position"]["width"] + data["position"]["x"] <= 1280, path.parent.name


def test_model_files_and_parameter(project):
    out, export = project
    model = out / "nordic_retail.SemanticModel" / "definition"
    tables = sorted(p.stem for p in (model / "tables").glob("*.tmdl"))
    assert tables == sorted(powerbi.TABLES)
    expr = (model / "expressions.tmdl").read_text(encoding="utf-8")
    assert "IsParameterQuery = true" in expr and str(export).replace("#", "#(#)") in expr
    fct = (model / "tables" / "fct_sales_line.tmdl").read_text(encoding="utf-8")
    assert "measure 'Net Sales' = CALCULATE" in fct and "isActive" not in fct
    rel = (model / "relationships.tmdl").read_text(encoding="utf-8")
    assert "fromColumn: fct_sales_line.date_key" in rel and "toColumn: dim_country.country" in rel
    assert (out / "nordic_retail.pbip").exists()
    pages = json.loads((out / "nordic_retail.Report/definition/pages/pages.json").read_text())
    assert pages["pageOrder"] == [
        "summary",
        "quality",
        "customers",
        "retention",
        "forecast",
        "churn",
        "products",
    ]


def test_measure_docs_are_in_sync():
    docs = (powerbi.ROOT / "docs" / "powerbi" / "measures.md").read_text(encoding="utf-8")
    assert docs == powerbi.measures_markdown(), "run `uv run build-powerbi --write-docs`"

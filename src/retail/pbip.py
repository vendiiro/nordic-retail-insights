# ruff: noqa: E501  (schema URLs and DAX strings are kept on one line)
"""Small writer for Power BI projects (PBIP): TMDL semantic model + PBIR report.

Adapted from the generator in vendiiro/nordic-data-platform (powerbi/build_pbip.py), which opened
and refreshed in Power BI Desktop. The model imports CSV files from a folder parameter
(`ExportFolder`) with the en-US locale, so "33100.00" loads as a number on a Finnish Windows too.
"""

from __future__ import annotations

import json
from pathlib import Path

# M type, TMDL data type, format string (None = default)
TYPES = {
    "text": ("type text", "string", None),
    "num": ("type number", "double", "#,0.00"),
    "int": ("Int64.Type", "int64", "0"),
    "date": ("type date", "dateTime", "yyyy-mm-dd"),
    "bool": ("type logical", "boolean", None),
}
PARAM = "ExportFolder"
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"


def q(name: str) -> str:
    """Quote a TMDL object name when needed."""
    return f"'{name}'" if any(c in name for c in " .=:'") else name


def m_query(table: str, columns: list[tuple[str, str]]) -> str:
    cols = ",\n".join(f'    {{"{c}", {TYPES[t][0]}}}' for c, t in columns)
    return (
        "let\n"
        f'    Source = Csv.Document(File.Contents({PARAM} & "\\{table}.csv"), '
        '[Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),\n"
        f'    Typed = Table.TransformColumnTypes(Headers, {{\n{cols}\n    }}, "en-US")\n'
        "in\n"
        "    Typed"
    )


def m_text(value: str) -> str:
    escaped = (
        value.replace("#", "#(#)")
        .replace('"', '""')
        .replace("\r", "#(cr)")
        .replace("\n", "#(lf)")
        .replace("\t", "#(tab)")
    )
    return f'"{escaped}"'


def table_tmdl(table, columns, measures, sort_by) -> str:
    lines = [f"table {table}", ""]
    for name, dax, fmt in measures:
        lines += [f"\tmeasure {q(name)} = {dax}", f"\t\tformatString: {fmt}", ""]
    for col, kind in columns:
        _, dtype, fmt = TYPES[kind]
        lines += [f"\tcolumn {col}", f"\t\tdataType: {dtype}"]
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines.append("\t\tsummarizeBy: none")
        if (table, col) in sort_by:
            lines.append(f"\t\tsortByColumn: {sort_by[(table, col)]}")
        lines += [f"\t\tsourceColumn: {col}", ""]
    lines += [f"\tpartition {table} = m", "\t\tmode: import", "\t\tsource ="]
    lines += ["\t\t\t\t" + line for line in m_query(table, columns).splitlines()]
    lines.append("")
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, data: dict) -> None:
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def build_model(base, export_dir, tables, relationships, measures, sort_by) -> None:
    write_json(base / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {},
    })  # fmt: skip
    d = base / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    model = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        f"annotation PBI_QueryOrder = {json.dumps([PARAM, *tables])}",
        "",
    ] + [f"ref table {t}" for t in tables]
    write(d / "model.tmdl", "\n".join(model) + "\n")
    write(
        d / "expressions.tmdl",
        f"expression {PARAM} = {m_text(str(export_dir))} "
        'meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        "\n\tannotation PBI_ResultType = Text\n",
    )
    rel = []
    for i, (ft, fc, tt, tc, active) in enumerate(relationships, 1):
        rel.append(f"relationship r{i}_{ft}_{fc}")
        if not active:
            rel.append("\tisActive: false")
        rel += [f"\tfromColumn: {ft}.{fc}", f"\ttoColumn: {tt}.{tc}", ""]
    if rel:
        write(d / "relationships.tmdl", "\n".join(rel))
    for t, columns in tables.items():
        write(d / "tables" / f"{t}.tmdl", table_tmdl(t, columns, measures.get(t, []), sort_by))


# ---------- report (PBIR) ----------
def measure(name: str, table: str) -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}",
        "nativeQueryRef": name,
    }


def column(table: str, col: str) -> dict:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
        "queryRef": f"{table}.{col}",
        "nativeQueryRef": col,
    }


def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def title(text: str) -> dict:
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'")}}]}


def visual(vid, x, y, w, h, vtype, roles, z, heading=None, sort=None) -> dict:
    v: dict = {
        "$schema": VC,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": {r: {"projections": p} for r, p in roles.items()}},
            "drillFilterOtherVisuals": True,
        },
    }
    if sort:
        v["visual"]["query"]["sortDefinition"] = {"sort": sort, "isDefaultSort": False}
    if heading:
        v["visual"]["visualContainerObjects"] = title(heading)
    return v


def textbox(vid, x, y, w, h, text, size, z) -> dict:
    return {
        "$schema": VC,
        "name": vid,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": [
                {"textRuns": [{"value": text, "textStyle": {"fontSize": f"{size}pt"}}]}
            ]}}]},
        },
    }  # fmt: skip


def kpi(vid, x, y, name, table, z, *, width=240, value_size=28) -> dict:
    """KPI card: no display units (1 033 036, not "1 M"), heading is the measure name."""
    v = visual(vid, x, y, width, 99, "card", {"Values": [measure(name, table)]}, z, heading=name)
    v["visual"]["objects"] = {
        "labels": [{"properties": {
            "labelDisplayUnits": lit("1D"), "fontSize": lit(f"{value_size}D"),
        }}],
        "categoryLabels": [{"properties": {"show": lit("false")}}],
    }  # fmt: skip
    return v


def slicer(vid, x, y, w, table, col, z, heading, *, dropdown=True) -> dict:
    v = visual(vid, x, y, w, 86, "slicer", {"Values": [column(table, col)]}, z, heading=heading)
    if dropdown:
        v["visual"]["objects"] = {"data": [{"properties": {"mode": lit("'Dropdown'")}}]}
    return v


def sort_column(table: str, col: str, direction: str = "Ascending") -> list:
    field = {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}
    return [{"field": field, "direction": direction}]


def sort_measure(table: str, name: str, direction: str = "Descending") -> list:
    field = {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}
    return [{"field": field, "direction": direction}]


def build_report(base: Path, theme: bytes, name: str, pages: list) -> None:
    """pages: (id, display name, height, [visual dicts])."""
    write_json(base / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{name}.SemanticModel"}},
    })  # fmt: skip
    d = base / "definition"
    write_json(d / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    })  # fmt: skip
    write_json(d / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {"baseTheme": {
            "name": "CY24SU10",
            "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
            "type": "SharedResources",
        }},
        "resourcePackages": [{
            "name": "SharedResources", "type": "SharedResources",
            "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}],
        }],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    })  # fmt: skip
    theme_dst = base / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json"
    theme_dst.parent.mkdir(parents=True, exist_ok=True)
    theme_dst.write_bytes(theme)
    write_json(d / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p[0] for p in pages],
        "activePageName": pages[0][0],
    })  # fmt: skip
    for pid, display, height, visuals in pages:
        pd = d / "pages" / pid
        write_json(pd / "page.json", {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
            "name": pid, "displayName": display, "displayOption": "FitToPage",
            "height": height, "width": 1280,
        })  # fmt: skip
        for v in visuals:
            write_json(pd / "visuals" / v["name"] / "visual.json", v)


def write_project_file(path: Path, name: str) -> None:
    write_json(path, {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{name}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })  # fmt: skip

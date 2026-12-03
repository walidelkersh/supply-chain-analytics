from contextlib import closing
import json
from pathlib import Path
import re

from openpyxl import load_workbook
import pyodbc
import pytest

from pipeline.db import connect


TABLES = {
    "Sales": "fact_sales",
    "Purchases": "fact_purchases",
    "Work Orders": "fact_work_orders",
    "Operations": "fact_operations",
    "Inventory": "fact_inventory_transactions",
    "Date": "dim_date",
    "Product": "dim_product",
    "Customer": "dim_customer",
    "Vendor": "dim_vendor",
    "Location": "dim_location",
    "Targets": None,
}
TABLE_DIR = (
    Path(__file__).resolve().parents[1]
    / "powerbi/supply-chain.SemanticModel/definition/tables"
)


@pytest.mark.parametrize(("name", "table"), TABLES.items())
def test_source_columns_match_source(request, name, table):
    if name == "Targets":
        with closing(load_workbook(TABLE_DIR.parents[3] / "excel/targets.xlsx")) as workbook:
            columns = {column.name for column in workbook["Targets"].tables["Targets"].tableColumns}
    else:
        request.getfixturevalue("sql_server")
        try:
            with closing(connect()) as connection, closing(connection.cursor()) as cursor:
                columns = {row[0] for row in cursor.execute(
                    "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
                    "WHERE TABLE_SCHEMA = 'gold' AND TABLE_NAME = ?",
                    table,
                )}
        except pyodbc.Error:
            pytest.skip("SQL Server or the gold tables are not reachable")
        if not columns:
            pytest.skip(f"The default database does not contain gold.{table}")
    source_columns = re.findall(
        r"^\t\tsourceColumn: ([^\r\n]+)$",
        (TABLE_DIR / f"{name}.tmdl").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert set(source_columns) == columns
    assert len(source_columns) == len(columns)


@pytest.mark.parametrize("name", TABLES)
def test_measures_have_descriptions(name):
    lines = (TABLE_DIR / f"{name}.tmdl").read_text(encoding="utf-8").splitlines()
    measures = [index for index, line in enumerate(lines) if line.startswith("\tmeasure ")]
    if name in {"Sales", "Purchases", "Work Orders", "Operations", "Inventory", "Targets"}:
        assert measures, f"{name} has no measures"
    assert all(
        index > 0 and re.fullmatch(r"\t/// \S.*", lines[index - 1])
        for index in measures
    ), f"{name} has a measure without a description immediately above it"


@pytest.mark.parametrize("name", TABLES)
def test_measures_do_not_shadow_columns(name):
    text = (TABLE_DIR / f"{name}.tmdl").read_text(encoding="utf-8")
    measures = re.findall(r"^\tmeasure (.+?) =", text, re.MULTILINE)
    columns = re.findall(r"^\tcolumn (.+)$", text, re.MULTILINE)
    assert not {name.strip("'").casefold() for name in measures} & {
        name.strip("'").casefold() for name in columns
    }


def test_report_visual_bindings_exist_in_model():
    fields = {}
    for path in TABLE_DIR.glob("*.tmdl"):
        declarations = re.findall(
            r"^(?:table|\t(?:column|measure)) ('(?:[^']|'')*'|\w+)(?=\s|$)",
            path.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        names = [
            name[1:-1].replace("''", "'") if name.startswith("'") else name
            for name in declarations
        ]
        fields[names[0]] = set(names[1:])

    def check_bindings(node, aliases, path):
        if isinstance(node, list):
            for child in node:
                check_bindings(child, aliases, path)
        elif isinstance(node, dict):
            aliases = aliases | {
                source["Name"]: source["Entity"]
                for source in node.get("From", [])
                if "Entity" in source
            }
            if "Property" in node:
                source = node["Expression"]["SourceRef"]
                entity = source.get("Entity") or aliases.get(source.get("Source"))
                assert entity in fields, f"{path}: unresolved source {source}"
                assert node["Property"] in fields[entity], (
                    f"{path}: {entity}[{node['Property']}] does not exist"
                )
            for child in node.values():
                check_bindings(child, aliases, path)

    pages = TABLE_DIR.parents[2] / "supply-chain.Report/definition/pages"
    visuals = list(pages.rglob("visual.json"))
    assert visuals, "The report has no visuals to check"
    for path in visuals + list(pages.glob("*/page.json")):
        check_bindings(json.loads(path.read_text(encoding="utf-8")), {}, path)

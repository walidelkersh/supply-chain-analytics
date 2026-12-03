from contextlib import closing
from pathlib import Path
import re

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
}
TABLE_DIR = (
    Path(__file__).resolve().parents[1]
    / "powerbi/supply-chain.SemanticModel/definition/tables"
)


@pytest.mark.parametrize(("name", "table"), TABLES.items())
def test_source_columns_match_real_gold(sql_server, name, table):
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
        r"^\t\tsourceColumn: (\w+)\s*$",
        (TABLE_DIR / f"{name}.tmdl").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert set(source_columns) == columns
    assert len(source_columns) == len(columns)


@pytest.mark.parametrize("name", TABLES)
def test_measures_have_descriptions(name):
    lines = (TABLE_DIR / f"{name}.tmdl").read_text(encoding="utf-8").splitlines()
    measures = [index for index, line in enumerate(lines) if line.startswith("\tmeasure ")]
    if name in {"Sales", "Purchases", "Work Orders", "Operations", "Inventory"}:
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

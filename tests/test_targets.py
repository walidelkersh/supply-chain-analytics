from contextlib import closing
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
import pyodbc
import pytest

from pipeline.db import connect


WORKBOOK = Path(__file__).resolve().parents[1] / "excel/targets.xlsx"
HEADERS = [
    "Month", "Revenue Target", "On-Time Production Target",
    "Scrap Rate Target", "Rejection Rate Target",
]


def test_targets_workbook():
    with closing(load_workbook(WORKBOOK)) as workbook:
        assert workbook.sheetnames == ["Read me", "Targets", "Checks"]
        sheet = workbook["Targets"]
        table = sheet.tables["Targets"]
        assert table.ref == "A1:E13"
        assert [column.name for column in table.tableColumns] == HEADERS
        rows = list(sheet[table.ref])
        assert [cell.value for cell in rows[0]] == HEADERS
        assert len(rows[1:]) == 12
        assert [row[0].value for row in rows[1:]] == [datetime(2024, month, 1) for month in range(1, 13)]
        assert all([cell.value for cell in row[2:]] == [0.72, 0.002, 0.05] for row in rows[1:])
        assert all(isinstance(row[1].value, (int, float)) and row[1].value % 10000 == 0 for row in rows[1:])
        assert all(cell.data_type != "f" and cell.value is not None for row in rows[1:] for cell in row)
        checks = workbook["Checks"]
        assert checks["B2"].value == "=ROWS(Targets[Month])=12"
        assert checks["B3"].value == "=COUNTBLANK(Targets[#Data])=0"
        assert all(checks.cell(row, 2).data_type == "f" for row in range(4, 7))
        assert checks["A7"].value == "All checks pass"
        assert checks["B7"].value == "=AND(B2:B6)"
    # Excel saves the results of its last calculation, so this checks what Excel itself computed.
    with closing(load_workbook(WORKBOOK, data_only=True)) as calculated:
        assert [calculated["Checks"].cell(row, 2).value for row in range(2, 8)] == [True] * 6


def test_revenue_targets_match_2023(sql_server):
    try:
        with closing(connect()) as connection, closing(connection.cursor()) as cursor:
            revenue = dict(cursor.execute("""
                SELECT d.[month], SUM(s.line_amount)
                FROM gold.fact_sales AS s
                JOIN gold.dim_date AS d ON d.date_key = s.order_date_key
                WHERE d.[year] = 2023
                GROUP BY d.[month]
            """).fetchall())
    except pyodbc.Error:
        pytest.skip("SQL Server or the gold tables are not reachable")
    assert set(revenue) == set(range(1, 13))
    with closing(load_workbook(WORKBOOK)) as workbook:
        for month, target, *_ in workbook["Targets"].iter_rows(min_row=2, values_only=True):
            assert target == round(Decimal("1.10") * revenue[month.month], -4)

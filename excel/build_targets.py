from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo

from pipeline.db import connect


def main():
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        revenue = dict(cursor.execute("""
            SELECT d.[month], SUM(s.line_amount)
            FROM gold.fact_sales AS s
            JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
            WHERE d.[year] = 2023
            GROUP BY d.[month]
        """).fetchall())
    if set(revenue) != set(range(1, 13)) or any(v is None for v in revenue.values()):
        raise ValueError("Expected revenue for all 12 months of 2023")

    workbook = Workbook()
    read_me = workbook.active
    read_me.title = "Read me"
    for explanation in (
        "Editable monthly targets for the 2024 supply chain planning exercise.",
        "These targets are an exercise set by rule, not AdventureWorks data.",
        "Month: first day of each calendar month in 2024, the last full year with every sales channel running.",
        "Revenue Target: 2023 same-month revenue times 1.10, rounded to the nearest $10,000 (ties to even).",
        "On-Time Production Target: 72% each month, up from 70.6% in 2023, measured by due date.",
        "Scrap Rate Target: 0.20% each month, down from 0.227% in 2023.",
        "Rejection Rate Target: 5% each month, down from 11.21% in 2023.",
        "Power BI reads the Excel table named Targets from this file. Edit its inputs; Checks recalculate in Excel.",
    ):
        read_me.append([explanation])
    read_me.column_dimensions["A"].width = 125

    targets = workbook.create_sheet("Targets")
    targets.append([
        "Month", "Revenue Target", "On-Time Production Target",
        "Scrap Rate Target", "Rejection Rate Target",
    ])
    for month in range(1, 13):
        targets.append([
            date(2024, month, 1), round(revenue[month] * Decimal("1.10"), -4),
            0.72, 0.002, 0.05,
        ])
    for row in targets.iter_rows(min_row=2):
        for cell, number_format in zip(row, ("yyyy-mm", "$#,##0", "0.00%", "0.00%", "0.00%")):
            cell.number_format = number_format
    for column, width in zip("ABCDE", (12, 20, 30, 22, 26)):
        targets.column_dimensions[column].width = width
    table = Table(displayName="Targets", ref="A1:E13")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    targets.add_table(table)
    targets.freeze_panes = "A2"

    checks = workbook.create_sheet("Checks")
    checks.append(["Check", "Pass"])
    checks.append(["12 monthly rows", "=ROWS(Targets[Month])=12"])
    checks.append(["No blank targets", "=COUNTBLANK(Targets[#Data])=0"])
    for column in ("On-Time Production Target", "Scrap Rate Target", "Rejection Rate Target"):
        checks.append([
            f"{column} between 0 and 1",
            f"=AND(COUNT(Targets[{column}])=ROWS(Targets[Month]),MIN(Targets[{column}])>=0,MAX(Targets[{column}])<=1)",
        ])
    checks.append(["All checks pass", "=AND(B2:B6)"])
    checks.column_dimensions["A"].width = 50
    checks.column_dimensions["B"].width = 18
    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.forceFullCalc = True
    workbook.calculation.calcMode = "auto"
    workbook.save(Path(__file__).with_name("targets.xlsx"))


if __name__ == "__main__":
    main()

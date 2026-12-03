from contextlib import closing
from pathlib import Path

from openpyxl import load_workbook

from pipeline.db import connect


WORKBOOK = Path(__file__).resolve().parents[1] / "excel/pivot-analysis.xlsx"
MEASURES = (
    "Revenue", "Orders", "Purchase Spend", "Units Received", "Rejection Rate",
    "Work Orders", "On-Time Production %", "Scrap Rate",
)


def test_pivot_analysis_workbook():
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        assert workbook.sheetnames == ["Read me", "KPIs", "Vendors", "Production", "Sales", "Checks"]
        checks = workbook["Checks"]
        assert [checks.cell(row, 1).value for row in range(2, 10)] == list(MEASURES)
        assert all(checks.cell(row, 5).value is True for row in range(2, 10))
        assert checks["A11"].value == "All checks pass"
        assert checks["E11"].value is True
        for row, name in enumerate(MEASURES, start=2):
            expected, actual = checks.cell(row, 2).value, checks.cell(row, 3).value
            assert isinstance(expected, (int, float)), name
            assert isinstance(actual, (int, float)), name
            tolerance = checks.cell(row, 4).value
            if name in ("Orders", "Work Orders"):
                assert tolerance == 0
                assert actual == expected, name
            else:
                assert tolerance == (0.01 if name in ("Revenue", "Purchase Spend") else 1e-9)
                assert abs(actual - expected) < tolerance, name

        kpis = workbook["KPIs"]
        assert [kpis.cell(1, column).value for column in range(1, 9)] == list(MEASURES)
        assert all(isinstance(kpis.cell(2, column).value, (int, float)) for column in range(1, 9))
        for column in range(1, 9):
            assert kpis.cell(2, column).number_format != "General"
        for row, year in enumerate(range(2022, 2026), start=6):
            assert str(kpis.cell(row, 1).value) == str(year)
            for column in range(2, 5):
                assert isinstance(kpis.cell(row, column).value, (int, float))
                assert kpis.cell(row, column).number_format != "General"

        vendors = workbook["Vendors"]
        assert isinstance(vendors["A4"].value, str)
        assert vendors["A4"].value.strip()
        assert vendors["A4"].value not in ("Grand Total", "Row Labels", "vendor_name", "(blank)")
        rates = [
            row[2] for row in vendors.iter_rows(min_row=4, max_col=4, values_only=True)
            if row[0] != "Grand Total" and isinstance(row[2], (int, float))
        ]
        assert rates
        assert rates == sorted(rates, reverse=True)
        production_labels = {
            cell.value for row in workbook["Production"].iter_rows(min_row=4, max_col=2)
            for cell in row if isinstance(cell.value, str)
        }
        assert {"Bikes", "Components", "Parts"} <= production_labels

    with closing(load_workbook(WORKBOOK)) as workbook:
        kpis = workbook["KPIs"]
        for column, name in enumerate(MEASURES, start=1):
            assert "CUBEVALUE(" in kpis.cell(2, column).value.upper()
            assert f"[Measures].[{name}]" in kpis.cell(2, column).value
        for row, year in enumerate(range(2022, 2026), start=6):
            member = kpis.cell(row, 1).value
            assert "CUBEMEMBER(" in member.upper()
            assert f"[dim_date].[year].&[{year}]" in member
            for column in range(2, 5):
                formula = kpis.cell(row, column).value
                assert "CUBEVALUE(" in formula.upper()
                assert f"$A{row}" in formula


def test_pivot_analysis_matches_sql(sql_server):
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        revenue, orders = cursor.execute("""
            SELECT SUM(line_amount), COUNT(DISTINCT sales_order_id) FROM gold.fact_sales
        """).fetchone()
        spend, received, rejected = cursor.execute("""
            SELECT SUM(line_amount), SUM(received_qty), SUM(rejected_qty) FROM gold.fact_purchases
        """).fetchone()
        work_orders, on_time, scrapped, ordered = cursor.execute("""
            SELECT COUNT_BIG(*), SUM(CAST(is_on_time AS BIGINT)),
                   SUM(CAST(scrapped_qty AS BIGINT)), SUM(CAST(order_qty AS BIGINT))
            FROM gold.fact_work_orders
        """).fetchone()
        expected = (
            revenue, orders, spend, received, rejected / received,
            work_orders, on_time / work_orders, scrapped / ordered,
        )
        yearly_revenue = dict(cursor.execute("""
            SELECT d.[year], SUM(s.line_amount)
            FROM gold.fact_sales AS s
            JOIN gold.dim_date AS d ON d.date_key = s.order_date_key
            WHERE d.[year] BETWEEN 2022 AND 2025 GROUP BY d.[year]
        """).fetchall())
        yearly_production = {
            year: completed / count
            for year, completed, count in cursor.execute("""
                SELECT d.[year], SUM(CAST(w.is_on_time AS BIGINT)), COUNT_BIG(*)
                FROM gold.fact_work_orders AS w
                JOIN gold.dim_date AS d ON d.date_key = w.due_date_key
                WHERE d.[year] BETWEEN 2022 AND 2025 GROUP BY d.[year]
            """)
        }
        yearly_rejection = {
            year: rejected / received
            for year, rejected, received in cursor.execute("""
                SELECT d.[year], SUM(p.rejected_qty), SUM(p.received_qty)
                FROM gold.fact_purchases AS p
                JOIN gold.dim_date AS d ON d.date_key = p.order_date_key
                WHERE d.[year] BETWEEN 2022 AND 2025 GROUP BY d.[year]
            """)
        }

    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        kpis = workbook["KPIs"]
        for column, (name, total) in enumerate(zip(MEASURES, expected), start=1):
            actual = kpis.cell(2, column).value
            if name in ("Orders", "Work Orders"):
                assert actual == total, name
            else:
                tolerance = 0.01 if name in ("Revenue", "Purchase Spend") else 1e-9
                assert abs(actual - float(total)) < tolerance, name
        for row, year in enumerate(range(2022, 2026), start=6):
            for column, totals, tolerance in (
                (2, yearly_revenue, 0.01), (3, yearly_production, 1e-9),
                (4, yearly_rejection, 1e-9),
            ):
                assert abs(kpis.cell(row, column).value - float(totals[year])) < tolerance, (year, column)

from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from pipeline.db import connect

EXCEL = Path(__file__).resolve().parents[1] / "excel"


def test_findings_in_readme_from_sql(sql_server):
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        q = lambda sql: [tuple(row) for row in cursor.execute(sql).fetchall()]
        assert q("""
            SELECT d.[year], ROUND(100.0 * AVG(CAST(w.is_on_time AS FLOAT)), 1)
            FROM gold.fact_work_orders AS w JOIN gold.dim_date AS d ON d.date_key = w.due_date_key
            GROUP BY d.[year] ORDER BY d.[year]
        """) == [(2022, 72.1), (2023, 70.6), (2024, 67.5), (2025, 66.6)]
        assert q("""
            SELECT ROUND(100.0 * SUM(w.scrapped_qty) / SUM(w.order_qty), 2)
            FROM gold.fact_work_orders AS w JOIN gold.dim_date AS d ON d.date_key = w.due_date_key
            WHERE d.[year] = 2023
        """) == [(Decimal("0.23"),)]
        assert q("""
            SELECT p.category, ROUND(100.0 * AVG(CAST(w.is_on_time AS FLOAT)), 1)
            FROM gold.fact_work_orders AS w JOIN gold.dim_product AS p ON p.product_key = w.product_key
            GROUP BY p.category ORDER BY p.category
        """) == [("Bikes", 44.0), ("Components", 63.7), ("Parts", 89.8)]
        assert q("""
            SELECT d.[year], ROUND(100.0 * SUM(f.rejected_qty) / SUM(f.received_qty), 1)
            FROM gold.fact_purchases AS f JOIN gold.dim_date AS d ON d.date_key = f.order_date_key
            GROUP BY d.[year] ORDER BY d.[year]
        """) == [(2022, Decimal("8.2")), (2023, Decimal("11.2")), (2024, Decimal("3.4")), (2025, Decimal("2.1"))]
        assert q("""
            SELECT TOP 1 v.vendor_name, ROUND(100.0 * SUM(f.rejected_qty) / SUM(f.received_qty), 2)
            FROM gold.fact_purchases AS f JOIN gold.dim_vendor AS v ON v.vendor_key = f.vendor_key
            GROUP BY v.vendor_name HAVING SUM(f.received_qty) >= 1000
            ORDER BY SUM(f.rejected_qty) * 1.0 / SUM(f.received_qty) DESC
        """) == [("Anderson's Custom Bikes", Decimal("5.48"))]
        # The last month with store orders, and the last with bike orders.
        assert q("""
            SELECT MAX(CASE WHEN c.customer_type = N'Store' THEN d.month_start END),
                   MAX(CASE WHEN p.category = N'Bikes' THEN d.month_start END)
            FROM gold.fact_sales AS s
            JOIN gold.dim_date AS d ON d.date_key = s.order_date_key
            JOIN gold.dim_customer AS c ON c.customer_key = s.customer_key
            JOIN gold.dim_product AS p ON p.product_key = s.product_key
        """)[0] == (date(2025, 4, 1), date(2025, 5, 1))
        assert q("""
            SELECT COUNT(DISTINCT purchase_order_id) FROM gold.fact_purchases AS f
            JOIN gold.dim_date AS d ON d.date_key = f.order_date_key
            WHERE d.[year] IN (2022, 2025) GROUP BY d.[year] ORDER BY d.[year]
        """) == [(28,), (2409,)]
        assert q("""
            SELECT ROUND(SUM(line_amount) / 1000000, 1), COUNT(DISTINCT sales_order_id)
            FROM gold.fact_sales
        """) == [(Decimal("109.8"), 31465)]
        assert q("""
            SELECT ROUND(SUM(s.line_amount) / 1000000, 1) FROM gold.fact_sales AS s
            JOIN gold.dim_date AS d ON d.date_key = s.order_date_key WHERE d.month_start = '20250401'
        """) == [(Decimal("5.2"),)]
        # Without a volume floor, the top of the rejection ranking is a vendor with 153 units.
        assert q("""
            SELECT TOP 1 v.vendor_name, SUM(f.received_qty)
            FROM gold.fact_purchases AS f JOIN gold.dim_vendor AS v ON v.vendor_key = f.vendor_key
            GROUP BY v.vendor_name ORDER BY SUM(f.rejected_qty) * 1.0 / SUM(f.received_qty) DESC
        """) == [("International", Decimal("153"))]
        assert q("SELECT COUNT(*) FROM gold.fact_operations WHERE actual_cost <> planned_cost") == [(0,)]


def test_findings_in_readme_from_workbooks():
    with closing(load_workbook(EXCEL / "inventory-planning.xlsx", data_only=True)) as workbook:
        plan = workbook["Plan"]
        rows = list(plan[plan.tables["Plan"].ref])
        headers = [cell.value for cell in rows[0]]
        planned = [dict(zip(headers, (cell.value for cell in row))) for row in rows[1:]]
        classes = {abc: [p for p in planned if p["ABC class"] == abc] for abc in "ABC"}
        assert [len(classes[abc]) for abc in "ABC"] == [53, 64, 121]
        bottle = next(p for p in planned if p["Product name"] == "Water Bottle - 30 oz.")
        assert (bottle["Reorder point"], bottle["AdventureWorks reorder point"], bottle["Lead time days"]) == (732, 3, 45)
    with closing(load_workbook(EXCEL / "targets.xlsx", data_only=True)) as workbook:
        targets = workbook["Targets"]
        revenue_target_2024 = sum(row[1].value for row in targets.iter_rows(min_row=2, max_row=13))
        assert revenue_target_2024 == 34_750_000
    with closing(load_workbook(EXCEL / "demand-forecast.xlsx", data_only=True)) as workbook:
        summary = workbook["Summary"]
        assert round(summary["B2"].value * 100, 1) == 10.8
        assert round(summary["B3"].value * 100, 1) == 42.2
        assert round(summary["B4"].value * 100, 1) == -11.8

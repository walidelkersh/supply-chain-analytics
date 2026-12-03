from contextlib import closing
from math import ceil, sqrt
from pathlib import Path
from statistics import NormalDist, mean, stdev

from openpyxl import load_workbook
from openpyxl.worksheet.formula import DataTableFormula
import pytest

from pipeline.db import connect
from test_gold import PRODUCTS_2024


WORKBOOK = Path(__file__).resolve().parents[1] / "excel/inventory-planning.xlsx"


def test_inventory_planning_workbook():
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        assert workbook.sheetnames == [
            "Read me", "Inputs", "Summary", "What-if", "Plan", "Demand", "Products", "Checks",
        ]
        plan = workbook["Plan"]
        assert "Plan" in plan.tables
        rows = list(plan[plan.tables["Plan"].ref])
        assert all(workbook["Checks"].cell(row, 2).value is True for row in range(2, 10))
        assert workbook["Checks"]["A9"].value == "All checks pass"
        assert isinstance(PRODUCTS_2024, int), "Fill PRODUCTS_2024 in test_gold.py with the verified real-data product count"
        assert len(rows) - 1 == PRODUCTS_2024
        assert len({row[0].value for row in rows[1:]}) == PRODUCTS_2024
        assert [workbook["Inputs"].cell(row, 2).value for row in range(2, 7)] == [
            0.95, 0, 0.80, 0.95, 30.4,
        ]
    with closing(load_workbook(WORKBOOK)) as workbook:
        assert set(workbook.defined_names) == {
            "ServiceLevel", "LeadTimeChange", "ClassACutoff", "ClassBCutoff", "DaysPerMonth",
        }
        # The product key is the one value written at build time; every other Plan column is a formula.
        assert all(
            cell.data_type == "f"
            for row in workbook["Plan"].iter_rows(min_row=2)
            for cell in row[1:]
        )
        scenarios = workbook["What-if"]
        table_formula = scenarios["C4"].value
        assert isinstance(table_formula, DataTableFormula)
        assert table_formula.dt2D in (True, "1")  # openpyxl keeps the XML attribute text
        assert table_formula.r1.replace("$", "") == "B11"
        assert table_formula.r2.replace("$", "") == "B12"
        assert scenarios["B3"].value == "=Summary!$B$7"
        assert scenarios["B11"].value == "=ServiceLevel"
        assert scenarios["B12"].value == "=LeadTimeChange"


def test_inventory_planning_matches_sql(sql_server):
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        products = [tuple(row) for row in cursor.execute("""
            SELECT p.product_key, p.lead_time_days, p.standard_cost
            FROM gold.dim_product AS p
            WHERE EXISTS (
                SELECT 1 FROM gold.product_monthly_demand AS d WHERE d.product_key = p.product_key
            )
            ORDER BY p.product_key
        """)]
        monthly = [tuple(row) for row in cursor.execute("""
            SELECT product_key, month_start, units
            FROM gold.product_monthly_demand ORDER BY product_key, month_start
        """)]
    assert len(products) >= 2
    demand = {key: [] for key, _, _ in products}
    for key, _, units in monthly:
        demand[key].append(units)
    assert all(len(units) == 24 for units in demand.values())
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        inputs = workbook["Inputs"]
        service, lead_change, _, _, days = [inputs.cell(row, 2).value for row in range(2, 7)]
        plan = workbook["Plan"]
        rows = list(plan[plan.tables["Plan"].ref])
        headers = [cell.value for cell in rows[0]]
        planned = {
            row[0].value: dict(zip(headers, (cell.value for cell in row)))
            for row in rows[1:]
        }
        for key, base_lead, _ in (products[0], products[-1]):
            lead = max(1, base_lead + lead_change)
            safety = ceil(NormalDist().inv_cdf(service) * stdev(demand[key]) / sqrt(days) * sqrt(lead))
            reorder = ceil(mean(demand[key]) / days * lead + safety)
            assert planned[key]["Safety stock"] == safety
            assert planned[key]["Reorder point"] == reorder
        scenarios = workbook["What-if"]
        assert [scenarios.cell(3, column).value for column in range(3, 7)] == [0.90, 0.95, 0.98, 0.99]
        assert [scenarios.cell(row, 2).value for row in range(4, 9)] == [-5, 0, 5, 10, 15]
        for row, change in enumerate((-5, 0, 5, 10, 15), start=4):
            for column, probability in enumerate((0.90, 0.95, 0.98, 0.99), start=3):
                expected_value = sum(
                    ceil(NormalDist().inv_cdf(probability) * stdev(demand[key]) / sqrt(days)
                         * sqrt(max(1, base_lead + change))) * float(cost)
                    for key, base_lead, cost in products
                )
                assert scenarios.cell(row, column).value == pytest.approx(expected_value, abs=0.01, rel=0)

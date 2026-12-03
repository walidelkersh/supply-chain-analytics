from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from statistics import mean

from openpyxl import load_workbook
from openpyxl.worksheet.formula import ArrayFormula
import pytest

from pipeline.db import connect


WORKBOOK = Path(__file__).resolve().parents[1] / "excel/demand-forecast.xlsx"


def test_demand_forecast_workbook():
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        assert workbook.sheetnames == ["Read me", "Inputs", "Summary", "Forecast", "Monthly revenue", "Checks"]
        checks = workbook["Checks"]
        assert checks["A8"].value == "All checks pass"
        assert all(checks.cell(row, 2).value is True for row in range(2, 9))
        history = workbook["Monthly revenue"]
        assert "MonthlyRevenue" in history.tables
        assert len(history[history.tables["MonthlyRevenue"].ref]) - 1 == 35
        forecast = workbook["Forecast"]
        assert "Forecast" in forecast.tables
        rows = list(forecast[forecast.tables["Forecast"].ref])[1:]
        assert len(rows) == 35
        expected_months = [
            datetime(year, month, 1)
            for year, months in (
                (2022, range(6, 13)), (2023, range(1, 13)),
                (2024, range(1, 13)), (2025, range(1, 5)),
            )
            for month in months
        ]
        assert [row[0].value for row in rows] == expected_months
        assert [row[0].value for row in history.iter_rows(min_row=2)] == expected_months
        assert [row[2].value for row in rows] == ["Training"] * 31 + ["Holdout"] * 4
        assert all(cell.value in (None, "") for row in rows[:31] for cell in row[3:])
        for row in rows[31:]:
            assert all(isinstance(row[column].value, (int, float)) for column in (1, 3, 4, 5, 6, 7, 8))
            assert row[4].value <= row[3].value <= row[5].value
        assert [workbook["Inputs"].cell(row, 2).value for row in range(2, 6)] == [
            datetime(2025, 1, 1), datetime(2025, 4, 1), 12, 0.95,
        ]
    with closing(load_workbook(WORKBOOK)) as workbook:
        assert set(workbook.defined_names) == {"HoldoutStart", "HoldoutEnd", "Seasonality", "Confidence"}
        forecast = workbook["Forecast"]
        for row in rows[31:]:
            formula = forecast.cell(row[0].row, 4).value
            # Excel can save Formula2 as a one-cell array formula.
            if isinstance(formula, ArrayFormula):
                formula = formula.text
            assert isinstance(formula, str)
            assert "FORECAST.ETS(" in formula.upper()
            assert "FILTER(" in formula.upper()
            assert "Forecast[Month]<HoldoutStart" in formula


def test_demand_forecast_accuracy():
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        forecast = workbook["Forecast"]
        rows = list(forecast[forecast.tables["Forecast"].ref])[1:]
        actuals = {row[0].value: row[1].value for row in rows}
        holdout = [row for row in rows if row[2].value == "Holdout"]
        assert len(holdout) == 4
        errors, naive_errors = [], []
        for row in holdout:
            month, actual, _, predicted, _, _, naive, error, naive_error = [cell.value for cell in row]
            assert naive == actuals[month.replace(year=month.year - 1)]
            errors.append(abs(predicted - actual) / abs(actual))
            naive_errors.append(abs(naive - actual) / abs(actual))
            assert error == pytest.approx(errors[-1])
            assert naive_error == pytest.approx(naive_errors[-1])
        summary = workbook["Summary"]
        assert summary["B2"].value == pytest.approx(mean(errors))
        assert summary["B3"].value == pytest.approx(mean(naive_errors))
        bias = sum(row[3].value - row[1].value for row in holdout) / sum(row[1].value for row in holdout)
        assert summary["B4"].value == pytest.approx(bias)
        assert summary["B6"].value == (
            "ETS beats the seasonal naive forecast" if mean(errors) < mean(naive_errors)
            else "ETS does not beat the seasonal naive forecast"
        )


def test_demand_forecast_matches_sql(sql_server):
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        monthly = {
            month: float(revenue)
            for month, revenue in cursor.execute("""
                SELECT d.month_start, SUM(s.line_amount) AS revenue
                FROM gold.fact_sales AS s
                INNER JOIN gold.dim_date AS d ON s.order_date_key = d.date_key
                WHERE d.month_start >= '20250101' AND d.month_start <= '20250401'
                GROUP BY d.month_start
                ORDER BY d.month_start
            """)
        }
    assert set(monthly) == {date(2025, month, 1) for month in range(1, 5)}
    with closing(load_workbook(WORKBOOK, data_only=True)) as workbook:
        forecast = workbook["Forecast"]
        rows = list(forecast[forecast.tables["Forecast"].ref])[1:]
        holdout = [row for row in rows if row[2].value == "Holdout"]
        assert len(holdout) == 4
        for row in holdout:
            assert row[1].value == pytest.approx(monthly[row[0].value.date()], abs=0.01, rel=0)

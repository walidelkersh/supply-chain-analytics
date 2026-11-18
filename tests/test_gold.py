from contextlib import closing
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from pipeline import build, checks
from pipeline.build import run_layer
from pipeline.checks import run_checks
from pipeline.db import connect
from pipeline.load_raw import load_table
from test_load_raw import sql_server, test_database


EXPECTED_COUNTS = {
    "dim_customer": 3,
    "dim_date": 4,
    "dim_location": 2,
    "dim_product": 2,
    "dim_vendor": 2,
}
EXPECTED_CHECKS = {
    "dim_customer_natural_id": 0,
    "dim_customer_reconciles_raw": 0,
    "dim_date_gaps": 0,
    "dim_date_natural_id": 0,
    "dim_location_natural_id": 0,
    "dim_location_reconciles_raw": 0,
    "dim_product_category": 0,
    "dim_product_natural_id": 0,
    "dim_product_reconciles_raw": 0,
    "dim_vendor_natural_id": 0,
    "dim_vendor_reconciles_raw": 0,
}


@pytest.fixture
def raw_dimensions(test_database, tmp_path):
    empty_file = tmp_path / "empty.csv"
    empty_file.write_bytes(b"")
    with closing(connect(test_database)) as connection:
        for source in (
            "Product", "ProductSubcategory", "ProductCategory", "Customer",
            "SalesTerritory", "Vendor", "Location", "SalesOrderHeader",
            "PurchaseOrderHeader", "PurchaseOrderDetail", "WorkOrder",
            "WorkOrderRouting", "TransactionHistory",
        ):
            assert load_table(connection, source, empty_file) == 0
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute("""
                INSERT INTO raw.product (
                    product_id, name, product_number, make_flag, finished_goods_flag,
                    color, safety_stock_level, reorder_point, standard_cost, list_price,
                    days_to_manufacture, product_line, class, product_subcategory_id,
                    sell_start_date, sell_end_date
                ) VALUES
                    ('10', 'Road Bike', 'BK-10', '1', '1', 'Red', '100', '75',
                     '22.5000', '40.0000', '2', 'R', 'H', '1',
                     '2024-06-07 00:00:00.000', '2024-06-10 00:00:00.000'),
                    ('2', 'Component', 'PC-2', '0', '0', NULL, '10', '5',
                     '.0000', '.0000', '0', NULL, NULL, NULL,
                     '2020-01-01 00:00:00.000', NULL);
                INSERT INTO raw.product_subcategory (product_subcategory_id, product_category_id, name)
                    VALUES ('1', '1', 'Road Bikes');
                INSERT INTO raw.product_category (product_category_id, name)
                    VALUES ('1', 'Bikes');
                INSERT INTO raw.customer (customer_id, person_id, store_id, territory_id, account_number)
                    VALUES ('10', NULL, '50', '1', 'ACCT10'),
                           ('2', '2', NULL, NULL, 'ACCT2'),
                           ('20', '20', NULL, '999', 'ACCT20');
                INSERT INTO raw.sales_territory (territory_id, name, country_region_code, [group])
                    VALUES ('1', 'North', 'US', 'North America');
                INSERT INTO raw.vendor (
                    business_entity_id, account_number, name, credit_rating,
                    preferred_vendor_status, active_flag
                ) VALUES ('10', 'VEND10', 'Parts Supply', '1', '1', '1'),
                         ('2', 'VEND2', 'Outside Works', '5', '0', '0');
                INSERT INTO raw.location (location_id, name, cost_rate, availability)
                    VALUES ('10', 'Assembly', '22.5000', '80.0000'),
                           ('1', 'Storage', '.0000', '.0000');
                INSERT INTO raw.sales_order_header (order_date, due_date, ship_date)
                    VALUES ('2024-06-07 00:00:00.000', '2024-06-09 00:00:00.000', NULL);
                INSERT INTO raw.purchase_order_header (order_date, ship_date)
                    VALUES ('2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000');
                INSERT INTO raw.purchase_order_detail (due_date)
                    VALUES ('2024-06-10 00:00:00.000');
                INSERT INTO raw.work_order (start_date, end_date, due_date)
                    VALUES ('2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000', '2024-06-09 00:00:00.000');
                INSERT INTO raw.work_order_routing (
                    scheduled_start_date, scheduled_end_date, actual_start_date, actual_end_date
                ) VALUES ('2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000',
                          '2024-06-08 00:00:00.000', '2024-06-10 00:00:00.000');
                INSERT INTO raw.transaction_history (transaction_date)
                    VALUES ('2024-06-08 00:00:00.000');
            """)
    return test_database


def test_full_dimension_rows_and_rebuild(raw_dimensions, monkeypatch):
    expected = {
        "dim_customer": [
            (1, 2, "ACCT2", "Individual", "Unknown", "Unknown", "Unknown"),
            (2, 10, "ACCT10", "Store", "North", "US", "North America"),
            (3, 20, "ACCT20", "Individual", "Unknown", "Unknown", "Unknown"),
        ],
        "dim_date": [
            (20240607, date(2024, 6, 7), 2024, 2, 6, "June", 5, "Friday", False),
            (20240608, date(2024, 6, 8), 2024, 2, 6, "June", 6, "Saturday", True),
            (20240609, date(2024, 6, 9), 2024, 2, 6, "June", 7, "Sunday", True),
            (20240610, date(2024, 6, 10), 2024, 2, 6, "June", 1, "Monday", False),
        ],
        "dim_location": [
            (1, 1, "Storage", Decimal("0.0000"), Decimal("0.0000"), False),
            (2, 10, "Assembly", Decimal("22.5000"), Decimal("80.0000"), True),
        ],
        "dim_product": [
            (1, 2, "PC-2", "Component", "Parts", "Parts", False, False, None,
             Decimal("0.0000"), Decimal("0.0000"), 10, 5, 0, None, None,
             date(2020, 1, 1), None),
            (2, 10, "BK-10", "Road Bike", "Road Bikes", "Bikes", True, True, "Red",
             Decimal("22.5000"), Decimal("40.0000"), 100, 75, 2, "R", "H",
             date(2024, 6, 7), date(2024, 6, 10)),
        ],
        "dim_vendor": [
            (1, 2, "VEND2", "Outside Works", 5, False, False),
            (2, 10, "VEND10", "Parts Supply", 1, True, True),
        ],
    }
    for first_weekday in (1, 7):
        def french_connection(database):
            connection = connect(database)
            with closing(connection.cursor()) as cursor:
                cursor.execute(f"SET LANGUAGE French; SET DATEFIRST {first_weekday}")
            return connection

        monkeypatch.setattr(build, "connect", french_connection)
        assert run_layer("gold", raw_dimensions) == EXPECTED_COUNTS
        with closing(connect(raw_dimensions)) as connection, closing(connection.cursor()) as cursor:
            for table, rows in expected.items():
                assert [tuple(row) for row in cursor.execute(
                    f"SELECT * FROM gold.[{table}] ORDER BY 1"
                )] == rows
        assert run_checks("gold", raw_dimensions) == EXPECTED_CHECKS


@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("sales_order_header", "order_date"),
        ("sales_order_header", "due_date"),
        ("sales_order_header", "ship_date"),
        ("purchase_order_header", "order_date"),
        ("purchase_order_header", "ship_date"),
        ("purchase_order_detail", "due_date"),
        ("work_order", "start_date"),
        ("work_order", "end_date"),
        ("work_order", "due_date"),
        ("work_order_routing", "scheduled_start_date"),
        ("work_order_routing", "scheduled_end_date"),
        ("work_order_routing", "actual_start_date"),
        ("work_order_routing", "actual_end_date"),
        ("transaction_history", "transaction_date"),
    ],
)
def test_each_fact_date_can_extend_the_calendar(raw_dimensions, table, column):
    with closing(connect(raw_dimensions)) as connection:
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute(f"UPDATE raw.[{table}] SET [{column}] = '2024-02-28 00:00:00.000'")
    assert run_layer("gold", raw_dimensions)["dim_date"] == 104
    with closing(connect(raw_dimensions)) as connection, closing(connection.cursor()) as cursor:
        assert tuple(cursor.execute(
            "SELECT MIN([date]), MAX([date]) FROM gold.dim_date"
        ).fetchone()) == (date(2024, 2, 28), date(2024, 6, 10))
        assert tuple(cursor.execute(
            "SELECT * FROM gold.dim_date WHERE date_key = 20240229"
        ).fetchone()) == (20240229, date(2024, 2, 29), 2024, 1, 2, "February", 4, "Thursday", False)


@pytest.mark.parametrize(
    ("check", "fault"),
    [
        ("dim_customer_natural_id", "UPDATE gold.dim_customer SET customer_id = 2 WHERE customer_id = 10"),
        ("dim_date_natural_id", "UPDATE gold.dim_date SET [date] = '20240607' WHERE date_key = 20240608"),
        ("dim_location_natural_id", "UPDATE gold.dim_location SET location_id = 1 WHERE location_id = 10"),
        ("dim_product_natural_id", "UPDATE gold.dim_product SET product_id = 2 WHERE product_id = 10"),
        ("dim_vendor_natural_id", "UPDATE gold.dim_vendor SET vendor_id = 2 WHERE vendor_id = 10"),
        ("dim_date_gaps", "DELETE FROM gold.dim_date WHERE date_key = 20240608"),
        ("dim_product_category", "UPDATE gold.dim_product SET category = N'Parts' WHERE product_id = 10"),
        ("dim_customer_reconciles_raw", "UPDATE gold.dim_customer SET customer_id = 999 WHERE customer_id = 10"),
        ("dim_product_reconciles_raw", "UPDATE gold.dim_product SET product_id = 999 WHERE product_id = 10"),
        ("dim_vendor_reconciles_raw", "UPDATE gold.dim_vendor SET vendor_id = 999 WHERE vendor_id = 10"),
        ("dim_location_reconciles_raw", "UPDATE gold.dim_location SET location_id = 999 WHERE location_id = 10"),
    ],
)
def test_each_check_catches_a_fault(raw_dimensions, check, fault):
    assert run_layer("gold", raw_dimensions) == EXPECTED_COUNTS
    assert run_checks("gold", raw_dimensions) == EXPECTED_CHECKS
    with closing(connect(raw_dimensions)) as connection:
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute(fault)
            violations = cursor.execute(
                (build.SQL_DIR / "checks" / "gold" / f"{check}.sql").read_text(encoding="utf-8")
            ).fetchall()
            assert len(violations) > 0
    with pytest.raises(ValueError, match=check):
        run_checks("gold", raw_dimensions)


def test_run_layer_orders_batches_and_rolls_back_on_error(tmp_path, monkeypatch):
    layer = tmp_path / "gold"
    layer.mkdir()
    (layer / "second.sql").write_text("SECOND;\nSTATEMENT;", encoding="utf-8")
    (layer / "first.sql").write_text("FIRST;\nSTATEMENT;", encoding="utf-8")
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.execute.return_value = cursor
    cursor.fetchone.side_effect = [(2,), (3,)]
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(build, "SQL_DIR", tmp_path)
    monkeypatch.setattr(build, "connect", Mock(return_value=connection))
    assert run_layer("gold", "throwaway") == {"first": 2, "second": 3}
    assert [call.args[0] for call in cursor.execute.call_args_list] == [
        "IF SCHEMA_ID(N'gold') IS NULL EXEC(N'CREATE SCHEMA [gold]')",
        "FIRST;\nSTATEMENT;",
        "SELECT COUNT_BIG(*) FROM [gold].[first]",
        "SECOND;\nSTATEMENT;",
        "SELECT COUNT_BIG(*) FROM [gold].[second]",
    ]
    connection.__exit__.assert_called_once_with(None, None, None)
    connection.__exit__.reset_mock()
    cursor.execute.side_effect = RuntimeError("SQL failed")
    with pytest.raises(RuntimeError, match="SQL failed"):
        run_layer("gold", "throwaway")
    assert connection.__exit__.call_args.args[0] is RuntimeError
    assert connection.close.call_count == 2


def test_checks_report_every_failure(tmp_path, monkeypatch):
    directory = tmp_path / "checks" / "gold"
    directory.mkdir(parents=True)
    (directory / "missing_customer.sql").write_text("SELECT 1", encoding="utf-8")
    (directory / "missing_product.sql").write_text("SELECT 2", encoding="utf-8")
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.execute.side_effect = [iter([(1,)]), iter([(2,), (3,)])]
    monkeypatch.setattr(checks, "SQL_DIR", tmp_path)
    monkeypatch.setattr(checks, "connect", Mock(return_value=connection))
    with pytest.raises(ValueError) as failure:
        run_checks("gold", "throwaway")
    assert str(failure.value) == "Failing checks: missing_customer: 1, missing_product: 2"
    connection.close.assert_called_once()


@pytest.mark.parametrize("runner", [run_layer, run_checks])
def test_invalid_or_missing_layer_does_not_connect(runner, tmp_path, monkeypatch):
    connection = Mock()
    monkeypatch.setattr(build, "SQL_DIR", tmp_path)
    monkeypatch.setattr(checks, "SQL_DIR", tmp_path)
    monkeypatch.setattr(build, "connect", connection)
    monkeypatch.setattr(checks, "connect", connection)
    with pytest.raises(ValueError, match="Invalid layer"):
        runner("../gold")
    with pytest.raises(ValueError, match="No SQL files"):
        runner("missing")
    connection.assert_not_called()


def test_real_gold_dimensions(sql_server):
    expected = {
        "dim_customer": 19820,
        "dim_date": 1286,
        "dim_location": 14,
        "dim_product": 504,
        "dim_vendor": 104,
    }
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        existing = {row[0] for row in cursor.execute(
            "SELECT name FROM sys.tables WHERE schema_id = SCHEMA_ID(N'gold')"
        )}
        if not expected.keys() <= existing:
            pytest.skip("The default database does not contain all expected gold tables")
        counts = {
            table: cursor.execute(f"SELECT COUNT_BIG(*) FROM gold.[{table}]").fetchone()[0]
            for table in expected
        }
        assert counts == expected
        # 261 days in 2022 + 365 in 2023 + 366 in 2024 + 294 in 2025, inclusive.
        assert tuple(cursor.execute(
            "SELECT MIN([date]), MAX([date]) FROM gold.dim_date"
        ).fetchone()) == (date(2022, 4, 15), date(2025, 10, 21))
        assert cursor.execute(
            "SELECT COUNT_BIG(*) FROM gold.dim_product WHERE category = N'Parts'"
        ).fetchone()[0] == 209
        assert cursor.execute(
            "SELECT COUNT_BIG(*) FROM gold.dim_location WHERE cost_rate > 0 AND is_work_center = 1"
        ).fetchone()[0] == 7
        assert [row[0] for row in cursor.execute(
            "SELECT location_id FROM gold.dim_location WHERE is_work_center = 1 ORDER BY location_id"
        )] == [10, 20, 30, 40, 45, 50, 60]
    assert run_checks("gold") == EXPECTED_CHECKS

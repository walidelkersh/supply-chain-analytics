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


PRODUCTS_2024 = 238

EXPECTED_COUNTS = {
    "dim_customer": 3,
    "dim_date": 4,
    "dim_location": 2,
    "dim_product": 2,
    "dim_vendor": 2,
    "fact_inventory_transactions": 3,
    "fact_operations": 3,
    "fact_purchases": 3,
    "fact_sales": 3,
    "fact_work_orders": 3,
    "product_monthly_demand": 48,
}
EXPECTED_CHECKS = {
    "dim_customer_natural_id": 0,
    "dim_customer_reconciles_raw": 0,
    "dim_date_gaps": 0,
    "dim_date_natural_id": 0,
    "dim_location_natural_id": 0,
    "dim_location_reconciles_raw": 0,
    "dim_product_category": 0,
    "dim_product_lead_time": 0,
    "dim_product_natural_id": 0,
    "dim_product_reconciles_raw": 0,
    "dim_vendor_natural_id": 0,
    "dim_vendor_reconciles_raw": 0,
    "fact_inventory_transactions_dimension_keys": 0,
    "fact_inventory_transactions_grain": 0,
    "fact_inventory_transactions_row_count": 0,
    "fact_operations_dimension_keys": 0,
    "fact_operations_grain": 0,
    "fact_operations_row_count": 0,
    "fact_purchases_dimension_keys": 0,
    "fact_purchases_grain": 0,
    "fact_purchases_line_amount": 0,
    "fact_purchases_rejected_qty": 0,
    "fact_purchases_row_count": 0,
    "fact_sales_dimension_keys": 0,
    "fact_sales_grain": 0,
    "fact_sales_line_amount": 0,
    "fact_sales_row_count": 0,
    "fact_work_orders_dimension_keys": 0,
    "fact_work_orders_grain": 0,
    "fact_work_orders_row_count": 0,
    "fact_work_orders_scrapped_qty": 0,
    "product_monthly_demand_grain": 0,
    "product_monthly_demand_months": 0,
    "product_monthly_demand_reconciles_sales": 0,
}


@pytest.fixture
def raw_dimensions(test_database, tmp_path):
    empty_file = tmp_path / "empty.csv"
    empty_file.write_bytes(b"")
    with closing(connect(test_database)) as connection:
        for source in (
            "Product", "ProductVendor", "ProductSubcategory", "ProductCategory", "Customer",
            "SalesTerritory", "Vendor", "Location", "SalesOrderHeader", "SalesOrderDetail",
            "PurchaseOrderHeader", "PurchaseOrderDetail", "WorkOrder",
            "WorkOrderRouting", "TransactionHistory", "ScrapReason",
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
                INSERT INTO raw.product_vendor (product_id, business_entity_id, average_lead_time)
                    VALUES ('2', '2', '60'), ('2', '10', '10'), ('10', '10', '1');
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
                INSERT INTO raw.sales_order_header (
                    sales_order_id, customer_id, online_order_flag, order_date, due_date, ship_date
                ) VALUES
                    ('100', '10', '1', '2024-06-07 00:00:00.000',
                     '2024-06-09 00:00:00.000', '2024-06-09 00:00:00.000'),
                    ('200', '2', '0', '2024-06-08 00:00:00.000',
                     '2024-06-09 00:00:00.000', '2024-06-10 00:00:00.000');
                INSERT INTO raw.sales_order_detail (
                    sales_order_id, sales_order_detail_id, product_id, order_qty,
                    unit_price, unit_price_discount, line_total
                ) VALUES ('100', '1', '10', '2', '12.5000', '.1000', '22.5000'),
                         ('100', '2', '2', '3', '1.2345', '.0000', '3.7035'),
                         ('200', '1', '10', '1', '40.0000', '.0000', '40.0000');
                INSERT INTO raw.purchase_order_header (
                    purchase_order_id, vendor_id, order_date, ship_date
                ) VALUES
                    ('300', '10', '2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000'),
                    ('400', '2', '2024-06-07 00:00:00.000', '2024-06-08 00:00:00.000');
                INSERT INTO raw.purchase_order_detail (
                    purchase_order_id, purchase_order_detail_id, due_date, product_id,
                    order_qty, unit_price, line_total, received_qty, rejected_qty, stocked_qty
                ) VALUES
                    ('300', '1', '2024-06-10 00:00:00.000', '2',
                     '10', '1.2500', '12.5000', '9.50', '.50', '9.00'),
                    ('300', '2', '2024-06-09 00:00:00.000', '10',
                     '2', '22.5000', '45.0000', '2.00', '.00', '2.00'),
                    ('400', '1', '2024-06-09 00:00:00.000', '2',
                     '4', '1.2345', '4.9380', '4.00', '.00', '4.00');
                INSERT INTO raw.scrap_reason (scrap_reason_id, name) VALUES ('7', 'Warped');
                INSERT INTO raw.work_order (
                    work_order_id, product_id, start_date, end_date, due_date,
                    order_qty, stocked_qty, scrapped_qty, scrap_reason_id
                ) VALUES
                    ('500', '10', '2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000',
                     '2024-06-09 00:00:00.000', '10', '9', '1', '7'),
                    ('600', '2', '2024-06-08 00:00:00.000', '2024-06-10 00:00:00.000',
                     '2024-06-09 00:00:00.000', '5', '5', '0', NULL),
                    ('700', '10', '2024-06-07 00:00:00.000', '2024-06-08 00:00:00.000',
                     '2024-06-09 00:00:00.000', '3', '3', '0', NULL);
                INSERT INTO raw.work_order_routing (
                    work_order_id, product_id, operation_sequence, location_id,
                    scheduled_start_date, scheduled_end_date, actual_start_date, actual_end_date,
                    actual_resource_hrs, planned_cost, actual_cost
                ) VALUES
                    ('500', '10', '1', '10', '2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000',
                     '2024-06-08 00:00:00.000', '2024-06-10 00:00:00.000', '1.25', '20.0000', '25.0000'),
                    ('500', '10', '2', '1', '2024-06-09 00:00:00.000', '2024-06-10 00:00:00.000',
                     '2024-06-09 00:00:00.000', '2024-06-09 00:00:00.000', '.50', '5.0000', '4.0000'),
                    ('500', '2', '1', '1', '2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000',
                     '2024-06-08 00:00:00.000', '2024-06-09 00:00:00.000', '.75', '6.0000', '6.0000');
                INSERT INTO raw.transaction_history (
                    transaction_id, transaction_date, product_id, transaction_type,
                    reference_order_id, reference_order_line_id, quantity, actual_cost
                ) VALUES
                    ('900', '2024-06-08 00:00:00.000', '10', 'W', '500', '0', '9', '22.5000'),
                    ('901', '2024-06-09 00:00:00.000', '10', 'S', '100', '1', '2', '12.5000'),
                    ('902', '2024-06-10 00:00:00.000', '2', 'P', '300', '1', '10', '1.2500');
            """)
    return test_database


def test_full_gold_rows_and_rebuild(raw_dimensions, monkeypatch):
    expected = {
        "dim_customer": [
            (1, 2, "ACCT2", "Individual", "Unknown", "Unknown", "Unknown"),
            (2, 10, "ACCT10", "Store", "North", "US", "North America"),
            (3, 20, "ACCT20", "Individual", "Unknown", "Unknown", "Unknown"),
        ],
        "dim_date": [
            (20240607, date(2024, 6, 7), 2024, 2, 6, "June", date(2024, 6, 1), 5, "Friday", False),
            (20240608, date(2024, 6, 8), 2024, 2, 6, "June", date(2024, 6, 1), 6, "Saturday", True),
            (20240609, date(2024, 6, 9), 2024, 2, 6, "June", date(2024, 6, 1), 7, "Sunday", True),
            (20240610, date(2024, 6, 10), 2024, 2, 6, "June", date(2024, 6, 1), 1, "Monday", False),
        ],
        "dim_location": [
            (1, 1, "Storage", Decimal("0.0000"), Decimal("0.0000"), False),
            (2, 10, "Assembly", Decimal("22.5000"), Decimal("80.0000"), True),
        ],
        "dim_product": [
            (1, 2, "PC-2", "Component", "Parts", "Parts", False, False, None,
             Decimal("0.0000"), Decimal("0.0000"), 10, 5, 0, 10, None, None,
             date(2020, 1, 1), None),
            (2, 10, "BK-10", "Road Bike", "Road Bikes", "Bikes", True, True, "Red",
             Decimal("22.5000"), Decimal("40.0000"), 100, 75, 2, 2, "R", "H",
             date(2024, 6, 7), date(2024, 6, 10)),
        ],
        "dim_vendor": [
            (1, 2, "VEND2", "Outside Works", 5, False, False),
            (2, 10, "VEND10", "Parts Supply", 1, True, True),
        ],
        "fact_sales": [
            (100, 1, 20240607, 20240609, 20240609, 2, 2, True, 2,
             Decimal("12.5000"), Decimal("0.1000"), Decimal("22.5000"), 2, True),
            (100, 2, 20240607, 20240609, 20240609, 1, 2, True, 3,
             Decimal("1.2345"), Decimal("0.0000"), Decimal("3.7035"), 2, True),
            (200, 1, 20240608, 20240609, 20240610, 2, 1, False, 1,
             Decimal("40.0000"), Decimal("0.0000"), Decimal("40.0000"), 2, False),
        ],
        "fact_purchases": [
            (300, 1, 20240608, 20240610, 20240609, 2, 1, 10,
             Decimal("1.2500"), Decimal("12.5000"), Decimal("9.5000"), Decimal("0.5000"), Decimal("9.0000")),
            (300, 2, 20240608, 20240609, 20240609, 2, 2, 2,
             Decimal("22.5000"), Decimal("45.0000"), Decimal("2.0000"), Decimal("0.0000"), Decimal("2.0000")),
            (400, 1, 20240607, 20240609, 20240608, 1, 1, 4,
             Decimal("1.2345"), Decimal("4.9380"), Decimal("4.0000"), Decimal("0.0000"), Decimal("4.0000")),
        ],
        "fact_work_orders": [
            (500, 2, 20240608, 20240609, 20240609, 10, 9, 1, "Warped", 0, True),
            (600, 1, 20240608, 20240610, 20240609, 5, 5, 0, None, 1, False),
            (700, 2, 20240607, 20240608, 20240609, 3, 3, 0, None, -1, True),
        ],
        "fact_operations": [
            (500, 1, 1, 1, 20240608, 20240609, 20240608, 20240609,
             Decimal("0.7500"), Decimal("6.0000"), Decimal("6.0000"), 0),
            (500, 1, 2, 2, 20240608, 20240609, 20240608, 20240610,
             Decimal("1.2500"), Decimal("20.0000"), Decimal("25.0000"), 1),
            (500, 2, 2, 1, 20240609, 20240610, 20240609, 20240609,
             Decimal("0.5000"), Decimal("5.0000"), Decimal("4.0000"), -1),
        ],
        "fact_inventory_transactions": [
            (900, 20240608, 2, "Work order", 500, 0, 9, Decimal("22.5000")),
            (901, 20240609, 2, "Sales order", 100, 1, 2, Decimal("12.5000")),
            (902, 20240610, 1, "Purchase order", 300, 1, 10, Decimal("1.2500")),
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
            cursor.execute("SELECT TOP (0) * FROM gold.dim_product")
            assert [column[0] for column in cursor.description] == [
                "product_key", "product_id", "product_number", "product_name", "subcategory",
                "category", "is_made_in_house", "is_finished_good", "color", "standard_cost",
                "list_price", "safety_stock_level", "reorder_point", "days_to_manufacture",
                "lead_time_days", "product_line", "class", "sell_start_date", "sell_end_date",
            ]
            cursor.execute("SELECT TOP (0) * FROM gold.dim_date")
            assert [column[0] for column in cursor.description] == [
                "date_key", "date", "year", "quarter", "month", "month_name",
                "month_start", "day_of_week", "day_name", "is_weekend",
            ]
            for table, rows in expected.items():
                assert [tuple(row) for row in cursor.execute(
                    f"SELECT * FROM gold.[{table}] ORDER BY 1, 2, 3"
                )] == rows
            assert [tuple(row) for row in cursor.execute("""
                SELECT product_key, month_start, units, revenue
                FROM gold.product_monthly_demand WHERE units <> 0 ORDER BY product_key
            """)] == [
                (1, date(2024, 6, 1), 3, Decimal("3.7035")),
                (2, date(2024, 6, 1), 3, Decimal("62.5000")),
            ]
        assert run_checks("gold", raw_dimensions) == EXPECTED_CHECKS


def test_monthly_demand_rows_and_sales_window(raw_dimensions):
    with closing(connect(raw_dimensions)) as connection:
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute("""
                UPDATE raw.sales_order_header SET order_date = '2023-01-15 00:00:00.000'
                WHERE sales_order_id = '200';
                UPDATE raw.sales_order_detail SET sales_order_id = '200' WHERE product_id = '2';
                INSERT INTO raw.sales_order_header (
                    sales_order_id, customer_id, online_order_flag, order_date, due_date, ship_date
                ) VALUES
                    ('99', '10', '1', '2022-12-31 00:00:00.000',
                     '2023-01-01 00:00:00.000', '2023-01-01 00:00:00.000'),
                    ('301', '10', '1', '2025-01-01 00:00:00.000',
                     '2025-01-02 00:00:00.000', '2025-01-02 00:00:00.000');
                INSERT INTO raw.sales_order_detail (
                    sales_order_id, sales_order_detail_id, product_id, order_qty,
                    unit_price, unit_price_discount, line_total
                ) VALUES ('99', '1', '10', '10', '40.0000', '.0000', '400.0000'),
                         ('301', '1', '10', '20', '40.0000', '.0000', '800.0000');
            """)
    assert run_layer("gold", raw_dimensions)["product_monthly_demand"] == 24
    with closing(connect(raw_dimensions)) as connection, closing(connection.cursor()) as cursor:
        assert [tuple(row) for row in cursor.execute("""
            SELECT product_key, month_start, units, revenue
            FROM gold.product_monthly_demand ORDER BY product_key, month_start
        """)] == [
            (2, date(2023, 1, 1), 1, Decimal("40.0000")),
            (2, date(2023, 2, 1), 0, Decimal("0.0000")),
            (2, date(2023, 3, 1), 0, Decimal("0.0000")),
            (2, date(2023, 4, 1), 0, Decimal("0.0000")),
            (2, date(2023, 5, 1), 0, Decimal("0.0000")),
            (2, date(2023, 6, 1), 0, Decimal("0.0000")),
            (2, date(2023, 7, 1), 0, Decimal("0.0000")),
            (2, date(2023, 8, 1), 0, Decimal("0.0000")),
            (2, date(2023, 9, 1), 0, Decimal("0.0000")),
            (2, date(2023, 10, 1), 0, Decimal("0.0000")),
            (2, date(2023, 11, 1), 0, Decimal("0.0000")),
            (2, date(2023, 12, 1), 0, Decimal("0.0000")),
            (2, date(2024, 1, 1), 0, Decimal("0.0000")),
            (2, date(2024, 2, 1), 0, Decimal("0.0000")),
            (2, date(2024, 3, 1), 0, Decimal("0.0000")),
            (2, date(2024, 4, 1), 0, Decimal("0.0000")),
            (2, date(2024, 5, 1), 0, Decimal("0.0000")),
            (2, date(2024, 6, 1), 2, Decimal("22.5000")),
            (2, date(2024, 7, 1), 0, Decimal("0.0000")),
            (2, date(2024, 8, 1), 0, Decimal("0.0000")),
            (2, date(2024, 9, 1), 0, Decimal("0.0000")),
            (2, date(2024, 10, 1), 0, Decimal("0.0000")),
            (2, date(2024, 11, 1), 0, Decimal("0.0000")),
            (2, date(2024, 12, 1), 0, Decimal("0.0000")),
        ]
    assert run_checks("gold", raw_dimensions) == EXPECTED_CHECKS


@pytest.mark.parametrize("sold", [True, False])
def test_bought_in_product_without_vendor(raw_dimensions, sold):
    with closing(connect(raw_dimensions)) as connection:
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute("DELETE FROM raw.product_vendor WHERE product_id = '2'")
            if not sold:
                cursor.execute("DELETE FROM raw.sales_order_detail WHERE product_id = '2'")
    run_layer("gold", raw_dimensions)
    with closing(connect(raw_dimensions)) as connection, closing(connection.cursor()) as cursor:
        assert cursor.execute(
            "SELECT lead_time_days FROM gold.dim_product WHERE product_id = 2"
        ).fetchone()[0] is None
        assert [tuple(row) for row in cursor.execute(
            (build.SQL_DIR / "checks" / "gold" / "dim_product_lead_time.sql").read_text(encoding="utf-8")
        )] == ([(2,)] if sold else [])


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
        ).fetchone()) == (20240229, date(2024, 2, 29), 2024, 1, 2, "February", date(2024, 2, 1), 4, "Thursday", False)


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
        ("dim_product_lead_time", "UPDATE gold.dim_product SET lead_time_days = NULL WHERE product_id = 10"),
        ("dim_customer_reconciles_raw", "UPDATE gold.dim_customer SET customer_id = 999 WHERE customer_id = 10"),
        ("dim_product_reconciles_raw", "UPDATE gold.dim_product SET product_id = 999 WHERE product_id = 10"),
        ("dim_vendor_reconciles_raw", "UPDATE gold.dim_vendor SET vendor_id = 999 WHERE vendor_id = 10"),
        ("dim_location_reconciles_raw", "UPDATE gold.dim_location SET location_id = 999 WHERE location_id = 10"),
        ("fact_inventory_transactions_grain", """
            ALTER TABLE gold.fact_inventory_transactions DROP CONSTRAINT PK_fact_inventory_transactions;
            INSERT INTO gold.fact_inventory_transactions SELECT * FROM gold.fact_inventory_transactions WHERE transaction_id = 900;
        """),
        ("fact_operations_grain", """
            ALTER TABLE gold.fact_operations DROP CONSTRAINT PK_fact_operations;
            INSERT INTO gold.fact_operations SELECT * FROM gold.fact_operations WHERE product_key = 1;
        """),
        ("fact_purchases_grain", """
            ALTER TABLE gold.fact_purchases DROP CONSTRAINT PK_fact_purchases;
            INSERT INTO gold.fact_purchases SELECT * FROM gold.fact_purchases WHERE purchase_order_id = 400;
        """),
        ("fact_sales_grain", """
            ALTER TABLE gold.fact_sales DROP CONSTRAINT PK_fact_sales;
            INSERT INTO gold.fact_sales SELECT * FROM gold.fact_sales WHERE sales_order_id = 200;
        """),
        ("fact_work_orders_grain", """
            ALTER TABLE gold.fact_work_orders DROP CONSTRAINT PK_fact_work_orders;
            INSERT INTO gold.fact_work_orders SELECT * FROM gold.fact_work_orders WHERE work_order_id = 500;
        """),
        ("fact_inventory_transactions_row_count", "DELETE FROM gold.fact_inventory_transactions WHERE transaction_id = 900"),
        ("fact_operations_row_count", "DELETE FROM gold.fact_operations WHERE product_key = 1"),
        ("fact_purchases_row_count", "DELETE FROM gold.fact_purchases WHERE purchase_order_id = 400"),
        ("fact_sales_row_count", "DELETE FROM gold.fact_sales WHERE sales_order_id = 200"),
        ("fact_work_orders_row_count", "DELETE FROM gold.fact_work_orders WHERE work_order_id = 500"),
        ("fact_purchases_line_amount", "UPDATE gold.fact_purchases SET line_amount = line_amount + 1 WHERE purchase_order_id = 400"),
        ("fact_sales_line_amount", "UPDATE gold.fact_sales SET line_amount = line_amount + 1 WHERE sales_order_id = 200"),
        ("fact_purchases_rejected_qty", "UPDATE gold.fact_purchases SET rejected_qty = received_qty + 1 WHERE purchase_order_id = 400"),
        ("fact_work_orders_scrapped_qty", "UPDATE gold.fact_work_orders SET scrapped_qty = order_qty + 1 WHERE work_order_id = 500"),
        ("product_monthly_demand_grain", """
            ALTER TABLE gold.product_monthly_demand DROP CONSTRAINT PK_product_monthly_demand;
            INSERT INTO gold.product_monthly_demand SELECT * FROM gold.product_monthly_demand
            WHERE product_key = 1 AND month_start = '20230101';
        """),
        ("product_monthly_demand_months", "DELETE FROM gold.product_monthly_demand WHERE product_key = 1 AND month_start = '20230101'"),
        ("product_monthly_demand_months", "DELETE FROM gold.product_monthly_demand WHERE product_key = 1"),
        ("product_monthly_demand_months", "UPDATE gold.product_monthly_demand SET month_start = '20230102' WHERE month_start = '20230101'"),
        ("product_monthly_demand_reconciles_sales", "UPDATE gold.product_monthly_demand SET units = units + 1 WHERE product_key = 1 AND month_start = '20240601'"),
        ("product_monthly_demand_reconciles_sales", "UPDATE gold.product_monthly_demand SET revenue = revenue + 1 WHERE product_key = 1 AND month_start = '20240601'"),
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


@pytest.mark.parametrize(
    ("table", "columns"),
    [
        ("fact_inventory_transactions", ("transaction_date_key", "product_key")),
        ("fact_operations", (
            "product_key", "location_key", "scheduled_start_date_key", "scheduled_end_date_key",
            "actual_start_date_key", "actual_end_date_key",
        )),
        ("fact_purchases", ("order_date_key", "due_date_key", "ship_date_key", "vendor_key", "product_key")),
        ("fact_sales", ("order_date_key", "due_date_key", "ship_date_key", "product_key", "customer_key")),
        ("fact_work_orders", ("product_key", "start_date_key", "end_date_key", "due_date_key")),
    ],
)
def test_each_fact_dimension_check_catches_missing_and_null_keys(raw_dimensions, table, columns):
    assert run_layer("gold", raw_dimensions) == EXPECTED_COUNTS
    assert run_checks("gold", raw_dimensions) == EXPECTED_CHECKS
    check = (build.SQL_DIR / "checks" / "gold" / f"{table}_dimension_keys.sql").read_text(encoding="utf-8")
    with closing(connect(raw_dimensions)) as connection, closing(connection.cursor()) as cursor:
        for column in columns:
            for key in (999, None):
                # The operations product key is also part of the primary key.
                if table == "fact_operations" and column == "product_key":
                    cursor.execute("ALTER TABLE gold.fact_operations DROP CONSTRAINT PK_fact_operations")
                    cursor.execute("ALTER TABLE gold.fact_operations ALTER COLUMN product_key INT NULL")
                cursor.execute(f"UPDATE gold.[{table}] SET [{column}] = ?", key)
                assert len(cursor.execute(check).fetchall()) == EXPECTED_COUNTS[table]
                connection.rollback()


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


def test_real_gold(sql_server):
    assert isinstance(PRODUCTS_2024, int), "Fill PRODUCTS_2024 with the verified real-data product count"
    expected = {
        "dim_customer": 19820,
        "dim_date": 1286,
        "dim_location": 14,
        "dim_product": 504,
        "dim_vendor": 104,
        "fact_inventory_transactions": 113443,
        "fact_operations": 67131,
        "fact_purchases": 8845,
        "fact_sales": 121317,
        "fact_work_orders": 72591,
        "product_monthly_demand": 24 * PRODUCTS_2024,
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
        assert cursor.execute(
            "SELECT COUNT(DISTINCT product_key) FROM gold.product_monthly_demand"
        ).fetchone()[0] == PRODUCTS_2024
        assert cursor.execute("SELECT COUNT_BIG(*) FROM raw.product_vendor").fetchone()[0] == 460
        assert cursor.execute("""
            SELECT COUNT_BIG(*)
            FROM gold.dim_product AS p
            WHERE p.lead_time_days >= 10
                AND EXISTS (SELECT 1 FROM gold.fact_sales AS s WHERE s.product_key = p.product_key)
        """).fetchone()[0] == 76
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
        assert tuple(cursor.execute("""
            SELECT
                ROUND(100.0 * SUM(CAST(is_on_time AS INT)) / COUNT_BIG(*), 1),
                ROUND(100.0 * SUM(CAST(scrapped_qty AS BIGINT)) / SUM(CAST(order_qty AS BIGINT)), 2)
            FROM gold.fact_work_orders
        """).fetchone()) == (Decimal("68.6"), Decimal("0.24"))
        assert cursor.execute("""
            SELECT ROUND(100.0 * SUM(rejected_qty) / SUM(received_qty), 2)
            FROM gold.fact_purchases
        """).fetchone()[0] == Decimal("3.12")
        assert tuple(cursor.execute("""
            SELECT COUNT(DISTINCT sales_order_id), MIN(days_to_ship), MAX(days_to_ship),
                   SUM(CASE WHEN is_shipped_on_time = 0 OR is_shipped_on_time IS NULL THEN 1 ELSE 0 END)
            FROM gold.fact_sales
        """).fetchone()) == (31465, 7, 8, 0)
    assert run_checks("gold") == EXPECTED_CHECKS

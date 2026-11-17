from contextlib import closing

import pyodbc
import pytest

from pipeline.db import connect, create_database
from pipeline.load_raw import load_table, snake_case


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("SalesOrderHeader", "sales_order_header"),
        ("SalesOrderID", "sales_order_id"),
        ("PurchasingWebServiceURL", "purchasing_web_service_url"),
        ("rowguid", "row_guid"),
        ("Group", "group"),
    ],
)
def test_snake_case(source, expected):
    assert snake_case(source) == expected


@pytest.fixture
def sql_server():
    try:
        connection = connect()
    except pyodbc.Error:
        pytest.skip("SQL Server or the default database is not reachable")
    connection.close()


@pytest.fixture
def test_database(sql_server):
    name = "supply_chain_test"
    with closing(connect("master")) as admin:
        admin.autocommit = True
        with closing(admin.cursor()) as cursor:
            if cursor.execute("SELECT DB_ID(?)", name).fetchone()[0] is not None:
                pytest.skip("supply_chain_test already exists; refusing to replace it")
            create_database(name)
            try:
                yield name
            finally:
                cursor.execute("ALTER DATABASE [supply_chain_test] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
                cursor.execute("DROP DATABASE [supply_chain_test]")


def test_load_two_literal_files(test_database, tmp_path):
    reasons = tmp_path / "ScrapReason.csv"
    reasons.write_bytes(
        '001\t  bent "edge"  \t\n002\t雪😀\t2001-01-01 00:00:00.000\n'.encode("utf-8")
    )
    locations = tmp_path / "Location.csv"
    locations.write_bytes(
        b'01\t Dock "A" \t0.00\t\t  unchanged  \n02\t\t1.20\t  \t2000-01-01\n'
    )

    create_database(test_database)
    with closing(connect(test_database)) as connection:
        assert load_table(connection, "ScrapReason", reasons) == 2
        assert load_table(connection, "Location", locations) == 2
        assert load_table(connection, "ScrapReason", reasons) == 2
        with closing(connection.cursor()) as cursor:
            assert [tuple(row) for row in cursor.execute(
                "SELECT * FROM raw.scrap_reason ORDER BY scrap_reason_id"
            )] == [
                ("001", '  bent "edge"  ', None),
                ("002", "雪😀", "2001-01-01 00:00:00.000"),
            ]
            assert [tuple(row) for row in cursor.execute(
                "SELECT * FROM raw.location ORDER BY location_id"
            )] == [
                ("01", ' Dock "A" ', "0.00", None, "  unchanged  "),
                ("02", None, "1.20", "  ", "2000-01-01"),
            ]


def test_real_data_row_counts(sql_server):
    expected = {
        "sales_order_header": 31465,
        "sales_order_detail": 121317,
        "purchase_order_header": 4012,
        "purchase_order_detail": 8845,
        "work_order": 72591,
        "work_order_routing": 67131,
        "transaction_history": 113443,
        "product": 504,
        "product_subcategory": 37,
        "product_category": 4,
        "customer": 19820,
        "sales_territory": 10,
        "vendor": 104,
        "location": 14,
        "scrap_reason": 16,
        "ship_method": 5,
        "product_inventory": 1069,
    }
    with closing(connect()) as connection, closing(connection.cursor()) as cursor:
        existing = {row[0] for row in cursor.execute(
            "SELECT name FROM sys.tables WHERE schema_id = SCHEMA_ID(N'raw')"
        )}
        if not expected.keys() <= existing:
            pytest.skip("The default database does not contain all expected raw tables")
        counts = {
            table: cursor.execute(f"SELECT COUNT_BIG(*) FROM [raw].[{table}]").fetchone()[0]
            for table in expected
        }
        assert counts == expected

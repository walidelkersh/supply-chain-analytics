from contextlib import closing

import pyodbc
import pytest

from pipeline.db import connect, create_database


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

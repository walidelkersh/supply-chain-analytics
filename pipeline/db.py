from contextlib import closing
import os

import pyodbc

# A pooled connection can outlive the test database it pointed at and hold it open.
pyodbc.pooling = False


def connect(database: str | None = None) -> pyodbc.Connection:
    connection_string = os.environ.get(
        "SQL_SERVER_CONNECTION",
        r"Driver={ODBC Driver 17 for SQL Server};Server=localhost\SQLEXPRESS;Trusted_Connection=yes",
    )
    if database is None:
        database = os.environ.get("SQL_SERVER_DATABASE", "supply_chain")
    database_attribute = database.replace("}", "}}")
    return pyodbc.connect(f"{connection_string};DATABASE={{{database_attribute}}}", timeout=5)


def create_database(database: str | None = None) -> None:
    if database is None:
        database = os.environ.get("SQL_SERVER_DATABASE", "supply_chain")
    with closing(connect("master")) as connection:
        connection.autocommit = True
        with closing(connection.cursor()) as cursor:
            if cursor.execute("SELECT DB_ID(?)", database).fetchone()[0] is None:
                identifier = database.replace("]", "]]")
                cursor.execute(f"CREATE DATABASE [{identifier}]")

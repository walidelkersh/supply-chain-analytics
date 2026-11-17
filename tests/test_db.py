from unittest.mock import Mock

from pipeline import db


def test_connect_defaults(monkeypatch):
    monkeypatch.delenv("SQL_SERVER_CONNECTION", raising=False)
    monkeypatch.delenv("SQL_SERVER_DATABASE", raising=False)
    driver_connect = Mock()
    monkeypatch.setattr(db.pyodbc, "connect", driver_connect)

    assert db.connect() is driver_connect.return_value
    driver_connect.assert_called_once_with(
        r"Driver={ODBC Driver 17 for SQL Server};Server=localhost\SQLEXPRESS;"
        "Trusted_Connection=yes;DATABASE={supply_chain}",
        timeout=5,
    )


def test_connect_environment_and_explicit_database(monkeypatch):
    monkeypatch.setenv("SQL_SERVER_CONNECTION", "Driver={ODBC Driver 18 for SQL Server};Server=ci")
    monkeypatch.setenv("SQL_SERVER_DATABASE", "warehouse")
    driver_connect = Mock()
    monkeypatch.setattr(db.pyodbc, "connect", driver_connect)

    assert db.connect() is driver_connect.return_value
    driver_connect.assert_called_with(
        "Driver={ODBC Driver 18 for SQL Server};Server=ci;DATABASE={warehouse}", timeout=5
    )
    assert db.connect("a}b") is driver_connect.return_value
    driver_connect.assert_called_with(
        "Driver={ODBC Driver 18 for SQL Server};Server=ci;DATABASE={a}}b}", timeout=5
    )

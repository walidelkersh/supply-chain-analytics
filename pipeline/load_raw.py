from contextlib import closing
from pathlib import Path
import re

import pyodbc

from pipeline.db import connect, create_database
from pipeline.source import FILES, download_file, read_rows


def snake_case(name: str) -> str:
    if name == "rowguid":
        return "row_guid"
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()


def load_table(connection: pyodbc.Connection, name: str, path: Path) -> int:
    _, columns = FILES[name]
    rows = read_rows(path, len(columns))
    table = f"[raw].[{snake_case(name)}]"
    definitions = ", ".join(f"[{snake_case(column)}] NVARCHAR(MAX)" for column in columns)
    placeholders = ", ".join("?" for _ in columns)
    with connection, closing(connection.cursor()) as cursor:
        cursor.execute("IF SCHEMA_ID(N'raw') IS NULL EXEC(N'CREATE SCHEMA [raw]')")
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        cursor.execute(f"CREATE TABLE {table} ({definitions})")
        cursor.fast_executemany = True
        for offset in range(0, len(rows), 1000):
            cursor.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows[offset:offset + 1000])
    return len(rows)


if __name__ == "__main__":
    paths = {name: download_file(name) for name in FILES}
    create_database()
    with closing(connect()) as connection:
        for name, path in paths.items():
            count = load_table(connection, name, path)
            print(f"{snake_case(name)}: {count}")

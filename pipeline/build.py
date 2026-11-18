from contextlib import closing
from pathlib import Path
import re
import sys

from pipeline.db import connect


SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def sql_files(layer: str, directory: Path) -> list[Path]:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", layer):
        raise ValueError(f"Invalid layer: {layer!r}")
    files = sorted((directory / layer).glob("*.sql"))
    if not files:
        raise ValueError(f"No SQL files for layer {layer!r} in {directory}")
    return files


def run_layer(layer: str, database: str | None = None) -> dict[str, int]:
    files = sql_files(layer, SQL_DIR)
    counts = {}
    with closing(connect(database)) as connection:
        with connection, closing(connection.cursor()) as cursor:
            cursor.execute(
                f"IF SCHEMA_ID(N'{layer}') IS NULL EXEC(N'CREATE SCHEMA [{layer}]')"
            )
            for path in files:
                cursor.execute(path.read_text(encoding="utf-8"))
                table = path.stem.replace("]", "]]")
                counts[path.stem] = cursor.execute(
                    f"SELECT COUNT_BIG(*) FROM [{layer}].[{table}]"
                ).fetchone()[0]
    return counts


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m pipeline.build <layer>")
    for table, count in run_layer(sys.argv[1]).items():
        print(f"{table}: {count}")

from contextlib import closing
import sys

from pipeline.build import SQL_DIR, sql_files
from pipeline.db import connect


def run_checks(layer: str, database: str | None = None) -> dict[str, int]:
    files = sql_files(layer, SQL_DIR / "checks")
    counts = {}
    with closing(connect(database)) as connection, closing(connection.cursor()) as cursor:
        for path in files:
            counts[path.stem] = sum(1 for _ in cursor.execute(path.read_text(encoding="utf-8")))
    failures = [f"{check}: {count}" for check, count in counts.items() if count]
    if failures:
        raise ValueError("Failing checks: " + ", ".join(failures))
    return counts


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m pipeline.checks <layer>")
    for check, count in run_checks(sys.argv[1]).items():
        print(f"{check}: {count}")

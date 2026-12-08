"""Initialize the Leaves Have Memory SQLite prototype database.

Usage:
    python src/init_db.py [--db data/leaves_have_memory.db] [--reset]
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = BASE_DIR / "schema" / "leaves_have_memory.sql"
DEFAULT_DB = BASE_DIR / "data" / "leaves_have_memory.db"


def init_database(db_path: Path = DEFAULT_DB, schema_path: Path = DEFAULT_SCHEMA, reset: bool = False) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if reset and db_path.exists():
        db_path.unlink()
        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(db_path) + suffix)
            if sidecar.exists():
                sidecar.unlink()

    schema_sql = schema_path.read_text(encoding="utf-8")
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
            ).fetchall()
        ]
        views = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name;"
            ).fetchall()
        ]
        if integrity != "ok" or fk_errors:
            raise RuntimeError(f"DB check failed: integrity={integrity}, fk_errors={fk_errors}")
        print(f"Initialized database: {db_path}")
        print(f"  SQLite version : {sqlite3.sqlite_version}")
        print(f"  Tables created : {len(tables)}")
        print(f"  Views created  : {len(views)}")
        print(f"  Integrity check: {integrity}")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize Leaves Have Memory SQLite database.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to SQLite database file.")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA, help="Path to SQL schema file.")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate database from scratch.")
    args = parser.parse_args()
    init_database(db_path=args.db, schema_path=args.schema, reset=args.reset)


if __name__ == "__main__":
    main()

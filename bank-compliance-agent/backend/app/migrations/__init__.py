from __future__ import annotations

import sqlite3
from pathlib import Path


class MigrationRunner:
    def __init__(self, db_path: Path | None = None, database_url: str | None = None, migrations_dir: Path | None = None) -> None:
        self._db_path = db_path
        self._database_url = database_url
        self._migrations_dir = migrations_dir or Path(__file__).resolve().parent

    def apply_pending(self) -> None:
        if self._database_url:
            self._apply_pending_postgres()
            return

        with sqlite3.connect(self._db_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migration (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            applied = {
                row[0] for row in connection.execute("SELECT version FROM schema_migration").fetchall()
            }
            for path in sorted(self._migrations_dir.glob("*.sql")):
                if path.name in applied:
                    continue
                connection.executescript(path.read_text(encoding="utf-8"))
                connection.execute(
                    "INSERT INTO schema_migration (version) VALUES (?)",
                    (path.name,),
                )

    def _apply_pending_postgres(self) -> None:
        from psycopg import connect as pg_connect
        from psycopg.rows import dict_row

        with pg_connect(self._database_url, row_factory=dict_row) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migration (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            applied = {
                row["version"] for row in connection.execute("SELECT version FROM schema_migration").fetchall()
            }
            for path in sorted(self._migrations_dir.glob("*.sql")):
                if path.name in applied:
                    continue
                for statement in self._split_statements(path.read_text(encoding="utf-8")):
                    connection.execute(statement)
                connection.execute(
                    "INSERT INTO schema_migration (version) VALUES (%s)",
                    (path.name,),
                )

    def _split_statements(self, script: str) -> list[str]:
        return [statement.strip() for statement in script.split(";") if statement.strip()]

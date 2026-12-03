from __future__ import annotations

import os
import sqlite3
from threading import Lock
from pathlib import Path
from typing import Any

from .migrations import MigrationRunner


DatabaseTarget = Path | str
SQLITE_BUSY_TIMEOUT_MS = max(int(os.getenv("BANK_COMPLIANCE_SQLITE_BUSY_TIMEOUT_MS", "250") or "250"), 0)
POSTGRES_CONNECT_TIMEOUT_SECONDS = max(int(os.getenv("BANK_COMPLIANCE_POSTGRES_CONNECT_TIMEOUT_SECONDS", "3") or "3"), 1)
POSTGRES_POOL_MIN_SIZE = max(int(os.getenv("BANK_COMPLIANCE_POSTGRES_POOL_MIN_SIZE", "1") or "1"), 1)
POSTGRES_POOL_MAX_SIZE = max(int(os.getenv("BANK_COMPLIANCE_POSTGRES_POOL_MAX_SIZE", "8") or "8"), POSTGRES_POOL_MIN_SIZE)
POSTGRES_POOL_TIMEOUT_SECONDS = max(int(os.getenv("BANK_COMPLIANCE_POSTGRES_POOL_TIMEOUT_SECONDS", "3") or "3"), 1)

_POSTGRES_POOLS: dict[str, Any] = {}
_POSTGRES_POOL_LOCK = Lock()


class PostgresConnection:
    def __init__(self, database_url: str) -> None:
        from psycopg import connect as pg_connect

        self._connection = pg_connect(database_url, **_postgres_connection_kwargs())

    def __enter__(self) -> PostgresConnection:
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc, exc_tb) -> bool | None:
        return self._connection.__exit__(exc_type, exc, exc_tb)

    def execute(self, query: str, params: Any = None):
        return self._connection.execute(_translate_query(query), params)

    def executemany(self, query: str, params_seq: Any):
        with self._connection.cursor() as cursor:
            cursor.executemany(_translate_query(query), params_seq)
            return cursor

    def __getattr__(self, name: str) -> Any:
        return getattr(self._connection, name)


class PooledPostgresConnection:
    def __init__(self, pool: Any, database_url: str) -> None:
        self._pool = pool
        self._database_url = database_url
        self._connection_cm = None
        self._connection = None

    def __enter__(self) -> PooledPostgresConnection:
        try:
            self._connection_cm = self._pool.connection(timeout=POSTGRES_POOL_TIMEOUT_SECONDS)
            self._connection = self._connection_cm.__enter__()
        except Exception as exc:
            self._connection_cm = None
            self._connection = None
            if exc.__class__.__name__ != "PoolTimeout":
                raise
            self._connection_cm = PostgresConnection(self._database_url)
            self._connection = self._connection_cm.__enter__()
        return self

    def __exit__(self, exc_type, exc, exc_tb) -> bool | None:
        if self._connection_cm is None:
            return None
        return self._connection_cm.__exit__(exc_type, exc, exc_tb)

    def execute(self, query: str, params: Any = None):
        if self._connection is None:
            raise RuntimeError("Database connection has not been entered.")
        return self._connection.execute(_translate_query(query), params)

    def executemany(self, query: str, params_seq: Any):
        if self._connection is None:
            raise RuntimeError("Database connection has not been entered.")
        with self._connection.cursor() as cursor:
            cursor.executemany(_translate_query(query), params_seq)
            return cursor

    def __getattr__(self, name: str) -> Any:
        if self._connection is None:
            raise AttributeError(name)
        return getattr(self._connection, name)


def configured_database_url() -> str | None:
    return os.getenv("BANK_COMPLIANCE_DATABASE_URL") or os.getenv("DATABASE_URL")


def _postgres_connection_kwargs() -> dict[str, Any]:
    from psycopg.rows import dict_row

    return {
        "row_factory": dict_row,
        "connect_timeout": POSTGRES_CONNECT_TIMEOUT_SECONDS,
    }


def _postgres_pool(database_url: str):
    try:
        from psycopg_pool import ConnectionPool
    except ImportError:
        return None

    with _POSTGRES_POOL_LOCK:
        pool = _POSTGRES_POOLS.get(database_url)
        if pool is None:
            pool = ConnectionPool(
                conninfo=database_url,
                min_size=POSTGRES_POOL_MIN_SIZE,
                max_size=POSTGRES_POOL_MAX_SIZE,
                timeout=POSTGRES_POOL_TIMEOUT_SECONDS,
                kwargs=_postgres_connection_kwargs(),
            )
            _POSTGRES_POOLS[database_url] = pool
        return pool


def _translate_query(query: str) -> str:
    return query.replace("?", "%s")


def default_db_path() -> Path:
    configured = os.getenv("BANK_COMPLIANCE_DB_PATH")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[1] / "data" / "bank_compliance.db"


def connect(db_path: DatabaseTarget | None = None) -> sqlite3.Connection | PostgresConnection:
    if isinstance(db_path, str):
        pool = _postgres_pool(db_path)
        if pool is not None:
            return PooledPostgresConnection(pool, db_path)
        return PostgresConnection(db_path)

    database_url = configured_database_url() if db_path is None else None
    if database_url:
        pool = _postgres_pool(database_url)
        if pool is not None:
            return PooledPostgresConnection(pool, database_url)
        return PostgresConnection(database_url)

    connection = sqlite3.connect((db_path or default_db_path()), timeout=SQLITE_BUSY_TIMEOUT_MS / 1000)
    connection.row_factory = sqlite3.Row
    connection.execute(f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_MS}")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def initialize_database(db_path: Path | None = None) -> DatabaseTarget:
    database_url = configured_database_url() if db_path is None else None
    if database_url:
        MigrationRunner(database_url=database_url).apply_pending()
        return database_url

    target = db_path or default_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    MigrationRunner(db_path=target).apply_pending()
    return target

from __future__ import annotations

import unittest
from unittest.mock import patch

from backend.app.database import PooledPostgresConnection


class PoolTimeout(Exception):
    pass


class _FailingPool:
    def connection(self, timeout=None):
        raise PoolTimeout(f"timeout={timeout}")


class _FakeDirectConnection:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.entered = False
        self.exited = False

    def __enter__(self):
        self.entered = True
        return self

    def __exit__(self, exc_type, exc, exc_tb):
        self.exited = True
        return None


class DatabasePoolingTests(unittest.TestCase):
    def test_pool_timeout_falls_back_to_direct_connection(self) -> None:
        direct_connection = _FakeDirectConnection("postgresql://example")

        with patch("backend.app.database.PostgresConnection", return_value=direct_connection) as direct_factory:
            with PooledPostgresConnection(_FailingPool(), "postgresql://example") as connection:
                self.assertIs(connection._connection, direct_connection)
                self.assertTrue(direct_connection.entered)

        direct_factory.assert_called_once_with("postgresql://example")
        self.assertTrue(direct_connection.exited)

"""PostgreSQL connection facade for the runtime database."""

from __future__ import annotations

import ipaddress
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import UUID

import psycopg
from psycopg import ClientCursor
from psycopg.conninfo import conninfo_to_dict
from psycopg.types.json import set_json_loads

from app.db.sqlite import Result

_WRITE_LOCK = threading.RLock()
_ADVISORY_LOCK_KEY = 0x5155495055
_CONNECTION_TIMEOUT_SECONDS = 5


def _is_loopback(dsn: str) -> bool:
    try:
        host = urlsplit(dsn).hostname
        if host is None:
            return False
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return host.lower() == "localhost"
    except ValueError:
        return False


class PostgresConnection:
    """Thread-safe facade matching the app's SQLite connection surface."""

    dialect: Literal["postgres"] = "postgres"

    def __init__(self, conn: psycopg.Connection[Any]) -> None:
        self._conn = conn
        set_json_loads(lambda value: value.decode(), conn)

    def execute(self, sql: str, parameters: Sequence[Any] = ()) -> Result:
        # Application SQL uses SQLite-style positional markers; ClientCursor binds
        # parameters client-side, so translate only those marker characters.
        query = sql.replace("?", "%s")
        with _WRITE_LOCK, self._conn.cursor() as cursor:
            cursor.execute(query, parameters)
            rows = cursor.fetchall() if cursor.description is not None else []
            converted = [tuple(_normalize(value) for value in row) for row in rows]
            return Result(converted, None, cursor.rowcount)

    @property
    def in_transaction(self) -> bool:
        return self._conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE

    def close(self) -> None:
        with _WRITE_LOCK:
            self._conn.close()

    @contextmanager
    def transaction(self) -> Iterator[PostgresConnection]:
        """Hold a transaction-scoped lock across all Quipu writers."""
        with _WRITE_LOCK, self._conn.transaction():
            self.execute("SELECT pg_advisory_xact_lock(?)", (_ADVISORY_LOCK_KEY,))
            yield self


def _normalize(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).isoformat()
    return value


def connect_postgres(dsn: str) -> PostgresConnection:
    """Connect without applying DDL; remote connections require TLS."""
    try:
        options = conninfo_to_dict(dsn)
    except psycopg.Error:
        raise ValueError("Invalid PostgreSQL connection settings") from None
    loopback = _is_loopback(dsn)
    sslmode = options.get("sslmode", "disable" if loopback else "verify-full")
    if not loopback and sslmode != "verify-full":
        raise ValueError("Verified TLS is required for non-loopback PostgreSQL connections")
    conn = psycopg.connect(
        dsn,
        autocommit=True,
        connect_timeout=_CONNECTION_TIMEOUT_SECONDS,
        cursor_factory=ClientCursor,
        sslmode=sslmode,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute("SET client_encoding TO 'UTF8'")
            cursor.execute("SET TIME ZONE 'UTC'")
            cursor.execute("SET search_path TO pg_catalog, quipu")
    except BaseException:
        conn.close()
        raise
    return PostgresConnection(conn)

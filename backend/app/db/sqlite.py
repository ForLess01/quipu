"""SQLite connection factory: foreign keys on, explicit transactions, schema applied.

The API shares one connection across FastAPI's thread pool. Every statement and every transaction
runs under one process-wide re-entrant lock, and query results are fully materialised before the lock
is released, so a reader can never run inside (or observe) another thread's open transaction.
"""

import sqlite3
import threading
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA_PATH = Path(__file__).with_name("schema_sqlite.sql")
WRITE_LOCK = threading.RLock()


class Result:
    """Materialised cursor: rows are fetched while the lock is held."""

    def __init__(self, rows: list[tuple[Any, ...]], lastrowid: int | None, rowcount: int) -> None:
        self._rows = rows
        self._index = 0
        self.lastrowid = lastrowid
        self.rowcount = rowcount

    def fetchone(self) -> tuple[Any, ...] | None:
        if self._index >= len(self._rows):
            return None
        row = self._rows[self._index]
        self._index += 1
        return row

    def fetchall(self) -> list[tuple[Any, ...]]:
        rows = self._rows[self._index :]
        self._index = len(self._rows)
        return rows

    def __iter__(self) -> Iterator[tuple[Any, ...]]:
        return iter(self.fetchall())


class SerializedConnection:
    """Thread-safe facade over one `sqlite3.Connection` (only the calls the app uses)."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, parameters: Sequence[Any] | dict[str, Any] = ()) -> Result:
        with WRITE_LOCK:
            cursor = self._conn.execute(sql, parameters)
            return Result(cursor.fetchall(), cursor.lastrowid, cursor.rowcount)

    def executemany(self, sql: str, seq_of_parameters: Iterable[Sequence[Any]]) -> Result:
        with WRITE_LOCK:
            cursor = self._conn.executemany(sql, seq_of_parameters)
            return Result([], cursor.lastrowid, cursor.rowcount)

    def executescript(self, script: str) -> None:
        with WRITE_LOCK:
            self._conn.executescript(script)

    @property
    def in_transaction(self) -> bool:
        return self._conn.in_transaction

    def close(self) -> None:
        with WRITE_LOCK:
            self._conn.close()


def connect(path: Path | str) -> SerializedConnection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    raw.execute("PRAGMA foreign_keys = ON")
    raw.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return SerializedConnection(raw)


@contextmanager
def transaction(conn: SerializedConnection) -> Iterator[SerializedConnection]:
    """All-or-nothing unit of work (BEGIN IMMEDIATE ... COMMIT / ROLLBACK) under `WRITE_LOCK`.

    The lock is held for the whole transaction, so statements from other threads wait until COMMIT.
    """
    with WRITE_LOCK:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")

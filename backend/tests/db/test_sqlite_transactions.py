"""The API shares one SQLite connection across FastAPI's thread pool; transactions must serialise."""

import threading
import time
from pathlib import Path

from app.db.sqlite import WRITE_LOCK, connect, transaction


def test_concurrent_transactions_on_shared_connection_are_serialised(tmp_path: Path) -> None:
    conn = connect(tmp_path / "quipu.sqlite3")
    errors: list[BaseException] = []

    def worker(worker_id: int) -> None:
        try:
            for i in range(20):
                with transaction(conn):
                    conn.execute(
                        "INSERT INTO admin_audit_log (environment, actor, action, reason) "
                        "VALUES ('demo', ?, 'trigger_ct', ?)",
                        (f"w{worker_id}", f"r{i}"),
                    )
                    time.sleep(0.0005)  # widen the window where another thread could BEGIN
        except BaseException as exc:  # noqa: BLE001 - collected and asserted below
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert conn.execute("SELECT COUNT(*) FROM admin_audit_log").fetchone() == (160,)
    conn.close()


def test_write_lock_is_reentrant_around_transactions(tmp_path: Path) -> None:
    conn = connect(tmp_path / "quipu.sqlite3")
    with WRITE_LOCK, transaction(conn):
        conn.execute(
            "INSERT INTO admin_audit_log (environment, actor, action, reason) "
            "VALUES ('demo', 'a', 'trigger_ct', 'r')"
        )
    assert conn.execute("SELECT COUNT(*) FROM admin_audit_log").fetchone() == (1,)
    conn.close()


def test_readers_never_observe_another_threads_uncommitted_transaction(tmp_path: Path) -> None:
    from app.db.registry_sqlite import SqliteRegistryRepository

    conn = connect(tmp_path / "quipu.sqlite3")
    for release_id, status in (("v1", "active"), ("v2", "archived")):
        conn.execute(
            "INSERT INTO model_releases (release_id, environment, status, catalog_version, "
            "feature_store_sha, artifact_sha256, min_client_version, hyperparameters, metrics, "
            "gate_decision, decision_reason) VALUES (?, 'demo', ?, 'c', 'f', 'a', '1.0.0', '{}', '{}', "
            "'PROMOTE', 'seed')",
            (release_id, status),
        )
    repo = SqliteRegistryRepository(conn)
    stop = threading.Event()
    observed: list[str | None] = []
    errors: list[BaseException] = []

    def writer() -> None:
        try:
            active, other = "v1", "v2"
            for _ in range(40):
                with transaction(conn):
                    conn.execute(
                        "UPDATE model_releases SET status = 'archived' WHERE release_id = ?", (active,)
                    )
                    time.sleep(0.001)  # mid-transaction: no active release is visible to this connection
                    conn.execute("UPDATE model_releases SET status = 'active' WHERE release_id = ?", (other,))
                active, other = other, active
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)
        finally:
            stop.set()

    def reader() -> None:
        try:
            while not stop.is_set():
                active = repo.get_active("demo")
                observed.append(active.release_id if active else None)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=writer)] + [threading.Thread(target=reader) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert observed  # readers ran
    assert None not in observed
    conn.close()

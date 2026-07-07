import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from core.config import config
from core.database.schema import SCHEMA

_schema_lock = threading.Lock()
_schema_ready = False


def _ensure_schema(path: Path) -> None:
    global _schema_ready
    if _schema_ready:
        return
    with _schema_lock:
        if _schema_ready:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()
        _schema_ready = True


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Opens a short-lived connection to the shared SQLite database.

    A fresh connection per call keeps things safe across threads (FastAPI's
    threadpool) and processes (the bot and the API run separately) without
    needing a connection pool for what is expected to be light traffic.
    """
    _ensure_schema(config.database_path)
    conn = sqlite3.connect(str(config.database_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

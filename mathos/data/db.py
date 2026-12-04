"""SQLite connection management.

* WAL journal + ``synchronous=NORMAL``: every committed answer survives a crash
  or a closed window; readers never block the writer.
* One connection shared by the app, guarded by a lock — pywebview calls the API
  from worker threads.
* ``transaction()`` is the only way to write: all-or-nothing.
"""

from __future__ import annotations

import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from mathos import __version__
from mathos.data.migrations import APP_VERSION_FOR_SCHEMA, LATEST_VERSION, MIGRATIONS
from mathos.core.errors import MathOSError

log = logging.getLogger(__name__)


class DatabaseError(MathOSError):
    code = "database_error"


class NewerDatabaseError(DatabaseError):
    """The database was written by a newer MathOS — usually an old copy of the app was started."""
    code = "database_newer"


class Database:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path) if str(path) != ":memory:" else path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        current = self.version
        if current > LATEST_VERSION:              # written by a newer app: refuse before changing anything
            self._conn.close()
            self._refuse_newer(current)
        self._conn.execute("PRAGMA foreign_keys = ON")
        if str(path) != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL")
            self._conn.execute("PRAGMA synchronous = NORMAL")
        self.migrate()

    # ----------------------------------------------------------- schema
    @property
    def version(self) -> int:
        return self._conn.execute("PRAGMA user_version").fetchone()[0]

    def migrate(self) -> None:
        current = self.version
        if current > LATEST_VERSION:
            self._refuse_newer(current)
        for version, sql in MIGRATIONS:
            if version <= current:
                continue
            log.info("Applying migration %d", version)
            with self.transaction() as conn:
                conn.executescript_in_tx(sql)  # type: ignore[attr-defined]
                conn.execute(f"PRAGMA user_version = {version}")

    @staticmethod
    def _refuse_newer(current: int) -> None:
        needed = APP_VERSION_FOR_SCHEMA.get(current)
        raise NewerDatabaseError(
            f"database version {current} is newer than this app ({LATEST_VERSION})",
            message_ka=(f"შენი მონაცემები MathOS-ის უფრო ახალი ვერსიით არის შენახული"
                        f"{f' ({needed} ან უფრო ახალი)' if needed else ''}, ახლა კი გაშვებულია ძველი ვერსია — {__version__}.\n\n"
                        "მონაცემები არ შეცვლილა და არ წაშლილა. დახურე ეს ფანჯარა და გაუშვი MathOS-ის ახალი ვერსია. "
                        "თუ კომპიუტერზე ძველი ასლიც გაქვს (მაგ. ძველი dist საქაღალდე ან ძველი მალსახმობი), წაშალე ის, "
                        "რომ შემთხვევით აღარ გაეშვას."),
        )

    # ------------------------------------------------------- transactions
    @contextmanager
    def transaction(self) -> Iterator["_Tx"]:
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield _Tx(self._conn)
                self._conn.execute("COMMIT")
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise

    # ------------------------------------------------------------ reads
    def query(self, sql: str, params: tuple | dict = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: tuple | dict = ()) -> sqlite3.Row | None:
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def scalar(self, sql: str, params: tuple | dict = ()) -> Any:
        row = self.query_one(sql, params)
        return None if row is None else row[0]

    def columns(self, table: str) -> list[str]:
        return [r["name"] for r in self.query(f"PRAGMA table_info({table})")]

    # ------------------------------------------------------------ backup
    def backup_to(self, target: Path) -> None:
        """Consistent snapshot using SQLite's online backup API (safe while running)."""
        target.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            dest = sqlite3.connect(str(target))
            try:
                self._conn.backup(dest)
            finally:
                dest.close()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class _Tx:
    """Write handle valid only inside ``Database.transaction()``."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)

    def executemany(self, sql: str, rows: list) -> sqlite3.Cursor:
        return self._conn.executemany(sql, rows)

    def query_one(self, sql: str, params: tuple | dict = ()) -> sqlite3.Row | None:
        return self._conn.execute(sql, params).fetchone()

    def executescript_in_tx(self, script: str) -> None:
        # sqlite3.executescript() would COMMIT first; run statements one by one instead.
        for statement in _split_sql(script):
            self._conn.execute(statement)


def _split_sql(script: str) -> list[str]:
    statements, buf = [], []
    for line in script.splitlines():
        buf.append(line)
        candidate = "\n".join(buf).strip()
        if candidate.endswith(";") and sqlite3.complete_statement(candidate):
            statements.append(candidate)
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements

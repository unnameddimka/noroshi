"""A single SQLite connection owned by one dedicated thread.

Every unit of work runs to completion on that thread, so player actions and background work
cannot interleave inside a transaction and database I/O never blocks the event loop.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from noroshi.storage.backup import PRE_MIGRATION, create_backup
from noroshi.storage.schema import (
    Migration,
    SchemaError,
    load_migrations,
    migrate,
    pending_migrations,
)

log = logging.getLogger(__name__)


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path, isolation_level=None, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    connection.execute("PRAGMA temp_store = MEMORY")
    mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
    if mode != "wal":
        connection.close()
        raise SchemaError("the database file system does not support WAL mode")
    connection.execute("PRAGMA synchronous = FULL")
    return connection


@contextmanager
def transaction(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Commit on success, roll back everything on any exception."""
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
        connection.execute("COMMIT")
    except BaseException:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="noroshi-db")
        self._connection: sqlite3.Connection | None = None

    async def open(
        self,
        now: int,
        backup_dir: Path | None = None,
        migrations: Sequence[Migration] | None = None,
    ) -> list[int]:
        """Connect and migrate. An existing database is backed up before it is migrated."""
        known = load_migrations() if migrations is None else migrations
        return await self._call(lambda: self._open(now, backup_dir, known))

    def _open(
        self, now: int, backup_dir: Path | None, migrations: Sequence[Migration]
    ) -> list[int]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = connect(self.path)
        try:
            missing = pending_migrations(connection, migrations)
            if backup_dir and missing and len(missing) < len(migrations):
                saved = create_backup(self.path, backup_dir, PRE_MIGRATION, now)
                log.info("database backed up before migration", extra={"backup": saved.name})
            versions = migrate(connection, migrations, now)
        except BaseException:
            connection.close()
            raise
        self._connection = connection
        return versions

    async def run[T](self, work: Callable[[sqlite3.Connection], T]) -> T:
        """Run one unit of work. Once started it finishes even if the caller is cancelled."""

        def call() -> T:
            if self._connection is None:
                raise RuntimeError("database is not open")
            return work(self._connection)

        return await self._call(call)

    async def _call[T](self, work: Callable[[], T]) -> T:
        return await asyncio.get_running_loop().run_in_executor(self._executor, work)

    async def close(self) -> None:
        def call() -> None:
            if self._connection is not None:
                self._connection.close()
                self._connection = None

        await self._call(call)
        self._executor.shutdown(wait=False)

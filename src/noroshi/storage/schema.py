"""Migration runner."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from importlib import resources

_FILE = re.compile(r"(\d{4})_([a-z0-9_]+)\.sql")
# First line of a migration that rebuilds a referenced table. Enforcement cannot be switched
# inside a transaction, so the runner does it around the migration; the check before COMMIT stays.
FOREIGN_KEYS_OFF = "-- noroshi: foreign_keys=off\n"


class SchemaError(Exception):
    """The database cannot be used by this version. The message is safe to log."""


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.encode()).hexdigest()


def load_migrations() -> list[Migration]:
    found = []
    for entry in resources.files("noroshi.storage.migrations").iterdir():
        if match := _FILE.fullmatch(entry.name):
            # Universal newlines: the checksum must not depend on the checkout's line endings.
            text = entry.read_text(encoding="utf-8").replace("\r\n", "\n")
            found.append(Migration(int(match[1]), match[2], text))
    found.sort(key=lambda migration: migration.version)
    if [migration.version for migration in found] != list(range(1, len(found) + 1)):
        raise SchemaError("packaged migrations are not numbered consecutively")
    return found


def _statements(sql: str) -> Iterator[str]:
    """Split a script so that it can run inside one explicit transaction."""
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            yield buffer
            buffer = ""
    if any(line.strip() and not line.lstrip().startswith("--") for line in buffer.splitlines()):
        raise SchemaError("a migration ends with an incomplete statement")


def applied_versions(connection: sqlite3.Connection) -> dict[int, str]:
    exists = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'schema_migrations'"
    ).fetchone()
    if not exists:
        return {}
    return dict(connection.execute("SELECT version, checksum FROM schema_migrations"))


def pending_migrations(
    connection: sqlite3.Connection, migrations: Sequence[Migration]
) -> list[Migration]:
    """Validate what has been applied and return what is missing."""
    applied = applied_versions(connection)
    known = {migration.version: migration for migration in migrations}
    if unknown := sorted(set(applied) - set(known)):
        raise SchemaError(
            f"database schema version {unknown[-1]} is newer than this application supports"
        )
    for version, checksum in applied.items():
        if known[version].checksum != checksum:
            raise SchemaError(f"migration {version} was changed after it had been applied")
    return [migration for migration in migrations if migration.version not in applied]


def migrate(connection: sqlite3.Connection, migrations: Sequence[Migration], now: int) -> list[int]:
    """Apply missing migrations, each in its own transaction, and return their versions."""
    done = []
    for migration in pending_migrations(connection, migrations):
        rebuild = migration.sql.startswith(FOREIGN_KEYS_OFF)
        if rebuild:
            connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN IMMEDIATE")
        try:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY,"
                " name TEXT NOT NULL, checksum TEXT NOT NULL, applied_at INTEGER NOT NULL) STRICT"
            )
            for statement in _statements(migration.sql):
                connection.execute(statement)
            connection.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at)"
                " VALUES (?, ?, ?, ?)",
                (migration.version, migration.name, migration.checksum, now),
            )
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise SchemaError("foreign key check failed")
            connection.execute("COMMIT")
        except (sqlite3.Error, SchemaError) as error:
            connection.execute("ROLLBACK")
            raise SchemaError(f"migration {migration.version} failed: {error}") from error
        finally:
            if rebuild:
                connection.execute("PRAGMA foreign_keys = ON")
        done.append(migration.version)
    return done

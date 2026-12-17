"""Online backup, verification and restore. A live WAL database is never copied as a file."""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from noroshi.storage.schema import SchemaError, load_migrations, pending_migrations

DAILY = "daily"
MANUAL = "manual"
PRE_MIGRATION = "pre-migration"
_NAME = re.compile(r"noroshi-(daily|manual|pre-migration)-(\d{8}T\d{6}Z)\.sqlite3")


class BackupError(Exception):
    """A backup or restore failed. The message is safe to log."""


def _read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=10)


def _copy(source: Path, target: Path) -> None:
    """Copy a consistent snapshot to `target`, which appears only when complete and verified."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    partial.unlink(missing_ok=True)
    try:
        partial.touch(mode=0o600)
        with closing(_read_only(source)) as reader, closing(sqlite3.connect(partial)) as writer:
            reader.backup(writer, pages=256, sleep=0.01)
            # A single self-contained file, without WAL side files.
            writer.execute("PRAGMA journal_mode = DELETE")
        verify(partial)
        with partial.open("rb+") as handle:
            os.fsync(handle.fileno())
        # Unlike replace(), a hard link never overwrites a file that appeared meanwhile.
        try:
            os.link(partial, target)
        except FileExistsError:
            raise BackupError(f"{target.name} already exists") from None
        except OSError:  # file systems without hard links
            if target.exists():
                raise BackupError(f"{target.name} already exists") from None
            partial.replace(target)
    except sqlite3.Error as error:
        raise BackupError(f"database copy failed: {error}") from error
    finally:
        partial.unlink(missing_ok=True)


def verify(path: Path) -> int:
    """Check integrity and schema compatibility; return the schema version."""
    if not path.is_file():
        raise BackupError(f"{path.name} does not exist")
    try:
        with closing(_read_only(path)) as connection:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise BackupError(f"integrity check failed: {result}")
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise BackupError("foreign key check failed")
            pending_migrations(connection, load_migrations())
            row = connection.execute("SELECT max(version) FROM schema_migrations").fetchone()
            return int(row[0])
    except (sqlite3.Error, SchemaError) as error:
        raise BackupError(f"verification failed: {error}") from error


def create_backup(source: Path, directory: Path, kind: str, now: int) -> Path:
    if not source.is_file():
        raise BackupError("the database does not exist")
    stamp = datetime.fromtimestamp(now, UTC).strftime("%Y%m%dT%H%M%SZ")
    target = directory / f"noroshi-{kind}-{stamp}.sqlite3"
    _copy(source, target)
    return target


def _taken_at(path: Path, kind: str) -> int | None:
    match = _NAME.fullmatch(path.name)
    if not match or match[1] != kind:
        return None
    parsed = datetime.strptime(match[2], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    return int(parsed.timestamp())


def latest_backup(directory: Path, kind: str = DAILY) -> int | None:
    """When the newest backup of this kind was taken."""
    if not directory.is_dir():
        return None
    return max(
        (t for p in directory.iterdir() if (t := _taken_at(p, kind)) is not None), default=None
    )


def prune_backups(directory: Path, keep_days: int, now: int) -> list[Path]:
    """Delete daily backups older than `keep_days`. Other files are never touched."""
    removed = []
    for path in sorted(directory.iterdir()):
        taken = _taken_at(path, DAILY)
        if taken is not None and taken < now - keep_days * 86_400:
            path.unlink()
            removed.append(path)
    return removed


def restore(backup: Path, target: Path) -> int:
    """Restore to a new path and return the schema version. Existing files are never replaced."""
    for suffix in ("", "-wal", "-shm"):
        if target.with_name(target.name + suffix).exists():
            raise BackupError(f"{target.name}{suffix} already exists; choose a new path")
    version = verify(backup)
    _copy(backup, target)
    return version

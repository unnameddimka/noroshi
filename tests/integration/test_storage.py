from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from noroshi.storage import backup
from noroshi.storage.backup import BackupError
from noroshi.storage.database import Database, connect, transaction
from noroshi.storage.repository import new_occurrence_id
from noroshi.storage.schema import Migration, SchemaError, load_migrations
from tests.integration.rig import Rig
from tests.support import CHANNEL, GUILD, PANEL_CHANNEL, FakeClock, jst

NOW = jst("2026-12-17 12:00")
DAY = 86_400


async def test_a24_clean_database_migrates_once(tmp_path: Path) -> None:
    path = tmp_path / "new" / "noroshi.sqlite3"
    expected = [migration.version for migration in load_migrations()]
    for versions in (expected, []):
        database = Database(path)
        assert await database.open(NOW) == versions
        await database.close()


async def test_connection_settings_are_durable(rig: Rig) -> None:
    assert await rig.scalar("PRAGMA journal_mode") == "wal"
    assert await rig.scalar("PRAGMA synchronous") == 2
    assert await rig.scalar("PRAGMA foreign_keys") == 1
    assert await rig.scalar("PRAGMA busy_timeout") == 10_000


async def test_a24_upgrade_takes_a_backup_first(rig: Rig, tmp_path: Path) -> None:
    boss = await rig.add()
    await rig.stop()
    current = len(load_migrations())
    upgrade = Migration(
        current + 1, "extra", "CREATE TABLE extra (id INTEGER PRIMARY KEY) STRICT;\n"
    )
    database = Database(rig.path)
    backups = tmp_path / "backups"
    assert await database.open(NOW, backups, [*load_migrations(), upgrade]) == [current + 1]
    await database.close()
    (saved,) = backups.iterdir()
    assert saved.name.startswith("noroshi-pre-migration-")
    assert backup.verify(saved) == current
    with closing(sqlite3.connect(saved)) as connection:
        assert connection.execute("SELECT id FROM bosses").fetchall() == [(boss.id,)]
    # The older application refuses the upgraded database instead of guessing.
    with pytest.raises(SchemaError, match="newer"):
        await Database(rig.path).open(NOW)
    # Rollback: restore the backup to a new path and keep working there.
    rig.path = tmp_path / "restored.sqlite3"
    backup.restore(saved, rig.path)
    await rig.start()
    assert [boss.name for boss in (await rig.tracker.overview()).bosses] == ["タラキン"]


async def test_failed_migration_leaves_the_database_unchanged(rig: Rig) -> None:
    await rig.add()
    before = await rig.dump()
    await rig.stop()
    number = len(load_migrations()) + 1
    broken = Migration(
        number, "broken", "CREATE TABLE extra (id INTEGER);\nINSERT INTO absent VALUES (1);\n"
    )
    with pytest.raises(SchemaError, match=f"migration {number} failed"):
        await Database(rig.path).open(NOW, migrations=[*load_migrations(), broken])
    await rig.start()
    assert await rig.dump() == before
    assert await rig.rows("SELECT name FROM sqlite_master WHERE name = 'extra'") == []


async def test_a42_upgrade_keeps_deletions_recorded_by_the_first_version(tmp_path: Path) -> None:
    path = tmp_path / "old.sqlite3"
    old = Database(path)
    await old.open(NOW, migrations=load_migrations()[:1])

    def fill(db: sqlite3.Connection) -> None:
        db.execute(
            "INSERT INTO guild_settings (guild_id, server_label, dashboard_channel_id, updated_at)"
            " VALUES (?, 'x', ?, ?)",
            (GUILD, PANEL_CHANNEL, NOW),
        )
        db.execute("INSERT INTO message_cleanup VALUES (7001, ?, ?)", (CHANNEL, NOW + 300))

    await old.run(fill)
    await old.close()
    rig = Rig(path, FakeClock(NOW))
    await rig.start()
    assert await rig.rows("SELECT * FROM feedback_cleanup") == [
        {
            "message_id": 7001,
            "guild_id": GUILD,
            "channel_id": CHANNEL,
            "delete_at": NOW + 300,
            "attempts": 0,
            "next_attempt_at": NOW + 300,
            "last_error": None,
            "kind": "feedback",
            "author_id": None,
            "edited_at": None,
            "generation": None,
        }
    ]
    assert await rig.tracker.due_cleanups() == []
    rig.clock.advance(300)
    assert [row.message_id for row in await rig.tracker.due_cleanups()] == [7001]
    await rig.stop()


async def test_edited_migration_is_detected(rig: Rig) -> None:
    first, *others = load_migrations()
    edited = Migration(first.version, first.name, first.sql + "-- changed\n")
    with pytest.raises(SchemaError, match="changed"):
        await Database(rig.path).open(NOW, migrations=[edited, *others])


def test_transaction_rolls_back_on_error(tmp_path: Path) -> None:
    with closing(connect(tmp_path / "x.sqlite3")) as connection:
        connection.execute("CREATE TABLE t (id INTEGER)")
        with pytest.raises(ValueError, match="stop"), transaction(connection):
            connection.execute("INSERT INTO t VALUES (1)")
            raise ValueError("stop")
        assert connection.execute("SELECT count(*) FROM t").fetchone()[0] == 0


async def test_a24_online_backup_of_a_live_database_restores(rig: Rig, tmp_path: Path) -> None:
    boss = await rig.add()
    saved = backup.create_backup(rig.path, tmp_path / "backups", backup.DAILY, NOW)
    assert saved.name == "noroshi-daily-20261217T030000Z.sqlite3"
    await rig.add("後で追加")
    target = tmp_path / "restored.sqlite3"
    assert backup.restore(saved, target) == load_migrations()[-1].version
    with closing(sqlite3.connect(target)) as connection:
        assert connection.execute("SELECT id FROM bosses").fetchall() == [(boss.id,)]
    assert [path.name for path in saved.parent.iterdir()] == [saved.name]


async def test_a24_restore_never_overwrites(rig: Rig, tmp_path: Path) -> None:
    saved = backup.create_backup(rig.path, tmp_path / "backups", backup.MANUAL, NOW)
    content = rig.path.read_bytes()
    with pytest.raises(BackupError, match="already exists"):
        backup.restore(saved, rig.path)
    assert rig.path.read_bytes() == content
    with pytest.raises(BackupError, match="already exists"):
        backup.create_backup(rig.path, tmp_path / "backups", backup.MANUAL, NOW)


def test_a24_damaged_or_foreign_files_fail_verification(tmp_path: Path) -> None:
    damaged = tmp_path / "damaged.sqlite3"
    damaged.write_bytes(b"not a database" * 100)
    foreign = tmp_path / "foreign.sqlite3"
    with closing(sqlite3.connect(foreign)) as connection:
        connection.execute("CREATE TABLE t (id INTEGER)")
    for path in (damaged, foreign, tmp_path / "absent.sqlite3"):
        with pytest.raises(BackupError):
            backup.verify(path)


async def test_retention_removes_only_old_daily_backups(rig: Rig, tmp_path: Path) -> None:
    directory = tmp_path / "backups"
    for age in (20, 8, 7, 0):
        backup.create_backup(rig.path, directory, backup.DAILY, NOW - age * DAY)
    kept = backup.create_backup(rig.path, directory, backup.PRE_MIGRATION, NOW - 20 * DAY)
    unrelated = directory / "notes.txt"
    unrelated.write_text("keep", encoding="utf-8")
    assert len(backup.prune_backups(directory, 7, NOW)) == 2
    assert kept.exists()
    assert unrelated.exists()
    assert len(list(directory.iterdir())) == 4
    assert backup.latest_backup(directory) == NOW


def test_occurrence_ids_grow_and_are_never_issued_again() -> None:
    now = jst("2026-12-17 12:00")
    issued = [500]  # counted by an earlier release
    for step in range(1000):
        issued.append(new_occurrence_id(now + step // 100, issued[-1]))
    assert issued == sorted(set(issued))
    # The clock was set back, or the same second comes again after a restore.
    assert new_occurrence_id(now - 86_400, issued[-1]) > issued[-1]
    assert len({new_occurrence_id(now, 500) for _ in range(100)}) == 100

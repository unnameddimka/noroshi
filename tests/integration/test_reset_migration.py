"""A50: upgrading a database of the previous release to the maintenance reset schema."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest

from noroshi.domain.schedule import State
from noroshi.storage import backup
from noroshi.storage.database import Database, connect
from noroshi.storage.schema import (
    FOREIGN_KEYS_OFF,
    Migration,
    SchemaError,
    load_migrations,
    migrate,
)
from tests.integration.rig import Rig
from tests.support import CHANNEL, GUILD, PANEL_CHANNEL, PLAYER, FakeClock, jst

NOW = jst("2026-12-17 12:00")
H = 3600
# Rows written the way the previous release writes them: a provisional chain with its basis, a
# suspended boss, a reported defeat, a removed boss, warnings in every state and a gap in the IDs.
SCHEMA_2_ROWS = [
    (
        "INSERT INTO guild_settings (guild_id, server_label, notification_channel_id,"
        " dashboard_channel_id, dashboard_message_id, dashboard_generation, updated_at)"
        " VALUES (?, 'テスト鯖', ?, ?, 5001, 2, ?)",
        (GUILD, CHANNEL, PANEL_CHANNEL, NOW),
    ),
    *(
        (
            "INSERT INTO bosses (id, guild_id, name, normalized_name, respawn_seconds,"
            " delay_override_seconds, last_defeat_at, suspended, revision, human_revision,"
            " created_at, updated_at, deleted_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (id_, GUILD, name, name, respawn, override, defeat, suspended, 5, 2, 1, NOW, deleted),
        )
        for id_, name, respawn, override, defeat, suspended, deleted in [
            (1, "タラキン", H, None, None, 0, None),
            (2, "フェリス", 2 * H, 45, None, 1, None),
            (3, "ブレカ", 3 * H, None, NOW - H, 0, None),
            (4, "消えたボス", H, None, None, 0, NOW - 60),
        ]
    ),
    *(
        (
            "INSERT INTO cycles (id, boss_id, expected_at, source, probable, delay_seconds,"
            " reported_defeat_at, assumed_defeat_at, basis_cycle_id, basis_expected_at,"
            " non_appearance_at, non_appearance_actor_id, created_at, superseded_at,"
            " superseded_reason, superseded_by) VALUES"
            " (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            row,
        )
        for row in [
            (
                1,
                1,
                NOW - 2 * H,
                "initial",
                0,
                30,
                None,
                None,
                None,
                None,
                None,
                None,
                1,
                NOW - 60,
                "assumed_defeat",
                None,
            ),
            (
                2,
                1,
                NOW - H + 30,
                "assumed_defeat",
                1,
                30,
                None,
                NOW - 2 * H + 30,
                None,
                None,
                None,
                None,
                NOW - 60,
                NOW - 60,
                "assumed_defeat",
                None,
            ),
            (
                3,
                1,
                NOW + 60,
                "assumed_defeat",
                1,
                30,
                None,
                NOW - H + 60,
                2,
                NOW - H + 30,
                None,
                None,
                NOW - 60,
                None,
                None,
                None,
            ),
            (
                4,
                2,
                NOW - 600,
                "manual_estimate",
                0,
                45,
                None,
                None,
                None,
                None,
                NOW - 300,
                PLAYER,
                1,
                None,
                None,
                None,
            ),
            (
                5,
                3,
                NOW + 2 * H,
                "reported_defeat",
                0,
                30,
                NOW - H,
                None,
                None,
                None,
                None,
                None,
                NOW - H,
                None,
                None,
                None,
            ),
            (
                6,
                4,
                NOW,
                "initial",
                0,
                30,
                None,
                None,
                None,
                None,
                None,
                None,
                1,
                NOW - 60,
                "deleted",
                None,
            ),
            (9, 1, NOW, "initial", 0, 30, None, None, None, None, None, None, 1, None, None, None),
        ]
    ),
    ("UPDATE cycles SET superseded_by = 3 WHERE id IN (1, 2)", ()),
    ("UPDATE bosses SET current_cycle_id = id + 2 WHERE id = 1", ()),
    ("UPDATE bosses SET current_cycle_id = 4 WHERE id = 2", ()),
    ("UPDATE bosses SET current_cycle_id = 5 WHERE id = 3", ()),
    # A pruned cycle: its ID must never be handed out again.
    ("DELETE FROM cycles WHERE id = 9", ()),
    (
        "INSERT INTO notification_delivery (cycle_id, status, attempts, next_retry_at,"
        " last_error, message_id, sent_at, updated_at) VALUES"
        " (1, 'sent', 1, NULL, NULL, 8001, ?, ?), (2, 'expired', 0, NULL, NULL, NULL, NULL, ?),"
        " (3, 'pending', 2, ?, 'http_503', NULL, NULL, ?), (4, 'expired', 1, NULL, NULL, NULL,"
        " NULL, ?)",
        (NOW - 2 * H - 290, NOW - 2 * H - 290, NOW, NOW - 5, NOW, NOW),
    ),
    (
        "INSERT INTO action_audit (guild_id, actor_id, operation, boss_id, cycle_id,"
        " before_json, after_json, interaction_id, created_at) VALUES"
        " (?, ?, 'non_appearance', 2, 4, '{}', '{}', 77, ?)",
        (GUILD, PLAYER, NOW - 300),
    ),
    ("INSERT INTO processed_interactions VALUES (77, 'non_appearance', ?)", (NOW - 300,)),
    (
        "INSERT INTO feedback_cleanup VALUES (7001, ?, ?, ?, 1, ?, 'http_500')",
        (GUILD, PANEL_CHANNEL, NOW + 200, NOW + 230),
    ),
]
OLD_TABLES = [
    "guild_settings",
    "notification_delivery",
    "action_audit",
    "processed_interactions",
]


def rows(connection: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    connection.row_factory = sqlite3.Row
    return [dict(row) for row in connection.execute(sql)]


@pytest.fixture
def schema_2(tmp_path: Path) -> Path:
    """A database exactly as the previous release leaves it."""
    path = tmp_path / "noroshi.sqlite3"
    with closing(connect(path)) as connection:
        migrate(connection, load_migrations()[:2], NOW - 86_400)
        connection.execute("BEGIN")
        for sql, values in SCHEMA_2_ROWS:
            connection.execute(sql, values)
        connection.execute("COMMIT")
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    return path


def snapshot(path: Path) -> dict[str, list[dict[str, Any]]]:
    with closing(sqlite3.connect(path)) as connection:
        found = {
            table: rows(connection, f"SELECT * FROM {table} ORDER BY 1")
            for table in [*OLD_TABLES, "feedback_cleanup"]
        }
        found["cycles"] = rows(connection, "SELECT * FROM cycles ORDER BY id")
        found["bosses"] = rows(connection, "SELECT * FROM bosses ORDER BY id")
        return found


async def test_a50_upgrade_preserves_everything_and_adds_defaults(
    schema_2: Path, tmp_path: Path
) -> None:
    before = snapshot(schema_2)
    database = Database(schema_2)
    backups = tmp_path / "backups"
    assert await database.open(NOW, backups) == [3, 4, 5]
    await database.close()

    after = snapshot(schema_2)
    for table in OLD_TABLES:
        assert after[table] == before[table], table
    # Same cycles with the same IDs, links and deadlines; only the new column is added, empty.
    assert [{k: v for k, v in row.items() if k != "reset_id"} for row in after["cycles"]] == (
        before["cycles"]
    )
    assert {row["reset_id"] for row in after["cycles"]} == {None}
    # Existing cleanup records are the bot's own feedback messages.
    assert after["feedback_cleanup"] == [
        {**row, "kind": "feedback", "author_id": None, "edited_at": None, "generation": None}
        for row in before["feedback_cleanup"]
    ]
    for old, new in zip(before["bosses"], after["bosses"], strict=True):
        assert new == {
            **old,
            "initial_delay_seconds": None,
            "maintenance_included": 1,
            "maintenance_anchor": None,
            "appearance_probability_percent": None,
        }

    with closing(sqlite3.connect(schema_2)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'cycles'"
        ).fetchone() == (9,)
        assert connection.execute("SELECT count(*) FROM maintenance_resets").fetchone() == (0,)
        names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master")}
        assert "cycles_new" not in names
        assert {"cycles_boss", "cycles_basis", "cycles_superseded_by", "cycles_reset"} <= names
        # Only a maintenance initialization may lack an estimate.
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO cycles (boss_id, expected_at, source, probable, delay_seconds,"
                " created_at) VALUES (1, NULL, 'manual_estimate', 0, 30, 0)"
            )

    (saved,) = backups.iterdir()
    assert backup.verify(saved) == 2


async def test_a56_upgrade_from_schema_4_only_adds_unknown_probability(
    schema_2: Path, tmp_path: Path
) -> None:
    """The deployed release has schema 4: resets, initial delays and search cleanups in use."""
    with closing(connect(schema_2)) as connection:
        assert migrate(connection, load_migrations()[:4], NOW) == [3, 4]
        connection.execute(
            "UPDATE bosses SET initial_delay_seconds = 3600, maintenance_included = 0,"
            " maintenance_anchor = ? WHERE id = 3",
            (NOW - 2 * H,),
        )
    before = snapshot(schema_2)
    backups = tmp_path / "backups"
    database = Database(schema_2)
    assert await database.open(NOW, backups) == [5]
    await database.close()
    after = snapshot(schema_2)
    expected = [{**row, "appearance_probability_percent": None} for row in before["bosses"]]
    assert after.pop("bosses") == expected
    del before["bosses"]
    assert after == before
    (saved,) = backups.iterdir()
    assert backup.verify(saved) == 4
    with pytest.raises(SchemaError, match="newer"):
        await Database(schema_2).open(NOW, migrations=load_migrations()[:4])
    with closing(sqlite3.connect(schema_2)) as connection:
        for value in (-1, 101, 33.5, "x"):
            with pytest.raises(sqlite3.IntegrityError):
                connection.execute("UPDATE bosses SET appearance_probability_percent = ?", (value,))
        for value in (0, 33, 100, None):
            connection.execute("UPDATE bosses SET appearance_probability_percent = ?", (value,))


async def test_a50_upgraded_timers_keep_running_unchanged(schema_2: Path) -> None:
    rig = Rig(schema_2, FakeClock(NOW))
    await rig.start()
    overview = await rig.tracker.overview()
    by_name = {boss.name: boss for boss in overview.bosses}
    assert set(by_name) == {"タラキン", "フェリス", "ブレカ"}
    chain = by_name["タラキン"]
    assert (chain.cycle_id, chain.expected_at, chain.probable) == (3, NOW + 60, True)
    assert (chain.basis_cycle_id, chain.basis_expected_at) == (2, NOW - H + 30)
    assert by_name["フェリス"].state is State.NOT_APPEARED
    assert by_name["ブレカ"].last_defeat_at == NOW - H
    for boss in overview.bosses:
        assert boss.maintenance_included
        assert boss.initial_delay_seconds is None
        assert boss.maintenance_anchor is None
    # The pending warning of the current cycle is still the one to retry.
    assert await rig.outbox.due() == [3]
    # A new cycle continues after the highest ID ever used, not after the highest one left.
    rig.clock.advance(120)
    await rig.tracker.reconcile_all()
    assert (await rig.view(chain)).cycle_id == 10
    await rig.stop()


async def test_a50_previous_release_refuses_the_upgraded_database(schema_2: Path) -> None:
    database = Database(schema_2)
    await database.open(NOW)
    await database.close()
    with pytest.raises(SchemaError, match="newer"):
        await Database(schema_2).open(NOW, migrations=load_migrations()[:2])


async def test_a50_restoring_the_pre_upgrade_backup_gives_back_schema_2(
    schema_2: Path, tmp_path: Path
) -> None:
    before = snapshot(schema_2)
    backups = tmp_path / "backups"
    database = Database(schema_2)
    await database.open(NOW, backups)
    await database.close()
    (saved,) = backups.iterdir()
    restored = tmp_path / "restored.sqlite3"
    backup.restore(saved, restored)
    old = Database(restored)
    assert await old.open(NOW, migrations=load_migrations()[:2]) == []
    await old.close()
    assert snapshot(restored) == before


@pytest.mark.parametrize(
    "body",
    [
        "INSERT INTO absent VALUES (1);\n",
        # Leaves a dangling reference behind: the check before COMMIT must catch it.
        "UPDATE bosses SET current_cycle_id = 999 WHERE id = 1;\n",
    ],
)
def test_a49_failed_rebuild_changes_nothing_and_restores_enforcement(
    schema_2: Path, body: str
) -> None:
    before = snapshot(schema_2)
    broken = Migration(3, "broken", FOREIGN_KEYS_OFF + "DROP TABLE notification_delivery;\n" + body)
    with closing(connect(schema_2)) as connection:
        with pytest.raises(SchemaError, match="migration 3 failed"):
            migrate(connection, [*load_migrations()[:2], broken], NOW)
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not connection.in_transaction
    assert snapshot(schema_2) == before

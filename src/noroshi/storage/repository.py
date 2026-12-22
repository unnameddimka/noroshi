"""SQL for bosses, cycles, deliveries, settings and audit. Callers own the transaction."""

from __future__ import annotations

import json
import secrets
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from noroshi.domain.delivery import SUSTAINED_FAILURES, is_temporary
from noroshi.domain.schedule import Source


def new_occurrence_id(now: int, last: int) -> int:
    """An ID that no other occurrence gets, not even after an older database was restored.

    Counting on from the highest ID would start again from the backup, and a button from before
    the restore would then mean another occurrence. The time and the highest ID so far (`last`)
    only keep IDs growing, also past the counted ones of earlier releases, which go on counting
    from here after a rollback. What makes an ID unique is the random part.
    """
    return max(now << 30, last + 1) + secrets.randbits(30)


@dataclass(frozen=True, slots=True)
class BossRow:
    id: int
    name: str
    normalized_name: str
    respawn_seconds: int
    delay_override_seconds: int | None
    current_cycle_id: int | None
    last_defeat_at: int | None
    suspended: bool
    revision: int
    human_revision: int
    deleted_at: int | None
    initial_delay_seconds: int | None
    maintenance_included: bool
    maintenance_anchor: int | None
    appearance_probability_percent: int | None


@dataclass(frozen=True, slots=True)
class CycleRow:
    id: int
    boss_id: int
    expected_at: int | None
    source: Source
    probable: bool
    delay_seconds: int
    reported_defeat_at: int | None
    assumed_defeat_at: int | None
    basis_cycle_id: int | None
    basis_expected_at: int | None
    non_appearance_at: int | None
    superseded_at: int | None
    reset_id: int | None


@dataclass(frozen=True, slots=True)
class Settings:
    guild_id: int
    server_label: str
    notification_channel_id: int | None
    notification_role_id: int | None
    dashboard_channel_id: int | None
    dashboard_message_id: int | None
    dashboard_generation: int


@dataclass(frozen=True, slots=True)
class DeliveryRow:
    cycle_id: int
    status: str
    attempts: int
    next_retry_at: int | None
    last_error: str | None
    message_id: int | None


_BOSS = ", ".join(BossRow.__slots__)
_CYCLE = ", ".join(CycleRow.__slots__)
_SETTINGS = ", ".join(Settings.__slots__)
_DELIVERY = ", ".join(DeliveryRow.__slots__)
_CLEANUP = "message_id, channel_id, attempts, last_error, kind, author_id, edited_at, generation"


def _boss(row: sqlite3.Row) -> BossRow:
    values = dict(row)
    values["suspended"] = bool(values["suspended"])
    values["maintenance_included"] = bool(values["maintenance_included"])
    return BossRow(**values)


def _cycle(row: sqlite3.Row) -> CycleRow:
    values = dict(row)
    values["probable"] = bool(values["probable"])
    values["source"] = Source(values["source"])
    return CycleRow(**values)


class CleanupKind(StrEnum):
    # The bot's own public success message for a player action.
    FEEDBACK = "feedback"
    # The bot's own temporary reply to a name typed in the panel channel.
    SEARCH_REPLY = "search_reply"
    # A member's own name message, selected by that member; checked again before deletion.
    SEARCH_QUERY = "search_query"


@dataclass(frozen=True, slots=True)
class CleanupRow:
    """A message that still has to be deleted."""

    message_id: int
    channel_id: int
    attempts: int
    last_error: str | None
    kind: CleanupKind = CleanupKind.FEEDBACK
    author_id: int | None = None
    edited_at: int | None = None
    generation: int | None = None


class Repository:
    def __init__(self, connection: sqlite3.Connection, guild_id: int) -> None:
        self._db = connection
        self.guild_id = guild_id

    # Settings

    def settings(self) -> Settings:
        row = self._db.execute(
            f"SELECT {_SETTINGS} FROM guild_settings WHERE guild_id = ?",  # noqa: S608
            (self.guild_id,),
        ).fetchone()
        return Settings(**dict(row))

    def ensure_guild(self, server_label: str, now: int) -> bool:
        """Create the guild row or update its label; report whether an existing label changed."""
        row = self._db.execute(
            "SELECT server_label FROM guild_settings WHERE guild_id = ?", (self.guild_id,)
        ).fetchone()
        if row is None:
            self._db.execute(
                "INSERT INTO guild_settings (guild_id, server_label, updated_at) VALUES (?, ?, ?)",
                (self.guild_id, server_label, now),
            )
            return False
        if row["server_label"] == server_label:
            return False
        self.update_settings(now, server_label=server_label)
        return True

    def update_settings(self, now: int, **values: int | str | None) -> None:
        self._update("guild_settings", "guild_id", self.guild_id, {**values, "updated_at": now})

    # Bosses

    def boss(self, boss_id: int) -> BossRow | None:
        row = self._db.execute(
            f"SELECT {_BOSS} FROM bosses"  # noqa: S608
            " WHERE id = ? AND guild_id = ? AND deleted_at IS NULL",
            (boss_id, self.guild_id),
        ).fetchone()
        return _boss(row) if row else None

    def bosses(self) -> list[BossRow]:
        rows = self._db.execute(
            f"SELECT {_BOSS} FROM bosses"  # noqa: S608
            " WHERE guild_id = ? AND deleted_at IS NULL ORDER BY normalized_name",
            (self.guild_id,),
        )
        return [_boss(row) for row in rows]

    def name_taken(self, normalized_name: str, except_id: int | None = None) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM bosses WHERE guild_id = ? AND normalized_name = ?"
            " AND deleted_at IS NULL AND id IS NOT ?",
            (self.guild_id, normalized_name, except_id),
        ).fetchone()
        return row is not None

    def insert_boss(
        self,
        name: str,
        normalized_name: str,
        respawn: int,
        override: int | None,
        now: int,
        *,
        initial_delay: int | None = None,
        included: bool = True,
        probability: int | None = None,
    ) -> int:
        cursor = self._db.execute(
            "INSERT INTO bosses (guild_id, name, normalized_name, respawn_seconds,"
            " delay_override_seconds, initial_delay_seconds, maintenance_included,"
            " appearance_probability_percent, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                self.guild_id,
                name,
                normalized_name,
                respawn,
                override,
                initial_delay,
                int(included),
                probability,
                now,
                now,
            ),
        )
        return int(cursor.lastrowid or 0)

    def set_first_cycle(self, boss_id: int, cycle_id: int) -> None:
        self._update("bosses", "id", boss_id, {"current_cycle_id": cycle_id})

    def change_boss(
        self, boss: BossRow, now: int, *, human: bool, **values: int | str | None
    ) -> None:
        """Compare-and-set against the revision that was read; only humans move the marker."""
        values = {
            **values,
            "revision": boss.revision + 1,
            "human_revision": boss.human_revision + int(human),
            "updated_at": now,
        }
        columns = ", ".join(f"{name} = ?" for name in values)
        cursor = self._db.execute(
            f"UPDATE bosses SET {columns} WHERE id = ? AND revision = ?",  # noqa: S608
            (*values.values(), boss.id, boss.revision),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("boss changed outside the serialized database worker")

    # Cycles

    def cycle(self, cycle_id: int | None) -> CycleRow | None:
        row = self._db.execute(
            f"SELECT {_CYCLE} FROM cycles WHERE id = ?",  # noqa: S608
            (cycle_id,),
        ).fetchone()
        return _cycle(row) if row else None

    def insert_cycle(
        self,
        boss_id: int,
        expected_at: int | None,
        source: Source,
        delay: int,
        now: int,
        *,
        reported_defeat_at: int | None = None,
        assumed_defeat_at: int | None = None,
        basis: CycleRow | None = None,
        reset_id: int | None = None,
    ) -> CycleRow:
        (last,) = self._db.execute("SELECT ifnull(max(id), 0) FROM cycles").fetchone()
        cursor = self._db.execute(
            "INSERT INTO cycles (id, boss_id, expected_at, source, probable, delay_seconds,"
            " reported_defeat_at, assumed_defeat_at, basis_cycle_id, basis_expected_at, created_at,"
            " reset_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                new_occurrence_id(now, last),
                boss_id,
                expected_at,
                source.value,
                int(source is Source.ASSUMED_DEFEAT),
                delay,
                reported_defeat_at,
                assumed_defeat_at,
                basis.id if basis else None,
                basis.expected_at if basis else None,
                now,
                reset_id,
            ),
        )
        created = self.cycle(cursor.lastrowid)
        if created is None:
            raise RuntimeError("inserted cycle cannot be read back")
        return created

    def supersede(self, cycle_id: int, reason: str, by: int | None, now: int) -> None:
        values = {"superseded_at": now, "superseded_reason": reason, "superseded_by": by}
        self._update("cycles", "id", cycle_id, values)

    def mark_not_appeared(self, cycle_id: int, actor_id: int, now: int) -> None:
        """Record the report and make the targeted occurrence the boss's current one again."""
        values = {
            "non_appearance_at": now,
            "non_appearance_actor_id": actor_id,
            "superseded_at": None,
            "superseded_reason": None,
            "superseded_by": None,
        }
        self._update("cycles", "id", cycle_id, values)

    # Maintenance resets

    def last_reset_anchor(self) -> int | None:
        row = self._db.execute(
            "SELECT max(maintenance_end) AS anchor FROM maintenance_resets WHERE guild_id = ?",
            (self.guild_id,),
        ).fetchone()
        return None if row["anchor"] is None else int(row["anchor"])

    def insert_reset(
        self,
        maintenance_end: int,
        actor_id: int,
        interaction_id: int,
        now: int,
        summary: Mapping[str, Any],
    ) -> int:
        cursor = self._db.execute(
            "INSERT INTO maintenance_resets (guild_id, maintenance_end, actor_id, interaction_id,"
            " applied_at, summary_json) VALUES (?, ?, ?, ?, ?, ?)",
            (
                self.guild_id,
                maintenance_end,
                actor_id,
                interaction_id,
                now,
                json.dumps(summary, ensure_ascii=False, sort_keys=True),
            ),
        )
        return int(cursor.lastrowid or 0)

    # Deliveries

    def delivery(self, cycle_id: int) -> DeliveryRow | None:
        row = self._db.execute(
            f"SELECT {_DELIVERY} FROM notification_delivery WHERE cycle_id = ?",  # noqa: S608
            (cycle_id,),
        ).fetchone()
        return DeliveryRow(**dict(row)) if row else None

    def close_delivery(self, cycle_id: int, status: str, now: int, *, create: bool) -> None:
        """End a delivery that has not been sent. `create` records a warning never attempted."""
        self._db.execute(
            "UPDATE notification_delivery SET status = ?, next_retry_at = NULL, updated_at = ?"
            " WHERE cycle_id = ? AND status = 'pending'",
            (status, now, cycle_id),
        )
        if create:
            self._db.execute(
                "INSERT INTO notification_delivery (cycle_id, status, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT (cycle_id) DO NOTHING",
                (cycle_id, status, now),
            )

    def copy_sent_delivery(self, source_id: int, target_id: int, now: int) -> None:
        self._db.execute(
            "INSERT INTO notification_delivery"
            " (cycle_id, status, attempts, message_id, sent_at, updated_at)"
            " SELECT ?, status, 0, message_id, sent_at, ? FROM notification_delivery"
            " WHERE cycle_id = ? AND status = 'sent'",
            (target_id, now, source_id),
        )

    def due_cycles(self, now: int, notice: int) -> list[int]:
        rows = self._db.execute(
            "SELECT c.id FROM bosses b JOIN cycles c ON c.id = b.current_cycle_id"
            " LEFT JOIN notification_delivery d ON d.cycle_id = c.id"
            " WHERE b.guild_id = ? AND b.deleted_at IS NULL AND b.suspended = 0"
            " AND c.expected_at > ? AND c.expected_at - ? <= ?"
            " AND (d.cycle_id IS NULL OR (d.status = 'pending' AND d.next_retry_at <= ?))"
            " ORDER BY c.expected_at, b.id",
            (self.guild_id, now, notice, now, now),
        )
        return [row["id"] for row in rows]

    def oldest_unsent_window(self, now: int, notice: int) -> int | None:
        """When the oldest still open, unsent warning window began."""
        row = self._db.execute(
            "SELECT min(c.expected_at - ?) AS opened FROM bosses b"
            " JOIN cycles c ON c.id = b.current_cycle_id"
            " LEFT JOIN notification_delivery d ON d.cycle_id = c.id"
            " WHERE b.guild_id = ? AND b.deleted_at IS NULL AND b.suspended = 0"
            " AND c.expected_at > ? AND c.expected_at - ? <= ?"
            " AND (d.cycle_id IS NULL OR d.status = 'pending')",
            (notice, self.guild_id, now, notice, now),
        ).fetchone()
        return None if row["opened"] is None else int(row["opened"])

    def warnings_failing(self, now: int) -> bool:
        """Whether the latest warnings all failed for good (specification section 4.2)."""
        _, failing = self._warning_evidence(now)
        return failing

    def _warning_evidence(self, now: int) -> tuple[list[int], bool]:
        """The occurrences that decide whether warnings are failing, and the decision.

        These are the latest failures up to the last delivered warning or the threshold, so there
        are never more of them than the threshold.

        Warnings are ordered by the end of their window. One counts as failed if it was not
        delivered by then and its last attempt was refused. Never attempted ones, those that only
        lacked a connection and those superseded before their time say nothing.
        """
        rows = self._db.execute(
            "SELECT d.cycle_id, d.status, d.last_error FROM notification_delivery d"
            " JOIN cycles c ON c.id = d.cycle_id JOIN bosses b ON b.id = c.boss_id"
            " WHERE b.guild_id = ? AND (d.status = 'sent' OR (d.last_error IS NOT NULL"
            " AND c.expected_at <= ?"
            " AND (c.superseded_at IS NULL OR c.superseded_at >= c.expected_at)))"
            " ORDER BY c.expected_at DESC, d.status = 'sent' DESC",
            (self.guild_id, now),
        )
        failed: list[int] = []
        for row in rows:
            if row["status"] == "sent":
                return [*failed, row["cycle_id"]], False
            if not is_temporary(row["last_error"]):
                failed.append(row["cycle_id"])
            if len(failed) == SUSTAINED_FAILURES:
                return failed, True
        return failed, False

    def start_attempt(self, cycle_id: int, next_retry_at: int, now: int) -> None:
        self._db.execute(
            "INSERT INTO notification_delivery"
            " (cycle_id, status, attempts, next_retry_at, updated_at) VALUES (?, 'pending', 1, ?, ?)"
            # Until this attempt has a result of its own, the result of the last one is unknown.
            " ON CONFLICT (cycle_id) DO UPDATE SET attempts = attempts + 1, last_error = NULL,"
            " next_retry_at = excluded.next_retry_at, updated_at = excluded.updated_at",
            (cycle_id, next_retry_at, now),
        )

    def finish_attempt(self, cycle_id: int, message_id: int, now: int) -> None:
        """Record what was sent, even if the cycle was superseded while it was in flight."""
        self._db.execute(
            "UPDATE notification_delivery SET status = 'sent', message_id = ?, sent_at = ?,"
            " next_retry_at = NULL, last_error = NULL, updated_at = ? WHERE cycle_id = ?",
            (message_id, now, now, cycle_id),
        )

    def fail_attempt(self, cycle_id: int, error: str, next_retry_at: int, now: int) -> None:
        self._db.execute(
            "UPDATE notification_delivery SET last_error = ?, updated_at = ?,"
            " next_retry_at = CASE status WHEN 'pending' THEN ? END WHERE cycle_id = ?",
            (error, now, next_retry_at, cycle_id),
        )

    def retry_pending_now(self, now: int) -> None:
        self._db.execute(
            "UPDATE notification_delivery SET next_retry_at = ? WHERE status = 'pending'", (now,)
        )

    # Audit and idempotency

    def audit(
        self,
        operation: str,
        now: int,
        *,
        actor_id: int | None = None,
        interaction_id: int | None = None,
        boss_id: int | None = None,
        cycle_id: int | None = None,
        before: Mapping[str, Any] | None = None,
        after: Mapping[str, Any] | None = None,
    ) -> None:
        before_json = None if before is None else json.dumps(before, ensure_ascii=False)
        after_json = None if after is None else json.dumps(after, ensure_ascii=False)
        self._db.execute(
            "INSERT INTO action_audit (guild_id, actor_id, operation, boss_id, cycle_id,"
            " before_json, after_json, interaction_id, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                self.guild_id,
                actor_id,
                operation,
                boss_id,
                cycle_id,
                before_json,
                after_json,
                interaction_id,
                now,
            ),
        )

    def already_processed(self, interaction_id: int) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM processed_interactions WHERE interaction_id = ?", (interaction_id,)
        ).fetchone()
        return row is not None

    def mark_processed(self, interaction_id: int, outcome: str, now: int) -> None:
        self._db.execute(
            "INSERT INTO processed_interactions (interaction_id, outcome, created_at)"
            " VALUES (?, ?, ?)",
            (interaction_id, outcome, now),
        )

    # Temporary panel messages

    def schedule_cleanup(
        self,
        channel_id: int,
        message_id: int,
        delete_at: int,
        kind: CleanupKind = CleanupKind.FEEDBACK,
        *,
        author_id: int | None = None,
        edited_at: int | None = None,
        generation: int | None = None,
    ) -> None:
        """Record a message for deletion. Recording it again can only make it due sooner."""
        self._db.execute(
            "INSERT INTO feedback_cleanup (message_id, guild_id, channel_id, delete_at,"
            " next_attempt_at, kind, author_id, edited_at, generation)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (message_id) DO UPDATE SET"
            " delete_at = min(delete_at, excluded.delete_at),"
            " next_attempt_at = min(next_attempt_at, excluded.next_attempt_at)",
            (
                message_id,
                self.guild_id,
                channel_id,
                delete_at,
                delete_at,
                kind.value,
                author_id,
                edited_at,
                generation,
            ),
        )

    def due_cleanups(self, now: int, limit: int) -> list[CleanupRow]:
        rows = self._db.execute(
            f"SELECT {_CLEANUP} FROM feedback_cleanup"  # noqa: S608
            " WHERE guild_id = ? AND next_attempt_at <= ? ORDER BY next_attempt_at LIMIT ?",
            (self.guild_id, now, limit),
        )
        found = []
        for row in rows:
            values = dict(row)
            values["kind"] = CleanupKind(values["kind"])
            found.append(CleanupRow(**values))
        return found

    def cleanup_ids(self) -> frozenset[int]:
        """Every message recorded for deletion, whether or not it is due."""
        rows = self._db.execute(
            "SELECT message_id FROM feedback_cleanup WHERE guild_id = ?", (self.guild_id,)
        )
        return frozenset(row["message_id"] for row in rows)

    def finish_cleanup(self, message_id: int) -> None:
        self._db.execute("DELETE FROM feedback_cleanup WHERE message_id = ?", (message_id,))

    def postpone_cleanup(self, message_id: int, next_attempt_at: int, error: str) -> None:
        self._db.execute(
            "UPDATE feedback_cleanup SET attempts = attempts + 1, next_attempt_at = ?,"
            " last_error = ? WHERE message_id = ?",
            (next_attempt_at, error, message_id),
        )

    # Retention

    def prune(self, now: int, history_before: int, interactions_before: int, limit: int) -> int:
        """Delete one bounded batch of old history. Current cycles and their basis always stay,
        and so do the few warnings that decide whether warnings are failing: only a delivered
        one may end that state, not the passing of time."""
        evidence, _ = self._warning_evidence(now)
        deleted = self._db.execute(
            "DELETE FROM cycles WHERE id IN (SELECT c.id FROM cycles c"
            " WHERE c.superseded_at < ? AND c.id NOT IN (SELECT value FROM json_each(?))"
            " AND NOT EXISTS (SELECT 1 FROM bosses b WHERE b.current_cycle_id = c.id)"
            " AND NOT EXISTS (SELECT 1 FROM cycles n JOIN bosses b ON b.current_cycle_id = n.id"
            "                 WHERE n.basis_cycle_id = c.id) LIMIT ?)",
            (history_before, json.dumps(evidence), limit),
        ).rowcount
        deleted += self._db.execute(
            "DELETE FROM action_audit WHERE id IN"
            " (SELECT id FROM action_audit WHERE created_at < ? LIMIT ?)",
            (history_before, limit),
        ).rowcount
        deleted += self._db.execute(
            "DELETE FROM processed_interactions WHERE interaction_id IN"
            " (SELECT interaction_id FROM processed_interactions WHERE created_at < ? LIMIT ?)",
            (interactions_before, limit),
        ).rowcount
        return deleted

    def _update(self, table: str, key: str, key_value: int, values: Mapping[str, Any]) -> None:
        # Table and column names come from this module only; values are always bound.
        columns = ", ".join(f"{name} = ?" for name in values)
        self._db.execute(
            f"UPDATE {table} SET {columns} WHERE {key} = ?",  # noqa: S608
            (*values.values(), key_value),
        )

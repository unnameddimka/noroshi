"""Durable state of five-minute warnings. No network access happens in here."""

from __future__ import annotations

import math
import sqlite3

from noroshi.application.ports import Alert, Clock
from noroshi.domain.limits import NOTICE_SECONDS
from noroshi.domain.probability import applicable_probability
from noroshi.domain.schedule import alert_due
from noroshi.storage.database import Database, transaction
from noroshi.storage.repository import Repository

# An attempt without a recorded result (crash, ambiguous network failure) is repeated after this.
UNRESOLVED_RETRY_SECONDS = 45
PERMANENT_RETRY_SECONDS = 60
FIRST_BACKOFF_SECONDS = 5
MAX_BACKOFF_SECONDS = 40


class AlertOutbox:
    def __init__(self, database: Database, clock: Clock, guild_id: int) -> None:
        self._db = database
        self._clock = clock
        self._guild_id = guild_id

    async def due(self) -> list[int]:
        """Current cycles inside their window that still need a warning. Empty without a channel."""
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> list[int]:
            repo = Repository(db, self._guild_id)
            if repo.settings().notification_channel_id is None:
                return []
            return repo.due_cycles(now, NOTICE_SECONDS)

        return await self._db.run(work)

    async def begin(self, cycle_id: int) -> Alert | None:
        """Revalidate right before sending and record the attempt; None if no longer wanted."""

        def work(db: sqlite3.Connection) -> Alert | None:
            now = self._clock.now()  # not earlier: this work may have waited for the database
            repo = Repository(db, self._guild_id)
            with transaction(db):
                settings = repo.settings()
                cycle = repo.cycle(cycle_id)
                boss = repo.boss(cycle.boss_id) if cycle else None
                delivery = repo.delivery(cycle_id)
                if (
                    settings.notification_channel_id is None
                    or cycle is None
                    or boss is None
                    or boss.suspended
                    or boss.current_cycle_id != cycle_id
                    or cycle.expected_at is None
                    or not alert_due(cycle.expected_at, now)
                    or (delivery is not None and delivery.status != "pending")
                ):
                    return None
                repo.start_attempt(cycle_id, now + UNRESOLVED_RETRY_SECONDS, now)
                return Alert(
                    cycle_id=cycle_id,
                    boss_name=boss.name,
                    expected_at=cycle.expected_at,
                    probable=cycle.probable,
                    server_label=settings.server_label,
                    channel_id=settings.notification_channel_id,
                    role_id=settings.notification_role_id,
                    now=now,
                    probability=applicable_probability(
                        boss.appearance_probability_percent, cycle.source
                    ),
                )

        return await self._db.run(work)

    async def sent(self, cycle_id: int, message_id: int) -> None:
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> None:
            with transaction(db):
                Repository(db, self._guild_id).finish_attempt(cycle_id, message_id, now)

        await self._db.run(work)

    async def failed(
        self, cycle_id: int, category: str, *, transient: bool, retry_after: float | None = None
    ) -> None:
        """Schedule the next attempt. It only happens while the window is still open."""
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> None:
            repo = Repository(db, self._guild_id)
            with transaction(db):
                delivery = repo.delivery(cycle_id)
                attempts = delivery.attempts if delivery else 1
                wait = PERMANENT_RETRY_SECONDS
                if transient:
                    backoff = FIRST_BACKOFF_SECONDS * 2 ** min(attempts - 1, 10)
                    wait = max(min(backoff, MAX_BACKOFF_SECONDS), math.ceil(retry_after or 0))
                repo.fail_attempt(cycle_id, category, now + wait, now)

        await self._db.run(work)

    async def oldest_unsent_window(self) -> int | None:
        now = self._clock.now()
        return await self._db.run(
            lambda db: Repository(db, self._guild_id).oldest_unsent_window(now, NOTICE_SECONDS)
        )

"""Use cases on a real temporary SQLite file, driven by a fake clock."""

from __future__ import annotations

import itertools
import sqlite3
from pathlib import Path
from typing import Any

from noroshi.application.alerts import AlertOutbox
from noroshi.application.model import (
    Actor,
    BossView,
    Committed,
    ConfirmationNeeded,
    CorrectEstimate,
    Outcome,
    ReportDefeat,
    ReportNonAppearance,
    ResetApplied,
    ResetPreview,
)
from noroshi.application.tracker import Tracker
from noroshi.domain.timeinput import DefeatTime
from noroshi.storage.database import Database
from tests.support import ADMIN, GUILD, PLAYER, SERVER, FakeClock, jst

START = "2026-12-17 12:00"
HOUR = 3600


class Rig:
    def __init__(self, path: Path, clock: FakeClock | None = None) -> None:
        self.path = path
        self.clock = clock or FakeClock(START)
        self._interactions = itertools.count(500_001)

    async def start(self, default_delay: int = 30) -> None:
        self.db = Database(self.path)
        await self.db.open(self.clock.now())
        self.tracker = Tracker(self.db, self.clock, GUILD, default_delay)
        self.outbox = AlertOutbox(self.db, self.clock, GUILD)
        await self.tracker.ensure_guild(SERVER)

    async def stop(self) -> None:
        await self.db.close()

    async def restart(self, default_delay: int = 30) -> None:
        await self.stop()
        await self.start(default_delay)

    def actor(self, user: int = PLAYER, *, admin: bool = False, guild: int | None = GUILD) -> Actor:
        return Actor(user, guild, admin, next(self._interactions))

    def admin(self) -> Actor:
        return self.actor(ADMIN, admin=True)

    async def add(
        self,
        name: str = "タラキン",
        at: str = "2026-12-17 13:00",
        hours: float = 1,
        delay: int | None = None,
        *,
        initial: float | None = None,
        included: bool = True,
        probability: int | None = None,
    ) -> BossView:
        return await self.tracker.register(
            self.admin(),
            name,
            round(hours * HOUR),
            jst(at),
            delay,
            initial_delay=None if initial is None else round(initial * HOUR),
            included=included,
            probability=probability,
        )

    async def preview(self, end: str, actor: Actor | None = None) -> ResetPreview:
        return await self.tracker.preview_reset(actor or self.admin(), jst(end))

    async def reset(self, end: str) -> ResetApplied:
        """Preview and confirm a maintenance reset at once."""
        preview = await self.preview(end)
        assert preview.token, preview
        applied = await self.tracker.confirm_reset(self.admin(), preview.token)
        assert isinstance(applied, ResetApplied), applied
        return applied

    async def view(self, boss: BossView) -> BossView:
        return await self.tracker.boss(self.actor(), boss.id)

    async def defeat_now(self, boss: BossView, actor: Actor | None = None, **kw: Any) -> Outcome:
        action = ReportDefeat(boss.id, DefeatTime(self.clock.now(), manual=False))
        return await self.tracker.submit(actor or self.actor(), action, **kw)

    async def defeat_at(self, boss: BossView, at: str, **kw: Any) -> Outcome:
        action = ReportDefeat(boss.id, DefeatTime(jst(at), manual=True))
        return await self.tracker.submit(self.actor(), action, **kw)

    async def correct(self, boss: BossView, at: str | int, **kw: Any) -> Outcome:
        instant = jst(at) if isinstance(at, str) else at
        return await self.tracker.submit(self.actor(), CorrectEstimate(boss.id, instant), **kw)

    async def not_appeared(self, boss: BossView, **kw: Any) -> Outcome:
        return await self.tracker.submit(self.actor(), ReportNonAppearance(boss.id), **kw)

    async def confirm(
        self, outcome: Outcome, user: int = PLAYER, *, admin: bool = False
    ) -> BossView:
        assert isinstance(outcome, ConfirmationNeeded), outcome
        done = await self.tracker.confirm(self.actor(user, admin=admin), outcome.token)
        assert isinstance(done, Committed), done
        return done.boss

    async def rows(self, sql: str, *values: Any) -> list[dict[str, Any]]:
        def work(db: sqlite3.Connection) -> list[dict[str, Any]]:
            return [dict(row) for row in db.execute(sql, values)]

        return await self.db.run(work)

    async def scalar(self, sql: str, *values: Any) -> Any:
        rows = await self.rows(sql, *values)
        return next(iter(rows[0].values()))

    async def execute(self, sql: str, *values: Any) -> None:
        await self.db.run(lambda db: db.execute(sql, values) and None)

    async def dump(self) -> dict[str, list[dict[str, Any]]]:
        """Everything that describes tracking state, to prove that nothing changed."""
        tables = ["bosses", "cycles", "notification_delivery", "action_audit", "guild_settings"]
        return {table: await self.rows(f"SELECT * FROM {table} ORDER BY 1") for table in tables}

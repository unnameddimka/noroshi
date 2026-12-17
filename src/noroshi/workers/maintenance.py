"""Daily backup and bounded retention."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from noroshi.application.ports import Clock
from noroshi.application.tracker import Tracker
from noroshi.storage import backup
from noroshi.workers.health import Health

log = logging.getLogger(__name__)

CHECK_SECONDS = 600
DAY_SECONDS = 86_400


class Maintenance:
    def __init__(
        self,
        tracker: Tracker,
        clock: Clock,
        health: Health,
        *,
        db_path: Path,
        backup_dir: Path,
        backup_days: int,
        history_days: int,
        interaction_days: int,
    ) -> None:
        self._tracker = tracker
        self._clock = clock
        self._health = health
        self._db_path = db_path
        self._backup_dir = backup_dir
        self._backup_days = backup_days
        self._history_days = history_days
        self._interaction_days = interaction_days

    async def run_once(self) -> None:
        removed = await self._tracker.prune(self._history_days, self._interaction_days)
        if removed:
            log.info("old history removed", extra={"rows": removed})
        # Outside the database thread: copying must not delay reports and alerts.
        await asyncio.to_thread(self._back_up)

    def _back_up(self) -> None:
        now = self._clock.now()
        try:
            latest = backup.latest_backup(self._backup_dir)
            # A backup "from the future" means that the clock was wrong; do not wait for it.
            if latest is None or not 0 <= now - latest < DAY_SECONDS:
                saved = backup.create_backup(self._db_path, self._backup_dir, backup.DAILY, now)
                latest = now
                removed = backup.prune_backups(self._backup_dir, self._backup_days, now)
                log.info("backup created", extra={"backup": saved.name, "removed": len(removed)})
            self._health.last_backup_at = latest
            self._health.backup_problem = None
        except (backup.BackupError, OSError) as error:
            self._health.backup_problem = type(error).__name__
            log.error("backup failed", extra={"error": str(error)})

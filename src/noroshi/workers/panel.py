"""Keeps the pinned panel current without flooding Discord."""

from __future__ import annotations

import asyncio
import logging
from typing import Protocol

log = logging.getLogger(__name__)

COALESCE_SECONDS = 2.0


class Panel(Protocol):
    problem: str | None

    async def publish(self, *, repair: bool = False) -> None: ...


class PanelWorker:
    def __init__(
        self,
        panel: Panel,
        available: asyncio.Event,
        *,
        refresh_seconds: float,
    ) -> None:
        self._panel = panel
        self._available = available
        self._refresh_seconds = refresh_seconds
        self._wanted = asyncio.Event()
        self._first = True

    def request(self) -> None:
        """Ask for an update soon. Requests that arrive together cause one update."""
        self._wanted.set()

    async def run(self) -> None:
        while True:
            # The first time, wait until Discord is ready and then repair whatever changed while
            # the application was not running.
            await self._available.wait()
            if not self._first:
                try:
                    async with asyncio.timeout(self._refresh_seconds):
                        await self._wanted.wait()
                except TimeoutError:
                    pass
                await asyncio.sleep(COALESCE_SECONDS)
            self._wanted.clear()
            try:
                await self._panel.publish(repair=self._first or self._panel.problem is not None)
            except Exception:
                log.exception("panel update failed")
            self._first = False

"""Tells the members once that the bot was updated (specification section 4.3).

What was announced is remembered in a small file next to the database, so that neither a restored
backup nor a rollback repeats it. Missing an announcement is acceptable, repeating one is not:
an attempt is recorded before the request, and one without a clear result counts as announced.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Final, Protocol

from noroshi.application.ports import Clock, DeliveryError
from noroshi.application.tracker import Tracker
from noroshi.domain.delivery import not_accepted
from noroshi.release import order

log = logging.getLogger(__name__)

FILE_NAME: Final = "announcement.json"
VERSION: Final = 1
# How long after the first attempt a refused announcement is tried again.
RETRY_SECONDS: Final = 3600
FIRST_BACKOFF_SECONDS: Final = 30
MAX_BACKOFF_SECONDS: Final = 600
SEND_TIMEOUT_SECONDS: Final = 30.0
POLL_SECONDS: Final = 1.0


@dataclass(frozen=True, slots=True)
class Record:
    """The newest announced release, and the one whose announcement is not finished."""

    announced: str | None = None
    unfinished: str | None = None
    first_attempt_at: int | None = None
    # Set before a request and cleared by its result: still set means that the result is unknown.
    attempting: bool = False


class UnreadableError(Exception):
    """The record exists but cannot be used."""


class AnnouncementGateway(Protocol):
    def available(self) -> bool:
        """Whether Discord is currently usable."""

    async def announce_release(self, channel_id: int, release: str) -> None:
        """Send the announcement, or raise DeliveryError."""


def read(path: Path) -> Record | None:
    """The record, or None if there is none."""
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise UnreadableError(type(error).__name__) from None
    try:
        if data["version"] != VERSION:
            raise ValueError
        record = Record(
            data["announced"], data["unfinished"], data["first_attempt_at"], data["attempting"]
        )
        for release in (record.announced, record.unfinished):
            if release is not None:
                order(release)
        if type(record.attempting) is not bool or (
            record.first_attempt_at is not None and type(record.first_attempt_at) is not int
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise UnreadableError("content") from None
    return record


def write(path: Path, record: Record) -> None:
    """Replace the record so that it is complete and on the disk, or raise OSError."""
    partial = path.with_name(path.name + ".partial")
    with partial.open("w", encoding="utf-8") as file:
        json.dump({"version": VERSION, **asdict(record)}, file, indent=1)
        file.flush()
        os.fsync(file.fileno())
    os.replace(partial, path)
    if os.name == "posix":
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


class Announcement:
    def __init__(
        self,
        tracker: Tracker,
        gateway: AnnouncementGateway,
        clock: Clock,
        db_path: Path,
        release: str,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._tracker = tracker
        self._gateway = gateway
        self._clock = clock
        self._db_path = db_path
        self._path = db_path.with_name(FILE_NAME)
        self._release = release
        self._sleep = sleep

    def prepare(self) -> None:
        """Recognize a first installation. Has to run before the database is created."""
        if self._db_path.exists() or self._path.exists():
            return
        try:
            write(self._path, Record(announced=self._release))
        except OSError as error:
            log.warning("announcement not recorded", extra={"error": type(error).__name__})

    async def run(self) -> None:
        """Announce this release if that has not been done. Returns when there is nothing left to
        do, and never raises: nothing else may depend on it."""
        try:
            await self._announce()
        except OSError as error:
            # Without a record nothing is sent, as it could not be prevented from repeating.
            log.warning("update not announced", extra={"error": type(error).__name__})
        except Exception:
            log.exception("update not announced")

    async def _announce(self) -> None:
        try:
            record = await asyncio.to_thread(read, self._path) or Record()
        except UnreadableError as error:
            log.warning("announcement record is unreadable", extra={"error": str(error)})
            await self._finish()
            return
        current = order(self._release)
        # After a rollback, the newer release may have been announced or may still be waiting.
        known = [release for release in (record.announced, record.unfinished) if release]
        if any(order(release) > current for release in known) or record.announced == self._release:
            return
        if record.unfinished != self._release:
            if (await self._tracker.settings()).notification_channel_id is None:
                await self._finish()
                return
            record = Record(announced=record.announced, unfinished=self._release)
            await self._save(record)
        if record.attempting:
            log.warning("result of the announcement is unknown; it is not repeated")
            await self._finish()
            return
        await self._send(record)

    async def _send(self, record: Record) -> None:
        pause: float = FIRST_BACKOFF_SECONDS
        while True:
            while not self._gateway.available():
                await self._sleep(POLL_SECONDS)
            now = self._clock.now()
            first = now if record.first_attempt_at is None else record.first_attempt_at
            if now - first > RETRY_SECONDS:
                log.warning("update not announced: it was refused for too long")
                await self._finish()
                return
            channel_id = (await self._tracker.settings()).notification_channel_id
            if channel_id is None:
                await self._finish()
                return
            await self._save(replace(record, first_attempt_at=first, attempting=True))
            try:
                async with asyncio.timeout(SEND_TIMEOUT_SECONDS):
                    await self._gateway.announce_release(channel_id, self._release)
            except DeliveryError as error:
                failure = error
            except TimeoutError:
                failure = DeliveryError("timeout")
            else:
                await self._finish()
                log.info("update announced", extra={"release": self._release})
                return
            details = {"error": failure.category, "fields": list(failure.fields)}
            if not not_accepted(failure.category):
                log.warning("result of the announcement is unknown", extra=details)
                await self._finish()
                return
            log.warning("announcement refused; trying again", extra=details)
            record = replace(record, first_attempt_at=first, attempting=False)
            await self._save(record)
            await self._sleep(max(pause, failure.retry_after or 0))
            pause = min(pause * 2, MAX_BACKOFF_SECONDS)

    async def _finish(self) -> None:
        await self._save(Record(announced=self._release))

    async def _save(self, record: Record) -> None:
        await asyncio.to_thread(write, self._path, record)

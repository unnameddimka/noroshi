"""The five-second heartbeat: advance timers and send due alerts."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import replace
from typing import Protocol

from noroshi.application.alerts import AlertOutbox
from noroshi.application.ports import AlertGateway, Clock, DeliveryError
from noroshi.application.tracker import Tracker
from noroshi.storage.repository import CleanupKind, CleanupRow
from noroshi.workers.health import Health

log = logging.getLogger(__name__)

MAX_CONCURRENT_SENDS = 5
SEND_TIMEOUT_SECONDS = 30.0
TICK_TIMEOUT_SECONDS = 60.0
# Give up, so that the container restarts, when nothing has worked for this long.
FATAL_AFTER_SECONDS = 120.0
# A member's query is given up after this many failed attempts; it simply stays in the channel.
MAX_QUERY_ATTEMPTS = 10


class WorkerFailedError(Exception):
    """A worker cannot continue. The process should end with an error."""


class SchedulerGateway(AlertGateway, Protocol):
    def connected(self) -> bool:
        """Whether the Discord connection is alive."""

    async def delete_own_message(self, channel_id: int, message_id: int) -> None:
        """Make sure a temporary message is gone, or raise DeliveryError."""

    async def delete_member_query(self, cleanup: CleanupRow) -> bool:
        """Delete a selected query if it is unchanged; False if it was left alone."""


class Scheduler:
    def __init__(
        self,
        tracker: Tracker,
        outbox: AlertOutbox,
        gateway: SchedulerGateway,
        clock: Clock,
        health: Health,
        *,
        tick_seconds: float,
        on_change: Callable[[], None],
        on_tick: Callable[[], None],
        panel_kept: Callable[[], AbstractAsyncContextManager[object]],
        fatal_after: float = FATAL_AFTER_SECONDS,
    ) -> None:
        self._tracker = tracker
        self._outbox = outbox
        self._gateway = gateway
        self._clock = clock
        self._health = health
        self._tick_seconds = tick_seconds
        self._on_change = on_change
        self._on_tick = on_tick
        # Keeps the panel where it is: a move waits until the block is left.
        self._panel_kept = panel_kept
        self._fatal_after = fatal_after
        self._unresolved: set[int] = set()
        self._failing = False
        # The refusal that was logged last, to log it once and not on every attempt.
        self._refusal: tuple[str, ...] | None = None
        self._sending: dict[int, asyncio.Task[None]] = {}
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_SENDS)

    async def run(self) -> None:
        """Tick until cancelled. Single failures are survived, a lasting one is fatal."""
        loop = asyncio.get_running_loop()
        last_success = loop.time()
        while True:
            started = loop.time()
            try:
                async with asyncio.timeout(TICK_TIMEOUT_SECONDS):
                    await self.tick()
                last_success = loop.time()
            except Exception as error:
                self._health.database_ok = False
                log.exception("scheduler tick failed")
                if loop.time() - last_success >= self._fatal_after:
                    raise WorkerFailedError("the scheduler keeps failing") from error
            self._on_tick()
            await asyncio.sleep(max(0.1, self._tick_seconds - (loop.time() - started)))

    async def tick(self) -> None:
        # Advance first: alerts and the panel must only ever see reconciled timers.
        advanced = await self._tracker.reconcile_all()
        overview = await self._tracker.overview()
        unresolved = {boss.cycle_id for boss in overview.unresolved}
        if advanced or unresolved != self._unresolved:
            self._unresolved = unresolved
            self._on_change()

        if overview.warnings_failing != self._failing:
            self._failing = overview.warnings_failing
            if self._failing:
                log.error("warnings are not being delivered")
            else:
                log.info("warnings are delivered again")
            self._on_change()

        health, settings = self._health, overview.settings
        health.notifications_failing = overview.warnings_failing
        health.oldest_pending_warning_at = await self._outbox.oldest_unsent_window()
        health.notifications_configured = settings.notification_channel_id is not None
        health.dashboard_configured = settings.dashboard_message_id is not None
        health.database_ok = True
        health.worker_at = self._clock.now()
        if self._gateway.connected():
            health.gateway_at = health.worker_at

        # While Discord is away nothing is attempted: alerts stay due until their window closes.
        if self._gateway.available():
            for cycle_id in await self._outbox.due():
                self._start_sending(cycle_id)

    def _start_sending(self, cycle_id: int) -> None:
        if cycle_id in self._sending:
            return
        task = asyncio.create_task(self._send(cycle_id), name=f"alert-{cycle_id}")
        self._sending[cycle_id] = task
        task.add_done_callback(lambda _: self._sending.pop(cycle_id, None))

    async def _send(self, cycle_id: int) -> None:
        """Deliver one alert. Bosses are independent: nothing here reaches the scheduler."""
        async with self._slots:
            try:
                alert = await self._outbox.begin(cycle_id)
                if alert is None:
                    return
                now = self._clock.now()
                if now >= alert.expected_at:
                    return  # expired since it was validated; it stays unsent and is never retried
                alert = replace(alert, now=now)
                failure = None
                try:
                    async with asyncio.timeout(SEND_TIMEOUT_SECONDS):
                        message_id = await self._gateway.send_alert(alert)
                except DeliveryError as error:
                    failure = error
                except TimeoutError:
                    failure = DeliveryError("timeout")
                if failure is None:
                    await self._outbox.sent(cycle_id, message_id)
                    self._refusal = None
                    log.info(
                        "alert sent",
                        extra={
                            "cycle_id": cycle_id,
                            "seconds_left": alert.expected_at - self._clock.now(),
                        },
                    )
                    return
                await self._outbox.failed(
                    cycle_id,
                    failure.category,
                    transient=failure.transient,
                    retry_after=failure.retry_after,
                )
                self._report(cycle_id, failure)
            except Exception:
                # The alert stays pending in the database and is tried again.
                log.exception("alert processing failed", extra={"cycle_id": cycle_id})

    def _report(self, cycle_id: int, failure: DeliveryError) -> None:
        """Log a failed attempt. A refusal stays the same until something is corrected, so it is
        logged once, and again when it changes or after a warning got through."""
        details: dict[str, object] = {"cycle_id": cycle_id, "error": failure.category}
        if not failure.transient:
            refusal = (failure.category, *failure.fields)
            if refusal == self._refusal:
                log.debug("alert not delivered", extra=details)
                return
            self._refusal = refusal
            if failure.fields:
                details["fields"] = list(failure.fields)
        log.warning("alert not delivered", extra=details)

    async def clean_up(self) -> None:
        """Delete temporary messages. Separate from the tick, which must never wait for Discord."""
        if not self._gateway.available():
            return
        for cleanup in await self._tracker.due_cleanups():
            try:
                async with asyncio.timeout(SEND_TIMEOUT_SECONDS):
                    if cleanup.kind is CleanupKind.SEARCH_QUERY:
                        if cleanup.attempts >= MAX_QUERY_ATTEMPTS:
                            log.info("selected query left in place: deletion kept failing")
                        else:
                            await self._delete_query(cleanup)
                    else:
                        await self._gateway.delete_own_message(
                            cleanup.channel_id, cleanup.message_id
                        )
            except DeliveryError as error:
                failure = error
            except TimeoutError:
                failure = DeliveryError("timeout")
            else:
                await self._tracker.finish_cleanup(cleanup.message_id)
                continue
            await self._tracker.postpone_cleanup(
                cleanup,
                failure.category,
                transient=failure.transient,
                retry_after=failure.retry_after,
            )
            if failure.category != cleanup.last_error:  # once per problem, not on every retry
                log.warning("temporary message not deleted", extra={"error": failure.category})

    async def _delete_query(self, cleanup: CleanupRow) -> None:
        """A member's query goes only from the current panel channel and only if unchanged;
        otherwise it is left alone and the record is finished.

        The panel cannot move from reading its channel until the deletion has been answered; a
        move waits for that, at most as long as the cleanup's time limit.
        """
        async with self._panel_kept():
            settings = await self._tracker.settings()
            current = (settings.dashboard_channel_id, settings.dashboard_generation)
            if current != (cleanup.channel_id, cleanup.generation):
                log.info("selected query left in place: the panel has moved")
            elif not await self._gateway.delete_member_query(cleanup):
                log.info("selected query left in place: it changed or cannot be checked")

    async def drain(self, seconds: float) -> None:
        """Let alerts that are being sent finish, so that a restart does not repeat them."""
        if not self._sending:
            return
        _, unfinished = await asyncio.wait(list(self._sending.values()), timeout=seconds)
        for task in unfinished:
            task.cancel()
        if unfinished:
            log.warning("alerts left unfinished", extra={"count": len(unfinished)})


async def every(
    seconds: float, work: Callable[[], Awaitable[None]], *, name: str, first: float = 0
) -> None:
    """Repeat independent work forever; a failure is logged and the next round still happens."""
    await asyncio.sleep(first)
    while True:
        try:
            await work()
        except Exception:
            log.exception("background work failed", extra={"worker": name})
        await asyncio.sleep(seconds)

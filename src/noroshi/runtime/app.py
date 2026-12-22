"""Wires storage, use cases, Discord and workers into one process and supervises them."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable

import discord

from noroshi.application.alerts import AlertOutbox
from noroshi.application.ports import Clock
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter.client import NoroshiClient
from noroshi.discord_adapter.dashboard import Dashboard
from noroshi.discord_adapter.flows import Flows
from noroshi.discord_adapter.gateway import NETWORK_ERRORS, DiscordGateway, classify
from noroshi.discord_adapter.search import DirectSearch
from noroshi.discord_adapter.upcoming import UpcomingRows, row_key
from noroshi.release import RELEASE_NOTES
from noroshi.runtime.config import Config
from noroshi.runtime.lock import exclusive
from noroshi.storage.database import Database
from noroshi.workers.announcement import Announcement
from noroshi.workers.health import Health
from noroshi.workers.maintenance import CHECK_SECONDS, Maintenance
from noroshi.workers.panel import PanelWorker
from noroshi.workers.scheduler import Scheduler, WorkerFailedError, every

log = logging.getLogger(__name__)

FIRST_RETRY_SECONDS = 5.0
MAX_RETRY_SECONDS = 300.0
# Together these stay below the container's 30-second stop grace period.
DRAIN_SECONDS = 10.0
CLOSE_SECONDS = 8.0
CLEANUP_SECONDS = 15.0


class Application:
    def __init__(self, config: Config, token: str, clock: Clock) -> None:
        self._config = config
        self._token = token
        self._clock = clock
        self._ready = asyncio.Event()
        self.health = Health(started_at=clock.now())
        self.database = Database(config.db_path)
        self.tracker = Tracker(self.database, clock, config.guild_id, config.default_delay_seconds)
        self.client = NoroshiClient(config.guild_id, direct_search=config.direct_search)
        self.gateway = DiscordGateway(self.client, config.guild_id)
        self.search = DirectSearch(
            self.tracker, self.gateway, clock, config.guild_id, enabled=config.direct_search
        )
        self.dashboard = Dashboard(self.tracker, self.gateway)
        self.panel = PanelWorker(
            self.dashboard, self._ready, refresh_seconds=config.dashboard_refresh_seconds
        )
        self.scheduler = Scheduler(
            self.tracker,
            AlertOutbox(self.database, clock, config.guild_id),
            self.gateway,
            clock,
            self.health,
            tick_seconds=config.tick_seconds,
            on_change=self.panel.request,
            on_tick=self._write_health,
            panel_kept=self.dashboard.keep_place,
        )
        self._maintenance = Maintenance(
            self.tracker,
            clock,
            self.health,
            db_path=config.db_path,
            backup_dir=config.backup_dir,
            backup_days=config.backup_days,
            history_days=config.history_days,
            interaction_days=config.interaction_days,
        )
        self._announcement = Announcement(
            self.tracker, self.gateway, clock, config.db_path, RELEASE_NOTES
        )
        flows = Flows(
            self.tracker,
            self.dashboard,
            self.gateway,
            clock,
            upcoming=UpcomingRows(row_key(token), config.guild_id),
            panel_feedback_seconds=config.panel_feedback_seconds,
            on_change=self.panel.request,
        )
        self.client.attach(flows, self._on_ready, self.search)

    async def run(self, stop: asyncio.Event) -> None:
        """Run until `stop` is set. Any other way out raises, so that the process exits nonzero."""
        with exclusive(self._config.db_path):
            self._announcement.prepare()
            versions = await self.database.open(self._clock.now(), self._config.backup_dir)
            try:
                log.info("database ready", extra={"migrations_applied": versions})
                await self.tracker.ensure_guild(self._config.server_label)
                advanced = await self.tracker.reconcile_all()
                overview = await self.tracker.overview()
                log.info(
                    "timers restored", extra={"bosses": len(overview.bosses), "advanced": advanced}
                )
                await self._supervise(stop)
            finally:
                await self.database.close()
                log.info("stopped")

    async def _supervise(self, stop: asyncio.Event) -> None:
        # Timers, health and backups do not wait for Discord.
        workers = [
            asyncio.create_task(self.scheduler.run(), name="scheduler"),
            asyncio.create_task(self.panel.run(), name="panel"),
            asyncio.create_task(
                every(CHECK_SECONDS, self._maintenance.run_once, name="maintenance"),
                name="maintenance",
            ),
            asyncio.create_task(
                every(CLEANUP_SECONDS, self.scheduler.clean_up, name="cleanup"), name="cleanup"
            ),
            asyncio.create_task(self._discord(), name="discord"),
        ]
        # Not one of the workers: it ends by itself, and nothing depends on it.
        announcement = asyncio.create_task(self._announcement.run(), name="announcement")
        stopping = asyncio.create_task(stop.wait(), name="stop")
        try:
            finished, _ = await asyncio.wait(
                [*workers, stopping], return_when=asyncio.FIRST_COMPLETED
            )
            for task in finished - {stopping}:
                error = task.exception()
                log.critical(
                    "stopping after a fatal failure",
                    extra={"worker": task.get_name(), "error": type(error).__name__},
                )
                raise error or WorkerFailedError(f"{task.get_name()} ended unexpectedly")
            log.info("stop requested")
        finally:
            await self._shut_down([*workers, announcement, stopping])

    async def _shut_down(self, tasks: list[asyncio.Task[None] | asyncio.Task[bool]]) -> None:
        """Stop starting new work, finish what is in flight, then leave Discord."""
        for task in tasks:
            if task.get_name() != "discord":
                task.cancel()
        await self._bounded(self.scheduler.drain(DRAIN_SECONDS), DRAIN_SECONDS + 1)
        await self._bounded(self.client.close(), CLOSE_SECONDS)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    @staticmethod
    async def _bounded(work: Awaitable[None], seconds: float) -> None:
        try:
            await asyncio.wait_for(work, seconds)
        except Exception as error:
            log.warning("shutdown step incomplete", extra={"error": type(error).__name__})

    async def _discord(self) -> None:
        """Log in, then stay connected. discord.py reconnects by itself; a rejected token or
        another permanent refusal ends the process."""
        await self._retry("login", self._log_in)
        registration = asyncio.create_task(self._register(), name="command-registration")
        try:
            while not self.client.is_closed():
                try:
                    await self.client.connect(reconnect=True)
                except discord.PrivilegedIntentsRequired:
                    if not self.search.enabled:
                        raise
                    # Not a reason to stop tracking, and restarting would only repeat it.
                    log.error(
                        "Discord refused the Message Content intent: direct search is off. Enable"
                        " it for the application in the Discord Developer Portal and restart, or"
                        " set NOROSHI_DIRECT_SEARCH=false"
                    )
                    self.search.intent_denied()
                    self.client.without_message_content()
                except AttributeError:
                    # discord.py handles every lost connection itself, but stumbles over its
                    # missing websocket when the very first attempt fails.
                    if self.client.ws is not None:
                        raise
                    log.warning("first connection failed; trying again")
                    await asyncio.sleep(FIRST_RETRY_SECONDS)
        finally:
            registration.cancel()

    async def _log_in(self) -> None:
        try:
            await self.client.login(self._token)
        except BaseException:
            # Release the failed attempt's session; the next attempt opens its own.
            await self.client.http.close()
            self.client.http.connector = discord.utils.MISSING
            raise

    async def _register(self) -> None:
        """Commands already known to Discord keep working if this fails for good."""
        # A missing installation is reported by the client, which registers again on joining.
        with contextlib.suppress(discord.DiscordException):
            await self._retry("command registration", self.client.register_commands)

    async def _retry(self, what: str, work: Callable[[], Awaitable[object]]) -> None:
        """Repeat `work` with growing pauses while the failure may be temporary."""
        pause = FIRST_RETRY_SECONDS
        while True:
            try:
                await work()
                return
            except (discord.DiscordException, *NETWORK_ERRORS) as error:
                failure = classify(error)
                if isinstance(error, discord.LoginFailure) or not failure.transient:
                    log.error(f"{what} was refused", extra={"error": failure.category})
                    raise
                log.warning(
                    f"{what} failed; trying again",
                    extra={"error": failure.category, "retry_in": pause},
                )
            await asyncio.sleep(pause)
            pause = min(pause * 2, MAX_RETRY_SECONDS)

    def _on_ready(self) -> None:
        self._ready.set()
        self.panel.request()
        self._check = asyncio.create_task(self._check_setup(), name="setup-check")

    async def _check_setup(self) -> None:
        """Point out setup problems in the log. All of them leave the application running."""
        settings = await self.tracker.settings()
        problems = self.gateway.setup_problems(settings, direct_search=self.search.enabled)
        for problem in problems:
            log.warning("setup problem", extra={"problem": problem})

    def _write_health(self) -> None:
        self.health.dashboard_problem = self.dashboard.problem
        self.health.commands_registered = self.client.commands_registered
        self.health.direct_search = self.search.status.value
        self.health.write(self._config.health_path, self._clock.now())

"""The whole application on a real database, against the fake Discord."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import aiohttp
import discord
import pytest

from noroshi.application.model import Actor
from noroshi.application.ports import SystemClock
from noroshi.discord_adapter.search import SearchStatus
from noroshi.release import RELEASE_NOTES
from noroshi.runtime import app as app_module
from noroshi.runtime.app import Application
from noroshi.runtime.config import Config
from noroshi.runtime.lock import AlreadyRunningError
from noroshi.storage import backup
from noroshi.workers import announcement, health, panel
from tests.contract.fake_discord import FakeDiscord, http_error
from tests.support import ADMIN, CHANNEL, GUILD, PANEL_CHANNEL

TOKEN = "synthetic-token"


@pytest.fixture
def config(tmp_path: Path) -> Config:
    return Config(
        guild_id=GUILD,
        server_label="テスト鯖",
        db_path=tmp_path / "data" / "noroshi.sqlite3",
        token_file=tmp_path / "token",
        health_path=tmp_path / "data" / "health.json",
        backup_dir=tmp_path / "backups",
        tick_seconds=1,
    )


class Running:
    """One application process, with login and the websocket replaced."""

    def __init__(self, config: Config, monkeypatch: pytest.MonkeyPatch) -> None:
        self.config = config
        self.app = Application(config, TOKEN, SystemClock())
        self.discord = FakeDiscord(self.app.client, monkeypatch)
        self.stop = asyncio.Event()
        self.logins = 0
        self.login_errors: list[Exception] = []
        self.connect_errors: list[Exception] = []
        monkeypatch.setattr(self.app.client, "login", self._login)
        monkeypatch.setattr(self.app.client, "connect", self._connect)

    async def _login(self, token: str) -> None:
        assert token == TOKEN
        self.logins += 1
        if self.login_errors:
            raise self.login_errors.pop(0)
        await self.discord.connect()
        self.app.client._ready.clear()

    async def _connect(self, *, reconnect: bool) -> None:
        assert reconnect
        if self.connect_errors:
            raise self.connect_errors.pop(0)
        self.app.client._ready.set()
        await self.app.client.on_ready()
        while not self.app.client.is_closed():
            await asyncio.sleep(0.01)

    def start(self) -> None:
        self.task = asyncio.create_task(self.app.run(self.stop))

    async def until(self, condition: Callable[[], bool]) -> None:
        async with asyncio.timeout(10):
            while not condition():
                if self.task.done():
                    self.task.result()
                    raise AssertionError("the application ended early")
                await asyncio.sleep(0.01)

    async def finish(self) -> None:
        self.stop.set()
        async with asyncio.timeout(10):
            await self.task


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(announcement, "POLL_SECONDS", 0.01)
    monkeypatch.setattr(app_module, "FIRST_RETRY_SECONDS", 0.01)
    monkeypatch.setattr(panel, "COALESCE_SECONDS", 0.01)


async def test_a01_a25_start_work_and_stop_gracefully(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.start()
    await running.until(lambda: len(running.discord.commands) == 26)
    await running.until(lambda: running.app.health.worker_at is not None)
    await running.until(config.health_path.exists)
    now = SystemClock().now()
    assert health.problems(config.health_path, now) == []
    await running.until(lambda: backup.latest_backup(config.backup_dir) is not None)
    report = json.loads(config.health_path.read_text(encoding="utf-8"))
    assert TOKEN not in str(report)
    assert str(GUILD) not in str(report)
    await running.finish()
    assert running.app.client.is_closed()


async def test_a21_a22_a24_everything_survives_a_restart(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = Running(config, monkeypatch)
    first.start()
    await first.until(lambda: len(first.discord.commands) == 26)
    await first.discord.command("通知先", by=ADMIN, options={"チャンネル": CHANNEL})
    await first.discord.command("パネル", by=ADMIN, options={"チャンネル": PANEL_CHANNEL})
    options = {"名前": "タラキン", "リスポーン時間": "12", "出現予定": "2030-01-01 12:00"}
    await first.discord.command("登録", by=ADMIN, options=options)
    (panel_id,) = [
        number
        for number, message in first.discord.messages.items()
        if message["channel_id"] == str(PANEL_CHANNEL)
    ]
    await first.until(lambda: "タラキン" in first.discord.text(panel_id))
    await first.finish()

    second = Running(config, monkeypatch)
    second.discord.messages, second.discord.ids = first.discord.messages, first.discord.ids
    second.discord.messages[panel_id]["pinned"] = False
    second.start()
    await second.until(lambda: second.discord.messages[panel_id]["pinned"])
    assert len(second.discord.public(PANEL_CHANNEL)) == 1
    settings = await second.app.tracker.settings()
    assert settings.notification_channel_id == CHANNEL
    (boss,) = await second.app.tracker.search(Actor(ADMIN, GUILD, False, 1), "")
    assert boss.name == "タラキン"
    await second.finish()


async def test_a25_transient_login_and_connection_failures_are_retried(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.login_errors = [http_error(503), aiohttp.ClientConnectionError(), TimeoutError()]
    running.connect_errors = [AttributeError("sequence")]
    running.start()
    await running.until(running.app.gateway.available)
    assert running.logins == 4
    await running.finish()


async def test_a54_refused_message_content_intent_turns_only_search_off(
    config: Config, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    running = Running(replace(config, direct_search=True), monkeypatch)
    assert running.app.client.intents.message_content
    running.connect_errors = [discord.PrivilegedIntentsRequired(None)]
    running.start()
    await running.until(running.app.gateway.available)
    assert running.app.search.status is SearchStatus.INTENT_DENIED
    assert not running.app.client.intents.message_content
    assert "Developer Portal" in caplog.text
    await running.until(
        lambda: (
            '"direct_search": "intent_denied"' in config.health_path.read_text("utf-8")
            if config.health_path.exists()
            else False
        )
    )
    await running.finish()


async def test_a54_refused_intent_without_search_ends_the_process(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.connect_errors = [discord.PrivilegedIntentsRequired(None)]
    running.start()
    with pytest.raises(discord.PrivilegedIntentsRequired):
        async with asyncio.timeout(10):
            await running.task


async def test_failed_command_registration_is_retried(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.discord.fail("PUT", ".*/commands", http_error(503))
    running.start()
    await running.until(lambda: running.app.client.commands_registered)
    await running.finish()


async def test_rejected_token_ends_the_process(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.login_errors = [discord.LoginFailure("Improper token has been passed.")]
    running.start()
    with pytest.raises(discord.LoginFailure):
        async with asyncio.timeout(10):
            await running.task


async def test_fatal_worker_failure_ends_the_process_and_releases_the_lock(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)

    async def broken() -> None:
        raise MemoryError

    monkeypatch.setattr(running.app.scheduler, "run", broken)
    running.start()
    with pytest.raises(MemoryError):
        async with asyncio.timeout(10):
            await running.task
    again = Running(config, monkeypatch)
    again.start()
    await again.until(again.app.gateway.available)
    await again.finish()


async def test_a25_second_process_is_refused(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.start()
    await running.until(running.app.gateway.available)
    with pytest.raises(AlreadyRunningError):
        await Application(config, TOKEN, SystemClock()).run(asyncio.Event())
    await running.finish()


async def test_real_login_failure_leaves_the_client_reusable(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Uses the library's own login against a closed local port; nothing leaves the machine."""
    monkeypatch.setattr(discord.http.Route, "BASE", "http://127.0.0.1:1")
    app = Application(config, TOKEN, SystemClock())
    attempt: Callable[[], Awaitable[None]] = app._log_in
    for _ in range(2):
        with pytest.raises(aiohttp.ClientConnectionError):
            await attempt()
    await app.client.close()


async def test_setup_problems_are_listed_without_identifiers(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    running = Running(config, monkeypatch)
    running.start()
    await running.until(running.app.gateway.available)
    actor = Actor(ADMIN, GUILD, True, 99)
    await running.app.tracker.set_notification_channel(actor, 3999)
    await running.app.tracker.set_notification_role(Actor(ADMIN, GUILD, True, 100), 4999)
    found = running.app.gateway.setup_problems(await running.app.tracker.settings())
    assert found == [
        "the notification channel is not available",
        "the panel channel is not configured",
        "the notification role does not exist",
    ]
    await running.finish()


async def test_a65_an_updated_installation_announces_once(
    config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = config.db_path.with_name("announcement.json")
    # Watched in memory: Windows cannot replace a file that is being read.
    written: list[announcement.Record] = []
    write = announcement.write

    def watched(target: Path, record: announcement.Record) -> None:
        write(target, record)
        written.append(record)

    monkeypatch.setattr(announcement, "write", watched)

    async def run(messages: FakeDiscord | None, *failures: Exception) -> FakeDiscord:
        """One process, until its panel is up to date and the announcement is decided."""
        written.clear()
        threads = ThreadPoolExecutor()
        asyncio.get_running_loop().set_default_executor(threads)
        expected = not path.exists()
        running = Running(config, monkeypatch)
        if messages is not None:
            running.discord.messages, running.discord.ids = messages.messages, messages.ids
        for failure in failures:
            running.discord.fail("POST", f"/channels/{CHANNEL}/messages", failure)
        running.start()
        await running.until(lambda: len(running.discord.commands) == 26)
        if messages is None:
            await running.discord.command("通知先", by=ADMIN, options={"チャンネル": CHANNEL})
            await running.discord.command("パネル", by=ADMIN, options={"チャンネル": PANEL_CHANNEL})
        if failures:
            await running.until(
                lambda: (
                    written[-1:] != []
                    and written[-1].first_attempt_at is not None
                    and not written[-1].attempting
                )
            )
        elif expected:
            await running.until(lambda: written[-1:] == [announcement.Record(RELEASE_NOTES)])
        await running.finish()
        # A read or write that was cut off by the stop still runs in its thread.
        threads.shutdown()
        return running.discord

    def announced(discord: FakeDiscord) -> int:
        return sum(RELEASE_NOTES in text for text in discord.public(CHANNEL))

    first = await run(None)
    assert announced(first) == 0  # a new installation
    path.unlink()  # as left by a release that did not know announcements
    second = await run(first)
    assert announced(second) == 1
    assert announced(await run(second)) == 1
    path.unlink()
    second.messages.clear()
    refused = await run(second, http_error(403, 50013))
    assert announced(refused) == 0
    left = announcement.read(path)
    assert left is not None
    assert (left.announced, left.unfinished) == (None, RELEASE_NOTES)

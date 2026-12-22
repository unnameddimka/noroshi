from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest

from noroshi.application.model import BossView
from noroshi.discord_adapter.client import NoroshiClient
from noroshi.discord_adapter.dashboard import Dashboard
from noroshi.discord_adapter.flows import Flows
from noroshi.discord_adapter.gateway import DiscordGateway
from noroshi.discord_adapter.search import DirectSearch
from noroshi.discord_adapter.upcoming import UpcomingRows, row_key
from tests.contract.fake_discord import FakeDiscord
from tests.integration.rig import Rig
from tests.support import ADMIN, GUILD, PANEL_CHANNEL


class Bot:
    """The complete Discord side on a real database, with a fake clock and a fake Discord."""

    def __init__(self, rig: Rig, monkeypatch: pytest.MonkeyPatch) -> None:
        self.rig = rig
        self.monkeypatch = monkeypatch
        self.changes = 0
        # Direct search, and whether the bot may delete members' messages for it.
        self.search_enabled = False
        self.manage_messages = False
        self.token = "synthetic-token"

    async def start(self) -> None:
        """Build everything anew on the same database, as a restart does."""
        previous = getattr(self, "discord", None)
        self.client = NoroshiClient(GUILD, direct_search=self.search_enabled)
        self.discord = FakeDiscord(self.client, self.monkeypatch)
        if previous is not None:
            self.discord.messages = previous.messages
            self.discord.ids = previous.ids
            self.discord.english = previous.english
        self.gateway = DiscordGateway(self.client, GUILD)
        self.dashboard = Dashboard(self.rig.tracker, self.gateway)
        flows = Flows(
            self.rig.tracker,
            self.dashboard,
            self.gateway,
            self.rig.clock,
            upcoming=UpcomingRows(row_key(self.token), GUILD),
            panel_feedback_seconds=300,
            on_change=self._changed,
        )
        self.search = DirectSearch(
            self.rig.tracker, self.gateway, self.rig.clock, GUILD, enabled=self.search_enabled
        )
        self.client.attach(flows, lambda: None, self.search)
        await self.discord.connect(manage_messages=self.manage_messages)
        assert await self.client.register_commands()

    def _changed(self) -> None:
        self.changes += 1

    async def restart(self) -> None:
        await self.rig.restart()
        await self.start()

    async def panel(self) -> int:
        """Create the panel and return its message ID."""
        await self.discord.command("パネル", by=ADMIN, options={"チャンネル": PANEL_CHANNEL})
        message_id = (await self.rig.tracker.settings()).dashboard_message_id
        assert message_id is not None
        return message_id

    async def card(self, boss: BossView) -> int:
        """Open the private boss view through the panel and return its message ID."""
        panel_id = (await self.rig.tracker.settings()).dashboard_message_id or await self.panel()
        await self.dashboard.publish()
        answer = await self.discord.select(panel_id, boss.name)
        assert answer.original is not None
        return answer.original


@pytest.fixture(autouse=True)
def _limits_respected() -> Iterator[None]:
    """Whatever a test does, no request may break a documented limit of Discord."""
    FakeDiscord.refused.clear()
    yield
    assert FakeDiscord.refused == []


@pytest.fixture
async def rig(tmp_path: Path) -> AsyncIterator[Rig]:
    rig = Rig(tmp_path / "noroshi.sqlite3")
    await rig.start()
    yield rig
    await rig.stop()


@pytest.fixture
async def bot(rig: Rig, monkeypatch: pytest.MonkeyPatch) -> Bot:
    bot = Bot(rig, monkeypatch)
    await bot.start()
    return bot

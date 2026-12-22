"""Warnings from the database to a Discord that enforces its documented limits (OBS-012)."""

from __future__ import annotations

import contextlib
from collections.abc import Callable

import pytest

from noroshi.workers.health import Health
from noroshi.workers.scheduler import Scheduler
from tests.contract.conftest import Bot
from tests.contract.discord_limits import NONCE, Refused, check_nonce
from tests.contract.fake_discord import http_error
from tests.contract.test_gateway import alert
from tests.support import CHANNEL

SEND = ("POST", rf"/channels/{CHANNEL}/messages")
LARGEST = 2**63 - 1


class Line:
    """The real scheduler and gateway of one bot."""

    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.health = Health(started_at=bot.rig.clock.now())
        self.scheduler = Scheduler(
            bot.rig.tracker,
            bot.rig.outbox,
            bot.gateway,
            bot.rig.clock,
            self.health,
            tick_seconds=5,
            on_change=lambda: None,
            on_tick=lambda: None,
            panel_kept=contextlib.nullcontext,
        )

    async def play(self, seconds: int, step: int = 5) -> None:
        for _ in range(seconds // step):
            self.bot.rig.clock.advance(step)
            await self.scheduler.tick()
            await self.scheduler.drain(1)

    def nonces(self) -> list[str]:
        requests = self.bot.discord.requests
        return [str(p["nonce"]) for m, path, p in requests if m == "POST" and "nonce" in p]


@pytest.fixture
async def line(bot: Bot) -> Line:
    await bot.rig.tracker.set_notification_channel(bot.rig.admin(), CHANNEL)
    return Line(bot)


@pytest.mark.parametrize("number", [1, 2042, 1_766_000_000 << 30, LARGEST])
async def test_a64_the_nonce_carries_the_whole_number(bot: Bot, number: int) -> None:
    await bot.gateway.send_alert(alert(cycle_id=number))
    *_, payload = bot.discord.requests[-1]
    assert payload["nonce"] == str(number)
    assert payload["enforce_nonce"] is True


def test_a64_the_simulation_knows_the_limit() -> None:
    check_nonce("x" * NONCE)
    with pytest.raises(Refused, match="nonce"):
        check_nonce(f"noroshi-{1_766_000_000 << 30}")


async def test_a16_a64_ordinary_occurrences_are_delivered(line: Line) -> None:
    boss = await line.bot.rig.add()
    assert boss.cycle_id > 10**17  # as issued since the release of 2026-12-20
    line.bot.rig.clock.set("2026-12-17 12:54:55")
    await line.play(30)
    (text,) = line.bot.discord.public()
    assert "タラキン" in text


async def test_a19_every_attempt_uses_the_same_nonce(line: Line) -> None:
    await line.bot.rig.add("A")
    await line.bot.rig.add("B")
    line.bot.discord.fail(*SEND, http_error(503), times=4)
    line.bot.rig.clock.set("2026-12-17 12:54:55")
    await line.play(120)
    assert len(line.nonces()) == 6
    assert len(set(line.nonces())) == 2
    assert len(line.bot.discord.public()) == 2


async def test_a18_a64_rejected_warnings_of_the_old_release(
    line: Line, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The one that is still open arrives after the update, the expired one never does."""
    bot = line.bot
    await bot.rig.add("古い", "2026-12-17 13:00")
    await bot.rig.add("新しい", "2026-12-17 13:06")
    original: Callable[..., object] = bot.gateway.channel

    class Prefixed:
        """What the release of 2026-12-20 sent."""

        def __init__(self, channel_id: int) -> None:
            self.channel = original(channel_id)

        async def send(self, text: str, *, nonce: str, **kw: object) -> object:
            return await self.channel.send(text, nonce=f"noroshi-{nonce}", **kw)  # type: ignore[attr-defined]

    with monkeypatch.context() as patch:
        patch.setattr(bot.gateway, "channel", Prefixed)
        bot.rig.clock.set("2026-12-17 12:54:55")
        await line.play(7 * 60)
    assert bot.discord.public() == []
    assert set(bot.discord.refused) == {"nonce: BASE_TYPE_MAX_LENGTH"}
    bot.discord.refused.clear()

    await bot.restart()
    updated = Line(bot)
    await updated.play(10 * 60)
    (text,) = bot.discord.public()
    assert "新しい" in text

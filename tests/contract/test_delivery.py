"""Warnings from the database to a Discord that enforces its documented limits (OBS-012)."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from dataclasses import replace

import pytest

from noroshi.discord_adapter import render, texts
from noroshi.workers.health import Health
from noroshi.workers.scheduler import Scheduler
from tests.contract.conftest import Bot
from tests.contract.discord_limits import NONCE, Refused, check_nonce
from tests.contract.fake_discord import http_error
from tests.contract.test_gateway import alert
from tests.support import CHANNEL, PANEL_CHANNEL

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


async def test_a64_a_rejected_field_is_named_without_its_content(
    line: Line, caplog: pytest.LogCaptureFixture
) -> None:
    await line.bot.rig.add("秘密のボス")
    errors = {
        "nonce": {"_errors": [{"code": "BASE_TYPE_MAX_LENGTH", "message": "秘密のボス"}]},
        "embeds": {"0": {"title": {"_errors": [{"code": "秘密", "message": "x"}]}}},
        "秘密": {"_errors": [{"code": "X", "message": "x"}]},
    }
    line.bot.discord.fail(*SEND, http_error(400, 50035, errors), times=2)
    line.bot.rig.clock.set("2026-12-17 12:54:55")
    await line.play(70)
    (record,) = [r for r in caplog.records if r.message == "alert not delivered"]
    assert vars(record)["error"] == "http_400_50035"
    assert vars(record)["fields"] == ["nonce: BASE_TYPE_MAX_LENGTH", "embeds.0.title: unknown"]
    assert "秘密" not in str([vars(r) for r in caplog.records if r.name.startswith("noroshi")])


async def test_a64_the_panel_warns_and_recovers_in_place(line: Line) -> None:
    bot = line.bot
    panel = await bot.panel()
    for number in range(3):
        await bot.rig.add(f"B{number}", f"2026-12-17 13:{number:02}", hours=24)
    await bot.rig.add("D", "2026-12-17 13:20", hours=24)
    await bot.dashboard.publish()
    assert texts.WARNINGS_FAILING not in bot.discord.text(panel)

    bot.discord.fail(*SEND, http_error(403, 50013), times=1000)
    bot.rig.clock.set("2026-12-17 12:54:55")
    await line.play(8 * 60)
    await bot.dashboard.publish()
    assert bot.discord.text(panel).count(texts.WARNINGS_FAILING) == 1
    assert bot.dashboard.problem is None
    # Its own line, for everyone, without a mention and without another message.
    assert bot.discord.messages[panel]["allowed_mentions"] == {"parse": []}
    assert bot.discord.public() == []
    assert len(bot.discord.public(PANEL_CHANNEL)) == 1

    bot.discord.failures.clear()
    await line.play(15 * 60)
    assert len(bot.discord.public()) == 1
    await bot.dashboard.publish()
    assert texts.WARNINGS_FAILING not in bot.discord.text(panel)
    assert (await bot.rig.tracker.settings()).dashboard_message_id == panel


@pytest.mark.parametrize("count", [0, 1, 9, 10, 11, 26, 60])
async def test_a64_a21_the_line_fits_every_panel(bot: Bot, count: int) -> None:
    name = "竜" * 76
    for number in range(count):
        await bot.rig.add(f"{name}{number:03}", f"2026-12-17 {13 + number % 9}:{number % 60:02}")
    overview = await bot.rig.tracker.overview()
    failing = replace(overview, warnings_failing=True)
    plain, warned = render.panel(overview), render.panel(failing)
    header = str(warned.to_components()[0]["content"])  # type: ignore[no-untyped-call]
    assert texts.WARNINGS_FAILING in header
    assert plain.total_children_count == warned.total_children_count or count > 9
    channel = bot.gateway.channel(PANEL_CHANNEL)
    await channel.send(view=warned)  # within every limit, or the simulation refuses it


async def test_a65_the_announcement_as_sent(bot: Bot) -> None:
    longest = "2026-12-22-999"
    await bot.gateway.announce_release(CHANNEL, longest)
    *_, payload = bot.discord.requests[-1]
    link = f"https://github.com/unnameddimka/noroshi/blob/main/doc/ja/release-notes/{longest}.md"
    assert payload["content"] == f"🔄 ノロシを更新しました。変更内容：{link}"
    assert payload["allowed_mentions"] == {"parse": []}
    assert payload["flags"] == 4  # no preview box
    assert payload["enforce_nonce"] is True
    assert len(payload["nonce"]) <= NONCE

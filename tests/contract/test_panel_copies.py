"""A21, A22, A42, A62: copies of the panel that never became active, and their deletion.

Review 004. A copy that is waiting to be deleted must never become the panel (REV-012), and a copy
that no longer exists must not replace a working panel (REV-013).
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Awaitable, Callable

import discord
import pytest

from noroshi.application.errors import DashboardChangedError
from noroshi.discord_adapter import texts
from tests.contract.conftest import Bot
from tests.contract.fake_discord import http_error
from tests.contract.test_direct_search import sweep
from tests.contract.test_panel_format import (
    FAILED,
    OLD_GENERATION,
    PIN,
    REFUSED,
    SEND,
    assert_replaced,
    layouts,
    old,
)
from tests.support import ADMIN, CHANNEL, PANEL_CHANNEL

__all__ = ["old"]  # the fixture


async def waiting(bot: Bot) -> None:
    async with asyncio.timeout(3):
        while not bot.discord.waiting:
            await asyncio.sleep(0.01)


async def leave_a_queued_copy(bot: Bot, old: int) -> int:
    """Two interrupted replacements. The newer copy was chosen and then deleted by somebody; the
    older one is left and is recorded for deletion."""
    bot.discord.lost.append((*SEND, TimeoutError()))
    await bot.dashboard.publish()
    (queued,) = layouts(bot)
    chosen = int(bot.discord._store(PANEL_CHANNEL, bot.discord.messages[queued])["id"])
    bot.discord.fail(*PIN, TimeoutError())
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    assert queued in {row.message_id for row in await bot.rig.tracker.due_cleanups()}
    del bot.discord.messages[chosen]
    return queued


async def refresh(bot: Bot) -> None:
    await bot.dashboard.publish()


async def command(bot: Bot) -> None:
    await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": PANEL_CHANNEL})


async def command_in_english(bot: Bot) -> None:
    bot.discord.english = True
    await command(bot)


SWITCHES = [refresh, command, command_in_english]
type Switch = Callable[[Bot], Awaitable[None]]


async def assert_only_the_copy_is_deleted(bot: Bot, queued: int) -> None:
    """After the real cleanup worker ran: the active panel is there, pinned and usable."""
    settings = await bot.rig.tracker.settings()
    current = settings.dashboard_message_id
    assert settings.dashboard_generation == OLD_GENERATION + 1
    assert current is not None
    assert current != queued
    for _ in range(3):
        await sweep(bot)
        bot.rig.clock.advance(60)
    assert layouts(bot)[-1:] == [current]
    assert queued not in bot.discord.messages
    assert bot.discord.messages[current]["pinned"]
    assert bot.dashboard.problem is None
    answer = await bot.discord.operate(current, "タラキン")
    assert "タラキン" in bot.discord.private(answer)
    assert await bot.rig.rows("SELECT * FROM feedback_cleanup") == []


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("switch", SWITCHES)
async def test_a62_rev012_copy_waiting_for_deletion_is_not_used(
    bot: Bot, old: int, switch: Switch, restart: bool
) -> None:
    queued = await leave_a_queued_copy(bot, old)
    if restart:
        await bot.restart()
    await switch(bot)
    await assert_only_the_copy_is_deleted(bot, queued)


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("switch", SWITCHES)
async def test_a42_a62_rev012_postponed_deletion_does_not_hit_the_panel(
    bot: Bot, old: int, switch: Switch, restart: bool
) -> None:
    """Discord could not delete the copy at first; the next attempt comes after the switch."""
    queued = await leave_a_queued_copy(bot, old)
    bot.discord.fail("DELETE", f".*/messages/{queued}", http_error(503))
    await sweep(bot)
    assert queued in bot.discord.messages
    if restart:
        await bot.restart()
    await switch(bot)
    await assert_only_the_copy_is_deleted(bot, queued)


@pytest.mark.parametrize("switch", SWITCHES)
async def test_a42_a62_rev012_deletion_under_way_does_not_hit_the_panel(
    bot: Bot, old: int, switch: Switch
) -> None:
    """The worker has read its record and sent the request before the switch begins."""
    queued = await leave_a_queued_copy(bot, old)
    deletion = asyncio.Event()
    bot.discord.held.append(("DELETE", f".*/messages/{queued}", deletion))
    sweeping = asyncio.create_task(sweep(bot))
    await waiting(bot)
    await switch(bot)
    assert (await bot.rig.tracker.settings()).dashboard_message_id != queued
    deletion.set()
    await sweeping
    await assert_only_the_copy_is_deleted(bot, queued)


async def test_a62_rev012_repeated_failures_do_not_collect_copies(bot: Bot, old: int) -> None:
    queued = await leave_a_queued_copy(bot, old)
    bot.discord.fail("DELETE", f".*/messages/{queued}", http_error(403, 50001))
    bot.discord.fail(*PIN, http_error(503), times=3)
    for _ in range(3):
        await bot.dashboard.publish()
        await sweep(bot)
    _, posted = layouts(bot)  # one copy waits for its deletion, one for its pin
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == posted
    bot.rig.clock.advance(3600)
    await assert_only_the_copy_is_deleted(bot, queued)


@pytest.mark.parametrize("restart", [False, True])
async def test_a22_a62_rev012_copy_of_a_failed_command_is_not_used(
    bot: Bot, old: int, monkeypatch: pytest.MonkeyPatch, restart: bool
) -> None:
    """The command was not carried out, and its copy could not be deleted at once either."""

    async def refused(*_: object) -> bool:
        return False

    bot.discord.fail("DELETE", ".*/messages/.*", http_error(503))
    with monkeypatch.context() as patched:
        patched.setattr(bot.rig.tracker, "set_dashboard", refused)
        await command(bot)
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    (copy,) = layouts(bot)
    if restart:
        await bot.restart()
    await bot.dashboard.publish()
    await assert_only_the_copy_is_deleted(bot, copy)


async def test_a22_rev012_panel_activated_during_shutdown_is_not_deleted(
    bot: Bot, old: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The database finishes what it started although the command was cancelled meanwhile."""
    original = bot.rig.tracker.set_dashboard

    async def cancelled(*arguments: object) -> bool:
        await original(*arguments)  # type: ignore[arg-type]
        raise asyncio.CancelledError

    channel = bot.client.get_channel(PANEL_CHANNEL)
    assert isinstance(channel, discord.TextChannel)
    monkeypatch.setattr(bot.rig.tracker, "set_dashboard", cancelled)
    with contextlib.suppress(asyncio.CancelledError):
        await bot.dashboard.relocate(bot.rig.admin(), channel)
    current = (await bot.rig.tracker.settings()).dashboard_message_id
    assert current != old
    await sweep(bot)
    assert bot.discord.messages[current]["pinned"]


async def test_a62_rev012_database_refuses_a_copy_waiting_for_deletion(bot: Bot, old: int) -> None:
    tracker, generation = bot.rig.tracker, OLD_GENERATION + 1
    before = await tracker.settings()
    assert await tracker.retire_panel_copy(PANEL_CHANNEL, 4242)
    assert not await tracker.replace_dashboard_message(PANEL_CHANNEL, old, 4242, generation)
    with pytest.raises(DashboardChangedError):
        await tracker.set_dashboard(bot.rig.admin(), PANEL_CHANNEL, 4242, generation)
    assert not await tracker.retire_panel_copy(PANEL_CHANNEL, old)  # this one is in use
    assert await tracker.settings() == before
    assert [row.message_id for row in await tracker.due_cleanups()] == [4242]


@pytest.mark.parametrize("english", [False, True])
@pytest.mark.parametrize("target", [PANEL_CHANNEL, CHANNEL])
async def test_a21_a22_a62_rev013_command_keeps_the_panel_if_the_new_one_is_deleted(
    bot: Bot, old: int, target: int, english: bool
) -> None:
    before = await bot.rig.dump()
    shown = dict(bot.discord.messages[old])
    present = set(bot.discord.messages)
    options = {"チャンネル": target}
    bot.discord.english = english
    pin = asyncio.Event()
    bot.discord.held.append((*PIN, pin))
    moving = asyncio.create_task(bot.discord.command("パネル", by=ADMIN, options=options))
    await waiting(bot)
    (posted,) = layouts(bot)
    del bot.discord.messages[posted]
    pin.set()
    assert bot.discord.private(await moving) == texts.PANEL_GONE
    after = await bot.rig.dump()
    for table in ("guild_settings", "action_audit", "bosses", "cycles"):
        assert after[table] == before[table]
    assert bot.discord.messages[old] == shown
    assert "タラキン" in bot.discord.private(await bot.discord.click(old, "一覧"))
    await sweep(bot)
    assert {n for n in bot.discord.messages if n in present} == present
    # Trying again works.
    await bot.discord.command("パネル", by=ADMIN, options=options)
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_channel_id, settings.dashboard_generation) == (
        target,
        OLD_GENERATION + 1,
    )
    current = settings.dashboard_message_id
    assert current not in (None, old, posted)
    assert bot.discord.messages[current]["pinned"]
    await sweep(bot)
    assert current in bot.discord.messages


async def test_a21_rev013_first_panel_deleted_before_it_is_pinned(bot: Bot) -> None:
    bot.discord.fail(*PIN, http_error(404, 10008))
    answer = await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    assert bot.discord.private(answer) == texts.PANEL_GONE
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_channel_id, settings.dashboard_message_id) == (None, None)


async def test_a22_rev013_channel_deleted_before_the_panel_is_pinned(bot: Bot, old: int) -> None:
    bot.discord.fail(*PIN, http_error(404, 10003))
    answer = await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    assert bot.discord.private(answer) == texts.PANEL_GONE
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    assert bot.discord.messages[old]["pinned"]


@pytest.mark.parametrize("english", [False, True])
@pytest.mark.parametrize("reason", [*REFUSED, *FAILED])
async def test_a21_a62_command_uses_an_existing_panel_without_a_pin(
    bot: Bot, old: int, reason: str, english: bool
) -> None:
    """D24 leaves the administrator's explicit command alone, whatever the reason."""
    error = http_error(*REFUSED[reason]) if reason in REFUSED else FAILED[reason]
    bot.discord.fail(*PIN, error)
    bot.discord.english = english
    options = {"チャンネル": PANEL_CHANNEL}
    answer = await bot.discord.command("パネル", by=ADMIN, options=options)
    assert bot.discord.private(answer) == texts.panel_created(PANEL_CHANNEL, False)
    (current,) = layouts(bot)
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_message_id, settings.dashboard_generation) == (
        current,
        OLD_GENERATION + 1,
    )
    assert bot.discord.text(old) == texts.PANEL_MOVED
    assert bot.dashboard.problem == "pin"
    await bot.dashboard.publish()
    del bot.discord.messages[old]  # it stays with its note; only the new one is of interest here
    assert await assert_replaced(bot, old) == current

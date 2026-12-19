"""A62: replacing a panel of a release with another message format, whatever interrupts it."""

from __future__ import annotations

import asyncio
import sqlite3
from typing import Any

import pytest

from noroshi.discord_adapter import texts
from tests.contract.conftest import Bot
from tests.contract.fake_discord import BOT, COMPONENTS_V2, http_error, user
from tests.support import ADMIN, CHANNEL, OTHER_PLAYER, PANEL_CHANNEL

OLD_GENERATION = 3
SEND = ("POST", f"/channels/{PANEL_CHANNEL}/messages")
PIN = ("PUT", ".*/pins/.*")


def legacy_message(bot: Bot, generation: int, *, pinned: bool = True) -> int:
    """The embed panel as release 47efe6b posts it."""

    def button(label: str, name: str) -> dict[str, Any]:
        custom_id = f"n1:panel:{generation}:{name}"
        return {"type": 2, "style": 2, "label": label, "custom_id": custom_id, "disabled": False}

    stored = bot.discord._store(
        PANEL_CHANNEL,
        {
            "embeds": [{"title": "ノロシ｜ボス出現予定", "description": "⏰ **タラキン**"}],
            "components": [
                {"type": 1, "components": [button("一覧", "list"), button("ヘルプ", "help")]}
            ],
        },
    )
    bot.discord.messages[int(stored["id"])]["pinned"] = pinned
    return int(stored["id"])


async def use(bot: Bot, message_id: int, generation: int) -> None:
    await bot.rig.execute(
        "UPDATE guild_settings SET dashboard_channel_id = ?, dashboard_message_id = ?,"
        " dashboard_generation = ?",
        PANEL_CHANNEL,
        message_id,
        generation,
    )


@pytest.fixture
async def old(bot: Bot) -> int:
    """The state right after the upgrade: the stored panel is the old release's message."""
    await bot.rig.tracker.set_notification_channel(bot.rig.admin(), CHANNEL)
    await bot.rig.add()
    message_id = legacy_message(bot, OLD_GENERATION)
    await use(bot, message_id, OLD_GENERATION)
    return message_id


def layouts(bot: Bot) -> list[int]:
    return [n for n, m in bot.discord.messages.items() if m["flags"] == COMPONENTS_V2]


async def clean_up(bot: Bot) -> None:
    for row in await bot.rig.tracker.due_cleanups():
        await bot.gateway.delete_own_message(row.channel_id, row.message_id)
        await bot.rig.tracker.finish_cleanup(row.message_id)


async def assert_replaced(bot: Bot, old: int) -> int:
    """Exactly one panel is left: the new one, pinned, working and healthy."""
    await clean_up(bot)
    settings = await bot.rig.tracker.settings()
    assert settings.dashboard_generation == OLD_GENERATION + 1
    current = settings.dashboard_message_id
    assert current is not None
    assert layouts(bot) == [current]
    assert old not in bot.discord.messages
    assert bot.discord.messages[current]["pinned"]
    assert bot.dashboard.problem is None
    answer = await bot.discord.operate(current, "タラキン")
    assert "出現予定：2026/12/17 13:00 JST" in bot.discord.private(answer)
    return current


async def test_a62_upgrade_replaces_the_old_panel_once(bot: Bot, old: int) -> None:
    before = await bot.rig.dump()
    control = bot.discord.component(old, "一覧")["custom_id"]
    await bot.dashboard.publish()
    current = (await bot.rig.tracker.settings()).dashboard_message_id
    assert current != old
    # Already retired, although it is still there until the next cleanup.
    assert bot.discord.private(await bot.discord.press(old, control)) == texts.OLD_PANEL
    assert await assert_replaced(bot, old) == current
    await bot.restart()
    bot.discord.requests.clear()
    for _ in range(3):
        await bot.dashboard.publish()
    assert not [r for r in bot.discord.requests if r[0] in ("POST", "PUT", "DELETE")]
    after = await bot.rig.dump()
    for table in ("bosses", "cycles", "notification_delivery"):
        assert after[table] == before[table]
    (settings,) = after["guild_settings"]
    changed = {"dashboard_message_id", "dashboard_generation", "updated_at"}
    assert {k for k in settings if settings[k] != before["guild_settings"][0][k]} <= changed
    assert after["action_audit"][-1]["operation"] == "dashboard_replaced"


async def test_a62_new_panel_is_pinned_before_the_old_one_is_replaced(bot: Bot, old: int) -> None:
    pin = asyncio.Event()
    bot.discord.held.append((*PIN, pin))
    publishing = asyncio.create_task(bot.dashboard.publish())
    while not bot.discord.waiting:
        await asyncio.sleep(0.01)
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    answer = await bot.discord.click(old, "一覧", by=OTHER_PLAYER)
    assert "タラキン" in bot.discord.private(answer)
    pin.set()
    await publishing
    await assert_replaced(bot, old)


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("fails", ["send refused", "send lost", "pin", "pin lost", "search"])
async def test_a62_interrupted_replacement_is_continued(
    bot: Bot, old: int, fails: str, restart: bool
) -> None:
    match fails:
        case "send refused":
            bot.discord.fail(*SEND, http_error(503))
        case "send lost":  # Discord posted it, but the answer never arrived
            bot.discord.lost.append((*SEND, TimeoutError()))
        case "pin":
            bot.discord.fail(*PIN, http_error(503))
        case "pin lost":
            bot.discord.lost.append((*PIN, TimeoutError()))
        case "search":
            bot.discord.fail("GET", ".*/messages", http_error(502))
    await bot.dashboard.publish()
    # The old panel is still the one in charge, and it still works.
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_message_id, settings.dashboard_generation) == (old, OLD_GENERATION)
    assert bot.dashboard.problem is not None
    assert "タラキン" in bot.discord.private(await bot.discord.click(old, "一覧"))
    assert len(layouts(bot)) == (fails in ("send lost", "pin", "pin lost"))
    if restart:
        await bot.restart()
    await bot.dashboard.publish()
    await assert_replaced(bot, old)


async def test_a62_failed_switch_is_continued_after_a_restart(
    bot: Bot, old: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: object) -> bool:
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as patched:
        patched.setattr(bot.rig.tracker, "replace_dashboard_message", broken)
        with pytest.raises(sqlite3.OperationalError):
            await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    assert len(layouts(bot)) == 1
    await bot.restart()
    await bot.dashboard.publish()
    await assert_replaced(bot, old)


async def test_a62_old_panel_is_removed_even_if_the_bot_stops_after_the_switch(
    bot: Bot, old: int
) -> None:
    await bot.dashboard.publish()
    assert old in bot.discord.messages
    await bot.restart()
    await bot.dashboard.publish()
    await assert_replaced(bot, old)


async def test_a62_refused_posting_keeps_the_old_panel_and_tells_administrators(
    bot: Bot, old: int
) -> None:
    bot.discord.fail(*SEND, http_error(403, 50013), times=3)
    for _ in range(3):
        await bot.dashboard.publish()
    assert bot.dashboard.problem == "http_403_50013"
    (warning,) = bot.discord.public(CHANNEL)
    assert "パネルを更新できません" in warning
    assert "タラキン" in bot.discord.private(await bot.discord.command("一覧"))
    assert "タラキン" in bot.discord.private(await bot.discord.click(old, "一覧"))
    await bot.dashboard.publish()
    await assert_replaced(bot, old)


REFUSED = {"permission": (403, 50013), "full": (400, 30003)}
# Anything else is no refusal, not even another answer that would not change by itself.
FAILED = {
    "outage": http_error(503),
    "rate limit": http_error(429),
    "access": http_error(403, 50001),
    "unknown answer": http_error(400, 50035),
    "wrong status": http_error(403),
    "lost": TimeoutError(),
}


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("reason", REFUSED)
async def test_a62_refused_pin_switches_and_warns(
    bot: Bot, old: int, reason: str, restart: bool
) -> None:
    """D24: an unpinned new panel beats an outdated one."""
    control = bot.discord.component(old, "一覧")["custom_id"]
    bot.discord.fail(*PIN, http_error(*REFUSED[reason]), times=3)
    for _ in range(3):
        await bot.dashboard.publish()
        assert bot.dashboard.problem == "pin"
    (current,) = layouts(bot)
    settings = await bot.rig.tracker.settings()
    assert settings.dashboard_message_id == current
    assert not bot.discord.messages[current]["pinned"]
    assert len(bot.discord.public(CHANNEL)) == 1
    assert "出現予定" in bot.discord.private(await bot.discord.operate(current, "タラキン"))
    assert bot.discord.private(await bot.discord.press(old, control)) == texts.OLD_PANEL
    if restart:
        await bot.restart()
    await bot.dashboard.publish()  # the permission was granted, or a pin was removed
    assert await assert_replaced(bot, old) == current
    assert len(bot.discord.public(CHANNEL)) == 1


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("reason", FAILED)
async def test_a62_other_pin_failures_keep_the_old_panel(
    bot: Bot, old: int, reason: str, restart: bool
) -> None:
    bot.discord.fail(*PIN, FAILED[reason], times=3)
    for _ in range(3):
        await bot.dashboard.publish()
        assert bot.dashboard.problem not in (None, "pin")
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_message_id, settings.dashboard_generation) == (old, OLD_GENERATION)
    await clean_up(bot)
    assert bot.discord.messages[old]["pinned"]
    assert "タラキン" in bot.discord.private(await bot.discord.click(old, "一覧"))
    (posted,) = layouts(bot)  # every attempt used the same message
    assert len(bot.discord.public(CHANNEL)) <= 1
    if restart:
        await bot.restart()
    await bot.dashboard.publish()
    assert await assert_replaced(bot, old) == posted


@pytest.mark.parametrize("restart", [False, True])
async def test_a62_new_panel_deleted_before_it_is_pinned(bot: Bot, old: int, restart: bool) -> None:
    lost = await publish_and_delete_before_the_pin(bot)
    settings = await bot.rig.tracker.settings()
    assert (settings.dashboard_message_id, settings.dashboard_generation) == (old, OLD_GENERATION)
    await clean_up(bot)
    assert bot.discord.messages[old]["pinned"]
    assert "タラキン" in bot.discord.private(await bot.discord.click(old, "一覧"))
    if restart:
        await bot.restart()
    await bot.dashboard.publish()
    assert await assert_replaced(bot, old) != lost


async def publish_and_delete_before_the_pin(bot: Bot) -> int:
    pin = asyncio.Event()
    bot.discord.held.append((*PIN, pin))
    publishing = asyncio.create_task(bot.dashboard.publish())
    while not bot.discord.waiting:
        await asyncio.sleep(0.01)
    (posted,) = layouts(bot)
    del bot.discord.messages[posted]
    pin.set()
    await publishing
    return posted


@pytest.mark.parametrize("error", [http_error(403, 50013), http_error(503)])
async def test_a22_a62_recreated_panel_is_used_before_it_is_pinned(
    bot: Bot, old: int, error: Exception
) -> None:
    """The panel itself was deleted, so there is nothing else that players could use."""
    await bot.dashboard.publish()
    current = await assert_replaced(bot, old)
    del bot.discord.messages[current]
    bot.discord.fail(*PIN, error)
    await bot.dashboard.publish()
    (recreated,) = layouts(bot)
    assert (await bot.rig.tracker.settings()).dashboard_message_id == recreated
    assert bot.dashboard.problem == "pin"
    assert "出現予定" in bot.discord.private(await bot.discord.operate(recreated, "タラキン"))
    await bot.dashboard.publish()
    assert await assert_replaced(bot, old) == recreated


async def test_a22_a62_recreated_panel_deleted_before_it_is_pinned(bot: Bot, old: int) -> None:
    await bot.dashboard.publish()
    current = await assert_replaced(bot, old)
    del bot.discord.messages[current]
    lost = await publish_and_delete_before_the_pin(bot)
    assert (await bot.rig.tracker.settings()).dashboard_message_id == current  # not the lost one
    await bot.dashboard.publish()
    assert await assert_replaced(bot, old) not in (current, lost)


async def test_a62_only_leftovers_of_this_replacement_are_touched(bot: Bot, old: int) -> None:
    """Two lost attempts; everything else in the channel is none of the bot's business."""
    bot.discord.lost.append((*SEND, TimeoutError()))
    await bot.dashboard.publish()
    (first,) = layouts(bot)
    # Posted by hand here: a second attempt whose search did not find the first one.
    second = int(bot.discord._store(PANEL_CHANNEL, bot.discord.messages[first])["id"])
    other = bot.discord.messages[first]
    foreign = int(bot.discord._store(PANEL_CHANNEL, other)["id"])
    bot.discord.messages[foreign]["author"] = user(OTHER_PLAYER)
    earlier = int(bot.discord._store(PANEL_CHANNEL, other)["id"])
    text = str(other["components"]).replace(f":{OLD_GENERATION + 1}:", ":1:")
    bot.discord.messages[earlier]["components"] = eval(text)
    plain = int(bot.discord._store(PANEL_CHANNEL, {"content": "お知らせ"})["id"])
    question = await bot.discord.post("雑談")
    await bot.restart()
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == second
    await clean_up(bot)
    assert first not in bot.discord.messages
    assert {second, foreign, earlier, plain, question} <= bot.discord.messages.keys()
    assert bot.discord.messages[second]["author"]["id"] == str(BOT)


async def test_a62_replacement_waits_for_feedback_being_posted(bot: Bot, old: int) -> None:
    async with bot.dashboard.keep_place() as channel:
        publishing = asyncio.create_task(bot.dashboard.publish())
        await asyncio.sleep(0.2)
        assert channel == PANEL_CHANNEL
        assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    await publishing
    await assert_replaced(bot, old)


async def test_a62_panel_moved_meanwhile_wins(
    bot: Bot, old: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = bot.rig.tracker.replace_dashboard_message

    async def overtaken(*arguments: Any) -> bool:
        await use(bot, 4242, OLD_GENERATION + 1)
        return await original(*arguments)

    monkeypatch.setattr(bot.rig.tracker, "replace_dashboard_message", overtaken)
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == 4242
    assert layouts(bot) == []


@pytest.mark.parametrize("target", [PANEL_CHANNEL, CHANNEL])
async def test_a62_panel_command_replaces_either_format(bot: Bot, old: int, target: int) -> None:
    """Also while automatic replacement is not possible."""
    options = {"チャンネル": target}
    await bot.discord.command("パネル", by=ADMIN, options=options)
    assert bot.discord.text(old) == texts.PANEL_MOVED
    assert bot.discord.messages[old]["embeds"]  # an old release can still take this one over
    assert not bot.discord.components(old)
    first = (await bot.rig.tracker.settings()).dashboard_message_id
    assert first is not None
    await bot.discord.command("パネル", by=ADMIN, options=options)
    assert bot.discord.text(first) == texts.PANEL_MOVED
    pinned = [n for n, m in bot.discord.messages.items() if m["pinned"]]
    assert pinned == [(await bot.rig.tracker.settings()).dashboard_message_id]


async def test_a62_upgrade_again_after_a_rollback(bot: Bot, old: int) -> None:
    """The rollback restored the database of before the upgrade. The old release found its panel
    deleted and posted another; the newer layout is still pinned, but rejected by both."""
    await bot.dashboard.publish()
    await clean_up(bot)
    (layout,) = layouts(bot)
    reposted = legacy_message(bot, OLD_GENERATION)
    await use(bot, reposted, OLD_GENERATION)
    stale = await bot.discord.click(layout, "一覧")
    assert bot.discord.private(stale) == texts.OLD_PANEL
    await bot.restart()
    await bot.dashboard.publish()
    assert await assert_replaced(bot, reposted) == layout

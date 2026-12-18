from __future__ import annotations

import asyncio
import sqlite3
from typing import Any

import discord
import pytest

from noroshi.application.errors import DashboardChangedError, DuplicateRequestError
from noroshi.application.ports import Alert
from noroshi.discord_adapter import flows, texts
from noroshi.discord_adapter.flows import Reply
from noroshi.domain.schedule import State
from tests.contract.conftest import Bot
from tests.contract.fake_discord import http_error
from tests.support import ADMIN, CHANNEL, OTHER_PLAYER, PANEL_CHANNEL, jst


async def edits(bot: Bot) -> int:
    return sum(method == "PATCH" for method, _, _ in bot.discord.requests)


async def unchanging_panel(bot: Bot, content: str) -> int:
    """A panel whose content does not depend on the time."""
    if content == "suspended only":
        boss = await bot.rig.add()
        bot.rig.clock.set("2026-12-17 13:00:10")
        await bot.rig.confirm(await bot.rig.not_appeared(boss))
    return await bot.panel()


async def refresh(bot: Bot, times: int = 3) -> None:
    for _ in range(times):
        bot.rig.clock.advance(60)
        await bot.dashboard.publish()


async def test_a21_panel_is_created_pinned_and_recorded(bot: Bot) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    message = bot.discord.messages[panel]
    assert message["channel_id"] == str(PANEL_CHANNEL)
    assert message["pinned"]
    assert bot.discord.labels(panel) == ["一覧", "ヘルプ", texts.RESET_BUTTON]
    text = bot.discord.text(panel)
    assert "タラキン" in text
    assert "最終更新：2026/12/17 12:00 JST" in text


async def test_empty_panel_explains_what_to_do(bot: Bot) -> None:
    assert texts.NO_BOSSES in bot.discord.text(await bot.panel())


async def test_panel_lists_everyone_in_the_right_section(bot: Bot) -> None:
    waiting = await bot.rig.add("待機", "2026-12-17 13:00", delay=3600)
    await bot.rig.add("推定", "2026-12-17 12:30")
    await bot.rig.add("未来", "2026-12-17 20:00")
    bot.rig.clock.set("2026-12-17 13:00:30")
    text = bot.discord.text(await bot.panel())
    assert f"**推定**：2026/12/17 13:30 JST — {texts.PROBABLE}" in text
    upcoming, unresolved = text.split(f"**{texts.SECTIONS[1]}**")
    assert "待機" in unresolved
    assert texts.STATES[State.POSSIBLY_APPEARED] in unresolved
    assert waiting.name not in upcoming


async def test_panel_is_edited_only_when_something_changed(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.advance(5)
    panel = await bot.panel()
    before = await edits(bot)
    await bot.dashboard.publish()
    bot.rig.clock.advance(5)
    await bot.dashboard.publish()
    assert await edits(bot) == before
    bot.rig.clock.advance(60)
    await bot.dashboard.publish()
    assert await edits(bot) == before + 1
    await bot.rig.tracker.edit(bot.rig.admin(), boss.id, name="改名")
    await bot.dashboard.publish()
    assert "改名" in bot.discord.text(panel)


async def test_a22_restart_edits_the_same_message_and_pins_it_again(bot: Bot) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    bot.discord.messages[panel]["pinned"] = False
    await bot.restart()
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == panel
    assert len(bot.discord.public(PANEL_CHANNEL)) == 1
    assert bot.discord.messages[panel]["pinned"]
    # Controls created before the restart still work.
    answer = await bot.discord.select(panel, "タラキン")
    assert "出現予定：2026/12/17 13:00 JST" in bot.discord.private(answer)


async def test_a22_deleted_panel_is_recreated_once(bot: Bot) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    del bot.discord.messages[panel]
    bot.rig.clock.advance(60)
    await bot.dashboard.publish()
    await bot.dashboard.publish()
    replacement = (await bot.rig.tracker.settings()).dashboard_message_id
    assert replacement != panel
    assert len(bot.discord.public(PANEL_CHANNEL)) == 1
    assert replacement is not None
    assert bot.discord.messages[replacement]["pinned"]
    assert "タラキン" in bot.discord.private(await bot.discord.select(replacement, "タラキン"))


@pytest.mark.parametrize("content", ["empty", "suspended only"])
async def test_a22_rev002_unchanged_panel_is_recreated_after_deletion(
    bot: Bot, content: str
) -> None:
    panel = await unchanging_panel(bot, content)
    await refresh(bot)
    del bot.discord.messages[panel]
    await refresh(bot)
    (message,) = [m for m in bot.discord.messages.values() if m["channel_id"] == str(PANEL_CHANNEL)]
    assert message["pinned"]
    assert (await bot.rig.tracker.settings()).dashboard_message_id == int(message["id"])
    assert bot.dashboard.problem is None
    answer = await bot.discord.click(int(message["id"]), "ヘルプ")
    assert bot.discord.private(answer) != texts.OLD_PANEL


@pytest.mark.parametrize("content", ["empty", "suspended only", "changing"])
async def test_a22_rev002_unpinned_panel_is_pinned_again(bot: Bot, content: str) -> None:
    if content == "changing":
        await bot.rig.add()
    panel = await unchanging_panel(bot, content)
    bot.discord.messages[panel]["pinned"] = False
    await refresh(bot, 1)
    assert bot.discord.messages[panel]["pinned"]
    assert len(bot.discord.public(PANEL_CHANNEL)) == 1


async def test_rev002_checking_an_intact_panel_changes_nothing(bot: Bot) -> None:
    await unchanging_panel(bot, "empty")
    bot.discord.requests.clear()
    await refresh(bot, 5)
    assert [method for method, _, _ in bot.discord.requests] == ["GET"] * 5


async def test_a19_rev002_failed_check_degrades_and_recovers(bot: Bot) -> None:
    await bot.rig.tracker.set_notification_channel(bot.rig.admin(), CHANNEL)
    panel = await unchanging_panel(bot, "empty")
    bot.discord.messages[panel]["pinned"] = False
    bot.discord.fail("PUT", ".*/pins/.*", http_error(403, 50013), times=3)
    await refresh(bot, 3)
    assert bot.dashboard.problem == "pin"
    assert len(bot.discord.public(CHANNEL)) == 1  # announced once
    bot.discord.fail("GET", ".*", http_error(503))
    await refresh(bot, 1)
    assert bot.dashboard.problem == "http_503_0"
    await refresh(bot, 1)
    assert bot.dashboard.problem is None
    assert bot.discord.messages[panel]["pinned"]
    assert len(bot.discord.public(PANEL_CHANNEL)) == 1


async def test_rev002_failed_edit_is_repeated_even_if_the_content_returns(bot: Bot) -> None:
    boss = await bot.rig.add("元の名前", "2026-12-18 13:00")
    panel = await bot.panel()
    await bot.rig.tracker.edit(bot.rig.admin(), boss.id, name="別の名前")
    bot.discord.fail("PATCH", ".*", http_error(503))
    await bot.dashboard.publish()
    # Discord had applied the edit although it answered with an error.
    bot.discord.messages[panel]["embeds"][0]["description"] = "別の名前"
    await bot.rig.tracker.edit(bot.rig.admin(), boss.id, name="元の名前")
    await bot.dashboard.publish()
    assert "元の名前" in bot.discord.text(panel)


@pytest.mark.parametrize("target", [PANEL_CHANNEL, CHANNEL])
@pytest.mark.parametrize("english", [False, True])
async def test_a15_a22_a45_rev003_repeated_relocation_changes_nothing(
    bot: Bot, target: int, english: bool
) -> None:
    await bot.rig.add()
    await bot.panel()
    options = {"チャンネル": target}
    await bot.discord.command("パネル", by=ADMIN, options=options, interaction_id=42)
    settings = await bot.rig.tracker.settings()
    panel = settings.dashboard_message_id
    assert panel is not None
    messages, audit = dict(bot.discord.messages), await bot.rig.rows("SELECT * FROM action_audit")
    bot.discord.english = english
    again = await bot.discord.command("パネル", by=ADMIN, options=options, interaction_id=42)
    assert bot.discord.private(again) == texts.DUPLICATE
    assert await bot.rig.tracker.settings() == settings
    assert await bot.rig.rows("SELECT * FROM action_audit") == audit
    assert {k: v for k, v in bot.discord.messages.items() if k in messages} == messages
    assert bot.discord.messages[panel]["pinned"]
    answer = await bot.discord.click(panel, "一覧")
    assert "タラキン" in bot.discord.private(answer)


async def test_a15_rev003_simultaneous_deliveries_create_one_panel(bot: Bot) -> None:
    old = await bot.panel()
    channel = bot.client.get_channel(CHANNEL)
    assert isinstance(channel, discord.TextChannel)
    actor = bot.rig.admin()
    results = await asyncio.gather(
        *(bot.dashboard.relocate(actor, channel) for _ in range(4)), return_exceptions=True
    )
    assert results.count(True) == 1
    assert sum(isinstance(result, DuplicateRequestError) for result in results) == 3
    (message,) = [m for m in bot.discord.messages.values() if m["pinned"]]
    settings = await bot.rig.tracker.settings()
    assert settings.dashboard_message_id == int(message["id"]) != old
    assert len(bot.discord.public(CHANNEL)) == 1


async def test_rev003_panel_that_was_not_activated_is_removed(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def refused(*_: object) -> bool:
        return False

    await bot.rig.add()
    panel = await bot.panel()
    monkeypatch.setattr(bot.rig.tracker, "set_dashboard", refused)
    answer = await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    assert bot.discord.private(answer) == texts.DUPLICATE
    assert bot.discord.public(CHANNEL) == []
    assert bot.discord.messages[panel]["pinned"]
    assert "タラキン" in bot.discord.text(panel)


async def test_a22_relocation_retires_the_old_panel(bot: Bot) -> None:
    await bot.rig.add()
    old = await bot.panel()
    old_control = bot.discord.menu(old)
    await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    settings = await bot.rig.tracker.settings()
    assert settings.dashboard_channel_id == CHANNEL
    assert bot.discord.text(old) == texts.PANEL_MOVED
    assert bot.discord.components(old) == []
    assert not bot.discord.messages[old]["pinned"]
    value = old_control["options"][0]["value"]
    late = await bot.discord.press(old, old_control["custom_id"], values=[value])
    assert bot.discord.private(late) == texts.OLD_PANEL


async def test_a22_old_panel_is_rejected_even_if_it_could_not_be_changed(bot: Bot) -> None:
    await bot.rig.add()
    old = await bot.panel()
    bot.discord.fail("PATCH", f".*/{old}", http_error(403, 50001))
    bot.discord.fail("DELETE", f".*/pins/{old}", http_error(403, 50013))
    await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    for label in ("一覧", "ヘルプ"):
        answer = await bot.discord.click(old, label)
        assert bot.discord.private(answer) == texts.OLD_PANEL


async def test_lost_relocation_race_leaves_no_second_panel(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bot.rig.add()
    panel = await bot.panel()

    async def lost(*_: object) -> None:
        raise DashboardChangedError

    monkeypatch.setattr(bot.rig.tracker, "set_dashboard", lost)
    answer = await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    assert bot.discord.private(answer) == texts.DASHBOARD_CHANGED
    assert bot.discord.public(CHANNEL) == []
    assert "タラキン" in bot.discord.text(panel)


async def test_a19_panel_trouble_is_announced_once_and_recovers(bot: Bot) -> None:
    await bot.rig.tracker.set_notification_channel(bot.rig.admin(), CHANNEL)
    await bot.rig.add()
    await bot.panel()
    bot.discord.fail("PATCH", ".*", http_error(403, 50001), times=3)
    for _ in range(3):
        bot.rig.clock.advance(60)
        await bot.dashboard.publish()
    (notice,) = bot.discord.public(CHANNEL)
    assert "パネルを更新できません" in notice
    assert bot.dashboard.problem == "http_403_50001"
    await bot.dashboard.publish()
    assert bot.dashboard.problem is None


async def test_unpinned_panel_still_works_and_says_so(bot: Bot) -> None:
    await bot.rig.add()
    bot.discord.fail("PUT", ".*/pins/.*", http_error(403, 50013))
    answer = await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": PANEL_CHANNEL})
    assert "ピン留めできませんでした" in bot.discord.private(answer)
    assert bot.dashboard.problem == "pin"


async def test_a04_a21_crowded_panel_reaches_every_boss_privately(bot: Bot) -> None:
    for index in range(60):
        await bot.rig.add(f"{'長' * 70}{index:02}", f"2026-12-17 14:{index:02}")
    panel = await bot.panel()
    shared = dict(bot.discord.messages[panel])
    found = await bot.discord.click(panel, "ほかのボスを探す")
    assert found.original is not None
    seen = {option["label"] for option in bot.discord.menu(found.original)["options"]}
    for _ in range(2):
        await bot.discord.click(found.original, "次へ ▶")
        seen |= {option["label"] for option in bot.discord.menu(found.original)["options"]}
    assert len(seen) == 60
    dialog = await bot.discord.click(found.original, "名前で検索")
    results = await bot.discord.submit(dialog, "59", found.original)
    assert "1体が見つかりました" in bot.discord.private(results)
    picked = await bot.discord.select(found.original, f"{'長' * 70}59")
    assert "14:59" in bot.discord.private(picked)
    nothing = await bot.discord.submit(dialog, "存在しない", found.original)
    assert "見つかりませんでした" in bot.discord.private(nothing)
    assert bot.discord.messages[panel] == shared


async def test_a06_defeat_now_from_the_panel(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.discord.click(card, "今、討伐した")
    assert bot.discord.text(card) == texts.DONE
    assert (await bot.rig.view(boss)).expected_at == jst("2026-12-17 14:00:10")
    panel_text, feedback = bot.discord.public(PANEL_CHANNEL)
    assert "タラキン" in panel_text
    assert "討伐を登録しました" in feedback


async def test_a41_feedback_is_temporary_only_in_the_panel_channel(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.discord.click(card, "今、討伐した")
    bot.rig.clock.set("2026-12-17 14:00:20")
    await bot.discord.command("討伐", options={"ボス": f"id:{boss.id}"}, channel=CHANNEL)
    (row,) = await bot.rig.rows("SELECT * FROM feedback_cleanup")
    assert row["channel_id"] == PANEL_CHANNEL
    assert row["delete_at"] == jst("2026-12-17 13:05:10")


async def clean_up(bot: Bot) -> None:
    for row in await bot.rig.tracker.due_cleanups():
        await bot.gateway.delete_own_message(row.channel_id, row.message_id)
        await bot.rig.tracker.finish_cleanup(row.message_id)


@pytest.mark.parametrize("alerts_in", [CHANNEL, PANEL_CHANNEL])
async def test_a41_only_player_results_disappear(bot: Bot, alerts_in: int) -> None:
    where = {"by": ADMIN, "channel": PANEL_CHANNEL}
    panel = await bot.panel()
    await bot.discord.command("通知先", options={"チャンネル": alerts_in}, **where)
    times = {"リスポーン時間": "1", "出現予定": "12:30"}
    await bot.discord.command("登録", options={"名前": "タラキン", **times}, **where)
    await bot.discord.command("登録", options={"名前": "消すボス", **times}, **where)
    await bot.discord.command("編集", options={"ボス": "タラキン", "リスポーン時間": "2"}, **where)
    asked = await bot.discord.command("削除", options={"ボス": "消すボス"}, **where)
    assert asked.original is not None
    await bot.discord.click(asked.original, texts.CONFIRM_BUTTON, by=ADMIN)
    bot.rig.clock.set("2026-12-17 12:30")
    alert_id = await bot.gateway.send_alert(
        Alert(
            1, "タラキン", jst("2026-12-17 12:35"), False, "x", alerts_in, None, bot.rig.clock.now()
        )
    )
    kept = set(bot.discord.messages)
    # An administrator's report is a player action like any other.
    await bot.discord.command("討伐", options={"ボス": "タラキン"}, **where)
    bot.rig.clock.set("2026-12-17 14:30:10")
    for name, options in (("未出現", {}), ("時刻修正", {"出現予定": "20:00"})):
        asked = await bot.discord.command(
            name, options={"ボス": "タラキン", **options}, channel=PANEL_CHANNEL
        )
        assert asked.original is not None
        await bot.discord.click(asked.original, texts.CONFIRM_BUTTON)
    audit = await bot.rig.rows("SELECT * FROM action_audit")
    recorded = await bot.rig.rows("SELECT message_id FROM feedback_cleanup")
    assert len(recorded) == 3
    assert not kept & {row["message_id"] for row in recorded}
    assert {panel, alert_id} <= kept
    bot.rig.clock.advance(300)
    await clean_up(bot)
    assert not {row["message_id"] for row in recorded} & set(bot.discord.messages)
    assert kept <= set(bot.discord.messages)
    assert await bot.rig.rows("SELECT * FROM action_audit") == audit


async def test_a42_recorded_deletion_is_not_retargeted_by_relocation(bot: Bot) -> None:
    boss = await bot.rig.add()
    await bot.panel()
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.discord.command("討伐", options={"ボス": boss.name}, channel=PANEL_CHANNEL)
    (row,) = await bot.rig.rows("SELECT * FROM feedback_cleanup")
    await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    await bot.restart()
    bot.rig.clock.advance(300)
    (due,) = await bot.rig.tracker.due_cleanups()
    assert (due.channel_id, due.message_id) == (PANEL_CHANNEL, row["message_id"])
    await clean_up(bot)
    assert row["message_id"] not in bot.discord.messages


async def start_moving(bot: Bot, channel_id: int) -> asyncio.Task[bool]:
    channel = bot.client.get_channel(channel_id)
    assert isinstance(channel, discord.TextChannel)
    task = asyncio.create_task(bot.dashboard.relocate(bot.rig.admin(), channel))
    await asyncio.sleep(0.2)
    return task


@pytest.mark.parametrize("alerts_in", [CHANNEL, PANEL_CHANNEL])
@pytest.mark.parametrize(("posted_in", "temporary"), [(PANEL_CHANNEL, True), (CHANNEL, False)])
async def test_a41_rev005_panel_stays_until_feedback_is_posted(
    bot: Bot, monkeypatch: pytest.MonkeyPatch, alerts_in: int, posted_in: int, temporary: bool
) -> None:
    """The panel moves to the other channel while feedback is on its way."""
    boss = await bot.rig.add()
    await bot.panel()
    await bot.rig.tracker.set_notification_channel(bot.rig.admin(), alerts_in)
    bot.rig.clock.set("2026-12-17 13:00:10")
    original, moving = Reply.public, []

    async def slow(reply: Reply, content: str) -> int | None:
        moving.append(await start_moving(bot, CHANNEL))
        settings = await bot.rig.tracker.settings()
        assert settings.dashboard_channel_id == PANEL_CHANNEL  # the move is waiting
        return await original(reply, content)

    monkeypatch.setattr(Reply, "public", slow)
    await bot.discord.command("討伐", options={"ボス": boss.name}, channel=posted_in)
    assert await moving[0]
    assert (await bot.rig.tracker.settings()).dashboard_channel_id == CHANNEL
    rows = await bot.rig.rows("SELECT message_id, channel_id, delete_at FROM feedback_cleanup")
    assert len(rows) == temporary
    if temporary:
        assert "討伐を登録しました" in bot.discord.text(rows[0]["message_id"])
        assert rows[0]["channel_id"] == PANEL_CHANNEL
        assert rows[0]["delete_at"] == jst("2026-12-17 13:05:10")


@pytest.mark.parametrize(("posted_in", "temporary"), [(PANEL_CHANNEL, False), (CHANNEL, True)])
async def test_a41_rev005_feedback_waits_for_the_panel_to_arrive(
    bot: Bot, monkeypatch: pytest.MonkeyPatch, posted_in: int, temporary: bool
) -> None:
    """Feedback is requested at the moment the new panel is being activated."""
    boss = await bot.rig.add()
    await bot.panel()
    bot.rig.clock.set("2026-12-17 13:00:10")
    original, ready = bot.rig.tracker.set_dashboard, asyncio.Event()

    async def slow(*arguments: Any) -> bool:
        await ready.wait()
        return await original(*arguments)

    monkeypatch.setattr(bot.rig.tracker, "set_dashboard", slow)
    moving = await start_moving(bot, CHANNEL)
    command = asyncio.create_task(
        bot.discord.command("討伐", options={"ボス": boss.name}, channel=posted_in)
    )
    await asyncio.sleep(0.2)
    assert (await bot.rig.view(boss)).last_defeat_at is not None  # committed without waiting
    assert not any("討伐を登録" in text for text in bot.discord.public(posted_in))
    ready.set()
    assert await moving
    await command
    assert any("討伐を登録" in text for text in bot.discord.public(posted_in))
    rows = await bot.rig.rows("SELECT channel_id FROM feedback_cleanup")
    assert rows == ([{"channel_id": CHANNEL}] if temporary else [])


async def test_rev005_hanging_feedback_does_not_hold_the_panel(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def hang(*_: object) -> None:
        await asyncio.Event().wait()

    boss = await bot.rig.add()
    await bot.panel()
    bot.rig.clock.set("2026-12-17 13:00:10")
    monkeypatch.setattr(flows, "POST_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(Reply, "public", hang)
    await bot.discord.command("討伐", options={"ボス": boss.name}, channel=PANEL_CHANNEL)
    assert await (await start_moving(bot, CHANNEL))
    assert (await bot.rig.view(boss)).last_defeat_at is not None


async def test_rev005_feedback_appears_even_if_the_panel_channel_is_unknown(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken() -> None:
        raise sqlite3.OperationalError("disk I/O error")

    boss = await bot.rig.add()
    await bot.panel()
    bot.rig.clock.set("2026-12-17 13:00:10")
    monkeypatch.setattr(bot.rig.tracker, "settings", broken)
    answer = await bot.discord.command("討伐", options={"ボス": boss.name}, channel=PANEL_CHANNEL)
    assert "討伐を登録しました" in bot.discord.text(answer.original)


async def test_unrecorded_cleanup_does_not_look_like_a_failed_change(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: int) -> None:
        raise sqlite3.OperationalError("disk I/O error")

    boss = await bot.rig.add()
    await bot.panel()
    bot.rig.clock.set("2026-12-17 13:00:10")
    monkeypatch.setattr(bot.rig.tracker, "schedule_cleanup", broken)
    answer = await bot.discord.command("討伐", options={"ボス": boss.name}, channel=PANEL_CHANNEL)
    assert "討伐を登録しました" in bot.discord.text(answer.original)
    assert all(texts.FAILED not in text for text in bot.discord.public(PANEL_CHANNEL))


async def test_a14_controls_belong_to_one_person(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    before = await bot.rig.dump()
    for label in ("今、討伐した", "討伐時刻を入力", "出現予定を修正", "出現しなかった"):
        answer = await bot.discord.click(card, label, by=OTHER_PLAYER)
        assert answer.modal is None
        assert texts.NOT_YOURS in bot.discord.text(answer.original)
        card = await bot.card(boss)
    assert await bot.rig.dump() == before


async def test_a14_correction_dialog_confirms_old_and_new_time(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    dialog = await bot.discord.click(card, "出現予定を修正")
    await bot.discord.submit(dialog, "18:45", card)
    text = bot.discord.text(card)
    assert "変更前の出現予定：2026/12/17 13:00 JST" in text
    assert "変更後の出現予定：2026/12/17 18:45 JST" in text
    await bot.discord.click(card, texts.CANCEL_BUTTON)
    assert bot.discord.text(card) == texts.CANCELLED
    assert (await bot.rig.view(boss)).expected_at == jst("2026-12-17 13:00")


async def test_invalid_dialog_input_keeps_the_controls(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    dialog = await bot.discord.click(card, "討伐時刻を入力")
    await bot.discord.submit(dialog, "さっき", card)
    assert "時刻を読み取れませんでした" in bot.discord.text(card)
    assert "今、討伐した" in bot.discord.labels(card)


async def test_a37_controls_opened_before_the_fight_work_after_the_advance(bot: Bot) -> None:
    boss = await bot.rig.add(hours=2)
    card = await bot.card(boss)
    dialog = await bot.discord.click(card, "討伐時刻を入力")
    bot.rig.clock.set("2026-12-17 13:03")
    await bot.rig.tracker.reconcile_all()
    await bot.restart()
    await bot.discord.submit(dialog, "13:02", card)
    assert (await bot.rig.view(boss)).expected_at == jst("2026-12-17 15:02")


async def test_a38_outdated_control_shows_the_current_state(bot: Bot) -> None:
    boss = await bot.rig.add()
    card = await bot.card(boss)
    await bot.rig.tracker.edit(bot.rig.admin(), boss.id, name="改名")
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.discord.click(card, "今、討伐した")
    text = bot.discord.text(card)
    assert texts.STALE in text
    assert "改名" in text
    # The refreshed controls are bound to the new state.
    await bot.discord.click(card, "今、討伐した")
    assert bot.discord.text(card) == texts.DONE


async def test_confirmation_does_not_survive_a_restart(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:00:10")
    card = await bot.card(boss)
    await bot.discord.click(card, "出現しなかった")
    confirm = bot.discord.component(card, texts.CONFIRM_BUTTON)["custom_id"]
    await bot.restart()
    await bot.discord.press(card, confirm)
    assert bot.discord.text(card) == texts.CONFIRMATION_GONE
    assert (await bot.rig.view(boss)).state is State.POSSIBLY_APPEARED


@pytest.mark.parametrize(
    "custom_id",
    ["", "n0:panel:1:list", "n1:panel:1:evil", "n1:act:now:1:2", "n1:confirm:yes:", "x" * 100],
)
async def test_a23_forged_controls_are_refused(bot: Bot, custom_id: str) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    before = await bot.rig.dump()
    answer = await bot.discord.press(panel, custom_id)
    assert bot.discord.private(answer) == texts.OLD_PANEL
    assert await bot.rig.dump() == before


async def test_a23_forged_menu_values_are_refused(bot: Bot) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    control = bot.discord.menu(panel)["custom_id"]
    for value in ("999", "1 OR 1=1", "9" * 30, "١"):
        answer = await bot.discord.press(panel, control, values=[value])
        assert bot.discord.private(answer) == texts.BOSS_GONE

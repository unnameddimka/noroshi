"""A63: the rows of /次のボス and /next stay usable, and only for the occurrence they showed."""

from __future__ import annotations

import asyncio
import base64
import shutil
from collections.abc import Awaitable, Callable
from dataclasses import replace
from pathlib import Path

import pytest

from noroshi.application.model import Binding, BossView, DeleteBoss
from noroshi.discord_adapter import pages, texts
from noroshi.discord_adapter.ids import MAX_CUSTOM_ID, UpcomingRowId, decode, encode
from noroshi.discord_adapter.upcoming import UpcomingRow, UpcomingRows, row_key
from noroshi.domain.schedule import State
from tests.contract.conftest import Bot
from tests.contract.fake_discord import Answer
from tests.integration.rig import HOUR
from tests.support import ADMIN, GUILD, OTHER_GUILD, OTHER_PLAYER, PANEL_CHANNEL, PLAYER, jst

NOW, AT, FIX, NONE = "今、討伐した", "討伐時刻を入力", "出現予定を修正", "出現しなかった"
NEXT_PAGE = "次へ ▶"
AHEAD = "まだ出現予定時刻になっていない"


async def next_list(bot: Bot, **kw: int) -> int:
    answer = await bot.discord.command("次のボス", **kw)  # type: ignore[arg-type]
    assert answer.original is not None
    return answer.original


def row_id(bot: Bot, shown: int, index: int = 0) -> str:
    return str(bot.discord.rows(shown)[index][1]["custom_id"])


async def card(bot: Bot, shown: int, name: str = "タラキン") -> int:
    """Press the row; the card has to offer its actions in a message of its own."""
    answer = await bot.discord.operate(shown, name)
    assert answer.original not in (None, shown)
    assert answer.original is not None
    assert NOW in bot.discord.labels(answer.original), bot.discord.text(answer.original)
    return answer.original


async def refused(bot: Bot, shown: int, name: str = "タラキン") -> str:
    """Press the row; it must show the state without offering anything, and change nothing."""
    await bot.rig.tracker.reconcile_all()
    before = await bot.rig.dump()
    answer = await bot.discord.operate(shown, name)
    text = bot.discord.private(answer)
    assert texts.ROW_GONE in text
    assert "状態：" in text
    assert answer.original is not None
    assert bot.discord.labels(answer.original) == []
    assert await bot.rig.dump() == before
    return text


# How long a row works


@pytest.mark.parametrize("english", [False, True])
@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("seconds", [pages.PAGE_SECONDS, 5 * HOUR])
async def test_a63_row_outlives_its_page(
    bot: Bot, seconds: int, restart: bool, english: bool
) -> None:
    await bot.rig.add(at="2026-12-17 13:00", delay=86_400)
    bot.discord.english = english
    shown = await next_list(bot)
    bot.rig.clock.advance(seconds)
    if restart:
        await bot.restart()
    opened = await card(bot, shown)
    assert bot.discord.rows(shown)  # the list itself is left alone
    if seconds < HOUR:
        assert "確認してください" in bot.discord.text(
            (await bot.discord.click(opened, NOW)).original
        )
    else:
        await bot.discord.click(opened, NOW)
        assert bot.discord.text(opened) == texts.DONE


async def test_a63_rows_of_every_page_and_the_later_boss(bot: Bot) -> None:
    for index in range(12):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 13:{index:02}", delay=86_400)
    shown = await next_list(bot)
    first = bot.discord.rows(shown)
    await bot.discord.click(shown, NEXT_PAGE)
    second = bot.discord.rows(shown)
    assert len(first) + len(second) == 12
    for text, _ in (first[0], second[0]):
        assert "ボス" in text
    assert "2026/12/17 12:00" in bot.discord.text(shown)  # when it was opened, on every page
    bot.rig.clock.advance(2 * HOUR)
    for _, button in first + second:
        answer = await bot.discord.press(shown, button["custom_id"])
        assert NOW in bot.discord.labels(answer.original or 0)


async def test_a63_later_boss_outside_the_window(bot: Bot) -> None:
    await bot.rig.add(at="2026-12-17 20:00", delay=86_400)
    shown = await next_list(bot)
    bot.rig.clock.advance(7 * HOUR)
    await bot.restart()
    await card(bot, shown)


@pytest.mark.parametrize("slow", [False, True])
@pytest.mark.parametrize("restart", [False, True])
async def test_a63_expired_page_button_leaves_the_rows(
    bot: Bot, restart: bool, slow: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    for index in range(12):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 13:{index:02}", delay=86_400)
    shown = await next_list(bot)
    before = bot.discord.text(shown)
    bot.rig.clock.advance(pages.PAGE_SECONDS)
    if restart:
        await bot.restart()
    if slow:
        monkeypatch.setattr("noroshi.discord_adapter.flows.DEFER_AFTER_SECONDS", 0)
    known = set(bot.discord.messages)
    await bot.discord.click(shown, NEXT_PAGE)
    assert bot.discord.text(shown) == before
    (told,) = set(bot.discord.messages) - known
    assert bot.discord.text(told) == texts.NEXT_PAGE_GONE
    assert bot.discord.messages[told]["flags"] & 64
    await card(bot, shown, "ボス00")


async def test_a63_nothing_is_stored_for_a_row(bot: Bot) -> None:
    await bot.rig.add(delay=86_400)
    before = await bot.rig.dump()
    shown = [await next_list(bot) for _ in range(3)]
    bot.rig.clock.advance(5 * HOUR)
    for message in shown:
        await card(bot, message)
    assert await bot.rig.dump() == before


@pytest.mark.parametrize("command", ["一覧", "全予定"])
async def test_a63_other_lists_keep_their_limit(bot: Bot, command: str) -> None:
    await bot.rig.add(delay=86_400)
    panel = await bot.panel()
    await bot.dashboard.publish()
    if command == "一覧":
        answer = await bot.discord.command(command)
    else:
        answer = await bot.discord.click(panel, command)
    assert answer.original is not None
    bot.rig.clock.advance(pages.PAGE_SECONDS)
    late = await bot.discord.operate(answer.original, "タラキン")
    assert bot.discord.private(late) == texts.PAGE_GONE


# Which occurrence


async def target(bot: Bot, boss: BossView) -> str:
    """The occurrence a non-appearance report was made for."""
    view = await bot.rig.view(boss)
    assert view.state is State.NOT_APPEARED
    return texts.format_jst(view.expected_at or 0)


async def confirm(bot: Bot, message: int) -> None:
    await bot.discord.click(message, texts.CONFIRM_BUTTON)


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("at", ["2026-12-17 13:00:40", "2026-12-17 13:40", "2026-12-17 14:00:45"])
async def test_a63_one_advancement_keeps_the_original(bot: Bot, at: str, restart: bool) -> None:
    """Also when the next occurrence has elapsed as well: a report must not move on to it."""
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set(at)
    await bot.rig.tracker.reconcile_all()
    if restart:
        await bot.restart()
    opened = await card(bot, shown)
    assert texts.earlier_occurrence(jst("2026-12-17 13:00")) in bot.discord.text(opened)
    await bot.discord.click(opened, NONE)
    assert "2026/12/17 13:00 JST" in bot.discord.text(opened)
    await confirm(bot, opened)
    assert await target(bot, boss) == "2026/12/17 13:00 JST"


async def test_a63_panel_card_still_means_the_latest(bot: Bot) -> None:
    """The contrast to the case above, and unchanged: the panel asks about the current state."""
    boss = await bot.rig.add()
    panel = await bot.panel()
    bot.rig.clock.set("2026-12-17 14:00:45")
    await bot.dashboard.publish()
    answer = await bot.discord.operate(panel, "タラキン")
    assert answer.original is not None
    await bot.discord.click(answer.original, NONE)
    await confirm(bot, answer.original)
    assert await target(bot, boss) == "2026/12/17 14:00 JST"


@pytest.mark.parametrize("label", [AT, FIX])
async def test_a63_dialogs_keep_the_original(bot: Bot, label: str) -> None:
    """A typing error shows the card again, still for the occurrence of the row."""
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 14:00:45")
    opened = await card(bot, shown)
    dialog = await bot.discord.click(opened, label)
    await bot.discord.submit(dialog, "1時", opened)
    assert texts.earlier_occurrence(jst("2026-12-17 13:00")) in bot.discord.text(opened)
    again = await bot.discord.click(opened, label)
    await bot.discord.submit(again, "1時", opened)
    await bot.discord.click(opened, NONE)
    await confirm(bot, opened)
    assert await target(bot, boss) == "2026/12/17 13:00 JST"


async def test_a63_dialog_error_after_a_change_offers_nothing_old(bot: Bot) -> None:
    await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:40")
    opened = await card(bot, shown)
    dialog = await bot.discord.click(opened, AT)
    bot.rig.clock.set("2026-12-17 14:01:30")  # beyond the occurrence
    await bot.discord.submit(dialog, "1時", opened)
    assert texts.STALE in bot.discord.text(opened)


@pytest.mark.parametrize(
    ("label", "text", "expected"),
    [(AT, "1302", "2026-12-17 14:02"), (FIX, "1430", "2026-12-17 14:30")],
)
async def test_a63_times_entered_from_an_old_row(
    bot: Bot, label: str, text: str, expected: str
) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:20")
    opened = await card(bot, shown)
    await bot.discord.submit(await bot.discord.click(opened, label), text, opened)
    if label == FIX:
        await confirm(bot, opened)
    assert bot.discord.text(opened) == texts.DONE
    view = await bot.rig.view(boss)
    assert (view.expected_at, view.probable) == (jst(expected), False)


async def test_a63_estimate_ahead_is_not_taken_for_its_predecessor(bot: Bot) -> None:
    """The row shows the estimate of 14:00:30. Before that, nobody can have missed it, and the
    occurrence of 13:00 is not what the row was about."""
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:00:40")
    await bot.rig.tracker.reconcile_all()
    shown = await next_list(bot)
    opened = await card(bot, shown)
    assert "出現回が対象です" not in bot.discord.text(opened)
    await bot.discord.click(opened, NONE)
    assert AHEAD in bot.discord.text(opened)
    assert (await bot.rig.view(boss)).state is State.EXPECTED
    bot.rig.clock.set("2026-12-17 14:00:40")
    opened = await card(bot, shown)
    await bot.discord.click(opened, NONE)
    await confirm(bot, opened)
    assert await target(bot, boss) == "2026/12/17 14:00 JST"


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("stepwise", [False, True])
async def test_a63_two_advancements_end_the_row(bot: Bot, stepwise: bool, restart: bool) -> None:
    await bot.rig.add()
    shown = await next_list(bot)
    if stepwise:
        bot.rig.clock.set("2026-12-17 13:00:40")
        await card(bot, shown)
    bot.rig.clock.set("2026-12-17 14:01:00")
    if restart:
        await bot.restart()
    assert "出現予定：2026/12/17 15:01 JST" in await refused(bot, shown)


# Which changes end a row

type Change = Callable[[Bot, BossView], Awaitable[object]]


async def edit(bot: Bot, boss: BossView, **values: object) -> None:
    changed = await bot.rig.tracker.edit(bot.rig.admin(), boss.id, **values)  # type: ignore[arg-type]
    assert changed[0] != changed[1]


EDITS: dict[str, Change] = {
    "interval": lambda bot, boss: edit(bot, boss, respawn=5 * HOUR),
    "delay": lambda bot, boss: edit(bot, boss, delay=77),
    "initial delay": lambda bot, boss: edit(bot, boss, initial_delay=0),
    "included": lambda bot, boss: edit(bot, boss, included=False),
    "probability": lambda bot, boss: edit(bot, boss, probability=33),
}


@pytest.mark.parametrize("advanced", [False, True])
@pytest.mark.parametrize("change", EDITS)
async def test_a63_catalog_edits_keep_the_row(bot: Bot, change: str, advanced: bool) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    await EDITS[change](bot, boss)
    bot.rig.clock.set("2026-12-17 13:00:40" if advanced else "2026-12-17 13:00:10")
    opened = await card(bot, shown)
    await bot.discord.click(opened, NOW)
    assert bot.discord.text(opened) == texts.DONE
    await refused(bot, shown)


async def test_a63_renamed_boss_is_shown_with_its_new_name(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    await edit(bot, boss, name="改名")
    assert "改名" in bot.discord.text(await card(bot, shown))


async def test_a63_edit_after_the_card_was_opened_still_counts(bot: Bot) -> None:
    """The card is a pending action with the existing rules; only the row tolerates the edit."""
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:10")
    opened = await card(bot, shown)
    await edit(bot, boss, delay=77)
    await bot.discord.click(opened, NOW)
    assert texts.STALE in bot.discord.text(opened)
    assert (await bot.rig.view(boss)).last_defeat_at is None


async def defeat(bot: Bot, boss: BossView) -> None:
    await bot.rig.defeat_now(boss)


async def defeat_by_another(bot: Bot, boss: BossView) -> None:
    await bot.rig.defeat_now(boss, bot.rig.actor(OTHER_PLAYER))


async def correct(bot: Bot, boss: BossView) -> None:
    await bot.rig.confirm(await bot.rig.correct(boss, "2026-12-17 13:30"))


async def correct_and_back(bot: Bot, boss: BossView) -> None:
    await correct(bot, boss)
    await bot.rig.confirm(await bot.rig.correct(boss, "2026-12-17 13:00"))


async def missed(bot: Bot, boss: BossView) -> None:
    await bot.rig.confirm(await bot.rig.not_appeared(boss))


async def missed_and_resumed(bot: Bot, boss: BossView) -> None:
    await missed(bot, boss)
    await bot.rig.confirm(await bot.rig.correct(boss, "2026-12-17 15:00"))


async def reset(bot: Bot, boss: BossView) -> None:
    await bot.rig.reset("2026-12-17 12:50")


ENDS: dict[str, Change] = {
    "defeat": defeat,
    "defeat by another member": defeat_by_another,
    "correction": correct,
    "correction and back": correct_and_back,
    "non-appearance": missed,
    "non-appearance and recovery": missed_and_resumed,
    "reset": reset,
}


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("initial", [None, 1])
@pytest.mark.parametrize("change", ENDS)
async def test_a63_reports_end_the_row(
    bot: Bot, change: str, initial: int | None, restart: bool
) -> None:
    boss = await bot.rig.add(initial=initial)
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await ENDS[change](bot, boss)
    if restart:
        await bot.restart()
    await refused(bot, shown)


async def test_a63_missed_predecessor_ends_the_row_of_the_estimate(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:00:40")
    await bot.rig.tracker.reconcile_all()
    shown = await next_list(bot)
    await missed(bot, boss)
    await refused(bot, shown)


@pytest.mark.parametrize("why", ["excluded", "defeated afterwards"])
async def test_a63_reset_that_skips_the_boss_keeps_the_row(bot: Bot, why: str) -> None:
    boss = await bot.rig.add(included=why != "excluded", initial=1)
    await bot.rig.add("別のボス", initial=1)
    if why != "excluded":
        bot.rig.clock.set("2026-12-17 13:00:10")
        await defeat(bot, boss)
    shown = await next_list(bot)
    bot.rig.clock.advance(300)
    await bot.rig.reset("2026-12-17 11:00" if why == "excluded" else "2026-12-17 13:00")
    await card(bot, shown)


async def test_a63_removed_boss(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    asked = await bot.rig.tracker.submit(bot.rig.admin(), DeleteBoss(boss.id))
    await bot.rig.confirm(asked, ADMIN, admin=True)
    await bot.rig.add()  # the same name again
    answer = await bot.discord.operate(shown, "タラキン")
    assert bot.discord.private(answer) == texts.BOSS_GONE


async def test_a63_row_cannot_report_the_next_occurrence(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.discord.click(await card(bot, shown), NOW)
    reported = await bot.rig.view(boss)
    for at in ("2026-12-17 13:01", "2026-12-17 14:00:15", "2026-12-17 14:30"):
        bot.rig.clock.set(at)
        await refused(bot, shown)
    assert (await bot.rig.view(boss)).last_defeat_at == reported.last_defeat_at


async def test_a63_only_one_of_two_open_cards_counts(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:10")
    first, second = await card(bot, shown), await card(bot, shown)
    assert first != second
    await asyncio.gather(bot.discord.click(first, NOW), bot.discord.click(second, NOW))
    answers = sorted([bot.discord.text(first), bot.discord.text(second)], key=len)
    assert answers[0] == texts.DONE
    assert texts.STALE in answers[1]
    assert len(await bot.rig.rows("SELECT * FROM action_audit WHERE operation = 'defeat'")) == 1
    assert (await bot.rig.view(boss)).last_defeat_at == jst("2026-12-17 13:00:10")


async def test_a63_members_with_their_own_lists(bot: Bot) -> None:
    await bot.rig.add()
    mine, theirs = await next_list(bot), await next_list(bot, by=OTHER_PLAYER)
    assert row_id(bot, mine) != row_id(bot, theirs)
    bot.rig.clock.set("2026-12-17 13:00:10")
    opened = await card(bot, mine)
    other = await bot.discord.operate(theirs, "タラキン", by=OTHER_PLAYER)
    await asyncio.gather(
        bot.discord.click(opened, NOW),
        bot.discord.click(other.original or 0, NOW, by=OTHER_PLAYER),
    )
    assert len(await bot.rig.rows("SELECT * FROM action_audit WHERE operation = 'defeat'")) == 1


async def test_a63_state_changes_between_card_and_commit(bot: Bot) -> None:
    """The check in the transaction decides, not the one when the row was pressed."""
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:40")
    opened = await card(bot, shown)
    bot.rig.clock.set("2026-12-17 14:01:30")
    await bot.discord.click(opened, NOW)
    assert texts.STALE in bot.discord.text(opened)
    assert (await bot.rig.view(boss)).last_defeat_at is None


async def test_a63_confirmation_still_expires(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    bot.rig.clock.set("2026-12-17 13:00:40")
    opened = await card(bot, shown)
    await bot.discord.click(opened, NONE)
    bot.rig.clock.advance(120)
    await confirm(bot, opened)
    assert texts.CONFIRMATION_GONE in bot.discord.text(opened)
    assert (await bot.rig.view(boss)).state is State.EXPECTED
    await card(bot, shown)  # but the row can start again


# After an older database was restored


async def back_up(bot: Bot) -> Path:
    await bot.rig.stop()
    backup = bot.rig.path.with_name("backup.sqlite3")
    shutil.copy(bot.rig.path, backup)
    await bot.rig.start()
    await bot.start()
    return backup


async def restore(bot: Bot, backup: Path) -> None:
    """Back to the backup; what Discord shows and the key stay as they are."""
    await bot.rig.stop()
    for leftover in bot.rig.path.parent.glob(bot.rig.path.name + "-*"):
        leftover.unlink()
    shutil.copy(backup, bot.rig.path)
    await bot.rig.start()
    await bot.start()


def count_occurrences(monkeypatch: pytest.MonkeyPatch) -> None:
    """Number occurrences so that the same steps after a restore give the same numbers."""
    monkeypatch.setattr("noroshi.storage.repository.new_occurrence_id", lambda now, last: last + 1)


async def use(bot: Bot, opened: int, label: str) -> str:
    """Use one action of an open card to the end and return the final text."""
    if label in (AT, FIX):
        dialog = await bot.discord.click(opened, label)
        await bot.discord.submit(dialog, "1340" if label == AT else "1500", opened)
    else:
        await bot.discord.click(opened, label)
    if texts.CONFIRM_BUTTON in bot.discord.labels(opened):
        await confirm(bot, opened)
    return bot.discord.text(opened)


async def test_rev014_row_never_reaches_another_boss(bot: Bot) -> None:
    """The other boss has the same number, revisions and instant as the one that was shown."""
    backup = await back_up(bot)
    old = await bot.rig.add()
    shown = await next_list(bot)
    await restore(bot, backup)
    new = await bot.rig.add("別のボス")
    assert (new.id, new.revision, new.human_revision, new.expected_at) == (
        (old.id, old.revision, old.human_revision, old.expected_at)
    )
    for at in ("2026-12-17 12:30", "2026-12-17 13:00:10", "2026-12-17 13:00:40"):
        bot.rig.clock.set(at)
        await refused(bot, shown)
    assert (await bot.rig.view(new)).last_defeat_at is None


@pytest.mark.parametrize("label", [NOW, AT, FIX, NONE])
@pytest.mark.parametrize("source", ["list", "panel"])
async def test_rev014_open_card_never_reaches_another_boss(
    bot: Bot, source: str, label: str
) -> None:
    await bot.panel()
    backup = await back_up(bot)
    await bot.rig.add()
    if source == "list":
        opened = await card(bot, await next_list(bot))
    else:
        await bot.dashboard.publish()
        settings = await bot.rig.tracker.settings()
        answer = await bot.discord.operate(settings.dashboard_message_id or 0, "タラキン")
        opened = answer.original or 0
    await restore(bot, backup)
    await bot.rig.add("別のボス")
    bot.rig.clock.set("2026-12-17 13:45:10")
    await bot.rig.tracker.reconcile_all()
    before = await bot.rig.dump()
    assert texts.STALE in await use(bot, opened, label)
    assert await bot.rig.dump() == before


@pytest.mark.parametrize("label", [NOW, AT, FIX, NONE])
@pytest.mark.parametrize("same_number", [False, True])
async def test_rev015_open_card_keeps_its_occurrence(
    bot: Bot, label: str, same_number: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Refused by the number, and even with an equal number by the instant, at the very commit."""
    if same_number:
        count_occurrences(monkeypatch)
    boss = await bot.rig.add()
    backup = await back_up(bot)
    bot.rig.clock.set("2026-12-17 12:30")
    await correct(bot, boss)
    old = await bot.rig.view(boss)
    shown = await next_list(bot)
    opened = await card(bot, shown)
    await restore(bot, backup)
    await bot.rig.confirm(await bot.rig.correct(boss, "2026-12-17 13:45"))
    new = await bot.rig.view(boss)
    assert (new.cycle_id == old.cycle_id) is same_number
    assert (new.revision, new.human_revision) == (old.revision, old.human_revision)
    await refused(bot, shown)
    bot.rig.clock.set("2026-12-17 13:45:10")
    before = await bot.rig.dump()
    assert texts.STALE in await use(bot, opened, label)
    assert await bot.rig.dump() == before


@pytest.mark.parametrize("label", [AT, FIX])
async def test_rev015_open_dialog_keeps_its_occurrence(
    bot: Bot, label: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    count_occurrences(monkeypatch)
    boss = await bot.rig.add()
    backup = await back_up(bot)
    bot.rig.clock.set("2026-12-17 12:30")
    await correct(bot, boss)
    opened = await card(bot, await next_list(bot))
    dialog = await bot.discord.click(opened, label)
    await restore(bot, backup)
    await bot.rig.confirm(await bot.rig.correct(boss, "2026-12-17 13:45"))
    bot.rig.clock.set("2026-12-17 13:45:10")
    before = await bot.rig.dump()
    for text in ("1340", "1時"):  # usable and mistyped
        await bot.discord.submit(dialog, text, opened)
        assert texts.STALE in bot.discord.text(opened)
    assert await bot.rig.dump() == before


async def test_a63_occurrence_that_the_backup_knows_stays_usable(bot: Bot) -> None:
    """It is the very same occurrence, and its report was lost with the restore."""
    boss = await bot.rig.add()
    shown = await next_list(bot)
    opened = await card(bot, shown)
    backup = await back_up(bot)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await defeat(bot, boss)
    await restore(bot, backup)
    await card(bot, shown)
    await bot.discord.click(opened, NOW)
    assert bot.discord.text(opened) == texts.DONE


async def test_a63_restored_database_with_an_older_record(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    await bot.rig.execute("UPDATE bosses SET revision = revision + 1 WHERE id = ?", boss.id)
    newer = await next_list(bot)
    await card(bot, shown)
    await bot.rig.execute("UPDATE bosses SET revision = revision - 1 WHERE id = ?", boss.id)
    await refused(bot, newer)


# Who may use it, and what a button is made of


async def test_a63_rows_are_personal(bot: Bot) -> None:
    await bot.rig.add("秘密のボス")
    mine, theirs = await next_list(bot), await next_list(bot, by=OTHER_PLAYER)
    before = await bot.rig.dump()
    answer = await bot.discord.press(theirs, row_id(bot, mine), by=OTHER_PLAYER)
    assert bot.discord.private(answer) == texts.NOT_YOURS
    assert await bot.rig.dump() == before


@pytest.mark.parametrize("guild_id", [None, OTHER_GUILD])
async def test_a63_rows_are_for_this_server(bot: Bot, guild_id: int | None) -> None:
    await bot.rig.add()
    shown = await next_list(bot)
    answer: Answer = await bot.discord.press(shown, row_id(bot, shown), guild_id=guild_id)
    assert bot.discord.private(answer) == texts.NOT_ALLOWED


async def test_a63_altered_buttons_are_refused(bot: Bot) -> None:
    await bot.rig.add()
    shown = await next_list(bot)
    control = row_id(bot, shown)
    prefix, sealed = control[:8], control[8:]
    raw = bytearray(base64.urlsafe_b64decode(sealed + "=="))
    altered = []
    for position in range(len(raw)):
        raw[position] ^= 1
        altered.append(prefix + base64.urlsafe_b64encode(bytes(raw)).decode().rstrip("="))
        raw[position] ^= 1
    assert len(altered) == 64
    for custom_id in [*altered[7:64:8], altered[48], altered[63]]:
        answer = await bot.discord.press(shown, custom_id)
        assert bot.discord.private(answer) == texts.PAGE_GONE
    for custom_id in (prefix + sealed[:-1], prefix + sealed + "A", prefix):
        answer = await bot.discord.press(shown, custom_id)
        assert bot.discord.private(answer) == texts.OLD_PANEL


async def test_a63_changed_token_ends_old_rows(bot: Bot) -> None:
    await bot.rig.add()
    shown = await next_list(bot)
    bot.token = "another-token"
    await bot.restart()
    answer = await bot.discord.operate(shown, "タラキン")
    assert bot.discord.private(answer) == texts.PAGE_GONE
    await card(bot, await next_list(bot))


async def test_a63_rows_of_the_previous_release(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await next_list(bot)
    answer = await bot.discord.press(shown, f"n1:open:{boss.id}:{'t' * 16}")
    assert bot.discord.private(answer) == texts.PAGE_GONE


def test_a63_largest_values_fit() -> None:
    largest = 2**63 - 1
    rows = UpcomingRows(row_key("token"), GUILD)
    boss = _boss(largest)
    control = rows.seal(largest, boss)
    custom_id = encode(control)
    assert len(custom_id) == 94 <= MAX_CUSTOM_ID
    assert decode(custom_id) == control
    binding = Binding(largest, largest, largest, largest, largest)
    assert rows.open(control) == UpcomingRow(largest, binding)


def test_a63_key_and_server_decide() -> None:
    control = UpcomingRows(row_key("token"), GUILD).seal(PLAYER, _boss(5))
    assert UpcomingRows(row_key("token"), GUILD).open(control) is not None
    assert UpcomingRows(row_key("token"), OTHER_GUILD).open(control) is None
    assert UpcomingRows(row_key("other"), GUILD).open(control) is None
    assert UpcomingRows(row_key("token"), GUILD).open(UpcomingRowId("A" * 86)) is None
    assert b"token" not in row_key("token")
    with pytest.raises(ValueError, match="estimate"):
        UpcomingRows(b"key", GUILD).seal(PLAYER, replace(_boss(5), expected_at=None))


def _boss(number: int) -> BossView:
    return BossView(
        **dict.fromkeys(BossView.__slots__, number)  # type: ignore[arg-type]
    )


async def test_a63_row_is_not_logged(bot: Bot, caplog: pytest.LogCaptureFixture) -> None:
    await bot.rig.add()
    shown = await next_list(bot, channel=PANEL_CHANNEL)
    bot.token = "another-token"
    await bot.restart()
    caplog.set_level("DEBUG", logger="noroshi")
    await bot.discord.operate(shown, "タラキン")
    sealed = row_id(bot, shown)[8:]
    assert sealed not in caplog.text
    assert "another-token" not in caplog.text

"""A51, A57–A59: the compact panel, the two-hour schedule and the reference, with their buttons."""

from __future__ import annotations

import re

import pytest

from noroshi.application.model import BossView, Overview
from noroshi.discord_adapter import pages, render, texts
from noroshi.discord_adapter.pages import Snapshot, ViewKind
from noroshi.discord_adapter.upcoming import UpcomingRows
from tests.contract.conftest import Bot
from tests.contract.fake_discord import COMPONENTS_V2, EPHEMERAL, Answer
from tests.support import ADMIN, CHANNEL, OTHER_GUILD, OTHER_PLAYER, PANEL_CHANNEL, PLAYER

NEXT_PAGE = "次へ ▶"


def names(bot: Bot, message_id: int) -> list[str]:
    """Bosses in the rows of a message, in order."""
    found = [
        re.search(r"\*\*(.+?)\*\*", text.splitlines()[-1]) for text in all_rows(bot, message_id)
    ]
    return [match[1] for match in found if match]


def all_rows(bot: Bot, message_id: int) -> list[str]:
    return [text for text, _ in bot.discord.rows(message_id)]


async def opened(answer: Answer) -> int:
    assert answer.original is not None
    return answer.original


async def every_page(bot: Bot, message_id: int) -> list[list[str]]:
    """The rows of every page, turning pages with the button."""
    result = [all_rows(bot, message_id)]
    while NEXT_PAGE in bot.discord.labels(message_id):
        if bot.discord.component(message_id, NEXT_PAGE)["disabled"]:
            break
        await bot.discord.click(message_id, NEXT_PAGE)
        result.append(all_rows(bot, message_id))
    return result


async def suspend(bot: Bot, boss: BossView) -> None:
    await bot.rig.confirm(await bot.rig.not_appeared(boss))


# The panel


async def test_a51_rows_are_compact_and_grouped_by_date(bot: Bot) -> None:
    await bot.rig.add("深夜", "2026-12-18 00:00")
    await bot.rig.add("同時b", "2026-12-17 23:59")
    await bot.rig.add("同時a", "2026-12-17 23:59")
    waiting = await bot.rig.add("待機", "2026-12-17 13:00", delay=3600)
    await bot.rig.add("推定", "2026-12-17 12:30", probability=100)
    bot.rig.clock.set("2026-12-17 13:00:30")
    panel = await bot.panel()
    assert all_rows(bot, panel) == [
        "### 2026/12/17\n⏰ 13:30 **推定** (100%) ※",
        "23:59 **同時a**",
        "23:59 **同時b**",
        "### 2026/12/18\n00:00 **深夜**",
        f"### {texts.AWAITING}\n**{waiting.name}**：確認待ち（過ぎた予定時刻：2026/12/17 13:00）",
    ]
    text = bot.discord.text(panel)
    assert text.count("JST") == 1
    assert texts.LEGEND in text
    assert "残り" not in text
    assert "リスポーン" not in text
    assert "ほかのボス：" not in text
    assert bot.discord.messages[panel]["flags"] & COMPONENTS_V2


async def test_a51_legend_appears_only_when_it_is_needed(bot: Bot) -> None:
    await bot.rig.add("確定", "2026-12-17 13:00")
    text = bot.discord.text(await bot.panel())
    assert texts.MARK not in text


async def test_a51_crowded_panel_shows_the_next_bosses_and_counts_the_rest(bot: Bot) -> None:
    """Two rows for reports that are awaited, the others for the nearest bosses."""
    for index in range(4):
        boss = await bot.rig.add(f"停止{index}", "2026-12-17 12:10", delay=86_400)
        bot.rig.clock.set("2026-12-17 12:10:10")
        await suspend(bot, boss)
        bot.rig.clock.set("2026-12-17 12:00")
    for index in range(3):
        await bot.rig.add(f"待機{index}", f"2026-12-17 12:1{index}", delay=86_400)
    for index in range(30):
        await bot.rig.add(f"未来{index:02}", f"2026-12-17 14:{index:02}")
    bot.rig.clock.set("2026-12-17 12:20")
    panel = await bot.panel()
    assert names(bot, panel) == [*(f"未来{i:02}" for i in range(8)), "待機0", "待機1"]
    text = bot.discord.text(panel)
    assert "ほかのボス：出現予定 22体／確認待ち 1体／未出現 4体" in text
    assert "ほかのボスを探す" in bot.discord.labels(panel)
    # Everyone is in the private schedule, in the same order.
    schedule = await opened(await bot.discord.click(panel, texts.ALL_BUTTON))
    assert "出現予定 30体／確認待ち 3体／未出現 4体／初回出現時刻未設定 0体" in bot.discord.text(
        schedule
    )
    seen = [row for page in await every_page(bot, schedule) for row in page]
    assert len(seen) == 37
    assert [row.splitlines()[-1] for row in seen[:8]] == [
        row.splitlines()[-1] for row in all_rows(bot, panel)[:8]
    ]


async def test_a51_unresolved_bosses_are_counted_even_without_a_row(bot: Bot) -> None:
    for index in range(3):
        await bot.rig.add(f"不明{index}", "2026-12-17 13:00")
    await bot.rig.reset("2026-12-17 11:00")
    panel = await bot.panel()
    assert all_rows(bot, panel)[0] == (f"### {texts.UNRESOLVED}\n**不明0**：初回出現時刻未設定")
    assert texts.NONE_UPCOMING in bot.discord.text(panel)
    for index in range(12):
        await bot.rig.add(f"未来{index:02}", f"2026-12-17 14:{index:02}")
    await bot.dashboard.publish()
    assert "不明0" not in "".join(all_rows(bot, panel))
    assert "初回出現時刻未設定 3体" in bot.discord.text(panel)


async def test_a59_row_opens_the_current_card_of_its_boss(bot: Bot) -> None:
    first = await bot.rig.add("一番", "2026-12-17 13:00")
    await bot.rig.add("二番", "2026-12-17 14:00")
    panel = await bot.panel()
    shared = dict(bot.discord.messages[panel])
    card = await opened(await bot.discord.operate(panel, "一番"))
    text = bot.discord.text(card)
    assert "出現予定：2026/12/17 13:00 JST" in text
    assert "残り：1時間" in text
    assert "今、討伐した" in bot.discord.labels(card)
    assert bot.discord.messages[card]["flags"] & EPHEMERAL
    assert bot.discord.messages[panel] == shared
    # The button names the boss only: what it shows is read when it is pressed.
    await bot.rig.confirm(await bot.rig.correct(first, "2026-12-17 15:30"))
    again = await bot.discord.operate(panel, "一番", by=OTHER_PLAYER)
    assert "出現予定：2026/12/17 15:30 JST" in bot.discord.private(again)


async def test_a59_rows_survive_refresh_and_restart_but_not_deletion(bot: Bot) -> None:
    boss = await bot.rig.add()
    panel = await bot.panel()
    (_, button), *_ = bot.discord.rows(panel)
    await bot.restart()
    answer = await bot.discord.press(panel, button["custom_id"])
    assert "出現予定：2026/12/17 13:00 JST" in bot.discord.private(answer)
    asked = await bot.discord.command("削除", by=ADMIN, options={"ボス": boss.name})
    await bot.discord.click(await opened(asked), texts.CONFIRM_BUTTON, by=ADMIN)
    before = await bot.rig.dump()
    late = await bot.discord.press(panel, button["custom_id"])
    assert bot.discord.private(late) == texts.BOSS_GONE
    assert await bot.rig.dump() == before


async def test_a59_rows_of_a_retired_panel_are_refused(bot: Bot) -> None:
    await bot.rig.add()
    old = await bot.panel()
    (_, button), *_ = bot.discord.rows(old)
    await bot.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    current = (await bot.rig.tracker.settings()).dashboard_message_id
    assert current is not None
    refused = [await bot.discord.press(old, button["custom_id"])]
    # Neither the old generation on the new message nor the new generation elsewhere.
    refused.append(await bot.discord.press(current, button["custom_id"]))
    refused.append(await bot.discord.press(old, bot.discord.rows(current)[0][1]["custom_id"]))
    for answer in refused:
        assert bot.discord.private(answer) == texts.OLD_PANEL


@pytest.mark.parametrize("guild_id", [None, OTHER_GUILD])
async def test_a59_rows_are_for_members_of_this_server(bot: Bot, guild_id: int | None) -> None:
    await bot.rig.add()
    panel = await bot.panel()
    answer = await bot.discord.operate(panel, "タラキン", guild_id=guild_id)
    assert bot.discord.private(answer) == texts.NOT_ALLOWED


# The next two hours


async def test_a58_window_excludes_now_and_includes_its_end(bot: Bot) -> None:
    for name, at in [
        ("今", "12:00"),
        ("直後", "12:00:01"),
        ("終わり", "14:00"),
        ("範囲外", "14:00:01"),
    ]:
        await bot.rig.add(name, f"2026-12-17 {at}", delay=3600)
    shown = await opened(await bot.discord.command("次のボス"))
    assert names(bot, shown) == ["直後", "終わり"]
    text = bot.discord.text(shown)
    assert "2026/12/17 12:00〜14:00" in text
    assert text.count("⏰") == 1
    assert "範囲外" not in text


async def test_a58_window_across_midnight_names_both_dates(bot: Bot) -> None:
    bot.rig.clock.set("2026-12-17 23:00")
    await bot.rig.add("前", "2026-12-17 23:59")
    await bot.rig.add("後", "2026-12-18 00:30")
    text = bot.discord.private(await bot.discord.command("次のボス"))
    assert "2026/12/17 23:00〜2026/12/18 01:00" in text
    assert "### 2026/12/17\n⏰ 23:59 **前**" in text
    assert "### 2026/12/18\n00:30 **後**" in text


async def test_a58_empty_window_says_so_and_names_the_later_boss(bot: Bot) -> None:
    assert texts.NO_BOSSES in bot.discord.private(await bot.discord.command("次のボス"))
    await bot.rig.add("待機", "2026-12-17 12:00", delay=3600)
    await bot.rig.add("後", "2026-12-18 12:00")
    await bot.rig.add("もっと後", "2026-12-19 12:00")
    shown = await opened(await bot.discord.command("次のボス"))
    text = bot.discord.text(shown)
    assert "これから2時間以内に出現予定のボスはありません" in text
    assert "1体あります" in text
    assert all_rows(bot, shown) == [f"### {texts.LATER}\n2026/12/18 12:00 **後**"]
    assert "出現予定：2026/12/18" in bot.discord.private(await bot.discord.operate(shown, "後"))


async def test_a58_turning_pages_keeps_the_window(bot: Bot) -> None:
    for index in range(27):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 12:{16 + index}")
    shown = await opened(await bot.discord.command("次のボス"))
    header = bot.discord.text(shown).split("###")[0]
    first = names(bot, shown)
    # Time passes and everything changes between two pages.
    bot.rig.clock.set("2026-12-17 12:14:40")
    await bot.rig.tracker.reconcile_all()
    await bot.rig.add("新顔", "2026-12-17 12:17")
    pages_seen = await every_page(bot, shown)
    assert bot.discord.text(shown).split("###")[0] == header
    assert len(pages_seen) == 3
    assert first == [f"ボス{i:02}" for i in range(10)]
    assert names(bot, shown) == [f"ボス{i:02}" for i in range(20, 27)]
    # A row still opens what is true now.
    card = bot.discord.private(await bot.discord.operate(shown, "ボス26"))
    assert "残り：27分" in card
    assert "新顔" in bot.discord.private(await bot.discord.command("次のボス"))


# The reference


async def test_a58_reference_lists_everyone_once_by_name(bot: Bot) -> None:
    await bot.rig.add("ベータ", "2026-12-17 13:00", hours=1.5)
    await bot.rig.add("ｱルファ", "2026-12-18 13:00", hours=2.0025, probability=0)
    stopped = await bot.rig.add("Alpha", "2026-12-17 12:00", delay=3600)
    await bot.rig.add("alpha2", "2026-12-17 12:00", hours=12, delay=3600, probability=33)
    bot.rig.clock.set("2026-12-17 12:00:10")
    await suspend(bot, stopped)
    shown = await opened(await bot.discord.command("一覧"))
    assert all_rows(bot, shown) == [
        "**Alpha**　リスポーン：1時間\n未出現（過ぎた予定時刻：2026/12/17 12:00）",
        "**alpha2**　リスポーン：12時間　通常出現確率：33%\n"
        "確認待ち（過ぎた予定時刻：2026/12/17 12:00）",
        "**ｱルファ**　リスポーン：2.0025時間　通常出現確率：0%\n出現予定：2026/12/18 13:00",
        "**ベータ**　リスポーン：1.5時間\n出現予定：2026/12/17 13:00",
    ]
    assert "JST" in bot.discord.text(shown)
    card = await opened(await bot.discord.operate(shown, "ベータ"))
    assert card != shown  # the list stays open above the card
    assert "今、討伐した" in bot.discord.labels(card)


async def test_a58_a59_every_boss_is_reachable_from_the_reference(bot: Bot) -> None:
    for index in range(53):
        await bot.rig.add(f"{'長' * 70}{index:02}", f"2026-12-17 14:{index:02}")
    shown = await opened(await bot.discord.command("一覧"))
    found = await every_page(bot, shown)
    assert [len(page) for page in found] == [10, 10, 10, 10, 10, 3]
    assert len({row for page in found for row in page}) == 53
    assert "6/6ページ　全53体" in bot.discord.text(shown)
    card = await bot.discord.operate(shown, f"{'長' * 70}52")
    assert "2026/12/17 14:52 JST" in bot.discord.private(card)
    # A page may also be chosen directly; one that does not exist shows the nearest.
    for number, expected in ((2, "2/6"), (99, "6/6"), (-1, "1/6")):
        answer = await bot.discord.command("一覧", options={"ページ": number})
        assert f"{expected}ページ" in bot.discord.private(answer)


# Private pages belong to one person, for a while


@pytest.mark.parametrize("label", [texts.ALL_BUTTON, texts.LIST_BUTTON])
async def test_a59_pages_are_personal_and_leave_the_panel_alone(bot: Bot, label: str) -> None:
    for index in range(25):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 14:{index:02}")
    panel = await bot.panel()
    shared = dict(bot.discord.messages[panel])
    mine = await opened(await bot.discord.click(panel, label, by=PLAYER))
    theirs = await opened(await bot.discord.click(panel, label, by=OTHER_PLAYER))
    await bot.discord.click(mine, NEXT_PAGE, by=PLAYER)
    assert "2/3ページ" in bot.discord.text(mine)
    assert "1/3ページ" in bot.discord.text(theirs)
    assert bot.discord.messages[panel] == shared
    before = await bot.rig.dump()
    custom_ids = [
        bot.discord.component(mine, NEXT_PAGE)["custom_id"],
        bot.discord.rows(mine)[0][1]["custom_id"],
    ]
    for custom_id in custom_ids:
        answer = await bot.discord.press(theirs, custom_id, by=OTHER_PLAYER)
        assert texts.PAGE_GONE in bot.discord.private(answer)
    assert await bot.rig.dump() == before


async def test_a59_expired_page_asks_to_reopen(bot: Bot) -> None:
    for index in range(12):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 20:{index:02}")
    shown = await opened(await bot.discord.command("一覧"))
    row = bot.discord.rows(shown)[0][1]["custom_id"]
    bot.rig.clock.advance(pages.PAGE_SECONDS - 1)
    assert "ボス00" in bot.discord.private(await bot.discord.press(shown, row))
    bot.rig.clock.advance(1)
    late = await bot.discord.press(shown, row)
    assert bot.discord.private(late) == texts.PAGE_GONE
    assert bot.discord.rows(shown)  # the page is still readable
    await bot.discord.click(shown, NEXT_PAGE)
    assert bot.discord.text(shown) == texts.PAGE_GONE


async def test_a59_pages_do_not_survive_a_restart(bot: Bot) -> None:
    await bot.rig.add()
    shown = await opened(await bot.discord.command("一覧"))
    await bot.restart()
    answer = await bot.discord.operate(shown, "タラキン")
    assert bot.discord.private(answer) == texts.PAGE_GONE


async def test_a59_private_row_of_a_deleted_or_unlisted_boss(bot: Bot) -> None:
    boss = await bot.rig.add()
    shown = await opened(await bot.discord.command("一覧"))
    other = await bot.rig.add("後から", "2026-12-17 14:00")
    row = bot.discord.rows(shown)[0][1]["custom_id"]
    forged = row.replace(f"open:{boss.id}:", f"open:{other.id}:")
    assert bot.discord.private(await bot.discord.press(shown, forged)) == texts.BOSS_GONE
    asked = await bot.discord.command("削除", by=ADMIN, options={"ボス": boss.name})
    await bot.discord.click(await opened(asked), texts.CONFIRM_BUTTON, by=ADMIN)
    assert bot.discord.private(await bot.discord.press(shown, row)) == texts.BOSS_GONE


async def test_a59_card_from_a_row_keeps_every_existing_check(bot: Bot) -> None:
    """The card is bound to its user and to what it showed, wherever it was opened."""
    boss = await bot.rig.add(delay=3600)
    shown = await opened(await bot.discord.command("次のボス", channel=PANEL_CHANNEL))
    card = await opened(await bot.discord.operate(shown, boss.name))
    stranger = await bot.discord.click(card, "今、討伐した", by=OTHER_PLAYER)
    assert texts.NOT_YOURS in bot.discord.text(stranger.original)
    card = await opened(await bot.discord.operate(shown, boss.name))
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.rig.tracker.edit(bot.rig.admin(), boss.id, name="改名")
    await bot.discord.click(card, "今、討伐した")
    assert texts.STALE in bot.discord.text(card)
    assert (await bot.rig.view(boss)).last_defeat_at is None
    await bot.discord.click(card, "今、討伐した")
    assert bot.discord.text(card) == texts.DONE


async def test_a59_slow_pages_are_deferred_in_the_right_way(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Discord cannot turn a page into an ordinary message, whichever answer comes late."""
    monkeypatch.setattr("noroshi.discord_adapter.flows.DEFER_AFTER_SECONDS", 0)
    for index in range(12):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 20:{index:02}")
    shown = await opened(await bot.discord.command("一覧"))
    turned = await bot.discord.click(shown, NEXT_PAGE)
    assert turned.original == shown
    assert "2/2ページ" in bot.discord.text(shown)
    card = await opened(await bot.discord.operate(shown, "ボス11"))
    assert card != shown
    assert "今、討伐した" in bot.discord.labels(card)


# Limits


@pytest.mark.parametrize("count", [0, 1, 9, 25, 26, 60])
async def test_a59_longest_names_stay_within_the_limits(bot: Bot, count: int) -> None:
    """The fake Discord rejects whatever the real one would: here every character is escaped."""
    for index in range(count):
        await bot.rig.add(f"{'*' * 77}{index:03}", "2026-12-17 12:30", probability=100)
    bot.rig.clock.set("2026-12-17 13:00")
    await bot.rig.tracker.reconcile_all()
    panel = await bot.panel()
    rows = bot.discord.rows(panel)
    assert len(rows) == min(count, 10)
    assert all(text.count(r"\*") == 77 for text, _ in rows)
    for label in (texts.ALL_BUTTON, texts.LIST_BUTTON):
        shown = await opened(await bot.discord.click(panel, label))
        assert sum(map(len, await every_page(bot, shown))) == count


async def test_a59_layouts_use_the_components_they_claim(bot: Bot) -> None:
    for index in range(40):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 12:{10 + index}")
    overview: Overview = await bot.rig.tracker.overview()
    assert render.panel(overview).total_children_count == render.MAX_COMPONENTS
    for kind in ViewKind:
        snapshot = Snapshot("t" * 16, PLAYER, 1, kind, overview, 0)
        view = render.page(snapshot, 1, UpcomingRows(b"key", 1))
        assert len(view.children) == 3 + render.PAGE_ROWS
        assert view.total_children_count <= render.MAX_COMPONENTS


def test_snapshots_are_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    from noroshi.application.model import Actor
    from tests.support import FakeClock

    monkeypatch.setattr(pages, "MAX_SNAPSHOTS", 3)
    store = pages.Snapshots(FakeClock(1000))
    actor = Actor(PLAYER, 1, False, 1)
    overview: Overview = None  # type: ignore[assignment]
    opened_pages = [store.open(actor, ViewKind.NEXT, overview) for _ in range(5)]
    for old in opened_pages[:2]:
        with pytest.raises(pages.PageGoneError):
            store.get(actor, old.token)
    assert store.get(actor, opened_pages[4].token) is opened_pages[4]
    with pytest.raises(pages.PageGoneError):
        store.get(Actor(PLAYER, 2, False, 1), opened_pages[4].token)  # another server

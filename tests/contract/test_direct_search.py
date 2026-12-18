"""A52–A54: direct name search in the panel channel, its cleanup and its Discord access."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import discord
import pytest

from noroshi.application.alerts import AlertOutbox
from noroshi.application.model import BossView, DeleteBoss
from noroshi.discord_adapter import search as search_module
from noroshi.discord_adapter import texts
from noroshi.discord_adapter.search import SearchStatus
from noroshi.workers import scheduler as scheduler_module
from noroshi.workers.health import Health
from noroshi.workers.scheduler import Scheduler
from tests.contract.conftest import Bot
from tests.contract.fake_discord import BOT, http_error
from tests.support import ADMIN, CHANNEL, GUILD, OTHER_PLAYER, PANEL_CHANNEL, PLAYER

SECRET = "今日の晩ごはんはカレーにしよう"


@pytest.fixture
async def searching(bot: Bot) -> Bot:
    """Direct search on, with Manage Messages in the panel channel and a small catalog."""
    bot.search_enabled = True
    bot.manage_messages = True
    await bot.start()
    for name in ("タラキン", "タラスク", "フェリス"):
        await bot.rig.add(name)
    await bot.panel()
    await bot.dashboard.publish()
    return bot


def replies(bot: Bot) -> list[int]:
    """The bot's public search replies that are still in the panel channel."""
    return [
        number
        for number, message in bot.discord.messages.items()
        if message["channel_id"] == str(PANEL_CHANNEL)
        and message["author"]["id"] == str(BOT)
        and message["content"].startswith("🔎")
    ]


def stored(database: Path, text: str) -> bool:
    """Whether the text is anywhere in the database files."""
    files = [database, database.with_name(database.name + "-wal")]
    return any(text.encode() in file.read_bytes() for file in files if file.exists())


async def sweep(bot: Bot) -> None:
    """One round of the real cleanup worker."""
    scheduler = Scheduler(
        bot.rig.tracker,
        AlertOutbox(bot.rig.db, bot.rig.clock, GUILD),
        bot.gateway,
        bot.rig.clock,
        Health(started_at=0),
        tick_seconds=5,
        on_change=lambda: None,
        on_tick=lambda: None,
        panel_kept=bot.dashboard.keep_place,
    )
    await scheduler.clean_up()


async def timers(bot: Bot) -> list[dict[str, object]]:
    return await bot.rig.rows("SELECT * FROM cycles ORDER BY id")


async def open_found(bot: Bot, text: str, *, by: int = PLAYER) -> tuple[int, int, str]:
    """Search, open the single match and return query, reply and the private view's text."""
    query = await bot.discord.post(text, by=by)
    reply = max(replies(bot))
    answer = await bot.discord.click(reply, texts.SEARCH_OPEN, by=by)
    return query, reply, bot.discord.private(answer)


# A52: matching and replies


async def test_a52_exact_match_opens_the_same_private_view(searching: Bot) -> None:
    before = await timers(searching)
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    content = searching.discord.messages[reply]["content"]
    assert "タラキン" in content
    assert f"<@{PLAYER}>" in content
    assert "削除されます" in content
    assert searching.discord.labels(reply) == [texts.SEARCH_OPEN]
    sent = next(r for r in searching.discord.requests if r[0] == "POST" and "content" in r[2])
    assert sent[2]["allowed_mentions"]["parse"] == []
    assert not sent[2]["allowed_mentions"].get("replied_user")
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    view = searching.discord.private(answer)
    assert "タラキン" in view
    assert "今、討伐した" in searching.discord.labels(answer.original or 0)
    # Looking is not reporting: no timer changes.
    assert await timers(searching) == before
    assert query in searching.discord.messages


async def test_a52_exact_match_wins_over_longer_names(searching: Bot) -> None:
    await searching.rig.add("タラ")
    await searching.discord.post("ﾀﾗ")  # half-width katakana normalizes to the same name
    (reply,) = replies(searching)
    assert searching.discord.labels(reply) == [texts.SEARCH_OPEN]
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert searching.discord.private(answer).startswith("タラ\n") or "タラスク" not in (
        searching.discord.private(answer)
    )


async def test_a52_unambiguous_partial_and_too_short_partial(searching: Bot) -> None:
    await searching.discord.post("フェ")
    (reply,) = replies(searching)
    assert "フェリス" in searching.discord.messages[reply]["content"]
    await searching.discord.post("フ", by=OTHER_PLAYER)
    assert replies(searching) == [reply]


async def test_a52_ambiguous_partial_offers_a_choice(searching: Bot) -> None:
    before = await timers(searching)
    await searching.discord.post("タラ")
    (reply,) = replies(searching)
    menu = searching.discord.menu(reply)
    assert sorted(option["label"] for option in menu["options"]) == ["タラキン", "タラスク"]
    answer = await searching.discord.select(reply, "タラスク")
    assert "タラスク" in searching.discord.private(answer)
    assert await timers(searching) == before


async def test_a52_more_than_25_matches_asks_for_more_and_deletes_nothing(searching: Bot) -> None:
    for number in range(26):
        await searching.rig.add(f"ボス{number:02}")
    query = await searching.discord.post("ボス")
    (reply,) = replies(searching)
    assert "もう少し詳しく" in searching.discord.messages[reply]["content"]
    assert searching.discord.components(reply) == []
    searching.rig.clock.advance(search_module.REPLY_SECONDS)
    await sweep(searching)
    assert query in searching.discord.messages
    assert replies(searching) == []


async def test_a52_no_match_is_ignored_and_nothing_is_kept(
    searching: Bot, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    requests = len(searching.discord.requests)
    query = await searching.discord.post(SECRET)
    assert searching.discord.requests[requests:] == []
    assert await searching.rig.rows("SELECT * FROM feedback_cleanup") == []
    assert query in searching.discord.messages
    assert SECRET not in caplog.text
    await searching.rig.restart()
    assert not stored(searching.rig.path, SECRET)


@pytest.mark.parametrize(
    ("where", "fields"),
    [
        ({"channel": CHANNEL}, {}),
        ({}, {"guild_id": None}),
        ({}, {"guild_id": str(GUILD + 1)}),
        (
            {},
            {
                "author": {
                    "id": str(OTHER_PLAYER),
                    "username": "b",
                    "discriminator": "0",
                    "avatar": None,
                    "global_name": None,
                    "bot": True,
                }
            },
        ),
        ({}, {"webhook_id": "5"}),
        (
            {},
            {
                "type": 19,
                "message_reference": {"message_id": "1", "channel_id": str(PANEL_CHANNEL)},
            },
        ),
        (
            {},
            {
                "attachments": [
                    {"id": "1", "filename": "a.png", "size": 1, "url": "x", "proxy_url": "x"}
                ]
            },
        ),
        ({}, {"pinned": True}),
        ({}, {"edited_timestamp": "2026-12-17T03:01:00+00:00"}),
        ({}, {"mention_everyone": True}),
    ],
)
async def test_a52_irrelevant_messages_are_ignored(
    searching: Bot, where: dict[str, int], fields: dict[str, object]
) -> None:
    requests = len(searching.discord.requests)
    await searching.discord.post("タラキン", **where, **fields)
    assert searching.discord.requests[requests:] == []


@pytest.mark.parametrize(
    "text",
    [
        "/討伐 タラキン",
        "!タラキン",
        "https://example.com/タラキン",
        "タラキン\nフェリス",
        "<@1> タラキン",
        "",
    ],
)
async def test_a52_commands_links_and_conversation_are_not_names(searching: Bot, text: str) -> None:
    requests = len(searching.discord.requests)
    await searching.discord.post(text)
    assert searching.discord.requests[requests:] == []


async def test_a52_a_repeated_event_is_answered_once(searching: Bot) -> None:
    query = await searching.discord.post("タラキン")
    state = searching.client._connection
    state.parse_message_create(dict(searching.discord.messages[query]))
    await searching.discord.post("フェリス", by=OTHER_PLAYER)
    assert len(replies(searching)) == 2


async def test_a52_concurrent_members_each_use_only_their_own_reply(searching: Bot) -> None:
    await searching.discord.post("タラキン")
    await searching.discord.post("フェリス", by=OTHER_PLAYER)
    mine, theirs = replies(searching)
    denied = await searching.discord.click(theirs, texts.SEARCH_OPEN)
    assert searching.discord.private(denied) == texts.NOT_YOURS
    assert (
        await searching.rig.rows("SELECT * FROM feedback_cleanup WHERE kind != ?", "search_reply")
        == []
    )
    answer = await searching.discord.click(theirs, texts.SEARCH_OPEN, by=OTHER_PLAYER)
    assert "フェリス" in searching.discord.private(answer)
    answer = await searching.discord.click(mine, texts.SEARCH_OPEN)
    assert "タラキン" in searching.discord.private(answer)


async def test_a52_a_second_click_does_not_open_twice(searching: Bot) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    await searching.discord.click(reply, texts.SEARCH_OPEN)
    again = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert searching.discord.private(again) == texts.SEARCH_GONE
    rows = await searching.rig.rows("SELECT message_id FROM feedback_cleanup")
    assert sorted(row["message_id"] for row in rows) == sorted([query, reply])


async def test_a52_switch_off_means_no_search(bot: Bot) -> None:
    await bot.rig.add("タラキン")
    await bot.panel()
    requests = len(bot.discord.requests)
    await bot.discord.post("タラキン")
    assert bot.discord.requests[requests:] == []


# A53: cleanup


async def test_a53_selected_query_and_reply_are_deleted_and_nothing_else(searching: Bot) -> None:
    other = await searching.discord.post(SECRET, by=OTHER_PLAYER)
    kept = set(searching.discord.messages)
    audit = await searching.rig.rows("SELECT * FROM action_audit")
    before = await timers(searching)
    query, reply, _ = await open_found(searching, "タラキン")
    rows = await searching.rig.rows("SELECT * FROM feedback_cleanup ORDER BY kind")
    assert [(row["kind"], row["message_id"]) for row in rows] == [
        ("search_query", query),
        ("search_reply", reply),
    ]
    assert rows[0]["author_id"] == PLAYER
    await sweep(searching)
    assert query not in searching.discord.messages
    assert reply not in searching.discord.messages
    assert kept <= set(searching.discord.messages)
    assert other in searching.discord.messages
    assert await searching.rig.rows("SELECT * FROM feedback_cleanup") == []
    assert await searching.rig.rows("SELECT * FROM action_audit") == audit
    assert await timers(searching) == before


async def test_a53_unselected_reply_expires_and_the_query_stays(searching: Bot) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    searching.rig.clock.advance(search_module.REPLY_SECONDS - 1)
    await sweep(searching)
    assert reply in searching.discord.messages
    searching.rig.clock.advance(1)
    late = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert searching.discord.private(late) == texts.SEARCH_GONE
    await sweep(searching)
    assert reply not in searching.discord.messages
    assert query in searching.discord.messages


async def test_a53_superseded_reply_goes_and_its_query_stays(searching: Bot) -> None:
    first = await searching.discord.post("タラキン")
    (old,) = replies(searching)
    other = await searching.discord.post("フェリス", by=OTHER_PLAYER)
    second = await searching.discord.post("フェリス")
    await sweep(searching)
    assert old not in searching.discord.messages
    assert first in searching.discord.messages
    assert len(replies(searching)) == 2  # the other member's reply was not touched
    assert other in searching.discord.messages
    assert second in searching.discord.messages


@pytest.mark.parametrize(
    "change", [{"edited_timestamp": "2026-12-17T03:01:00+00:00"}, {"pinned": True}]
)
async def test_a53_edited_or_pinned_query_stays(searching: Bot, change: dict[str, object]) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    searching.discord.messages[query].update(change)
    await searching.discord.click(reply, texts.SEARCH_OPEN)
    await sweep(searching)
    assert query in searching.discord.messages
    assert reply not in searching.discord.messages
    assert await searching.rig.rows("SELECT * FROM feedback_cleanup") == []


async def test_a53_controls_expire_on_restart_but_recorded_cleanup_remains(searching: Bot) -> None:
    pending = await searching.discord.post("タラキン")
    (unused,) = replies(searching)
    query, reply, _ = await open_found(searching, "フェリス", by=OTHER_PLAYER)
    await searching.restart()
    gone = await searching.discord.click(unused, texts.SEARCH_OPEN)
    assert searching.discord.private(gone) == texts.SEARCH_GONE
    await sweep(searching)
    assert query not in searching.discord.messages
    assert reply not in searching.discord.messages
    assert pending in searching.discord.messages


async def test_a53_query_stays_after_the_panel_moves(searching: Bot) -> None:
    pending = await searching.discord.post("フェリス", by=OTHER_PLAYER)
    (unused,) = replies(searching)
    query, reply, _ = await open_found(searching, "タラキン")
    await searching.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    gone = await searching.discord.click(unused, texts.SEARCH_OPEN, by=OTHER_PLAYER)
    assert searching.discord.private(gone) == texts.SEARCH_GONE
    await sweep(searching)
    assert query in searching.discord.messages
    assert reply not in searching.discord.messages
    assert pending in searching.discord.messages


async def test_rev011_a_move_waits_for_a_query_deletion_under_way(searching: Bot) -> None:
    other = await searching.discord.post(SECRET, by=OTHER_PLAYER)
    query, _, _ = await open_found(searching, "タラキン")
    fetched = asyncio.Event()
    searching.discord.held.append(("GET", rf"/channels/\d+/messages/{query}", fetched))
    before = asyncio.all_tasks()
    cleanup = asyncio.create_task(sweep(searching))
    await until(lambda: searching.discord.waiting == 1)
    move = asyncio.create_task(
        searching.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    )
    await until(
        lambda: any(f"/channels/{CHANNEL}/messages" in r[1] for r in searching.discord.requests)
    )
    for _ in range(20):
        await asyncio.sleep(0)
    # The new panel is posted, but it cannot become the active one yet.
    assert (await searching.rig.tracker.settings()).dashboard_channel_id == PANEL_CHANNEL
    assert not move.done()
    fetched.set()
    await cleanup
    await move
    await settle(before)
    deletions = [r[1] for r in searching.discord.requests if r[0] == "DELETE"]
    assert f"/channels/{PANEL_CHANNEL}/messages/{query}" in deletions
    assert (await searching.rig.tracker.settings()).dashboard_channel_id == CHANNEL
    assert other in searching.discord.messages


async def test_rev011_a_query_is_not_deleted_once_the_panel_has_moved(
    searching: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The deletion runs out of time while the message is being read; the move goes ahead and
    the next attempt leaves the query alone."""
    other = await searching.discord.post(SECRET, by=OTHER_PLAYER)
    query, _, _ = await open_found(searching, "タラキン")
    fetched = asyncio.Event()
    searching.discord.held.append(("GET", rf"/channels/\d+/messages/{query}", fetched))
    monkeypatch.setattr(scheduler_module, "SEND_TIMEOUT_SECONDS", 0.05)
    before = asyncio.all_tasks()
    cleanup = asyncio.create_task(sweep(searching))
    await until(lambda: searching.discord.waiting == 1)
    move = asyncio.create_task(
        searching.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    )
    await cleanup
    await move
    assert (await searching.rig.tracker.settings()).dashboard_channel_id == CHANNEL
    (row,) = await searching.rig.rows("SELECT * FROM feedback_cleanup WHERE kind = 'search_query'")
    assert (row["attempts"], row["last_error"]) == (1, "timeout")
    fetched.set()
    await settle(before)
    searching.rig.clock.advance(3600)
    await sweep(searching)
    assert query in searching.discord.messages
    assert other in searching.discord.messages
    deletions = [r[1] for r in searching.discord.requests if r[0] == "DELETE"]
    assert not any(str(query) in path or str(other) in path for path in deletions)
    assert (
        await searching.rig.rows("SELECT * FROM feedback_cleanup WHERE kind = 'search_query'") == []
    )


async def test_a53_a_failed_private_response_deletes_nothing(searching: Bot) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    target = await boss(searching, "タラキン")
    await searching.rig.confirm(
        await searching.rig.tracker.submit(searching.rig.admin(), DeleteBoss(target.id)),
        ADMIN,
        admin=True,
    )
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert searching.discord.private(answer) == texts.BOSS_GONE
    kinds = await searching.rig.rows("SELECT kind FROM feedback_cleanup")
    assert kinds == [{"kind": "search_reply"}]
    searching.rig.clock.advance(search_module.REPLY_SECONDS)
    await sweep(searching)
    assert query in searching.discord.messages


async def test_a53_transient_failure_is_retried(searching: Bot) -> None:
    query, _, _ = await open_found(searching, "タラキン")
    searching.discord.fail("DELETE", rf"/channels/\d+/messages/{query}", http_error(503))
    await sweep(searching)
    assert query in searching.discord.messages
    (row,) = await searching.rig.rows("SELECT * FROM feedback_cleanup")
    assert (row["attempts"], row["last_error"]) == (1, "http_503_0")
    searching.rig.clock.advance(3600)
    await sweep(searching)
    assert query not in searching.discord.messages


async def test_a53_already_deleted_query_is_fine(searching: Bot) -> None:
    query, _, _ = await open_found(searching, "タラキン")
    del searching.discord.messages[query]
    await sweep(searching)
    assert await searching.rig.rows("SELECT * FROM feedback_cleanup") == []


async def test_a53_lost_permission_leaves_the_query_and_gives_up(searching: Bot) -> None:
    query, _, _ = await open_found(searching, "タラキン")
    searching.manage_messages = False
    await searching.start()
    for _ in range(12):
        searching.rig.clock.advance(3600)
        await sweep(searching)
    assert query in searching.discord.messages
    assert not any(r[0] == "DELETE" and str(query) in r[1] for r in searching.discord.requests)
    assert await searching.rig.rows("SELECT * FROM feedback_cleanup") == []


async def boss(bot: Bot, name: str) -> BossView:
    (found,) = await bot.rig.tracker.search(bot.rig.admin(), name)
    return found


# A54: access


async def test_a54_intents_follow_the_switch(bot: Bot) -> None:
    for enabled in (False, True):
        bot.search_enabled = enabled
        await bot.start()
        intents = bot.client.intents
        assert (intents.message_content, intents.guild_messages) == (enabled, enabled)
        assert not intents.members
        assert not intents.presences
        assert intents.guilds
        assert bot.client._connection.max_messages is None


async def test_a54_missing_permission_degrades_search_but_not_commands(bot: Bot) -> None:
    bot.search_enabled = True
    await bot.start()
    await bot.rig.add("タラキン")
    await bot.panel()
    problems = bot.gateway.setup_problems(await bot.rig.tracker.settings(), direct_search=True)
    assert "direct search lacks permissions: manage_messages" in problems
    without = bot.gateway.setup_problems(await bot.rig.tracker.settings())
    assert not any("direct search" in problem for problem in without)
    requests = len(bot.discord.requests)
    await bot.discord.post("タラキン")
    assert bot.discord.requests[requests:] == []
    assert bot.search.status is SearchStatus.MISSING_PERMISSIONS
    answer = await bot.discord.command("次のボス")
    assert "タラキン" in bot.discord.private(answer)


async def test_a54_denied_intent_turns_search_off(searching: Bot) -> None:
    searching.search.intent_denied()
    searching.client.without_message_content()
    assert not searching.client.intents.message_content
    requests = len(searching.discord.requests)
    await searching.discord.post("タラキン")
    assert searching.discord.requests[requests:] == []
    assert searching.search.status is SearchStatus.INTENT_DENIED


async def test_a54_a_stale_control_from_a_disabled_search_is_refused(searching: Bot) -> None:
    await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    searching.search_enabled = False
    await searching.start()
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert searching.discord.private(answer) == texts.SEARCH_GONE


# Review 002: races and the order of checks


class Held:
    """The tracker as direct search sees it, with chosen calls held until released."""

    def __init__(self, tracker: Any) -> None:
        self._tracker = tracker
        self.hold: dict[str, int] = {}
        self.waiting = 0
        self.release = asyncio.Event()

    def __getattr__(self, name: str) -> Any:
        method = getattr(self._tracker, name)
        if not self.hold.get(name):
            return method

        async def held(*args: Any, **kwargs: Any) -> Any:
            self.hold[name] -= 1
            self.waiting += 1
            await self.release.wait()
            return await method(*args, **kwargs)

        return held


def hold(bot: Bot, monkeypatch: pytest.MonkeyPatch, **calls: int) -> Held:
    held = Held(bot.rig.tracker)
    held.hold = dict(calls)
    monkeypatch.setattr(bot.search, "_tracker", held)
    return held


async def until(condition: Callable[[], bool]) -> None:
    async with asyncio.timeout(5):
        while not condition():
            await asyncio.sleep(0.001)


async def settle(before: set[asyncio.Task[Any]]) -> None:
    while pending := asyncio.all_tasks() - before - {asyncio.current_task()}:
        await asyncio.wait(pending)


async def test_rev006_one_member_typing_twice_quickly_keeps_one_reply(searching: Bot) -> None:
    before = asyncio.all_tasks()
    searching.discord.held_sends = asyncio.Event()
    first = await searching.discord.post("タラキン", settle=False)
    second = await searching.discord.post("フェリス", settle=False)
    await until(lambda: searching.discord.waiting_sends == 2)
    searching.discord.held_sends.set()
    await settle(before)
    older, newer = sorted(replies(searching))
    gone = await searching.discord.click(older, texts.SEARCH_OPEN)
    assert searching.discord.private(gone) == texts.SEARCH_GONE
    rows = await searching.rig.rows("SELECT message_id, delete_at FROM feedback_cleanup")
    due = {row["message_id"]: row["delete_at"] for row in rows}
    assert due[older] == searching.rig.clock.now()
    await sweep(searching)
    assert replies(searching) == [newer]
    assert {first, second} <= set(searching.discord.messages)
    answer = await searching.discord.click(newer, texts.SEARCH_OPEN)
    assert "フェリス" in searching.discord.private(answer)


async def test_rev006_other_members_are_not_superseded_by_a_race(searching: Bot) -> None:
    before = asyncio.all_tasks()
    searching.discord.held_sends = asyncio.Event()
    await searching.discord.post("タラキン", settle=False)
    await searching.discord.post("フェリス", by=OTHER_PLAYER, settle=False)
    await until(lambda: searching.discord.waiting_sends == 2)
    searching.discord.held_sends.set()
    await settle(before)
    mine, theirs = sorted(replies(searching))
    assert "タラキン" in searching.discord.private(
        await searching.discord.click(mine, texts.SEARCH_OPEN)
    )
    assert "フェリス" in searching.discord.private(
        await searching.discord.click(theirs, texts.SEARCH_OPEN, by=OTHER_PLAYER)
    )


async def test_rev006_a_failed_send_leaves_no_session(searching: Bot) -> None:
    searching.discord.fail("POST", r"/channels/\d+/messages", http_error(503))
    query = await searching.discord.post("タラキン")
    assert replies(searching) == []
    assert searching.search._sessions == {}
    assert query in searching.discord.messages
    await searching.discord.post("フェリス")
    (reply,) = replies(searching)
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert "フェリス" in searching.discord.private(answer)


async def test_rev007_parallel_clicks_open_once(
    searching: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    held = hold(searching, monkeypatch, settings=2)
    clicks = [
        asyncio.create_task(searching.discord.click(reply, texts.SEARCH_OPEN)) for _ in range(2)
    ]
    await until(lambda: held.waiting == 2)
    held.release.set()
    answers = await asyncio.gather(*clicks)
    seen = [searching.discord.private(answer) for answer in answers]
    assert seen.count(texts.SEARCH_GONE) == 1
    (opened,) = [text for text in seen if text != texts.SEARCH_GONE]
    assert opened.startswith("タラキン")
    rows = await searching.rig.rows("SELECT message_id, kind FROM feedback_cleanup ORDER BY kind")
    assert rows == [
        {"message_id": query, "kind": "search_query"},
        {"message_id": reply, "kind": "search_reply"},
    ]


@pytest.mark.parametrize("meanwhile", ["superseded", "expired", "moved"])
async def test_rev007_a_click_waiting_meanwhile_finds_the_reply_gone(
    searching: Bot, monkeypatch: pytest.MonkeyPatch, meanwhile: str
) -> None:
    query = await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    held = hold(searching, monkeypatch, settings=1)
    click = asyncio.create_task(searching.discord.click(reply, texts.SEARCH_OPEN))
    await until(lambda: held.waiting == 1)
    match meanwhile:
        case "superseded":
            await searching.discord.post("フェリス")
        case "expired":
            searching.rig.clock.advance(search_module.REPLY_SECONDS)
        case "moved":
            await searching.discord.command("パネル", by=ADMIN, options={"チャンネル": CHANNEL})
    held.release.set()
    answer = await click
    assert searching.discord.private(answer) == texts.SEARCH_GONE
    kinds = await searching.rig.rows(
        "SELECT kind FROM feedback_cleanup WHERE message_id = ?", query
    )
    assert kinds == []


async def test_rev007_failed_response_does_not_override_a_newer_reply(
    searching: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    old_query = await searching.discord.post("タラキン")
    (old,) = replies(searching)
    held = hold(searching, monkeypatch, boss=1)
    click = asyncio.create_task(searching.discord.click(old, texts.SEARCH_OPEN))
    await until(lambda: held.waiting == 1)
    await searching.discord.post("フェリス")
    (newer,) = [number for number in replies(searching) if number != old]
    target = await boss(searching, "タラキン")
    await searching.rig.confirm(
        await searching.rig.tracker.submit(searching.rig.admin(), DeleteBoss(target.id)),
        ADMIN,
        admin=True,
    )
    held.release.set()
    assert searching.discord.private(await click) == texts.BOSS_GONE
    again = await searching.discord.click(old, texts.SEARCH_OPEN)
    assert searching.discord.private(again) == texts.SEARCH_GONE
    await sweep(searching)
    assert replies(searching) == [newer]
    assert old_query in searching.discord.messages
    answer = await searching.discord.click(newer, texts.SEARCH_OPEN)
    assert "フェリス" in searching.discord.private(answer)


async def test_rev007_failed_response_can_be_retried_while_valid(searching: Bot) -> None:
    await searching.discord.post("タラキン")
    (reply,) = replies(searching)
    searching.discord.fail("POST", r"/interactions/\d+/.+/callback", http_error(503))
    await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert (
        await searching.rig.rows("SELECT * FROM feedback_cleanup WHERE kind = 'search_query'") == []
    )
    answer = await searching.discord.click(reply, texts.SEARCH_OPEN)
    assert "タラキン" in searching.discord.private(answer)


CALLBACK = r"/interactions/\d+/.+/callback"


@pytest.mark.parametrize("newer_outcome", ["used", "failed"])
async def test_rev007_failed_response_after_a_newer_reply_was_used_stays_gone(
    searching: Bot, monkeypatch: pytest.MonkeyPatch, newer_outcome: str
) -> None:
    """The newer reply is no longer active when the old response fails; the old one stays gone."""
    old_query = await searching.discord.post("タラキン")
    (old,) = replies(searching)
    held = hold(searching, monkeypatch, boss=1)
    click = asyncio.create_task(searching.discord.click(old, texts.SEARCH_OPEN))
    await until(lambda: held.waiting == 1)
    newer_query = await searching.discord.post("フェリス")
    (newer,) = [number for number in replies(searching) if number != old]
    if newer_outcome == "failed":
        searching.discord.fail("POST", CALLBACK, http_error(503))
    await searching.discord.click(newer, texts.SEARCH_OPEN)
    searching.discord.fail("POST", CALLBACK, http_error(503))
    held.release.set()
    await click
    again = await searching.discord.click(old, texts.SEARCH_OPEN)
    assert searching.discord.private(again) == texts.SEARCH_GONE
    rows = await searching.rig.rows(
        "SELECT message_id FROM feedback_cleanup WHERE kind = 'search_query'"
    )
    used = [newer_query] if newer_outcome == "used" else []
    assert [row["message_id"] for row in rows] == used
    await sweep(searching)
    assert old not in replies(searching)
    assert old_query in searching.discord.messages
    if newer_outcome == "failed":
        # The newer reply failed on its own and may still be used.
        answer = await searching.discord.click(newer, texts.SEARCH_OPEN)
        assert "フェリス" in searching.discord.private(answer)


@pytest.fixture
def reads(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Channels whose message text was read by anyone after delivery."""
    seen: list[int] = []
    slot = discord.Message.__dict__["content"]
    parsing = [True]

    class Spy:
        def __get__(self, message: Any, owner: Any = None) -> Any:
            if message is None:
                return self
            if not parsing[0]:
                seen.append(message.channel.id)
            return slot.__get__(message, owner)

        def __set__(self, message: Any, value: str) -> None:
            slot.__set__(message, value)

    monkeypatch.setattr(discord.Message, "content", Spy())
    parsing[0] = False
    return seen


async def test_rev010_off_panel_text_is_never_read(searching: Bot, reads: list[int]) -> None:
    await searching.discord.post("タラキン", channel=CHANNEL)
    assert CHANNEL not in reads
    await searching.discord.post("タラキン")
    assert PANEL_CHANNEL in reads
    assert len(replies(searching)) == 1


async def test_rev010_without_permissions_text_is_not_read(bot: Bot, reads: list[int]) -> None:
    bot.search_enabled = True
    await bot.start()
    await bot.rig.add("タラキン")
    await bot.panel()
    await bot.discord.post("タラキン")
    assert reads == []
    assert bot.search.status is SearchStatus.MISSING_PERMISSIONS

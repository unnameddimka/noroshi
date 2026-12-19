from __future__ import annotations

import asyncio
import re
from typing import Any

import pytest

from noroshi.discord_adapter import flows, texts
from noroshi.discord_adapter.flows import Flows
from noroshi.domain.schedule import State
from tests.contract.conftest import Bot
from tests.contract.fake_discord import PLAYER_PERMISSIONS, http_error
from tests.support import (
    ADMIN,
    ALIASES,
    CHANNEL,
    GUILD,
    OTHER_GUILD,
    OTHER_PLAYER,
    PANEL_CHANNEL,
    ROLE,
    jst,
)

STRING, INTEGER, BOOLEAN, CHANNEL_OPTION, ROLE_OPTION = 3, 4, 5, 7, 8
COMMANDS: dict[str, list[tuple[str, int, bool]]] = {
    "次のボス": [],
    "一覧": [("ページ", INTEGER, False)],
    "討伐": [("ボス", STRING, True), ("討伐時刻", STRING, False)],
    "時刻修正": [("ボス", STRING, True), ("出現予定", STRING, True)],
    "未出現": [("ボス", STRING, True)],
    "登録": [
        ("名前", STRING, True),
        ("リスポーン時間", STRING, True),
        ("出現予定", STRING, True),
        ("討伐待機秒数", INTEGER, False),
        ("初回出現時間", STRING, False),
        ("リセット対象", BOOLEAN, False),
        ("通常出現確率", INTEGER, False),
    ],
    "編集": [
        ("ボス", STRING, True),
        ("名前", STRING, False),
        ("リスポーン時間", STRING, False),
        ("討伐待機秒数", INTEGER, False),
        ("デフォルトに戻す", BOOLEAN, False),
        ("初回出現時間", STRING, False),
        ("初回時間を未設定に", BOOLEAN, False),
        ("リセット対象", BOOLEAN, False),
        ("通常出現確率", INTEGER, False),
        ("出現確率を未設定に", BOOLEAN, False),
    ],
    "削除": [("ボス", STRING, True)],
    "通知先": [("チャンネル", CHANNEL_OPTION, True)],
    "通知ロール": [("ロール", ROLE_OPTION, False)],
    "パネル": [("チャンネル", CHANNEL_OPTION, True)],
    "リセット": [("メンテ終了日時", STRING, True)],
    "ヘルプ": [],
}
ADMIN_COMMANDS = {"登録", "編集", "削除", "通知先", "通知ロール", "パネル", "リセット"}


@pytest.fixture(params=["japanese", "english"])
async def bot(bot: Bot, request: pytest.FixtureRequest) -> Bot:
    """A45: every test in this file runs with both names of the commands."""
    bot.discord.english = request.param == "english"
    return bot


def is_japanese(text: str) -> bool:
    return re.search("[ぁ-んァ-ヶ一-龠]", text) is not None


async def test_a44_command_catalogue_matches_the_specification(bot: Bot) -> None:
    sent = {command["name"]: command for command in bot.discord.commands}
    assert len(bot.discord.commands) == 26
    assert ALIASES.keys() == COMMANDS.keys()
    assert sent.keys() == COMMANDS.keys() | {english for english, _ in ALIASES.values()}
    for name, options in COMMANDS.items():
        english_name, english_options = ALIASES[name]
        translated = [(english_options[key], kind, required) for key, kind, required in options]
        for command, expected in ((sent[name], options), (sent[english_name], translated)):
            actual = [
                (option["name"], option["type"], option.get("required", False))
                for option in command.get("options", [])
            ]
            assert actual == expected
            restricted = command.get("default_member_permissions")
            assert (restricted is not None) == (name in ADMIN_COMMANDS)
            for option in command.get("options", []):
                assert option.get("autocomplete", False) == (option["name"] in ("ボス", "boss"))
            # Names that depend on the client's language would hide one of the two.
            for described in (command, *command.get("options", [])):
                assert not described.get("name_localizations")
                assert not described.get("description_localizations")
                assert 1 < len(described["description"]) <= 100
                assert is_japanese(described["description"]) == is_japanese(command["name"])


async def test_commands_are_registered_once_and_only_for_the_guild(bot: Bot) -> None:
    await bot.client.register_commands()
    puts = [path for method, path, _ in bot.discord.requests if method == "PUT"]
    assert puts == [f"/applications/9999/guilds/{GUILD}/commands"]


async def test_missing_installation_is_reported_and_can_be_retried(bot: Bot) -> None:
    bot.client.commands_registered = False
    bot.discord.fail("PUT", ".*/commands", http_error(403, 50001))
    assert not await bot.client.register_commands()
    assert await bot.client.register_commands()


async def test_intents_are_minimal(bot: Bot) -> None:
    enabled = {name for name, value in bot.client.intents if value}
    assert enabled == {"guilds"}


async def test_register_shows_resolved_time_and_public_result(bot: Bot) -> None:
    options = {"名前": "タラキン", "リスポーン時間": "1.5", "出現予定": "11:00"}
    await bot.discord.command("登録", by=ADMIN, options=options)
    (text,) = bot.discord.public()
    assert "**タラキン** を登録しました" in text
    assert "2026/12/18 11:00 JST" in text  # the next 11:00 is tomorrow
    assert "1.5時間" in text
    assert bot.changes == 1
    (boss,) = (await bot.rig.tracker.overview()).bosses
    assert boss.respawn_seconds == 5400


async def test_a13_every_admin_command_is_checked_by_the_server(bot: Bot) -> None:
    boss = await bot.rig.add()
    value = f"id:{boss.id}"
    before = await bot.rig.dump()
    calls: dict[str, dict[str, Any]] = {
        "登録": {"名前": "X", "リスポーン時間": "1", "出現予定": "21:00"},
        "編集": {"ボス": value, "名前": "X"},
        "削除": {"ボス": value},
        "通知先": {"チャンネル": CHANNEL},
        "通知ロール": {"ロール": ROLE},
        "パネル": {"チャンネル": PANEL_CHANNEL},
        "リセット": {"メンテ終了日時": "2026-12-17 11:00"},
    }
    assert calls.keys() == ADMIN_COMMANDS
    for name, options in calls.items():
        answer = await bot.discord.command(name, options=options)
        assert bot.discord.private(answer) == texts.ADMIN_ONLY, name
    assert await bot.rig.dump() == before


@pytest.mark.parametrize("permission", [0x20, 0x8])
async def test_manage_guild_or_administrator_suffices(bot: Bot, permission: int) -> None:
    answer = await bot.discord.command(
        "通知先", permissions=permission, options={"チャンネル": CHANNEL}
    )
    assert "通知先を" in bot.discord.private(answer)


@pytest.mark.parametrize("guild_id", [OTHER_GUILD, None])
async def test_a23_commands_elsewhere_reveal_nothing(bot: Bot, guild_id: int | None) -> None:
    boss = await bot.rig.add()
    before = await bot.rig.dump()
    for name, options in (("一覧", {}), ("次のボス", {}), ("討伐", {"ボス": f"id:{boss.id}"})):
        answer = await bot.discord.command(name, by=ADMIN, guild_id=guild_id, options=options)
        if answer.original is not None:  # discord.py itself drops commands of other guilds
            assert bot.discord.private(answer) == texts.NOT_ALLOWED
    assert bot.discord.public() == []
    assert await bot.rig.dump() == before


async def test_a07_a39_defeat_by_command(bot: Bot) -> None:
    await bot.rig.add("ボスA", hours=2)
    bot.rig.clock.set("2026-12-17 13:05")
    answer = await bot.discord.command(
        "討伐", options={"ボス": "ボスＡ", "討伐時刻": "2026-12-17 13:02"}
    )
    assert answer.kinds == [4]
    (text,) = bot.discord.public()
    assert "討伐時刻：2026/12/17 13:02 JST" in text
    assert "次回の出現予定：2026/12/17 15:02 JST" in text
    assert texts.PROBABLE not in text


async def test_typed_name_is_never_guessed(bot: Bot) -> None:
    for name in ("アンタラス", "アンタラス改"):
        await bot.rig.add(name)
    before = await bot.rig.dump()
    partial = await bot.discord.command("未出現", options={"ボス": "アンタ"})
    assert "候補：アンタラス、アンタラス改" in bot.discord.private(partial)
    unknown = await bot.discord.command("未出現", options={"ボス": "なし"})
    assert "見つかりませんでした" in bot.discord.private(unknown)
    for forged in ("id:999", "id:99999999999999999999"):
        gone = await bot.discord.command("未出現", options={"ボス": forged})
        assert bot.discord.private(gone) == texts.BOSS_GONE
    assert await bot.rig.dump() == before


async def test_a04_autocomplete_reaches_every_boss(bot: Bot) -> None:
    for index in range(30):
        await bot.rig.add(f"ボス{index:02}")
    found = set()
    for query in ("", "ﾎﾞｽ2", "ボス29"):
        answer = await bot.discord.command("討伐", options={"ボス": query}, focused="ボス")
        assert answer.choices is not None
        assert len(answer.choices) <= 25
        found |= {choice["name"] for choice in answer.choices}
    assert len(found) == 30


async def test_list_pages_cover_thirty_bosses(bot: Bot) -> None:
    for index in range(30):
        await bot.rig.add(f"ボス{index:02}")
    answer = await bot.discord.command("一覧")
    assert answer.original is not None
    seen = bot.discord.private(answer)
    for _ in range(2):
        await bot.discord.click(answer.original, "次へ ▶")
        seen += bot.discord.private(answer)
    assert all(f"ボス{index:02}" in seen for index in range(30))
    assert bot.discord.component(answer.original, "次へ ▶")["disabled"]


async def test_a01_empty_server(bot: Bot) -> None:
    for name in ("次のボス", "一覧"):
        assert texts.NO_BOSSES in bot.discord.private(await bot.discord.command(name))


async def test_a05_a32_next_boss_skips_unresolved_and_labels_probable(bot: Bot) -> None:
    suspended = await bot.rig.add("停止中")
    await bot.rig.add("推定", hours=2)
    bot.rig.clock.set("2026-12-17 13:00:10")
    await bot.rig.confirm(await bot.rig.not_appeared(suspended))
    waiting = bot.discord.private(await bot.discord.command("次のボス"))
    assert "これから2時間以内に出現予定のボスはありません" in waiting
    bot.rig.clock.set("2026-12-17 14:00:30")
    text = bot.discord.private(await bot.discord.command("次のボス"))
    assert f"### 2026/12/17\n⏰ 15:00 **推定** {texts.MARK}" in text
    assert texts.LEGEND in text
    listed = bot.discord.private(await bot.discord.command("一覧"))
    assert "未出現（過ぎた予定時刻：2026/12/17 13:00）" in listed
    assert "停止中" not in text


async def test_invalid_input_is_explained_without_change(bot: Bot) -> None:
    boss = await bot.rig.add()
    before = await bot.rig.dump()
    for name, options, words in (
        ("討伐", {"ボス": f"id:{boss.id}", "討伐時刻": "25:00"}, "時刻を読み取れません"),
        ("討伐", {"ボス": f"id:{boss.id}", "討伐時刻": "2026-12-18 10:00"}, "未来の日時"),
        ("登録", {"名前": "X", "リスポーン時間": "0", "出現予定": "21:00"}, "リスポーン時間"),
        ("編集", {"ボス": f"id:{boss.id}"}, "1つ以上"),
        (
            "編集",
            {"ボス": f"id:{boss.id}", "討伐待機秒数": 5, "デフォルトに戻す": True},
            "同時に指定できません",
        ),
    ):
        answer = await bot.discord.command(name, by=ADMIN, options=options)
        assert words in bot.discord.private(answer)
    assert await bot.rig.dump() == before


async def test_edit_shows_before_and_after(bot: Bot) -> None:
    boss = await bot.rig.add()
    options = {"ボス": f"id:{boss.id}", "名前": "新名", "リスポーン時間": "8", "討伐待機秒数": 60}
    await bot.discord.command("編集", by=ADMIN, options=options)
    (text,) = bot.discord.public()
    assert "タラキン → 新名" in text
    assert "1時間 → 8時間（次の計算から適用）" in text
    assert "30秒（全体の設定） → 60秒（個別設定）（次の出現回から適用）" in text
    assert "現在の出現予定は変わりません：2026/12/17 13:00 JST" in text


async def test_deletion_needs_confirmation_by_the_same_administrator(bot: Bot) -> None:
    boss = await bot.rig.add()
    asked = await bot.discord.command("削除", by=ADMIN, options={"ボス": f"id:{boss.id}"})
    assert asked.original is not None
    assert "一覧から削除します" in bot.discord.private(asked)
    assert (await bot.rig.view(boss)).id == boss.id
    # Permission is checked again when the button is pressed.
    demoted = await bot.discord.click(
        asked.original, texts.CONFIRM_BUTTON, by=ADMIN, permissions=PLAYER_PERMISSIONS
    )
    assert bot.discord.private(demoted) == texts.NOT_YOURS
    assert (await bot.rig.view(boss)).id == boss.id


async def test_notification_channel_permissions_are_checked(bot: Bot) -> None:
    guild = bot.client.get_guild(GUILD)
    assert guild is not None
    role = guild.get_role(4002)
    assert role is not None
    role._permissions = 0
    answer = await bot.discord.command("通知先", by=ADMIN, options={"チャンネル": CHANNEL})
    text = bot.discord.private(answer)
    assert "「メッセージを送信」" in text
    assert (await bot.rig.tracker.settings()).notification_channel_id is None


async def test_a17_role_configuration(bot: Bot) -> None:
    bad = await bot.discord.command("通知ロール", by=ADMIN, options={"ロール": GUILD})
    assert bot.discord.private(bad) == texts.ROLE_INVALID
    good = await bot.discord.command("通知ロール", by=ADMIN, options={"ロール": ROLE})
    assert "メンションします" in bot.discord.private(good)
    assert (await bot.rig.tracker.settings()).notification_role_id == ROLE
    cleared = await bot.discord.command("通知ロール", by=ADMIN)
    assert bot.discord.private(cleared) == texts.ROLE_CLEARED
    assert (await bot.rig.tracker.settings()).notification_role_id is None


async def test_a23_names_cannot_mention_or_format(bot: Bot) -> None:
    name = "**@everyone** <@&100000000000000000>"
    options = {"名前": name, "リスポーン時間": "1", "出現予定": "21:00"}
    await bot.discord.command("登録", by=ADMIN, options=options)
    (message,) = bot.discord.messages.values()
    assert "@everyone" not in message["content"]
    assert "<@&100000000000000000>" not in message["content"]
    assert message["allowed_mentions"] == {"parse": []}


async def test_a15_slow_work_is_deferred_and_answered_once(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    boss = await bot.rig.add(hours=2)
    bot.rig.clock.set("2026-12-17 13:00:10")
    monkeypatch.setattr(flows, "DEFER_AFTER_SECONDS", 0.01)
    original = Flows.act

    async def slow(*args: Any, **kwargs: Any) -> None:
        await asyncio.sleep(0.05)
        await original(*args, **kwargs)

    monkeypatch.setattr(Flows, "act", slow)
    answer = await bot.discord.command("討伐", options={"ボス": f"id:{boss.id}"})
    assert answer.kinds == [5]
    assert bot.discord.private(answer) == texts.DONE
    assert len(bot.discord.public()) == 1
    assert (await bot.rig.view(boss)).expected_at == jst("2026-12-17 15:00:10")


async def test_a15_repeated_delivery_of_an_interaction(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:00:10")
    options = {"ボス": f"id:{boss.id}"}
    await bot.discord.command("討伐", options=options, interaction_id=42)
    state = await bot.rig.dump()
    again = await bot.discord.command("討伐", options=options, interaction_id=42)
    assert bot.discord.private(again) == texts.DUPLICATE
    assert await bot.rig.dump() == state


async def test_failed_announcement_does_not_undo_the_change(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:00:10")
    bot.discord.fail("POST", "/interactions/.*", http_error(500))
    await bot.discord.command("討伐", options={"ボス": f"id:{boss.id}"})
    assert (await bot.rig.view(boss)).expected_at == jst("2026-12-17 14:00:10")
    assert bot.changes == 1


async def test_internal_failure_is_reported_safely(
    bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_: Any) -> None:
        raise OSError("secret path /data")

    monkeypatch.setattr(bot.rig.tracker, "overview", fail)
    assert bot.discord.private(await bot.discord.command("一覧")) == texts.FAILED


async def test_help_explains_the_essentials(bot: Bot) -> None:
    text = bot.discord.private(await bot.discord.command("ヘルプ", by=OTHER_PLAYER))
    for words in ("2026-12-31 21:30", texts.PROBABLE, "目安", "/時刻修正", "/未出現", "/討伐"):
        assert words in text
    for name in COMMANDS:
        assert f"/{name}" in text


async def test_suspended_boss_is_shown_as_such(bot: Bot) -> None:
    boss = await bot.rig.add()
    bot.rig.clock.set("2026-12-17 13:10")
    answer = await bot.discord.command("未出現", options={"ボス": f"id:{boss.id}"})
    assert answer.original is not None
    text = bot.discord.private(answer)
    assert "未出現として報告する出現回：2026/12/17 13:00 JST" in text
    assert f"変更前の出現予定：2026/12/17 14:00 JST — {texts.PROBABLE}" in text
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON)
    assert (await bot.rig.view(boss)).state is State.NOT_APPEARED
    (public,) = bot.discord.public()
    assert "未出現を登録しました" in public


async def test_a44_help_lists_both_names_in_japanese(bot: Bot) -> None:
    text = bot.discord.private(await bot.discord.command("ヘルプ"))
    for japanese, (english, _) in ALIASES.items():
        (line,) = [line for line in text.splitlines() if line.startswith(f"`/{japanese}` ")]
        assert line.startswith(f"`/{japanese}` `/{english}` ")
        assert is_japanese(line.replace(japanese, ""))


async def test_a37_rev001_button_keeps_the_occurrence_of_its_card(bot: Bot) -> None:
    boss = await bot.rig.add(hours=12)
    bot.rig.clock.set("2026-12-17 13:00:10")
    card = await bot.card(boss)
    bot.rig.clock.set("2026-12-18 01:00:40")  # the next occurrence, 01:00:30, has elapsed
    asked = await bot.discord.click(card, "出現しなかった")
    assert "未出現として報告する出現回：2026/12/17 13:00 JST" in bot.discord.private(asked)
    bot.rig.clock.set("2026-12-18 01:01:00")
    late = await bot.discord.click(card, texts.CONFIRM_BUTTON)
    assert texts.STALE in bot.discord.private(late)

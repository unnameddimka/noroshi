"""A45: the Japanese and the English name of a command leave exactly the same traces."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest

from noroshi.discord_adapter import texts
from tests.contract.conftest import Bot
from tests.contract.fake_discord import Answer
from tests.integration.rig import Rig
from tests.support import ADMIN, ALIASES, CHANNEL, OTHER_GUILD, PANEL_CHANNEL, PLAYER, ROLE

NEW = {
    "名前": "タラキン",
    "リスポーン時間": "1.5",
    "出現予定": "13:00",
    "討伐待機秒数": 60,
    "リセット対象": True,
}
BOSS = {"ボス": "タラキン"}
# Valid calls of every command, in an order that works, and where the clock stands.
STORY: list[tuple[str, str, dict[str, Any]]] = [
    ("12:00", "通知先", {"チャンネル": CHANNEL}),
    ("12:00", "通知ロール", {"ロール": ROLE}),
    ("12:00", "パネル", {"チャンネル": PANEL_CHANNEL}),
    ("12:00", "登録", NEW),
    ("12:01", "次のボス", {}),
    ("13:00", "討伐", {**BOSS, "討伐時刻": "1300"}),
    ("14:30", "未出現", BOSS),
    ("14:31", "一覧", {"ページ": 1}),
    ("14:32", "時刻修正", {**BOSS, "出現予定": "2026-12-17 1600"}),
    ("16:00", "討伐", BOSS),
    (
        "16:33",
        "編集",
        {**BOSS, "名前": "新タラキン", "デフォルトに戻す": True, "初回出現時間": "0.5"},
    ),
    ("16:34", "ヘルプ", {}),
    ("16:34", "リセット", {"メンテ終了日時": "2026-12-17 1630"}),
    ("16:35", "削除", {"ボス": "新タラキン"}),
]
INVALID: list[tuple[str, dict[str, Any]]] = [
    ("一覧", {"ページ": 99}),
    ("討伐", {"ボス": "いない"}),
    ("討伐", {**BOSS, "討伐時刻": "2026-12-18 12:00"}),
    ("時刻修正", {**BOSS, "出現予定": "25:00"}),
    ("時刻修正", {**BOSS, "出現予定": "905"}),
    ("リセット", {"メンテ終了日時": "1200"}),
    ("未出現", BOSS),
    ("登録", NEW),
    ("登録", {**NEW, "名前": "別", "リスポーン時間": "0"}),
    ("登録", {**NEW, "名前": "別", "討伐待機秒数": 0}),
    ("編集", {**BOSS, "討伐待機秒数": 5, "デフォルトに戻す": True}),
    ("編集", {**BOSS, "初回出現時間": "-1"}),
    ("編集", {**BOSS, "初回出現時間": "1", "初回時間を未設定に": True}),
    ("リセット", {"メンテ終了日時": "12:00"}),
    ("リセット", {"メンテ終了日時": "2026-12-18 12:00"}),
    ("削除", {"ボス": "いない"}),
    ("通知ロール", {}),
]


class Recorder:
    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self._folder = folder
        self._monkeypatch = monkeypatch

    @asynccontextmanager
    async def bot(self, language: str) -> AsyncIterator[Bot]:
        # Both runs have to number their occurrences alike to be comparable.
        self._monkeypatch.setattr(
            "noroshi.storage.repository.new_occurrence_id", lambda now, last: last + 1
        )
        rig = Rig(self._folder / f"{language}.sqlite3")
        await rig.start()
        bot = Bot(rig, self._monkeypatch)
        await bot.start()
        bot.discord.english = language == "english"
        try:
            yield bot
        finally:
            await rig.stop()


@pytest.fixture
def recorder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Recorder:
    return Recorder(tmp_path, monkeypatch)


async def traces(bot: Bot) -> dict[str, Any]:
    """Every message anyone could see, and everything stored."""
    messages = [
        (number, message["channel_id"], message.get("flags"), bot.discord.text(number))
        for number, message in bot.discord.messages.items()
    ]
    handled = await bot.rig.rows("SELECT * FROM processed_interactions ORDER BY 1")
    cleanup = await bot.rig.rows("SELECT * FROM feedback_cleanup ORDER BY 1")
    return {"messages": messages, "handled": handled, "cleanup": cleanup, **await bot.rig.dump()}


async def confirm(bot: Bot, answer: Answer, by: int) -> bool:
    """Press the confirmation button if there is one."""
    if answer.original is None or texts.CONFIRM_BUTTON not in bot.discord.labels(answer.original):
        return False
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=by)
    return True


async def test_a45_every_operation_has_the_same_effect(recorder: Recorder) -> None:
    assert {name for _, name, _ in STORY} == ALIASES.keys()
    results = []
    for language in ("japanese", "english"):
        async with recorder.bot(language) as bot:
            confirmed = []
            for time, name, options in STORY:
                bot.rig.clock.set(f"2026-12-17 {time}")
                await bot.rig.tracker.reconcile_all()
                answer = await bot.discord.command(
                    name, by=ADMIN, options=options, channel=PANEL_CHANNEL
                )
                if await confirm(bot, answer, ADMIN):
                    confirmed.append(name)
            assert confirmed == ["未出現", "時刻修正", "リセット", "削除"]
            results.append(await traces(bot))
    assert results[0] == results[1]
    operations = [row["operation"] for row in results[0]["action_audit"]]
    assert len(operations) == 12, operations


async def test_a45_invalid_input_is_refused_alike(recorder: Recorder) -> None:
    results = []
    for language in ("japanese", "english"):
        async with recorder.bot(language) as bot:
            await bot.discord.command("登録", by=ADMIN, options=NEW)
            for name, options in INVALID:
                await bot.discord.command(name, by=ADMIN, options=options)
            results.append(await traces(bot))
    assert results[0] == results[1]
    assert len(results[0]["bosses"]) == 1


@pytest.mark.parametrize(
    ("by", "context"),
    [(PLAYER, {}), (ADMIN, {"guild_id": OTHER_GUILD}), (ADMIN, {"guild_id": None})],
)
async def test_a45_access_is_the_same(
    recorder: Recorder, by: int, context: dict[str, int | None]
) -> None:
    results = []
    for language in ("japanese", "english"):
        async with recorder.bot(language) as bot:
            boss = await bot.rig.add("既存")
            for _, name, options in STORY:
                given = options | ({"ボス": f"id:{boss.id}"} if "ボス" in options else {})
                await bot.discord.command(name, by=by, options=given, **context)
            suggested = await bot.discord.command(
                "討伐", by=by, options={"ボス": ""}, focused="ボス", **context
            )
            results.append((await traces(bot), suggested.choices))
    assert results[0] == results[1]
    stored, choices = results[0]
    assert len(stored["bosses"]) == 1
    assert bool(choices) == (not context)


async def test_a45_a15_the_same_interaction_counts_once(recorder: Recorder) -> None:
    """Both names share the record of handled interactions."""
    async with recorder.bot("japanese") as bot:
        await bot.rig.add("タラキン", "2026-12-17 12:30")
        bot.rig.clock.set("2026-12-17 12:30:05")
        await bot.discord.command("討伐", options=BOSS, interaction_id=777)
        before = await bot.rig.dump()
        bot.discord.english = True
        repeated = await bot.discord.command("討伐", options=BOSS, interaction_id=777)
        assert bot.discord.private(repeated) == texts.DUPLICATE
        assert await bot.rig.dump() == before

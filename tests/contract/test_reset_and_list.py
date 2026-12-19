"""A47–A51 through Discord: maintenance reset, new boss settings and the chronological list."""

from __future__ import annotations

import pytest

from noroshi.discord_adapter import texts
from noroshi.domain.schedule import State
from tests.contract.conftest import Bot
from tests.contract.fake_discord import Answer
from tests.support import ADMIN, CHANNEL, OTHER_PLAYER, PLAYER, jst

END = {"メンテ終了日時": "2026-12-17 11:00"}


@pytest.fixture(params=["japanese", "english"])
async def bot(bot: Bot, request: pytest.FixtureRequest) -> Bot:
    """Both names of every command."""
    bot.discord.english = request.param == "english"
    return bot


async def catalog(bot: Bot) -> None:
    await bot.discord.command(
        "登録",
        by=ADMIN,
        options={"名前": "ゼロ", "リスポーン時間": "6", "出現予定": "14:00", "初回出現時間": "0"},
    )
    await bot.discord.command(
        "登録",
        by=ADMIN,
        options={"名前": "小数", "リスポーン時間": "6", "出現予定": "14:00", "初回出現時間": "1.5"},
    )
    await bot.discord.command(
        "登録", by=ADMIN, options={"名前": "不明", "リスポーン時間": "6", "出現予定": "14:00"}
    )
    await bot.discord.command(
        "登録",
        by=ADMIN,
        options={
            "名前": "対象外",
            "リスポーン時間": "6",
            "出現予定": "14:00",
            "初回出現時間": "1",
            "リセット対象": False,
        },
    )


async def preview(bot: Bot, by: int = ADMIN) -> Answer:
    return await bot.discord.command("リセット", by=by, options=END)


async def test_a47_a50_add_shows_zero_and_unknown_initial_delays(bot: Bot) -> None:
    await catalog(bot)
    (zero, unknown) = bot.discord.public()[0:3:2]
    assert "メンテナンスリセット：対象　初回出現時間：0時間" in zero
    assert "初回出現時間：未設定" in unknown
    views = {boss.name: boss for boss in (await bot.rig.tracker.overview()).bosses}
    assert views["ゼロ"].initial_delay_seconds == 0
    assert views["不明"].initial_delay_seconds is None
    assert not views["対象外"].maintenance_included
    assert views["小数"].initial_delay_seconds == 5400


async def test_a47_reset_by_command_previews_then_announces(bot: Bot) -> None:
    await catalog(bot)
    await bot.panel()
    before = await bot.rig.dump()
    answer = await preview(bot)
    text = bot.discord.private(answer)
    assert "メンテナンス終了：**2026/12/17 11:00 JST**" in text
    assert "再設定：2体／初回出現時刻未設定：1体／そのまま：0体／対象外：1体" in text
    assert "**小数**：2026/12/17 14:00 JST → 2026/12/17 12:30 JST（＋1.5時間）" in text
    assert "**ゼロ**：2026/12/17 14:00 JST → 2026/12/17 11:00 JST（＋0時間）" in text
    assert "**不明**：2026/12/17 14:00 JST → 初回出現時刻未設定" in text
    assert await bot.rig.dump() == before
    assert answer.original is not None
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=ADMIN)
    assert bot.discord.text(answer.original) == texts.DONE
    (announcement,) = [line for line in bot.discord.public() if "リセットを適用しました" in line]
    assert "初回出現時刻未設定（討伐か時刻修正で再開）：不明" in announcement
    # An administrator's result stays; only player results are temporary.
    assert await bot.rig.rows("SELECT * FROM feedback_cleanup") == []
    views = {boss.name: boss for boss in (await bot.rig.tracker.overview()).bosses}
    assert views["小数"].expected_at == jst("2026-12-17 12:30")
    assert views["不明"].state is State.UNRESOLVED
    assert views["対象外"].expected_at == jst("2026-12-17 14:00")


async def test_a47_cancel_and_permissions(bot: Bot) -> None:
    await catalog(bot)
    before = await bot.rig.dump()
    refused = await preview(bot, PLAYER)
    assert bot.discord.private(refused) == texts.ADMIN_ONLY
    answer = await preview(bot)
    assert answer.original is not None
    by_player = await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=PLAYER)
    assert texts.ADMIN_ONLY in bot.discord.text(by_player.original)
    answer = await preview(bot)
    assert answer.original is not None
    other = await bot.discord.click(
        answer.original, texts.CONFIRM_BUTTON, by=OTHER_PLAYER, permissions=1 << 5
    )
    assert texts.NOT_YOURS in bot.discord.text(other.original)
    answer = await preview(bot)
    assert answer.original is not None
    await bot.discord.click(answer.original, texts.CANCEL_BUTTON, by=ADMIN)
    assert bot.discord.text(answer.original) == texts.CANCELLED
    assert await bot.rig.dump() == before


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("11:00", "メンテナンス終了日時を読み取れませんでした"),
        ("2026-12-17 12:01", "未来の日時は指定できません"),
    ],
)
async def test_a47_invalid_maintenance_end_is_explained(bot: Bot, value: str, message: str) -> None:
    await catalog(bot)
    before = await bot.rig.dump()
    answer = await bot.discord.command("リセット", by=ADMIN, options={"メンテ終了日時": value})
    assert message in bot.discord.private(answer)
    assert await bot.rig.dump() == before


async def test_a47_reset_from_the_panel_button(bot: Bot) -> None:
    await catalog(bot)
    panel = await bot.panel()
    shared = dict(bot.discord.messages[panel])
    player = await bot.discord.click(panel, texts.RESET_BUTTON, by=PLAYER)
    assert player.modal is None
    assert bot.discord.private(player) == texts.ADMIN_ONLY
    dialog = await bot.discord.click(panel, texts.RESET_BUTTON, by=ADMIN)
    assert dialog.modal is not None
    wrong = await bot.discord.submit(dialog, "11:00", panel, by=ADMIN)
    assert "日付も必須" in bot.discord.private(wrong)
    shown = await bot.discord.submit(dialog, "2026-12-17 11:00", panel, by=ADMIN)
    assert "再設定：2体" in bot.discord.private(shown)
    # A player who got hold of the dialog is refused by the server.
    forged = await bot.discord.submit(dialog, "2026-12-17 11:00", panel, by=PLAYER)
    assert bot.discord.private(forged) == texts.ADMIN_ONLY
    assert shown.original is not None
    await bot.discord.click(shown.original, texts.CONFIRM_BUTTON, by=ADMIN)
    assert (await bot.rig.tracker.overview()).inactive[0].name == "不明"
    assert bot.discord.messages[panel]["id"] == shared["id"]


async def test_a49_changed_state_gives_a_fresh_preview(bot: Bot) -> None:
    await catalog(bot)
    answer = await preview(bot)
    await bot.discord.command(
        "編集", by=ADMIN, options={"ボス": "不明", "初回出現時間": "2"}, channel=CHANNEL
    )
    assert answer.original is not None
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=ADMIN)
    text = bot.discord.text(answer.original)
    assert texts.RESET_REFRESHED in text
    assert "**不明**：2026/12/17 14:00 JST → 2026/12/17 13:00 JST（＋2時間）" in text
    assert await bot.rig.rows("SELECT * FROM maintenance_resets") == []
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=ADMIN)
    assert len(await bot.rig.rows("SELECT * FROM maintenance_resets")) == 1
    again = await preview(bot)
    assert texts.RESET_ALREADY in bot.discord.private(again)
    assert again.original is not None
    assert bot.discord.labels(again.original) == []


async def test_a47_long_preview_is_paginated(bot: Bot) -> None:
    for index in range(32):
        await bot.rig.add(f"{'長' * 70}{index:02}", "2026-12-17 14:00", initial=1)
    answer = await preview(bot)
    assert answer.original is not None
    seen = set()
    for page in range(3):
        text = bot.discord.text(answer.original)
        assert f"{page + 1}/3ページ" in text
        seen |= {index for index in range(32) if f"{'長' * 70}{index:02}" in text}
        if page < 2:
            await bot.discord.click(answer.original, "次へ ▶", by=ADMIN)
    assert seen == set(range(32))
    await bot.discord.click(answer.original, texts.CONFIRM_BUTTON, by=ADMIN)
    assert all(boss.maintenance_anchor for boss in (await bot.rig.tracker.overview()).bosses)


async def test_a50_edit_sets_and_clears_the_new_settings(bot: Bot) -> None:
    await catalog(bot)
    await bot.discord.command(
        "編集",
        by=ADMIN,
        options={"ボス": "ゼロ", "初回時間を未設定に": True, "リセット対象": False},
    )
    text = bot.discord.public()[-1]
    assert "初回出現時間：0時間 → 未設定（次のリセットから適用）" in text
    assert "メンテナンスリセット：対象 → 対象外（次のリセットから適用）" in text
    assert "現在の出現予定は変わりません：2026/12/17 14:00 JST" in text
    conflict = await bot.discord.command(
        "編集", by=ADMIN, options={"ボス": "ゼロ", "初回出現時間": "1", "初回時間を未設定に": True}
    )
    assert "同時に指定できません" in bot.discord.private(conflict)
    refused = await bot.discord.command(
        "編集", by=PLAYER, options={"ボス": "ゼロ", "リセット対象": True}
    )
    assert bot.discord.private(refused) == texts.ADMIN_ONLY


async def test_a56_probability_through_the_commands(bot: Bot) -> None:
    create = {"名前": "確率", "リスポーン時間": "1", "出現予定": "14:00"}
    await bot.discord.command("登録", by=ADMIN, options={**create, "通常出現確率": 33})
    assert "通常出現確率：33%" in bot.discord.public()[-1]
    await bot.discord.command("登録", by=ADMIN, options={**create, "名前": "未知"})
    assert "通常出現確率：未設定" in bot.discord.public()[-1]
    bosses = {boss.name: boss for boss in (await bot.rig.tracker.overview()).bosses}
    # The catalog value belongs to the details even where it does not apply to the estimate.
    assert "通常出現確率：33%" in bot.discord.text(await bot.card(bosses["確率"]))
    assert "通常出現確率：未設定" in bot.discord.text(await bot.card(bosses["未知"]))

    async def edit(**options: object) -> str:
        answer = await bot.discord.command("編集", by=ADMIN, options={"ボス": "確率", **options})
        return bot.discord.text(answer.original)

    assert "通常出現確率：33% → 0%" in await edit(通常出現確率=0)
    assert "通常出現確率：0% → 未設定" in await edit(出現確率を未設定に=True)
    assert "同時に指定できません" in await edit(通常出現確率=1, 出現確率を未設定に=True)
    for value in (-1, 101):
        assert "0〜100の整数" in await edit(通常出現確率=value)
    refused = await bot.discord.command("編集", options={"ボス": "確率", "通常出現確率": 1})
    assert bot.discord.private(refused) == texts.ADMIN_ONLY


async def test_a48_unresolved_card_and_recovery_by_edit(bot: Bot) -> None:
    await catalog(bot)
    await bot.rig.reset("2026-12-17 11:00")
    unknown = (await bot.rig.tracker.overview()).inactive[0]
    card = await bot.card(unknown)
    text = bot.discord.text(card)
    assert texts.STATES[State.UNRESOLVED] in text
    assert "適用済みのメンテナンス終了：2026/12/17 11:00 JST" in text
    assert "初回出現時間：未設定" in text
    assert "残り" not in text
    assert bot.discord.component(card, "出現しなかった").get("disabled")
    await bot.discord.command("編集", by=ADMIN, options={"ボス": "不明", "初回出現時間": "3"})
    text = bot.discord.public()[-1]
    assert "メンテナンス終了（2026/12/17 11:00 JST）をもとに出現予定を設定しました" in text
    assert "2026/12/17 14:00 JST" in text


async def test_rev008_recovery_and_reporting_delay_in_one_edit(bot: Bot) -> None:
    """REV-008 through both command names: the new cycle uses the delay set in the same edit."""
    await catalog(bot)
    await bot.rig.reset("2026-12-17 11:00")
    options = {"ボス": "不明", "初回出現時間": "3", "討伐待機秒数": 120}
    await bot.discord.command("編集", by=ADMIN, options=options)
    (view,) = [boss for boss in (await bot.rig.tracker.overview()).bosses if boss.name == "不明"]
    assert (view.expected_at, view.effective_delay_seconds) == (jst("2026-12-17 14:00"), 120)
    assert view.cycle_delay_seconds == 120


# A51: the chronological overview


async def test_a51_chronological_panel_and_list(bot: Bot) -> None:
    await bot.rig.add("待機", "2026-12-17 13:00", delay=3600)
    await bot.rig.add("推定", "2026-12-17 12:30")
    await bot.rig.add("未来", "2026-12-17 20:00")
    await bot.rig.add("同時b", "2026-12-17 15:00")
    await bot.rig.add("同時a", "2026-12-17 15:00")
    stopped = await bot.rig.add("停止", "2026-12-17 13:00")
    await bot.rig.add("不明", "2026-12-17 23:00")
    await bot.rig.add("固定", "2026-12-17 23:00", included=False)
    bot.rig.clock.set("2026-12-17 13:00:30")
    await bot.rig.confirm(await bot.rig.not_appeared(stopped))
    # Only 不明 is reset (the others are excluded) and becomes unresolved.
    for name in ("待機", "推定", "未来", "同時b", "同時a", "停止"):
        boss = next(b for b in (await bot.rig.tracker.overview()).bosses if b.name == name)
        await bot.rig.tracker.edit(bot.rig.admin(), boss.id, included=False)
    await bot.rig.reset("2026-12-17 13:00")
    text = bot.discord.text(await bot.panel())

    upcoming, rest = text.split(f"**{texts.SECTIONS[1]}**")
    awaiting, inactive = rest.split(f"**{texts.SECTIONS[2]}**")
    order = ["推定", "同時a", "同時b", "未来", "固定"]
    positions = [upcoming.index(f"**{name}**") for name in order]
    assert positions == sorted(positions)
    assert f"⏰ **推定**：2026/12/17 13:30 JST — {texts.PROBABLE}　残り30分　← 次のボス" in upcoming
    assert "・**同時a**：2026/12/17 15:00 JST　残り1時間59分" in upcoming
    assert "**待機**：出現の可能性あり・要確認（予定時刻：2026/12/17 13:00 JST）" in awaiting
    assert "残り" not in awaiting + inactive
    assert "・**不明**：初回出現時刻未設定" in inactive
    assert "・**停止**：未出現（報告済み）（予定時刻：2026/12/17 13:00 JST）" in inactive
    assert inactive.index("不明") < inactive.index("停止")  # by normalized name, not by time

    listed = bot.discord.private(await bot.discord.command("一覧"))
    for title in texts.SECTIONS:
        assert f"**{title}**" in listed
    assert "リスポーン：1時間　メンテナンスリセット：対象外　初回出現時間：未設定" in listed


async def test_a51_crowded_panel_keeps_counts_and_list_reaches_everyone(bot: Bot) -> None:
    for index in range(40):
        await bot.rig.add(f"{'長' * 70}{index:02}", f"2026-12-17 14:{index:02}")
    for index in range(12):
        await bot.rig.add(f"不明{'長' * 60}{index:02}", "2026-12-17 23:00", hours=24)
    await bot.rig.reset("2026-12-17 11:00")  # every boss is unresolved now
    for index in range(30):
        await bot.rig.add(f"後{'長' * 70}{index:02}", f"2026-12-17 15:{index:02}")
    text = bot.discord.text(await bot.panel())
    assert f"**{texts.SECTIONS[2]}**" in text
    assert "体（「一覧」で確認できます）" in text
    first_page = await bot.discord.command("一覧")
    assert first_page.original is not None
    seen = set()
    for _ in range(9):
        page = bot.discord.text(first_page.original)
        seen |= {line for line in page.splitlines() if line.startswith(("・", "⏰"))}
        if bot.discord.component(first_page.original, "次へ ▶").get("disabled"):
            break
        await bot.discord.click(first_page.original, "次へ ▶")
    assert len(seen) == 82


async def test_a51_personal_list_pages_do_not_touch_the_panel(bot: Bot) -> None:
    for index in range(25):
        await bot.rig.add(f"ボス{index:02}", f"2026-12-17 14:{index:02}")
    panel = await bot.panel()
    shared = dict(bot.discord.messages[panel])
    mine = await bot.discord.click(panel, "一覧", by=PLAYER)
    theirs = await bot.discord.click(panel, "一覧", by=OTHER_PLAYER)
    assert mine.original is not None
    assert theirs.original is not None
    await bot.discord.click(mine.original, "次へ ▶", by=PLAYER)
    assert "2/3ページ" in bot.discord.text(mine.original)
    assert "1/3ページ" in bot.discord.text(theirs.original)
    assert bot.discord.messages[panel] == shared

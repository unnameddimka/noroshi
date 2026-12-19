"""Slash command definitions. Names and parameters are contracts of the specification.

Every command exists under a Japanese and an English name at the same time, whatever the
language of the Discord client. Both names run the same function and answer in Japanese.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

import discord
from discord import app_commands

from noroshi.application.model import (
    Action,
    Actor,
    CorrectEstimate,
    DeleteBoss,
    ReportDefeat,
    ReportNonAppearance,
)
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.flows import BOSS_VALUE, Flows, Interaction, Reply
from noroshi.discord_adapter.gateway import (
    NETWORK_ERRORS,
    NOTIFICATION_PERMISSIONS,
    PANEL_PERMISSIONS,
    classify,
)
from noroshi.discord_adapter.pages import ViewKind
from noroshi.domain.intervals import parse_initial_delay_hours, parse_respawn_hours
from noroshi.domain.timeinput import DefeatTime, TimePurpose, parse_jst

log = logging.getLogger(__name__)

Handler = Callable[..., Coroutine[Any, Any, None]]


@dataclass(frozen=True, slots=True)
class Option:
    """Texts of one command parameter. Its English name is the name of the function parameter."""

    japanese_name: str
    japanese: str
    english: str


TIME = "2130・21:30・2026-12-31 2130・2026-12-31 21:30（日本時間）"
TIME_EN = "2130, 21:30, 2026-12-31 2130 or 2026-12-31 21:30 (Japan time)"
DELAY = "討伐報告がないとき、討伐と仮定するまでの秒数"
DELAY_EN = "Seconds until an unreported defeat is assumed"
HOURS = "時間単位（例：12、1.5）"
HOURS_EN = "In hours, such as 12 or 1.5"
BOSS = Option("ボス", "対象のボス（候補から選択）", "The boss (choose a suggestion)")
APPEARANCE = Option("出現予定", TIME, TIME_EN)
INITIAL = "メンテナンス終了から最初の出現までの時間（例：0、1.5）"
INITIAL_EN = "Hours from maintenance end to the first appearance, such as 0 or 1.5"
INCLUDED = "メンテナンスリセットで出現予定を再設定するか"
INCLUDED_EN = "Whether a maintenance reset sets this boss's time"

PROBABILITY = "ゲームの通常リスポーンでの出現確率（0〜100の整数・%）"
PROBABILITY_EN = "The game's ordinary respawn probability, a whole percentage 0-100"


def initial_hours(text: str | None) -> int | None:
    return None if text is None else parse_initial_delay_hours(text)


class CommandTree(app_commands.CommandTree[discord.Client]):
    async def on_error(
        self, interaction: Interaction, error: app_commands.AppCommandError, /
    ) -> None:
        """Only reached for problems before a command body runs, such as unusable options."""
        log.warning("command rejected", extra={"error": type(error).__name__})
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(texts.BAD_OPTION, ephemeral=True)
        except (discord.DiscordException, *NETWORK_ERRORS) as failure:
            log.warning(
                "interaction could not be answered", extra={"error": classify(failure).category}
            )


def add_commands(tree: CommandTree, flows: Flows, guild: discord.abc.Snowflake) -> None:
    """Define every command for the configured guild. Nothing is sent to Discord here."""

    async def suggest(interaction: Interaction, current: str) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=boss.name, value=f"{BOSS_VALUE}{boss.id}")
            for boss in await flows.suggestions(interaction, current)
        ]

    def command(
        japanese_name: str,
        english_name: str,
        japanese: str,
        english: str,
        /,
        *,
        admin: bool = False,
        **options: Option,
    ) -> Callable[[Handler], Handler]:
        """Register one function under both names. Only the visible texts differ."""

        def register(handler: Handler) -> Handler:
            if "boss" in options:
                app_commands.autocomplete(boss=suggest)(handler)
            if admin:
                app_commands.default_permissions(manage_guild=True)(handler)

            def add(name: str, description: str, names: list[str], explained: list[str]) -> None:
                # A command copies these settings when it is created, so they can be replaced.
                app_commands.rename(**dict(zip(options, names, strict=True)))(handler)
                app_commands.describe(**dict(zip(options, explained, strict=True)))(handler)
                tree.add_command(
                    app_commands.Command(name=name, description=description, callback=handler),
                    guild=guild,
                )

            values = list(options.values())
            add(
                japanese_name,
                f"【管理者】{japanese}" if admin else japanese,
                [option.japanese_name for option in values],
                [option.japanese for option in values],
            )
            add(
                english_name,
                f"[Admin] {english}" if admin else english,
                list(options),
                [option.english for option in values],
            )
            return handler

        return register

    @command(
        "次のボス",
        "next",
        "2時間以内に出現予定のボスを時刻順に表示します",
        "Show the bosses expected within the next two hours",
    )
    async def next_boss(interaction: Interaction) -> None:
        await flows.guard(
            interaction, lambda actor, reply: flows.show_page(reply, actor, ViewKind.NEXT)
        )

    @command(
        "一覧",
        "list",
        "すべてのボスを名前順に、リスポーン時間と状態つきで表示します",
        "Show all bosses by name with their respawn intervals and states",
        page=Option("ページ", "表示するページ番号", "Page number"),
    )
    async def list_bosses(interaction: Interaction, page: int = 1) -> None:
        await flows.guard(
            interaction,
            lambda actor, reply: flows.show_page(reply, actor, ViewKind.REFERENCE, page),
        )

    @command(
        "討伐",
        "defeat",
        "ボスの討伐を登録します",
        "Report that a boss was defeated",
        boss=BOSS,
        defeat_time=Option("討伐時刻", f"省略すると今。{TIME}", f"Now if omitted. {TIME_EN}"),
    )
    async def defeat(interaction: Interaction, boss: str, defeat_time: str | None = None) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            time = DefeatTime(received_at, manual=False)
            if defeat_time is not None:
                instant = parse_jst(defeat_time, received_at, TimePurpose.DEFEAT)
                time = DefeatTime(instant, manual=True)
            if target := await flows.resolve(reply, actor, boss):
                await flows.act(interaction, reply, actor, ReportDefeat(target.id, time))

        await flows.guard(interaction, work)

    @command(
        "時刻修正",
        "correct",
        "次の出現予定時刻を修正します",
        "Correct the next expected appearance time",
        boss=BOSS,
        appearance_time=APPEARANCE,
    )
    async def correct(interaction: Interaction, boss: str, appearance_time: str) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            instant = parse_jst(appearance_time, received_at, TimePurpose.APPEARANCE)
            if target := await flows.resolve(reply, actor, boss):
                await flows.act(interaction, reply, actor, CorrectEstimate(target.id, instant))

        await flows.guard(interaction, work)

    async def on_boss(
        interaction: Interaction, boss: str, action: type[ReportNonAppearance] | type[DeleteBoss]
    ) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            if target := await flows.resolve(reply, actor, boss):
                request: Action = action(target.id)
                await flows.act(interaction, reply, actor, request)

        await flows.guard(interaction, work, admin=action is DeleteBoss)

    @command(
        "未出現",
        "missed",
        "予定時刻に出現しなかったことを報告します",
        "Report that a boss did NOT appear; pauses its timer and alerts",
        boss=BOSS,
    )
    async def not_appeared(interaction: Interaction, boss: str) -> None:
        await on_boss(interaction, boss, ReportNonAppearance)

    @command(
        "登録",
        "add",
        "ボスを登録します",
        "Add a boss",
        admin=True,
        name=Option("名前", "ボスの名前", "Name of the boss"),
        respawn_hours=Option("リスポーン時間", HOURS, HOURS_EN),
        appearance_time=APPEARANCE,
        defeat_delay_seconds=Option("討伐待機秒数", DELAY, DELAY_EN),
        initial_delay_hours=Option(
            "初回出現時間", f"{INITIAL}。省略すると未設定", f"{INITIAL_EN}. Unknown if omitted"
        ),
        maintenance_included=Option(
            "リセット対象", f"{INCLUDED}（省略すると対象）", f"{INCLUDED_EN} (default: yes)"
        ),
        appearance_probability_percent=Option(
            "通常出現確率",
            f"{PROBABILITY}。省略すると未設定",
            f"{PROBABILITY_EN}. Unknown if omitted",
        ),
    )
    async def add(
        interaction: Interaction,
        name: str,
        respawn_hours: str,
        appearance_time: str,
        defeat_delay_seconds: int | None = None,
        initial_delay_hours: str | None = None,
        maintenance_included: bool = True,
        appearance_probability_percent: int | None = None,
    ) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            respawn = parse_respawn_hours(respawn_hours)
            instant = parse_jst(appearance_time, received_at, TimePurpose.APPEARANCE)
            boss = await flows.tracker.register(
                actor,
                name,
                respawn,
                instant,
                defeat_delay_seconds,
                initial_delay=initial_hours(initial_delay_hours),
                included=maintenance_included,
                probability=appearance_probability_percent,
            )
            await flows.announce(interaction, reply, texts.registered(boss, instant, actor.user_id))

        await flows.guard(interaction, work, admin=True)

    @command(
        "編集",
        "edit",
        "ボスの設定を変更します",
        "Change the settings of a boss",
        admin=True,
        boss=BOSS,
        name=Option("名前", "新しい名前", "New name"),
        respawn_hours=Option(
            "リスポーン時間",
            f"{HOURS}。次の計算から適用",
            f"{HOURS_EN}. Applies from the next calculation",
        ),
        defeat_delay_seconds=Option(
            "討伐待機秒数",
            f"{DELAY}。次の出現回から適用",
            f"{DELAY_EN}. Applies from the next cycle",
        ),
        reset_delay=Option(
            "デフォルトに戻す",
            "討伐待機秒数を全体の設定に戻す",
            "Return the delay to the general setting",
        ),
        initial_delay_hours=Option(
            "初回出現時間",
            f"{INITIAL}。次のリセットから適用",
            f"{INITIAL_EN}. Applies from the next reset",
        ),
        clear_initial_delay=Option(
            "初回時間を未設定に",
            "初回出現時間を未設定に戻す",
            "Make the first-appearance hours unknown again",
        ),
        maintenance_included=Option(
            "リセット対象",
            f"{INCLUDED}。次のリセットから適用",
            f"{INCLUDED_EN}. From the next reset",
        ),
        appearance_probability_percent=Option("通常出現確率", PROBABILITY, PROBABILITY_EN),
        clear_appearance_probability=Option(
            "出現確率を未設定に",
            "通常出現確率を未設定に戻す",
            "Make the ordinary probability unknown again",
        ),
    )
    async def edit(
        interaction: Interaction,
        boss: str,
        name: str | None = None,
        respawn_hours: str | None = None,
        defeat_delay_seconds: int | None = None,
        reset_delay: bool = False,
        initial_delay_hours: str | None = None,
        clear_initial_delay: bool = False,
        maintenance_included: bool | None = None,
        appearance_probability_percent: int | None = None,
        clear_appearance_probability: bool = False,
    ) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            respawn = None if respawn_hours is None else parse_respawn_hours(respawn_hours)
            initial = initial_hours(initial_delay_hours)
            target = await flows.resolve(reply, actor, boss)
            if target is None:
                return
            before, after = await flows.tracker.edit(
                actor,
                target.id,
                name=name,
                respawn=respawn,
                delay=defeat_delay_seconds,
                reset_delay=reset_delay,
                initial_delay=initial,
                clear_initial_delay=clear_initial_delay,
                included=maintenance_included,
                probability=appearance_probability_percent,
                clear_probability=clear_appearance_probability,
            )
            if before == after:
                await reply.private(texts.UNCHANGED)
            else:
                await flows.announce(interaction, reply, texts.edited(before, after, actor.user_id))

        await flows.guard(interaction, work, admin=True)

    @command(
        "削除",
        "remove",
        "ボスを一覧から削除します",
        "Remove a boss from the list",
        admin=True,
        boss=BOSS,
    )
    async def remove(interaction: Interaction, boss: str) -> None:
        await on_boss(interaction, boss, DeleteBoss)

    @command(
        "通知先",
        "channel",
        "通知するチャンネルを設定します",
        "Choose the channel for alerts",
        admin=True,
        channel=Option(
            "チャンネル", "5分前の通知を送るチャンネル", "Where the five-minute alerts are sent"
        ),
    )
    async def notification_channel(interaction: Interaction, channel: discord.TextChannel) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            if missing := flows.gateway.missing_permissions(channel, NOTIFICATION_PERMISSIONS):
                await reply.private(texts.missing_permissions(channel.id, missing))
                return
            await flows.tracker.set_notification_channel(actor, channel.id)
            await reply.private(texts.notification_channel_set(channel.id))

        await flows.guard(interaction, work, admin=True)

    @command(
        "通知ロール",
        "role",
        "通知でメンションするロールを設定します",
        "Choose the role that alerts mention",
        admin=True,
        role=Option("ロール", "省略するとメンションを解除します", "Omit it to mention nobody"),
    )
    async def notification_role(interaction: Interaction, role: discord.Role | None = None) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            if role is None:
                await flows.tracker.set_notification_role(actor, None)
                await reply.private(texts.ROLE_CLEARED)
                return
            if role.is_default() or role.guild.id != interaction.guild_id:
                await reply.private(texts.ROLE_INVALID)
                return
            await flows.tracker.set_notification_role(actor, role.id)
            channel_id = (await flows.tracker.settings()).notification_channel_id
            mentionable = flows.gateway.role_mentionable(role, channel_id)
            await reply.private(texts.role_set(role.id, mentionable))

        await flows.guard(interaction, work, admin=True)

    @command(
        "パネル",
        "panel",
        "ボス情報のパネルを作成・移動します",
        "Create the boss panel or move it",
        admin=True,
        channel=Option("チャンネル", "パネルを表示するチャンネル", "Where the panel is shown"),
    )
    async def panel(interaction: Interaction, channel: discord.TextChannel) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            missing = flows.gateway.missing_permissions(channel, PANEL_PERMISSIONS)
            if missing and missing != ["pin_messages"]:
                await reply.private(texts.missing_permissions(channel.id, missing))
                return
            await reply.defer()
            pinned = await flows.dashboard.relocate(actor, channel)
            await reply.private(texts.panel_created(channel.id, pinned))

        await flows.guard(interaction, work, admin=True)

    @command(
        "リセット",
        "reset",
        "メンテナンス後に出現予定をまとめて再設定します",
        "Reset the expected times after a maintenance",
        admin=True,
        maintenance_end=Option(
            "メンテ終了日時",
            "実際に終了した日時 2026-12-23 1500・2026-12-23 15:00（日本時間・日付も必須）",
            "When it ended: 2026-12-23 1500 or 2026-12-23 15:00 (Japan time, with date)",
        ),
    )
    async def maintenance_reset(interaction: Interaction, maintenance_end: str) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            await flows.preview_reset(reply, actor, maintenance_end, received_at)

        await flows.guard(interaction, work, admin=True)

    @command(
        "ヘルプ", "help", "ノロシの使い方を表示します", "Show how to use Noroshi (in Japanese)"
    )
    async def show_help(interaction: Interaction) -> None:
        await flows.guard(interaction, lambda _, reply: reply.private(None, render.help_embed()))

"""Slash command definitions. Names and parameters are contracts of the specification."""

from __future__ import annotations

import logging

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
from noroshi.domain.intervals import parse_respawn_hours
from noroshi.domain.timeinput import DefeatTime, TimePurpose, parse_jst

log = logging.getLogger(__name__)

BOSS = "対象のボス（候補から選択）"
TIME = "21:30 または 2026-12-31 21:30（日本時間）"
DELAY = "討伐報告がないとき、討伐と仮定するまでの秒数"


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
    admin_only = app_commands.default_permissions(manage_guild=True)
    boss_names = app_commands.autocomplete

    async def suggest(interaction: Interaction, current: str) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=boss.name, value=f"{BOSS_VALUE}{boss.id}")
            for boss in await flows.suggestions(interaction, current)
        ]

    @tree.command(
        name="次のボス", description="次に出現予定のボスと残り時間を表示します", guild=guild
    )
    async def next_boss(interaction: Interaction) -> None:
        await flows.guard(interaction, lambda _, reply: flows.show_next(reply))

    @tree.command(name="一覧", description="すべてのボスの出現予定と状態を表示します", guild=guild)
    @app_commands.rename(page="ページ")
    @app_commands.describe(page="表示するページ番号")
    async def list_bosses(interaction: Interaction, page: int = 1) -> None:
        await flows.guard(interaction, lambda _, reply: flows.show_list(reply, page))

    @tree.command(name="討伐", description="ボスの討伐を登録します", guild=guild)
    @app_commands.rename(boss="ボス", at="討伐時刻")
    @app_commands.describe(boss=BOSS, at=f"省略すると今。{TIME}")
    @boss_names(boss=suggest)
    async def defeat(interaction: Interaction, boss: str, at: str | None = None) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            time = DefeatTime(received_at, manual=False)
            if at is not None:
                time = DefeatTime(parse_jst(at, received_at, TimePurpose.DEFEAT), manual=True)
            if target := await flows.resolve(reply, actor, boss):
                await flows.act(interaction, reply, actor, ReportDefeat(target.id, time))

        await flows.guard(interaction, work)

    @tree.command(name="時刻修正", description="次の出現予定時刻を修正します", guild=guild)
    @app_commands.rename(boss="ボス", expected="出現予定")
    @app_commands.describe(boss=BOSS, expected=TIME)
    @boss_names(boss=suggest)
    async def correct(interaction: Interaction, boss: str, expected: str) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            instant = parse_jst(expected, received_at, TimePurpose.APPEARANCE)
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

    @tree.command(
        name="未出現", description="予定時刻に出現しなかったことを報告します", guild=guild
    )
    @app_commands.rename(boss="ボス")
    @app_commands.describe(boss=BOSS)
    @boss_names(boss=suggest)
    async def not_appeared(interaction: Interaction, boss: str) -> None:
        await on_boss(interaction, boss, ReportNonAppearance)

    @tree.command(name="登録", description="【管理者】ボスを登録します", guild=guild)
    @app_commands.rename(
        name="名前", respawn="リスポーン時間", expected="出現予定", delay="討伐待機秒数"
    )
    @app_commands.describe(
        name="ボスの名前", respawn="時間単位（例：12、1.5）", expected=TIME, delay=DELAY
    )
    @admin_only
    async def register(
        interaction: Interaction, name: str, respawn: str, expected: str, delay: int | None = None
    ) -> None:
        received_at = flows.clock.now()

        async def work(actor: Actor, reply: Reply) -> None:
            seconds = parse_respawn_hours(respawn)
            instant = parse_jst(expected, received_at, TimePurpose.APPEARANCE)
            boss = await flows.tracker.register(actor, name, seconds, instant, delay)
            await flows.announce(interaction, reply, texts.registered(boss, instant, actor.user_id))

        await flows.guard(interaction, work, admin=True)

    @tree.command(name="編集", description="【管理者】ボスの設定を変更します", guild=guild)
    @app_commands.rename(
        boss="ボス",
        name="名前",
        respawn="リスポーン時間",
        delay="討伐待機秒数",
        reset="デフォルトに戻す",
    )
    @app_commands.describe(
        boss=BOSS,
        name="新しい名前",
        respawn="時間単位（例：12、1.5）。次の計算から適用",
        delay=f"{DELAY}。次の出現回から適用",
        reset="討伐待機秒数を全体の設定に戻す",
    )
    @boss_names(boss=suggest)
    @admin_only
    async def edit(
        interaction: Interaction,
        boss: str,
        name: str | None = None,
        respawn: str | None = None,
        delay: int | None = None,
        reset: bool = False,
    ) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            seconds = None if respawn is None else parse_respawn_hours(respawn)
            target = await flows.resolve(reply, actor, boss)
            if target is None:
                return
            before, after = await flows.tracker.edit(
                actor, target.id, name=name, respawn=seconds, delay=delay, reset_delay=reset
            )
            if before == after:
                await reply.private(texts.UNCHANGED)
            else:
                await flows.announce(interaction, reply, texts.edited(before, after, actor.user_id))

        await flows.guard(interaction, work, admin=True)

    @tree.command(name="削除", description="【管理者】ボスを一覧から削除します", guild=guild)
    @app_commands.rename(boss="ボス")
    @app_commands.describe(boss=BOSS)
    @boss_names(boss=suggest)
    @admin_only
    async def delete(interaction: Interaction, boss: str) -> None:
        await on_boss(interaction, boss, DeleteBoss)

    @tree.command(
        name="通知先", description="【管理者】通知するチャンネルを設定します", guild=guild
    )
    @app_commands.rename(channel="チャンネル")
    @app_commands.describe(channel="5分前の通知を送るチャンネル")
    @admin_only
    async def notification_channel(interaction: Interaction, channel: discord.TextChannel) -> None:
        async def work(actor: Actor, reply: Reply) -> None:
            if missing := flows.gateway.missing_permissions(channel, NOTIFICATION_PERMISSIONS):
                await reply.private(texts.missing_permissions(channel.id, missing))
                return
            await flows.tracker.set_notification_channel(actor, channel.id)
            await reply.private(texts.notification_channel_set(channel.id))

        await flows.guard(interaction, work, admin=True)

    @tree.command(
        name="通知ロール",
        description="【管理者】通知でメンションするロールを設定します",
        guild=guild,
    )
    @app_commands.rename(role="ロール")
    @app_commands.describe(role="省略するとメンションを解除します")
    @admin_only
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

    @tree.command(
        name="パネル", description="【管理者】ボス情報のパネルを作成・移動します", guild=guild
    )
    @app_commands.rename(channel="チャンネル")
    @app_commands.describe(channel="パネルを表示するチャンネル")
    @admin_only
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

    @tree.command(name="ヘルプ", description="ノロシの使い方を表示します", guild=guild)
    async def show_help(interaction: Interaction) -> None:
        await flows.guard(interaction, lambda _, reply: reply.private(None, render.help_embed()))

"""Embeds, controls and dialogs, kept within Discord's size limits."""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Iterator, Sequence
from typing import Any, Final

import discord

from noroshi.application.model import BossView, ConfirmationNeeded, Overview, ResetPreview
from noroshi.discord_adapter import texts
from noroshi.discord_adapter.ids import (
    ActionId,
    ConfirmId,
    ControlId,
    ListPageId,
    PanelControl,
    PanelId,
    PickerPageId,
    PickerSearchId,
    PickerSelectId,
    ResetConfirmId,
    ResetDialogId,
    ResetPageId,
    SearchId,
    Verb,
    encode,
)
from noroshi.domain.schedule import State
from noroshi.domain.timeinput import format_jst

COLOR: Final = 0xD9480F
OPTION_LIMIT: Final = 25
LIST_PAGE: Final = 10
# Discord allows 4096 characters in a description and 6000 in a whole embed.
PANEL_BUDGET: Final = 3500
# Most rows shown per section of the pinned list: upcoming, awaiting a report, inactive.
PANEL_ROWS: Final = (15, 5, 5)
RESET_PAGE: Final = 15
BUTTON = discord.ButtonStyle


def view_of(*items: discord.ui.Item[Any]) -> discord.ui.View:
    """A view that only carries components. It is stopped at once so that discord.py does not
    keep it in memory: interactions are routed by custom ID, which also works after a restart."""
    view = discord.ui.View(timeout=None)
    for item in items:
        view.add_item(item)
    view.stop()
    return view


def button(
    label: str,
    control: ControlId,
    style: discord.ButtonStyle = BUTTON.secondary,
    *,
    row: int | None = None,
    disabled: bool = False,
) -> discord.ui.Button[Any]:
    return discord.ui.Button(
        label=label, custom_id=encode(control), style=style, row=row, disabled=disabled
    )


def boss_select(
    bosses: Sequence[BossView], control: ControlId, placeholder: str
) -> discord.ui.Select[Any]:
    options = [
        discord.SelectOption(
            label=boss.name,
            value=str(boss.id),
            description=(
                texts.estimate(boss.expected_at, boss.probable)
                if boss.state is State.EXPECTED
                else texts.STATES[boss.state]
            ),
        )
        for boss in bosses[:OPTION_LIMIT]
    ]
    return discord.ui.Select(
        custom_id=encode(control), placeholder=placeholder, options=options, row=0
    )


def _fit(lines: Iterable[str], limit: int, budget: int) -> list[str]:
    """As many whole lines as the count and character budgets allow."""
    chosen: list[str] = []
    for line in itertools.islice(lines, limit):
        budget -= len(line) + 1
        if budget < 0:
            break
        chosen.append(line)
    return chosen


def sections(overview: Overview) -> list[list[BossView]]:
    return [overview.upcoming, overview.awaiting, overview.inactive]


def _rows(overview: Overview, bosses: Iterable[BossView]) -> Iterator[str]:
    nearest = overview.upcoming[0].id if overview.upcoming else None
    for boss in bosses:
        yield texts.row(boss, overview.now, nearest=boss.id == nearest)


def panel(overview: Overview) -> tuple[discord.Embed, discord.ui.View]:
    """The shared pinned message: the compact chronological list, bounded, with omitted counts.

    Only its footer changes when nothing else does. Every section with bosses shows at least how
    many it holds, so that nobody is hidden without a trace.
    """
    parts = [f"サーバー：{texts.safe(overview.settings.server_label)}"]
    if not overview.bosses:
        parts.append(texts.NO_BOSSES)
    elif not overview.upcoming:
        parts.append("これから出現予定のボスはありません。")
    groups = [
        (title, group) for title, group in zip(texts.SECTIONS, sections(overview), strict=True)
    ]
    # Room for every header and omitted count first, then rows in chronological order.
    reserved = sum(len(title) + len(texts.omitted(999)) + 8 for title, group in groups if group)
    budget = PANEL_BUDGET - sum(map(len, parts)) - reserved
    for (title, group), limit in zip(groups, PANEL_ROWS, strict=True):
        if not group:
            continue
        shown = _fit(_rows(overview, group), limit, budget)
        budget -= sum(len(line) + 1 for line in shown)
        if hidden := len(group) - len(shown):
            shown.append(texts.omitted(hidden))
        parts.append(f"**{title}**\n" + "\n".join(shown))

    embed = discord.Embed(title="ノロシ｜ボス出現予定", description="\n\n".join(parts), color=COLOR)
    embed.set_footer(text=f"最終更新：{format_jst(overview.now)}　※予定時刻は目安です")
    return embed, _panel_controls(overview)


def _panel_controls(overview: Overview) -> discord.ui.View:
    generation = overview.settings.dashboard_generation
    items: list[discord.ui.Item[Any]] = []
    bosses = overview.bosses
    if bosses:
        # Alphabetical while everything fits, so that options keep their place; else the nearest.
        shown = bosses[:OPTION_LIMIT]
        shown.sort(key=lambda boss: boss.normalized_name)
        hint = "ボスを選んで登録・修正"
        if len(bosses) > OPTION_LIMIT:
            hint += f"（直近{OPTION_LIMIT}体）"
        items.append(boss_select(shown, PanelId(generation, PanelControl.SELECT), hint))
    if len(bosses) > OPTION_LIMIT:
        items.append(
            button(
                "ほかのボスを探す", PanelId(generation, PanelControl.FIND), BUTTON.primary, row=1
            )
        )
    items.append(button("一覧", PanelId(generation, PanelControl.LIST), row=1))
    items.append(button("ヘルプ", PanelId(generation, PanelControl.HELP), row=1))
    # Visible to everyone, as Discord cannot hide a button per member; checked on use.
    items.append(button(texts.RESET_BUTTON, PanelId(generation, PanelControl.RESET), row=1))
    return view_of(*items)


def pages(count: int, size: int) -> int:
    return max(1, -(-count // size))


def boss_list(overview: Overview, page: int) -> tuple[discord.Embed, discord.ui.View]:
    """One page of all bosses, in the sections and order of the panel, with interval details."""
    entries = [
        (title, boss)
        for title, group in zip(texts.SECTIONS, sections(overview), strict=True)
        for boss in group
    ]
    bosses = overview.bosses
    total = pages(len(entries), LIST_PAGE)
    page = min(max(page, 1), total)
    start = (page - 1) * LIST_PAGE
    blocks: list[str] = []
    rows = dict(zip((boss.id for boss in bosses), _rows(overview, bosses), strict=True))
    previous = None
    for title, boss in entries[start : start + LIST_PAGE]:
        if title != previous:
            blocks.append(f"**{title}**")
            previous = title
        blocks.append(texts.list_line(rows[boss.id], boss))
    embed = discord.Embed(
        title="ボス一覧", description="\n".join(blocks) or texts.NO_BOSSES, color=COLOR
    )
    embed.set_footer(
        text=f"{page}/{total}ページ　全{len(bosses)}体　{format_jst(overview.now)}現在"
    )
    if total == 1:
        return embed, view_of()
    return embed, view_of(
        button("◀ 前へ", ListPageId(max(page - 1, 1)), disabled=page == 1),
        # Distinct IDs even when both buttons would lead to the same page.
        button("次へ ▶", ListPageId(page + 1), disabled=page == total),
    )


def picker(bosses: Sequence[BossView], page: int) -> tuple[str, discord.ui.View]:
    """The private, paginated selector for servers with more bosses than one menu can hold."""
    ordered = sorted(bosses, key=lambda boss: boss.normalized_name)
    total = pages(len(ordered), OPTION_LIMIT)
    page = min(max(page, 1), total)
    shown = ordered[(page - 1) * OPTION_LIMIT : page * OPTION_LIMIT]
    items: list[discord.ui.Item[Any]] = [
        button("名前で検索", PickerSearchId(), BUTTON.primary, row=1),
        button("◀ 前へ", PickerPageId(max(page - 1, 1)), row=1, disabled=page == 1),
        button("次へ ▶", PickerPageId(page + 1), row=1, disabled=page == total),
    ]
    if shown:
        items.insert(0, boss_select(shown, PickerSelectId(), "ボスを選択"))
    return f"ボスを選んでください（名前順 {page}/{total}ページ）。", view_of(*items)


def search_results(bosses: Sequence[BossView]) -> tuple[str, discord.ui.View]:
    again = button("もう一度検索", PickerSearchId(), BUTTON.primary, row=1)
    back = button("全体から選ぶ", PickerPageId(1), row=1)
    if not bosses:
        return "一致するボスが見つかりませんでした。", view_of(again, back)
    text = f"{len(bosses)}体が見つかりました。"
    if len(bosses) > OPTION_LIMIT:
        text += f"{OPTION_LIMIT}体だけ表示しています。名前を詳しく入力すると絞り込めます。"
    return text, view_of(boss_select(bosses, PickerSelectId(), "ボスを選択"), again, back)


def boss_card(boss: BossView, now: int, user_id: int) -> tuple[discord.Embed, discord.ui.View]:
    embed = discord.Embed(
        title=texts.safe(boss.name), description=texts.card(boss, now), color=COLOR
    )

    def control(verb: Verb) -> ActionId:
        return ActionId(verb, user_id, boss.binding)

    not_appeared = ActionId(Verb.NOT_APPEARED, user_id, boss.non_appearance_binding(now))
    return embed, view_of(
        button("今、討伐した", control(Verb.DEFEAT_NOW), BUTTON.success, row=0),
        button("討伐時刻を入力", control(Verb.DEFEAT_AT), BUTTON.primary, row=0),
        button("出現予定を修正", control(Verb.CORRECT), row=1),
        # Without an estimate there is no occurrence that could have failed to appear.
        button("出現しなかった", not_appeared, BUTTON.danger, row=1, disabled=boss.unresolved),
    )


def reset_preview(preview: ResetPreview, page: int = 1) -> tuple[discord.Embed, discord.ui.View]:
    """An administrator's personal preview, paginated, with confirm and cancel."""
    entries = [] if preview.already_applied else preview.entries
    total = pages(len(entries), RESET_PAGE) if preview.token else 1
    page = min(max(page, 1), total)
    shown = entries[(page - 1) * RESET_PAGE : page * RESET_PAGE]
    description = texts.reset_preview(preview, shown, page, total)
    if hidden := len(entries) - len(shown) if total == 1 else 0:
        description += f"\n{texts.omitted(hidden)}"
    if preview.refreshed:
        description = f"{texts.RESET_REFRESHED}\n\n{description}"
    embed = discord.Embed(title=texts.RESET_TITLE, description=description, color=COLOR)
    if not preview.token:
        return embed, view_of()
    items: list[discord.ui.Item[Any]] = [
        button(texts.CONFIRM_BUTTON, ResetConfirmId(preview.token, True), BUTTON.danger, row=0),
        button(texts.CANCEL_BUTTON, ResetConfirmId(preview.token, False), row=0),
    ]
    if total > 1:
        items.append(
            button(
                "◀ 前へ", ResetPageId(preview.token, max(page - 1, 1)), row=1, disabled=page == 1
            )
        )
        items.append(
            button("次へ ▶", ResetPageId(preview.token, page + 1), row=1, disabled=page == total)
        )
    return embed, view_of(*items)


def confirmation(needed: ConfirmationNeeded) -> tuple[discord.Embed, discord.ui.View]:
    embed = discord.Embed(
        title="確認してください", description=texts.confirmation(needed), color=COLOR
    )
    return embed, view_of(
        button(texts.CONFIRM_BUTTON, ConfirmId(needed.token, True), BUTTON.danger),
        button(texts.CANCEL_BUTTON, ConfirmId(needed.token, False)),
    )


def help_embed() -> discord.Embed:
    embed = discord.Embed(title="ノロシの使い方", color=COLOR)
    for name, value in texts.HELP:
        embed.add_field(name=name, value=value, inline=False)
    return embed


INPUT_ID: Final = "value"


def _dialog(title: str, control: ControlId, field: discord.ui.TextInput[Any]) -> discord.ui.Modal:
    modal = discord.ui.Modal(title=title, custom_id=encode(control), timeout=None)
    modal.add_item(field)
    modal.stop()  # routed by custom ID, like every other control
    return modal


def time_dialog(control: ActionId) -> discord.ui.Modal:
    defeat = control.verb is Verb.DEFEAT_AT
    return _dialog(
        "討伐時刻を入力" if defeat else "出現予定を修正",
        control,
        discord.ui.TextInput(
            label="討伐時刻（日本時間）" if defeat else "次の出現予定（日本時間）",
            placeholder="21:30 または 2026-12-31 21:30",
            custom_id=INPUT_ID,
            max_length=40,
        ),
    )


def search_reply(
    found: Sequence[BossView], token: str, requester_id: int, now: int
) -> tuple[str, discord.ui.View]:
    """The temporary public reply to a name typed in the panel channel."""
    seconds = 120
    if len(found) == 1:
        return texts.search_found(found[0], requester_id, now, seconds), view_of(
            button(texts.SEARCH_OPEN, SearchId(token, False), BUTTON.primary)
        )
    if len(found) <= OPTION_LIMIT:
        menu = boss_select(found, SearchId(token, True), "ボスを選択")
        return texts.search_choices(len(found), requester_id, seconds), view_of(menu)
    return texts.search_too_many(len(found), requester_id), view_of()


def reset_dialog() -> discord.ui.Modal:
    return _dialog(
        texts.RESET_BUTTON,
        ResetDialogId(),
        discord.ui.TextInput(
            label="メンテナンス終了日時（日本時間・日付も必須）",
            placeholder="2026-12-23 15:00",
            custom_id=INPUT_ID,
            max_length=40,
        ),
    )


def search_dialog() -> discord.ui.Modal:
    return _dialog(
        "ボスを検索",
        PickerSearchId(),
        discord.ui.TextInput(label="名前の一部", custom_id=INPUT_ID, max_length=80),
    )

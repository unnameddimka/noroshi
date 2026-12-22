"""Layouts, embeds, controls and dialogs, kept within Discord's size limits.

The shared panel and the private schedule and reference pages are Components V2 layouts: every
boss is a section with its own button. Cards, confirmations and previews are embeds.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final

import discord

from noroshi.application.model import BossView, ConfirmationNeeded, Overview, ResetPreview
from noroshi.discord_adapter import texts
from noroshi.discord_adapter.ids import (
    ActionId,
    ConfirmId,
    ControlId,
    PageId,
    PageRowId,
    PanelControl,
    PanelId,
    PanelRowId,
    PickerPageId,
    PickerSearchId,
    PickerSelectId,
    ResetConfirmId,
    ResetDialogId,
    ResetPageId,
    SearchId,
    UpcomingRowId,
    Verb,
    decode,
    encode,
)
from noroshi.discord_adapter.pages import Snapshot, ViewKind
from noroshi.discord_adapter.upcoming import UpcomingRows
from noroshi.domain.limits import NEXT_WINDOW_SECONDS
from noroshi.domain.ordering import within
from noroshi.domain.schedule import State

COLOR: Final = 0xD9480F
OPTION_LIMIT: Final = 25
# Discord's limits for one layout: components, counting nested ones, and characters of text.
MAX_COMPONENTS: Final = 40
MAX_TEXT: Final = 4000
# A row is a section, its text and its button.
ROW_COMPONENTS: Final = 3
PAGE_ROWS: Final = 10
# Rows of the pinned panel kept for bosses that await a report, when there are such bosses.
AWAITING_ROWS: Final = 2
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
    bosses: Sequence[BossView], control: ControlId, placeholder: str, *, row: int | None = 0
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
        custom_id=encode(control), placeholder=placeholder, options=options, row=row
    )


@dataclass(frozen=True, slots=True)
class _Row:
    """A boss on a page: the heading it belongs under, its text and its button."""

    heading: str | None
    text: str
    control: ControlId


def layout_of(*items: discord.ui.Item[Any]) -> discord.ui.LayoutView:
    """Like `view_of`, for a Components V2 message."""
    view = discord.ui.LayoutView(timeout=None)
    for item in items:
        view.add_item(item)
    view.stop()
    return view


def notice(text: str) -> discord.ui.LayoutView:
    return layout_of(discord.ui.TextDisplay(text))


def _sections(rows: Iterable[_Row]) -> list[discord.ui.Item[Any]]:
    """One section per row. A heading is part of the first row below it, which saves components
    for rows and keeps the two together."""
    items: list[discord.ui.Item[Any]] = []
    previous = None
    for row in rows:
        text = row.text
        if row.heading is not None and row.heading != previous:
            text = f"### {row.heading}\n{text}"
        previous = row.heading
        items.append(
            discord.ui.Section(
                discord.ui.TextDisplay[Any](text), accessory=button(texts.ROW_BUTTON, row.control)
            )
        )
    return items


def groups(overview: Overview) -> list[tuple[str, list[BossView]]]:
    """Every boss once, in the order of the schedule."""
    return [
        (texts.UPCOMING, overview.upcoming),
        (texts.AWAITING, overview.awaiting),
        (texts.SUSPENDED, [boss for boss in overview.inactive if not boss.unresolved]),
        (texts.UNRESOLVED, [boss for boss in overview.inactive if boss.unresolved]),
    ]


def _heading(group: str, boss: BossView) -> str:
    """Future bosses are grouped by date, the others by what is wrong with their estimate."""
    if group == texts.UPCOMING and boss.expected_at is not None:
        return texts.day(boss.expected_at)
    return group


def _quotas(counts: Sequence[int], slots: int) -> list[int]:
    """Rows per group on the panel: first a few that await a report, then the next bosses, then
    whatever still fits."""
    upcoming, awaiting, suspended, unresolved = counts
    reserved = min(awaiting, AWAITING_ROWS, slots)
    shown = min(upcoming, slots - reserved)
    result = [shown]
    slots -= shown
    for count in (awaiting, suspended, unresolved):
        result.append(min(count, slots))
        slots -= result[-1]
    return result


def panel(overview: Overview, *, updated: bool = True) -> discord.ui.LayoutView:
    """The shared pinned message: a compact chronological schedule with a button per boss.

    What does not fit is counted per group and remains reachable through the private schedule.
    Without `updated` the update time is left out, to compare what is shown.
    """
    generation = overview.settings.dashboard_generation
    controls = _panel_controls(overview)
    used = 2 + sum(1 + len(row.children) for row in controls)  # with the header and the footer
    slots = (MAX_COMPONENTS - used) // ROW_COMPONENTS
    found = groups(overview)
    nearest = overview.upcoming[0].id if overview.upcoming else None
    while True:
        rows: list[_Row] = []
        hidden: list[tuple[str, int]] = []
        probable = False
        quotas = _quotas([len(group) for _, group in found], slots)
        for (title, group), quota in zip(found, quotas, strict=True):
            for boss in group[:quota]:
                probable = probable or boss.probable
                rows.append(
                    _Row(
                        _heading(title, boss),
                        texts.schedule_row(boss, nearest=boss.id == nearest),
                        PanelRowId(generation, boss.id),
                    )
                )
            if len(group) > quota:
                hidden.append((title, len(group) - quota))
        header = texts.panel_header(
            overview.settings.server_label, overview.now if updated else None
        )
        if overview.warnings_failing:
            header += f"\n{texts.WARNINGS_FAILING}"
        if overview.bosses and not overview.upcoming:
            header += f"\n{texts.NONE_UPCOMING}"
        footer = [texts.omitted(hidden)] if hidden else []
        if probable:
            footer.append(texts.LEGEND)
        footer.append(texts.PANEL_HINT if overview.bosses else texts.NO_BOSSES)
        view = layout_of(
            discord.ui.TextDisplay(header),
            *_sections(rows),
            discord.ui.TextDisplay("\n".join(footer)),
            *controls,
        )
        if view.content_length() <= MAX_TEXT or not slots:
            return view
        slots -= 1


def _panel_controls(overview: Overview) -> list[discord.ui.ActionRow[Any]]:
    generation = overview.settings.dashboard_generation

    def control(label: str, name: PanelControl) -> discord.ui.Button[Any]:
        return button(label, PanelId(generation, name))

    rows: list[discord.ui.ActionRow[Any]] = []
    bosses = overview.bosses
    if bosses:
        # Alphabetical while everything fits, so that options keep their place; else the nearest.
        shown = bosses[:OPTION_LIMIT]
        shown.sort(key=lambda boss: boss.normalized_name)
        hint = "ボスを選んで登録・修正"
        if len(bosses) > OPTION_LIMIT:
            hint += f"（直近{OPTION_LIMIT}体）"
        menu = boss_select(shown, PanelId(generation, PanelControl.SELECT), hint, row=None)
        rows.append(discord.ui.ActionRow(menu))
    items = [
        control(texts.ALL_BUTTON, PanelControl.SCHEDULE),
        control(texts.LIST_BUTTON, PanelControl.LIST),
        control(texts.HELP_BUTTON, PanelControl.HELP),
        # Visible to everyone, as Discord cannot hide a button per member; checked on use.
        control(texts.RESET_BUTTON, PanelControl.RESET),
    ]
    if len(bosses) > OPTION_LIMIT:
        items.insert(0, control(texts.FIND_BUTTON, PanelControl.FIND))
    rows.append(discord.ui.ActionRow(*items))
    return rows


def pages(count: int, size: int) -> int:
    return max(1, -(-count // size))


def page(snapshot: Snapshot, number: int, upcoming: UpcomingRows) -> discord.ui.LayoutView:
    """One page of a private view, always computed from the state it was opened with."""

    def control(boss: BossView) -> ControlId:
        if snapshot.kind is ViewKind.NEXT:  # outlives the snapshot
            return upcoming.seal(snapshot.user_id, boss)
        return PageRowId(snapshot.token, boss.id)

    overview, now = snapshot.overview, snapshot.overview.now
    entries: list[tuple[str | None, BossView, str]] = []
    extra = ""
    match snapshot.kind:
        case ViewKind.NEXT:
            header = texts.next_header(now, now + NEXT_WINDOW_SECONDS)
            inside, later = within(overview.upcoming, now, NEXT_WINDOW_SECONDS)
            entries = [
                (
                    _heading(texts.UPCOMING, boss),
                    boss,
                    texts.schedule_row(boss, nearest=boss is inside[0]),
                )
                for boss in inside
            ]
            if not inside:
                extra = texts.none_in_window(len(overview.bosses), len(overview.unresolved))
                entries = [(texts.LATER, boss, texts.dated_row(boss)) for boss in later[:1]]
        case ViewKind.SCHEDULE:
            header = texts.page_header(texts.SCHEDULE_TITLE, now)
            found = groups(overview)
            extra = texts.group_counts([(title, len(group)) for title, group in found])
            nearest = overview.upcoming[0] if overview.upcoming else None
            entries = [
                (_heading(title, boss), boss, texts.schedule_row(boss, nearest=boss is nearest))
                for title, group in found
                for boss in group
            ]
        case ViewKind.REFERENCE:
            header = texts.page_header(texts.REFERENCE_TITLE, now)
            ordered = sorted(overview.bosses, key=lambda boss: (boss.normalized_name, boss.id))
            entries = [(None, boss, texts.reference_row(boss)) for boss in ordered]
    if not overview.bosses:
        extra = texts.NO_BOSSES
    total = pages(len(entries), PAGE_ROWS)
    number = min(max(number, 1), total)
    shown = entries[(number - 1) * PAGE_ROWS : number * PAGE_ROWS]
    items: list[discord.ui.Item[Any]] = [
        discord.ui.TextDisplay(f"{header}\n{extra}" if extra else header),
        *_sections(_Row(heading, text, control(boss)) for heading, boss, text in shown),
    ]
    footer = [texts.LEGEND] if any(boss.probable for _, boss, _ in shown) else []
    if total > 1:
        footer.append(texts.page_footer(number, total, len(entries)))
    if footer:
        items.append(discord.ui.TextDisplay("　".join(footer)))
    if total > 1:
        items.append(
            discord.ui.ActionRow(
                button("◀ 前へ", PageId(snapshot.token, max(number - 1, 1)), disabled=number == 1),
                # Distinct IDs even when both buttons would lead to the same page.
                button("次へ ▶", PageId(snapshot.token, number + 1), disabled=number == total),
            )
        )
    return layout_of(*items)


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
    return (
        f"ボスを選んでください（名前順 {page}/{total}ページ）。{texts.PICKER_HINT}",
        view_of(*items),
    )


def search_results(bosses: Sequence[BossView]) -> tuple[str, discord.ui.View]:
    again = button("もう一度検索", PickerSearchId(), BUTTON.primary, row=1)
    back = button("全体から選ぶ", PickerPageId(1), row=1)
    if not bosses:
        return "一致するボスが見つかりませんでした。", view_of(again, back)
    text = f"{len(bosses)}体が見つかりました。"
    if len(bosses) > OPTION_LIMIT:
        text += f"{OPTION_LIMIT}体だけ表示しています。名前を詳しく入力すると絞り込めます。"
    return text, view_of(boss_select(bosses, PickerSelectId(), "ボスを選択"), again, back)


def shows_upcoming_rows(message: discord.Message | None) -> bool:
    """Whether the message is an upcoming-boss list with buttons that still lead somewhere."""
    return message is not None and any(
        isinstance(item, discord.SectionComponent)
        and isinstance(item.accessory, discord.Button)
        and isinstance(decode(item.accessory.custom_id or ""), UpcomingRowId)
        for item in message.components
    )


def boss_state(boss: BossView, now: int) -> discord.Embed:
    """The card without anything to press."""
    return discord.Embed(
        title=texts.safe(boss.name), description=texts.card(boss, now), color=COLOR
    )


def boss_card(
    boss: BossView, now: int, user_id: int, occurrence_id: int | None = None
) -> tuple[discord.Embed, discord.ui.View]:
    """`occurrence_id` keeps every action with that occurrence. Without it they concern the
    current state, and a non-appearance report the occurrence that has elapsed."""
    binding = boss.binding
    not_appeared = boss.non_appearance_binding(now)
    if occurrence_id is not None:
        instant = boss.instant_of(occurrence_id)
        binding = not_appeared = replace(binding, occurrence_id=occurrence_id, expected_at=instant)

    def control(verb: Verb) -> ActionId:
        return ActionId(verb, user_id, binding)

    return boss_state(boss, now), view_of(
        button("今、討伐した", control(Verb.DEFEAT_NOW), BUTTON.success, row=0),
        button("討伐時刻を入力", control(Verb.DEFEAT_AT), BUTTON.primary, row=0),
        button("出現予定を修正", control(Verb.CORRECT), row=1),
        # Without an estimate there is no occurrence that could have failed to appear.
        button(
            "出現しなかった",
            ActionId(Verb.NOT_APPEARED, user_id, not_appeared),
            BUTTON.danger,
            row=1,
            disabled=boss.unresolved,
        ),
    )


def reset_preview(preview: ResetPreview, page: int = 1) -> tuple[discord.Embed, discord.ui.View]:
    """An administrator's personal preview, paginated, with confirm and cancel."""
    entries = [] if preview.already_applied else preview.entries
    total = pages(len(entries), RESET_PAGE) if preview.token else 1
    page = min(max(page, 1), total)
    shown = entries[(page - 1) * RESET_PAGE : page * RESET_PAGE]
    description = texts.reset_preview(preview, shown, page, total)
    if hidden := len(entries) - len(shown) if total == 1 else 0:
        description += f"\n{texts.reset_omitted(hidden)}"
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
            placeholder="2130・21:30・2026-12-31 2130・2026-12-31 21:30",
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
            placeholder="2026-12-23 1500 または 2026-12-23 15:00",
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

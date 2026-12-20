"""What happens when someone runs a command, presses a button or submits a dialog."""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

import discord

from noroshi.application.errors import (
    BossGoneError,
    ConfirmationGoneError,
    DashboardChangedError,
    DuplicateRequestError,
    NotAllowedError,
    PanelGoneError,
    StaleActionError,
)
from noroshi.application.model import (
    Action,
    Actor,
    Binding,
    BossView,
    Committed,
    ConfirmationNeeded,
    CorrectEstimate,
    DeleteBoss,
    Duplicate,
    Outcome,
    ReportDefeat,
    ReportNonAppearance,
    ResetApplied,
    Unchanged,
)
from noroshi.application.ports import Clock
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.dashboard import Dashboard
from noroshi.discord_adapter.gateway import NETWORK_ERRORS, DiscordGateway, classify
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
)
from noroshi.discord_adapter.pages import PageGoneError, Snapshots, ViewKind
from noroshi.discord_adapter.upcoming import UpcomingRows
from noroshi.domain.errors import DomainError
from noroshi.domain.names import normalize_name, rank_matches
from noroshi.domain.timeinput import DefeatTime, TimePurpose, parse_jst, parse_maintenance_end

if TYPE_CHECKING:
    from noroshi.discord_adapter.search import DirectSearch

log = logging.getLogger(__name__)

Interaction = discord.Interaction[discord.Client]

# Discord drops an interaction that is not acknowledged within three seconds.
DEFER_AFTER_SECONDS = 1.5
# A panel that is being moved waits for feedback that is being posted, but not forever.
POST_TIMEOUT_SECONDS = 30.0
BOSS_VALUE = "id:"
_MENTIONS = discord.AllowedMentions.none()


class Reply:
    """Answers one interaction exactly once, however long the work behind it takes.

    A private answer replaces the private message an interaction came from; otherwise it is a new
    message that only its user can see. Discord cannot turn a Components V2 page back into an
    ordinary message, so only another page replaces a page (`turns_page`), and a boss opened from
    a page appears below it.
    """

    def __init__(self, interaction: Interaction, *, turns_page: bool = False) -> None:
        self._interaction = interaction
        message = interaction.message
        private = message is not None and message.flags.ephemeral
        is_page = message is not None and message.flags.components_v2
        self._turns_page = private and is_page and turns_page
        self._replaces = private and (self._turns_page or not is_page)
        self._used = False

    async def defer(self) -> None:
        if not self._interaction.response.is_done():
            if self._replaces:
                await self._interaction.response.defer()
            else:
                await self._interaction.response.defer(ephemeral=True, thinking=True)

    async def private(
        self,
        content: str | None = None,
        embed: discord.Embed | None = None,
        view: discord.ui.View | None = None,
    ) -> None:
        if self._turns_page:
            await self.page(render.notice(content or ""))
            return
        self._used = True
        response = self._interaction.response
        embeds = [embed] if embed else []
        if response.is_done():
            await self._interaction.edit_original_response(
                content=content, embeds=embeds, view=view, allowed_mentions=_MENTIONS
            )
        elif self._replaces:
            await response.edit_message(
                content=content, embeds=embeds, view=view, allowed_mentions=_MENTIONS
            )
        else:
            await response.send_message(
                content,
                embeds=embeds,
                view=view or discord.utils.MISSING,
                ephemeral=True,
                allowed_mentions=_MENTIONS,
            )

    async def beside(self, content: str) -> None:
        """A private message of its own: the page it came from stays as it is."""
        self._used = True
        if self._interaction.response.is_done():
            await self._interaction.followup.send(
                content, ephemeral=True, allowed_mentions=_MENTIONS
            )
        else:
            await self._interaction.response.send_message(
                content, ephemeral=True, allowed_mentions=_MENTIONS
            )

    async def page(self, view: discord.ui.LayoutView) -> None:
        """Show a Components V2 page. It carries no content or embeds of its own."""
        self._used = True
        response = self._interaction.response
        if response.is_done():
            await self._interaction.edit_original_response(view=view, allowed_mentions=_MENTIONS)
        elif self._turns_page:
            await response.edit_message(view=view, allowed_mentions=_MENTIONS)
        else:
            await response.send_message(view=view, ephemeral=True, allowed_mentions=_MENTIONS)

    async def public(self, content: str) -> int | None:
        """Tell the channel about a committed change and return the message ID."""
        if not self._replaces and not self._interaction.response.is_done():
            self._used = True
            sent = await self._interaction.response.send_message(
                content, allowed_mentions=_MENTIONS
            )
            return sent.message_id
        if not self._used:
            await self.private(texts.DONE)
        message = await self._interaction.followup.send(
            content, ephemeral=False, wait=True, allowed_mentions=_MENTIONS
        )
        return message.id


class Flows:
    def __init__(
        self,
        tracker: Tracker,
        dashboard: Dashboard,
        gateway: DiscordGateway,
        clock: Clock,
        *,
        upcoming: UpcomingRows,
        panel_feedback_seconds: int,
        on_change: Callable[[], None],
    ) -> None:
        self.tracker = tracker
        self.dashboard = dashboard
        self.gateway = gateway
        self.clock = clock
        self._upcoming = upcoming
        self._panel_feedback_seconds = panel_feedback_seconds
        self._on_change = on_change
        # Set by the client when direct search is configured.
        self.search: DirectSearch | None = None
        self._snapshots = Snapshots(clock)

    @staticmethod
    def actor(interaction: Interaction) -> Actor:
        """Identity and permissions as Discord sent them with this very interaction."""
        granted = interaction.permissions
        return Actor(
            user_id=interaction.user.id,
            guild_id=interaction.guild_id,
            is_admin=granted.administrator or granted.manage_guild,
            interaction_id=interaction.id,
        )

    async def guard(
        self,
        interaction: Interaction,
        work: Callable[[Actor, Reply], Awaitable[None]],
        *,
        admin: bool = False,
        turns_page: bool = False,
    ) -> None:
        """Authorize, run the work, defer if it is slow, and explain every refusal."""
        actor, reply = self.actor(interaction), Reply(interaction, turns_page=turns_page)

        async def run() -> None:
            self.tracker.authorize(actor)
            if admin and not actor.is_admin:
                await reply.private(texts.ADMIN_ONLY)
                return
            await work(actor, reply)

        task = asyncio.ensure_future(run())
        try:
            done, _ = await asyncio.wait({task}, timeout=DEFER_AFTER_SECONDS)
            if not done:
                try:
                    await reply.defer()
                except (discord.DiscordException, *NETWORK_ERRORS) as error:
                    # The work goes on: what it commits still reaches the panel.
                    log.warning(
                        "interaction could not be deferred",
                        extra={"error": classify(error).category},
                    )
            await task
        except Exception as error:
            await self._explain(interaction, reply, actor, error)
        finally:
            # Only on shutdown: a started database write still runs to completion.
            if not task.done():
                task.cancel()

    async def _explain(
        self, interaction: Interaction, reply: Reply, actor: Actor, error: Exception
    ) -> None:
        try:
            match error:
                case DomainError():
                    await reply.private(f"⚠️ {texts.INVALID[error.code]}")
                case NotAllowedError():
                    await reply.private(texts.NOT_ALLOWED)
                case BossGoneError():
                    await reply.private(texts.BOSS_GONE)
                case StaleActionError():
                    await self.show_boss(reply, actor, error.boss, f"⚠️ {texts.STALE}")
                case PageGoneError():
                    await reply.private(texts.PAGE_GONE)
                case ConfirmationGoneError():
                    await reply.private(texts.CONFIRMATION_GONE)
                case DuplicateRequestError():
                    await reply.private(texts.DUPLICATE)
                case DashboardChangedError():
                    await reply.private(texts.DASHBOARD_CHANGED)
                case PanelGoneError():
                    await reply.private(texts.PANEL_GONE)
                case _:
                    log.error(
                        "interaction failed",
                        exc_info=error,
                        extra={"interaction_type": interaction.type.name},
                    )
                    await reply.private(texts.FAILED)
        except (discord.DiscordException, *NETWORK_ERRORS) as failure:
            log.warning(
                "interaction could not be answered", extra={"error": classify(failure).category}
            )

    # Choosing a boss

    async def suggestions(self, interaction: Interaction, current: str) -> list[BossView]:
        actor = self.actor(interaction)
        try:
            return (await self.tracker.search(actor, current))[: render.OPTION_LIMIT]
        except NotAllowedError:
            return []

    async def resolve(self, reply: Reply, actor: Actor, value: str) -> BossView | None:
        """A boss chosen from the suggestions, or typed exactly. Anything else is not guessed."""
        identifier = value.removeprefix(BOSS_VALUE)
        if value.startswith(BOSS_VALUE) and identifier.isascii() and identifier.isdigit():
            if len(identifier) > 18:
                raise BossGoneError
            return await self.tracker.boss(actor, int(identifier))
        matches = await self.tracker.search(actor, value)
        if matches and matches[0].normalized_name == normalize_name(value):
            return matches[0]
        names = [boss.name for boss in matches[:5]] if value.strip() else []
        await reply.private(texts.choose_from(names, len(matches) > len(names)))
        return None

    # Showing information

    async def show_boss(
        self, reply: Reply, actor: Actor, boss: BossView, note: str | None = None
    ) -> None:
        embed, view = render.boss_card(boss, self.clock.now(), actor.user_id)
        await reply.private(note, embed, view)

    async def _show_occurrence(
        self,
        reply: Reply,
        actor: Actor,
        boss: BossView,
        occurrence_id: int,
        note: str | None = None,
    ) -> None:
        """The card for one occurrence, which stays the target although the estimate may have
        moved on."""
        notes = [note] if note else []
        if occurrence_id == boss.basis_cycle_id and boss.basis_expected_at is not None:
            notes.append(texts.earlier_occurrence(boss.basis_expected_at))
        now = self.clock.now()
        embed, view = render.boss_card(boss, now, actor.user_id, occurrence_id)
        await reply.private("\n".join(notes) or None, embed, view)

    async def _on_upcoming_row(self, reply: Reply, actor: Actor, control: UpcomingRowId) -> None:
        row = self._upcoming.open(control)
        if row is None:
            await reply.private(texts.PAGE_GONE)
            return
        if row.user_id != actor.user_id:
            await reply.private(texts.NOT_YOURS)
            return
        try:
            boss = await self.tracker.shown_occurrence(actor, row.binding)
        except StaleActionError as error:
            embed = render.boss_state(error.boss, self.clock.now())
            await reply.private(f"⚠️ {texts.ROW_GONE}", embed)
            return
        await self._show_occurrence(reply, actor, boss, row.binding.occurrence_id)

    async def show_page(self, reply: Reply, actor: Actor, kind: ViewKind, page: int = 1) -> None:
        """Open a private schedule or reference on the state of this moment."""
        snapshot = self._snapshots.open(actor, kind, await self.tracker.overview())
        await reply.page(render.page(snapshot, page, self._upcoming))

    async def show_picker(self, reply: Reply, page: int) -> None:
        content, view = render.picker((await self.tracker.overview()).bosses, page)
        await reply.private(content, None, view)

    # Maintenance reset (administrators)

    async def preview_reset(self, reply: Reply, actor: Actor, text: str, received_at: int) -> None:
        """Resolve the maintenance end as typed and show the personal preview."""
        maintenance_end = parse_maintenance_end(text, received_at)
        embed, view = render.reset_preview(await self.tracker.preview_reset(actor, maintenance_end))
        await reply.private(None, embed, view)

    async def _on_reset(
        self, interaction: Interaction, reply: Reply, actor: Actor, control: ResetConfirmId
    ) -> None:
        if not control.accept:
            await self.tracker.cancel(actor, control.token)
            await reply.private(texts.CANCELLED)
            return
        result = await self.tracker.confirm_reset(actor, control.token)
        if isinstance(result, ResetApplied):
            if result.duplicate:
                await reply.private(texts.RESET_ALREADY)
            else:
                await self.announce(interaction, reply, texts.reset_applied(result, actor.user_id))
            return
        embed, view = render.reset_preview(result)
        await reply.private(None, embed, view)

    # Changing timers

    async def act(
        self,
        interaction: Interaction,
        reply: Reply,
        actor: Actor,
        action: Action,
        binding: Binding | None = None,
    ) -> None:
        outcome = await self.tracker.submit(actor, action, binding)
        await self.show_outcome(interaction, reply, actor, outcome)

    async def show_outcome(
        self, interaction: Interaction, reply: Reply, actor: Actor, outcome: Outcome
    ) -> None:
        match outcome:
            case Committed():
                await self.announce(
                    interaction,
                    reply,
                    texts.committed(outcome, actor.user_id),
                    temporary=not isinstance(outcome.action, DeleteBoss),
                )
            case ConfirmationNeeded():
                embed, view = render.confirmation(outcome)
                await reply.private(None, embed, view)
            case Unchanged(boss=boss):
                await self.show_boss(reply, actor, boss, texts.UNCHANGED)
            case Duplicate():
                await reply.private(texts.DUPLICATE)

    async def announce(
        self, interaction: Interaction, reply: Reply, content: str, *, temporary: bool = False
    ) -> None:
        """Publish a committed change. Failing to do so never undoes it: the panel follows.

        Temporary feedback, meant for player actions, is deleted later if it is in the panel's
        channel, so that the pinned panel stays easy to find.
        """
        self._on_change()
        if not temporary:
            await self._post(reply, content)
            return
        try:
            # Whether the feedback is temporary depends on where the panel is while it is posted.
            async with self.dashboard.keep_place() as panel_channel_id:
                message_id = await self._post(reply, content)
        except sqlite3.Error:
            log.exception("panel channel could not be read")
            await self._post(reply, content)
            return
        channel_id = interaction.channel_id
        if message_id is None or channel_id is None or channel_id != panel_channel_id:
            return
        try:
            await self.tracker.schedule_cleanup(
                channel_id, message_id, self._panel_feedback_seconds
            )
        except Exception:
            # The change is committed and announced; the player must not be told otherwise.
            log.exception("temporary message could not be recorded")

    async def _post(self, reply: Reply, content: str) -> int | None:
        """Post feedback on a committed change; None if Discord did not accept it in time."""
        try:
            async with asyncio.timeout(POST_TIMEOUT_SECONDS):
                return await reply.public(content)
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            log.warning(
                "committed change could not be announced",
                extra={"error": classify(error).category},
            )
            return None

    # Components and dialogs

    async def on_component(self, interaction: Interaction) -> None:
        received_at = self.clock.now()
        data: Any = interaction.data or {}
        control = decode(str(data.get("custom_id", "")))

        async def work(actor: Actor, reply: Reply) -> None:
            if control is None:
                await reply.private(texts.OLD_PANEL)
            elif interaction.type is discord.InteractionType.modal_submit:
                await self._on_dialog(interaction, reply, actor, control, received_at)
            else:
                values = [str(value) for value in data.get("values", [])]
                await self._on_control(interaction, reply, actor, control, values, received_at)

        await self.guard(interaction, work, turns_page=isinstance(control, PageId))

    async def _on_control(
        self,
        interaction: Interaction,
        reply: Reply,
        actor: Actor,
        control: ControlId,
        values: list[str],
        received_at: int,
    ) -> None:
        match control:
            case PanelId():
                if not await self._on_active_panel(interaction, control.generation):
                    await reply.private(texts.OLD_PANEL)
                elif control.control is PanelControl.SELECT:
                    await self._show_selected(reply, actor, values)
                elif control.control is PanelControl.FIND:
                    await self.show_picker(reply, 1)
                elif control.control is PanelControl.LIST:
                    await self.show_page(reply, actor, ViewKind.REFERENCE)
                elif control.control is PanelControl.SCHEDULE:
                    await self.show_page(reply, actor, ViewKind.SCHEDULE)
                elif control.control is PanelControl.RESET:
                    if actor.is_admin:
                        await interaction.response.send_modal(render.reset_dialog())
                    else:
                        await reply.private(texts.ADMIN_ONLY)
                else:
                    await reply.private(None, render.help_embed())
            case PanelRowId():
                # The row only names a boss: what can be done is decided by its current state.
                if await self._on_active_panel(interaction, control.generation):
                    boss = await self.tracker.boss(actor, control.boss_id)
                    await self.show_boss(reply, actor, boss)
                else:
                    await reply.private(texts.OLD_PANEL)
            case PageId(token=token, page=page):
                try:
                    snapshot = self._snapshots.get(actor, token)
                except PageGoneError:
                    if not render.shows_upcoming_rows(interaction.message):
                        raise
                    await reply.beside(texts.NEXT_PAGE_GONE)  # the rows can still be used
                    return
                await reply.page(render.page(snapshot, page, self._upcoming))
            case UpcomingRowId():
                await self._on_upcoming_row(reply, actor, control)
            case PageRowId(token=token, boss_id=boss_id):
                offered = self._snapshots.get(actor, token).overview.bosses
                if all(boss.id != boss_id for boss in offered):
                    raise BossGoneError
                await self.show_boss(reply, actor, await self.tracker.boss(actor, boss_id))
            case PickerPageId(page=page):
                await self.show_picker(reply, page)
            case PickerSelectId():
                await self._show_selected(reply, actor, values)
            case PickerSearchId():
                await interaction.response.send_modal(render.search_dialog())
            case ActionId():
                await self._on_action(interaction, reply, actor, control, received_at)
            case ResetConfirmId() | ResetPageId() | ResetDialogId() if not actor.is_admin:
                await reply.private(texts.ADMIN_ONLY)
            case ResetConfirmId():
                try:
                    await self._on_reset(interaction, reply, actor, control)
                except NotAllowedError:
                    await reply.private(texts.NOT_YOURS)
            case ResetPageId(token=token, page=page):
                try:
                    preview = await self.tracker.pending_reset(actor, token)
                except NotAllowedError:
                    await reply.private(texts.NOT_YOURS)
                    return
                embed, view = render.reset_preview(preview, page)
                await reply.private(None, embed, view)
            case ResetDialogId():
                await interaction.response.send_modal(render.reset_dialog())
            case SearchId():
                if self.search is None:
                    await reply.private(texts.SEARCH_GONE)
                else:
                    await self.search.on_control(reply, actor, control, values, self.show_boss)
            case ConfirmId(token=token, accept=accept):
                try:
                    if accept:
                        outcome = await self.tracker.confirm(actor, token)
                        await self.show_outcome(interaction, reply, actor, outcome)
                    else:
                        await self.tracker.cancel(actor, token)
                        await reply.private(texts.CANCELLED)
                except NotAllowedError:
                    await reply.private(texts.NOT_YOURS)

    async def _on_active_panel(self, interaction: Interaction, generation: int) -> bool:
        """Whether a shared control belongs to the one panel that is in use."""
        settings = await self.tracker.settings()
        message_id = interaction.message.id if interaction.message else None
        active = (settings.dashboard_generation, settings.dashboard_message_id)
        return (generation, message_id) == active

    async def _show_selected(self, reply: Reply, actor: Actor, values: list[str]) -> None:
        value = values[0] if values else ""
        if not (value.isascii() and value.isdigit() and len(value) <= 18):
            raise BossGoneError
        await self.show_boss(reply, actor, await self.tracker.boss(actor, int(value)))

    async def _on_action(
        self,
        interaction: Interaction,
        reply: Reply,
        actor: Actor,
        control: ActionId,
        received_at: int,
    ) -> None:
        if control.user_id != actor.user_id:
            await reply.private(texts.NOT_YOURS)
            return
        boss_id = control.binding.boss_id
        match control.verb:
            case Verb.DEFEAT_NOW:
                action: Action = ReportDefeat(boss_id, DefeatTime(received_at, manual=False))
                await self.act(interaction, reply, actor, action, control.binding)
            case Verb.NOT_APPEARED:
                await self.act(
                    interaction, reply, actor, ReportNonAppearance(boss_id), control.binding
                )
            case Verb.DEFEAT_AT | Verb.CORRECT:
                await interaction.response.send_modal(render.time_dialog(control))

    async def _on_dialog(
        self,
        interaction: Interaction,
        reply: Reply,
        actor: Actor,
        control: ControlId,
        received_at: int,
    ) -> None:
        data: Any = interaction.data or {}
        text = _input_value(data.get("components", []))
        if isinstance(control, ResetDialogId):
            if not actor.is_admin:
                await reply.private(texts.ADMIN_ONLY)
                return
            await self.preview_reset(reply, actor, text, received_at)
            return
        if isinstance(control, PickerSearchId):
            found = rank_matches(
                text, (await self.tracker.overview()).bosses, lambda boss: boss.normalized_name
            )
            content, view = render.search_results(found)
            await reply.private(content, None, view)
            return
        if not isinstance(control, ActionId) or control.user_id != actor.user_id:
            await reply.private(texts.NOT_YOURS)
            return
        boss_id = control.binding.boss_id
        try:
            if control.verb is Verb.DEFEAT_AT:
                instant = parse_jst(text, received_at, TimePurpose.DEFEAT)
                action: Action = ReportDefeat(boss_id, DefeatTime(instant, manual=True))
            else:
                instant = parse_jst(text, received_at, TimePurpose.APPEARANCE)
                action = CorrectEstimate(boss_id, instant)
        except DomainError as error:
            # Keep the buttons at hand so that the player can simply try again.
            note = f"⚠️ {texts.INVALID[error.code]}"
            if control.binding.expected_at is not None:
                boss = await self.tracker.still_bound(actor, control.binding)
                occurrence_id = control.binding.occurrence_id
                await self._show_occurrence(reply, actor, boss, occurrence_id, note)
            else:
                await self.show_boss(reply, actor, await self.tracker.boss(actor, boss_id), note)
            return
        await self.act(interaction, reply, actor, action, control.binding)


def _input_value(components: Any) -> str:
    """Find the text field in a submitted dialog, whatever container it is nested in."""
    for component in components if isinstance(components, list) else [components]:
        if component.get("custom_id") == render.INPUT_ID:
            return str(component.get("value", ""))
        for key in ("components", "component"):
            if nested := component.get(key):
                return _input_value(nested)
    return ""

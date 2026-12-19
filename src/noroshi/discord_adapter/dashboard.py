"""The managed panel: one pinned message that mirrors the database."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from typing import Any

import discord

from noroshi.application.errors import DuplicateRequestError, PanelGoneError
from noroshi.application.model import Actor, Overview
from noroshi.application.ports import DeliveryError
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.gateway import NETWORK_ERRORS, DiscordGateway, classify
from noroshi.discord_adapter.ids import PanelId, decode

log = logging.getLogger(__name__)

_MENTIONS = discord.AllowedMentions.none()
UNKNOWN_CHANNEL = 10003
UNKNOWN_MESSAGE = 10008
# Discord's answers that mean "this message will not be pinned": the permission is missing, or the
# channel has no room for another pin. The documentation gives no HTTP status for them.
PIN_REFUSED = frozenset({50013, 30003})
# How far an interrupted replacement is searched for.
SEARCHED_PINS = 50
SEARCHED_MESSAGES = 100


@dataclass(frozen=True)
class _PinFailure:
    error: DeliveryError
    code: int | None  # Discord's own error code, if it answered

    @property
    def refused(self) -> bool:
        return self.code in PIN_REFUSED

    @property
    def message_gone(self) -> bool:
        return self.code in (UNKNOWN_MESSAGE, UNKNOWN_CHANNEL)


class _Place:
    """Keeps the panel where it is while results are posted or members' queries are deleted.

    Any number of these may be under way at once. A move waits for them, and new posts wait for
    the move, which only takes one database write.
    """

    def __init__(self) -> None:
        self._entrance = asyncio.Lock()
        self._posts = 0
        self._no_posts = asyncio.Event()
        self._no_posts.set()

    @asynccontextmanager
    async def kept(self) -> AsyncIterator[None]:
        async with self._entrance:
            self._posts += 1
            self._no_posts.clear()
        try:
            yield
        finally:
            self._posts -= 1
            if not self._posts:
                self._no_posts.set()

    @asynccontextmanager
    async def moved(self) -> AsyncIterator[None]:
        async with self._entrance:
            await self._no_posts.wait()
            yield


class Dashboard:
    def __init__(self, tracker: Tracker, gateway: DiscordGateway) -> None:
        self._tracker = tracker
        self._gateway = gateway
        self._lock = asyncio.Lock()
        self._place = _Place()
        # What the message is known to show; None if that is not certain.
        self._published: tuple[int, Any] | None = None
        self._notified = False
        # Why the panel cannot be kept up to date; None while it is healthy.
        self.problem: str | None = None

    @asynccontextmanager
    async def keep_place(self) -> AsyncIterator[int | None]:
        """The panel's channel, which does not change until the block is left.

        Also its generation: only a move changes either, and a move waits for the block.
        """
        async with self._place.kept():
            yield (await self._tracker.settings()).dashboard_channel_id

    async def publish(self) -> None:
        """Bring the panel up to date. Failures degrade the panel and never stop the caller.

        Every time the stored message is checked: it is pinned again if necessary. It is edited
        only if its content has to change, and replaced only if it is gone or was posted by a
        release with another message format.
        """
        async with self._lock:
            overview = await self._tracker.overview()
            settings = overview.settings
            channel_id, message_id = settings.dashboard_channel_id, settings.dashboard_message_id
            if channel_id is None or message_id is None:
                self.problem = None
                return
            try:
                failure = await self._update(overview, channel_id, message_id)
            except DeliveryError as error:
                await self._degrade(overview, channel_id, error.category)
            except (discord.DiscordException, *NETWORK_ERRORS) as error:
                await self._degrade(overview, channel_id, classify(error).category)
            else:
                if failure is None:
                    self.problem = None
                    self._notified = False
                else:
                    await self._degrade(overview, channel_id, "pin")

    async def _update(
        self, overview: Overview, channel_id: int, message_id: int
    ) -> _PinFailure | None:
        """Returns why the panel could not be pinned, if so."""
        wanted = (message_id, _content(overview))
        message = self._gateway.channel(channel_id).get_partial_message(message_id)
        known = self._published
        generation = overview.settings.dashboard_generation
        try:
            # After a restart or a failed edit the message may show anything, in either format.
            unsure = known is None or known[0] != message_id
            current = await message.fetch() if unsure or known == wanted else None
            if current is None or current.flags.components_v2:
                if current is None or known != wanted:
                    self._published = None
                    view = render.panel(overview)
                    current = await message.edit(view=view, allowed_mentions=_MENTIONS)
                    self._published = wanted
                return None if current.pinned else await self._pin(message)
            # An embed could be turned into a layout, but never back: both directions use a new
            # message, and the old one stays in charge until that is ready.
            generation += 1
        except discord.NotFound as error:
            if error.code != UNKNOWN_MESSAGE:  # nothing else means that the panel was deleted
                raise
        return await self._replace(overview, channel_id, message_id, generation)

    async def _replace(
        self, overview: Overview, channel_id: int, old_id: int, generation: int
    ) -> _PinFailure | None:
        """Post, pin, switch, in this order. A repeated attempt continues an interrupted one.

        A new generation means that the old message still works. Then only an explicit refusal of
        the pin lets the new one take over unpinned, marked as degraded; after any other failure
        the old one stays in charge and the next refresh tries again.
        """
        target = _with_generation(overview, generation)
        old_works = generation != overview.settings.dashboard_generation
        message = await self._post(self._gateway.channel(channel_id), target, old_id)
        failure = await self._pin(message)
        if failure and (failure.message_gone or (old_works and not failure.refused)):
            raise failure.error
        async with self._place.moved():
            switched = await self._tracker.replace_dashboard_message(
                channel_id, old_id, message.id, generation
            )
        if not switched:
            await self._discard(message)
            return None
        self._published = (message.id, _content(target))
        log.info("panel was posted again", extra={"new_format": old_works})
        return failure

    async def _post(
        self, channel: discord.abc.Messageable, overview: Overview, active_id: int | None
    ) -> discord.Message:
        """Post a panel, or take over the one that an interrupted attempt left behind."""
        view = render.panel(overview)
        found = await self._unfinished(channel, overview, active_id)
        for extra in found[1:]:
            await self._tracker.retire_panel_copy(extra.channel.id, extra.id)
        if found:
            log.info("interrupted panel replacement is continued")
            return await found[0].edit(view=view, allowed_mentions=_MENTIONS)
        return await channel.send(view=view, allowed_mentions=_MENTIONS)

    async def _unfinished(
        self, channel: discord.abc.Messageable, overview: Overview, active_id: int | None
    ) -> list[discord.Message]:
        """Panels this bot posted for this very switch that never became active, newest first.

        Only its own messages with panel controls of exactly this generation qualify, and none that
        is recorded for deletion. Discord may also have accepted a message although sending it
        seemed to fail.
        """
        # Read before the search: a record disappears only once its message is gone, and new ones
        # for panels are made only under the lock that is held here.
        retired = await self._tracker.retired_messages()
        found: dict[int, discord.Message] = {}
        try:
            async for pinned in channel.pins(limit=SEARCHED_PINS):
                found[pinned.id] = pinned
            async for message in channel.history(limit=SEARCHED_MESSAGES):
                found[message.id] = message
        except discord.Forbidden as error:
            log.info("panel channel not searched", extra={"error": classify(error).category})
        generation = overview.settings.dashboard_generation
        return [
            message
            for _, message in sorted(found.items(), reverse=True)
            if message.id != active_id
            and message.id not in retired
            and self._gateway.is_own(message)
            and _panel_generation(message) == generation
        ]

    async def relocate(self, actor: Actor, channel: discord.TextChannel) -> bool:
        """Post and pin a new panel, make it the active one, then retire the old one.

        Returns whether the new panel could be pinned. It is used without a pin as well, but not
        if it no longer exists. Until the new message is recorded the old panel stays active;
        afterwards its controls are rejected by their generation.
        """
        self._tracker.authorize(actor, admin=True)
        async with self._lock:
            if await self._tracker.already_handled(actor):
                raise DuplicateRequestError
            overview = await self._tracker.overview()
            old = overview.settings
            target = _with_generation(overview, old.dashboard_generation + 1)
            message = await self._post(channel, target, old.dashboard_message_id)
            try:
                failure = await self._pin(message)
                if failure and failure.message_gone:
                    raise PanelGoneError
                async with self._place.moved():
                    activated = await self._tracker.set_dashboard(
                        actor, channel.id, message.id, target.settings.dashboard_generation
                    )
                if not activated:
                    raise DuplicateRequestError
            except BaseException:
                await self._discard(message)
                raise
            self._published = (message.id, _content(target))
            self.problem = None if failure is None else "pin"
            self._notified = False
            if old.dashboard_channel_id and old.dashboard_message_id:
                await self._quietly(
                    self._retire(old.dashboard_channel_id, old.dashboard_message_id)
                )
            return failure is None

    async def _discard(self, message: discord.Message) -> None:
        """Delete a copy that did not become the active panel, now or later.

        It is recorded first, because the answer to the deletion can get lost. If that fails, the
        message stays, and the next attempt continues with it.
        """
        try:
            retired = await self._tracker.retire_panel_copy(message.channel.id, message.id)
        except Exception:
            log.exception("unused panel left in place")
            return
        if retired:
            await self._quietly(message.delete())

    async def _retire(self, channel_id: int, message_id: int) -> None:
        """Point to the new panel in the format the old message has, and unpin it."""
        message = self._gateway.channel(channel_id).get_partial_message(message_id)
        if (await message.fetch()).flags.components_v2:
            await self._quietly(message.edit(view=render.notice(texts.PANEL_MOVED)))
        else:
            embed = discord.Embed(description=texts.PANEL_MOVED)
            await self._quietly(message.edit(content=None, embed=embed, view=None))
        await self._quietly(message.unpin())

    async def _pin(self, message: discord.Message | discord.PartialMessage) -> _PinFailure | None:
        try:
            await message.pin()
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            failure = classify(error)
            log.info("pinning failed", extra={"error": failure.category})
            code = error.code if isinstance(error, discord.HTTPException) else None
            return _PinFailure(failure, code)
        return None

    async def _quietly(self, operation: Any) -> None:
        try:
            await operation
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            log.info("old panel cleanup skipped", extra={"error": classify(error).category})

    async def _degrade(self, overview: Overview, channel_id: int, problem: str) -> None:
        """Log and announce a problem once, not on every refresh."""
        if self.problem != problem:
            log.warning("panel is degraded", extra={"error": problem})
        self.problem = problem
        target = overview.settings.notification_channel_id
        transient = problem.startswith(("network_", "http_5", "http_429", "rate_limited"))
        if not self._notified and not transient and target is not None:
            self._notified = True
            await self._gateway.notify_panel_problem(target, channel_id)


def _content(overview: Overview) -> Any:
    """What decides whether an edit is needed: everything except the update time."""
    return render.panel(overview, updated=False).to_components()  # type: ignore[no-untyped-call]


def _panel_generation(message: discord.Message) -> int | None:
    """The generation of the panel controls on a layout message, if it has any."""
    if not message.flags.components_v2:
        return None
    for row in message.components:
        for item in row.children if isinstance(row, discord.ActionRow) else ():
            control = decode(item.custom_id or "")
            if isinstance(control, PanelId):
                return control.generation
    return None


def _with_generation(overview: Overview, generation: int) -> Overview:
    settings = replace(overview.settings, dashboard_generation=generation)
    return replace(overview, settings=settings)

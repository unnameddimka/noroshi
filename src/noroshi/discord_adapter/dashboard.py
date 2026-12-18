"""The managed panel: one pinned message that mirrors the database."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from typing import Any

import discord

from noroshi.application.errors import DuplicateRequestError
from noroshi.application.model import Actor, Overview
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.gateway import NETWORK_ERRORS, DiscordGateway, classify

log = logging.getLogger(__name__)

_MENTIONS = discord.AllowedMentions.none()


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

        Every time the stored message is checked: it is pinned again if necessary, and a new one
        is posted only if it is gone. It is edited only if its content has to change.
        """
        async with self._lock:
            overview = await self._tracker.overview()
            settings = overview.settings
            channel_id, message_id = settings.dashboard_channel_id, settings.dashboard_message_id
            if channel_id is None or message_id is None:
                self.problem = None
                return
            try:
                await self._update(overview, channel_id, message_id)
            except (discord.DiscordException, *NETWORK_ERRORS) as error:
                await self._degrade(overview, channel_id, classify(error).category)

    async def _update(self, overview: Overview, channel_id: int, message_id: int) -> None:
        embed, view = render.panel(overview)
        content = self._content(embed, view)
        message = self._gateway.channel(channel_id).get_partial_message(message_id)
        try:
            if self._published == (message_id, content):
                current = await message.fetch()
            else:
                self._published = None  # after a failed edit the message may show either content
                current = await message.edit(embed=embed, view=view, allowed_mentions=_MENTIONS)
            pinned = current.pinned or await self._pin(message)
        except discord.NotFound as error:
            if error.code != 10008:  # only "Unknown Message" means that the panel was deleted
                raise
            message_id, pinned = await self._recreate(channel_id, message_id, embed, view)
        self._published = (message_id, content)
        if pinned:
            self.problem = None
            self._notified = False
        else:
            await self._degrade(overview, channel_id, "pin")

    async def _recreate(
        self, channel_id: int, old_id: int, embed: discord.Embed, view: discord.ui.View
    ) -> tuple[int, bool]:
        message = await self._gateway.channel(channel_id).send(
            embed=embed, view=view, allowed_mentions=_MENTIONS
        )
        if not await self._tracker.replace_dashboard_message(old_id, message.id):
            await message.delete()  # relocated meanwhile; this copy was never active
            return old_id, True
        log.info("deleted panel was created again")
        return message.id, await self._pin(message)

    async def relocate(self, actor: Actor, channel: discord.TextChannel) -> bool:
        """Post a new panel, make it the active one, then retire the old one.

        Returns whether the new panel could be pinned. Until the new message is recorded the old
        panel stays active; afterwards its controls are rejected by their generation.
        """
        self._tracker.authorize(actor, admin=True)
        async with self._lock:
            if await self._tracker.already_handled(actor):
                raise DuplicateRequestError
            overview = await self._tracker.overview()
            old = overview.settings
            generation = old.dashboard_generation + 1
            embed, view = render.panel(_with_generation(overview, generation))
            message = await channel.send(embed=embed, view=view, allowed_mentions=_MENTIONS)
            try:
                async with self._place.moved():
                    activated = await self._tracker.set_dashboard(
                        actor, channel.id, message.id, generation
                    )
                if not activated:
                    raise DuplicateRequestError
            except BaseException:
                await self._quietly(message.delete())
                raise
            self._published = (message.id, self._content(embed, view))
            pinned = await self._pin(message)
            self.problem = None if pinned else "pin"
            self._notified = False
            if old.dashboard_channel_id and old.dashboard_message_id:
                await self._retire(old.dashboard_channel_id, old.dashboard_message_id)
            return pinned

    async def _retire(self, channel_id: int, message_id: int) -> None:
        message = self._gateway.channel(channel_id).get_partial_message(message_id)
        await self._quietly(message.edit(content=texts.PANEL_MOVED, embed=None, view=None))
        await self._quietly(message.unpin())

    async def _pin(self, message: discord.Message | discord.PartialMessage) -> bool:
        try:
            await message.pin()
        except discord.HTTPException as error:
            log.info("pinning failed", extra={"error": classify(error).category})
            return False
        return True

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

    @staticmethod
    def _content(embed: discord.Embed, view: discord.ui.View) -> Any:
        """What decides whether an edit is needed: everything except the update time."""
        return embed.title, embed.description, view.to_components()


def _with_generation(overview: Overview, generation: int) -> Overview:
    settings = replace(overview.settings, dashboard_generation=generation)
    return replace(overview, settings=settings)

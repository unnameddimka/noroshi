"""The managed panel: one pinned message that mirrors the database."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import replace
from typing import Any

import discord

from noroshi.application.model import Actor, Overview
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.gateway import NETWORK_ERRORS, DiscordGateway, classify

log = logging.getLogger(__name__)

_MENTIONS = discord.AllowedMentions.none()


class Dashboard:
    def __init__(self, tracker: Tracker, gateway: DiscordGateway) -> None:
        self._tracker = tracker
        self._gateway = gateway
        self._lock = asyncio.Lock()
        self._published: tuple[int, Any] | None = None
        self._notified = False
        # Why the panel cannot be kept up to date; None while it is healthy.
        self.problem: str | None = None

    async def publish(self, *, repair: bool = False) -> None:
        """Bring the panel up to date. Failures degrade the panel and never stop the caller.

        `repair` edits and pins the stored message again even if nothing changed, which is needed
        at startup and after problems. A new message is posted only if the old one is gone.
        """
        async with self._lock:
            overview = await self._tracker.overview()
            settings = overview.settings
            channel_id, message_id = settings.dashboard_channel_id, settings.dashboard_message_id
            if channel_id is None or message_id is None:
                self.problem = None
                return
            try:
                await self._update(overview, channel_id, message_id, repin=repair)
            except (discord.DiscordException, *NETWORK_ERRORS) as error:
                await self._degrade(overview, channel_id, classify(error).category)

    async def _update(
        self, overview: Overview, channel_id: int, message_id: int, *, repin: bool
    ) -> None:
        embed, view = render.panel(overview)
        content = self._content(embed, view)
        if self._published == (message_id, content) and not repin:
            return
        message = self._gateway.channel(channel_id).get_partial_message(message_id)
        pinned = True
        try:
            await message.edit(embed=embed, view=view, allowed_mentions=_MENTIONS)
            if repin:
                pinned = await self._pin(message)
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
        async with self._lock:
            self._tracker.authorize(actor, admin=True)
            overview = await self._tracker.overview()
            old = overview.settings
            generation = old.dashboard_generation + 1
            embed, view = render.panel(_with_generation(overview, generation))
            message = await channel.send(embed=embed, view=view, allowed_mentions=_MENTIONS)
            try:
                await self._tracker.set_dashboard(actor, channel.id, message.id, generation)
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

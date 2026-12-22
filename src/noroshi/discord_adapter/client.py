"""The Discord client: minimal intents, command registration and interaction routing."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import discord

from noroshi.discord_adapter import attempts
from noroshi.discord_adapter.commands import CommandTree, add_commands
from noroshi.discord_adapter.flows import Flows, Interaction
from noroshi.discord_adapter.search import DirectSearch

log = logging.getLogger(__name__)

# Longest rate limit waited out inside the library; anything above is rescheduled by the worker.
MAX_RATE_LIMIT_SECONDS = 30.0


class NoroshiClient(discord.Client):
    def __init__(self, guild_id: int, *, direct_search: bool = False) -> None:
        # Guild metadata only: no members or presences. Message content only for direct search,
        # and no message is ever cached (max_messages=None).
        intents = discord.Intents(guilds=True)
        if direct_search:
            intents.guild_messages = True
            intents.message_content = True
        super().__init__(
            intents=intents,
            allowed_mentions=discord.AllowedMentions.none(),
            max_messages=None,
            max_ratelimit_timeout=MAX_RATE_LIMIT_SECONDS,
            http_trace=attempts.trace(),
        )
        self.tree = CommandTree(self)
        self.flows: Flows | None = None
        self.search: DirectSearch | None = None
        self.commands_registered = False
        self._target = discord.Object(guild_id)
        self._on_first_ready: Callable[[], None] = lambda: None

    def attach(
        self,
        flows: Flows,
        on_first_ready: Callable[[], None],
        search: DirectSearch | None = None,
    ) -> None:
        """Connect the application once, before logging in."""
        self.flows = flows
        self.search = search
        flows.search = search
        self._on_first_ready = on_first_ready
        add_commands(self.tree, flows, self._target)

    async def register_commands(self) -> bool:
        """Publish the guild's commands. Called during startup, not on every reconnect."""
        if self.commands_registered:
            return True
        try:
            registered = await self.tree.sync(guild=self._target)
        except discord.Forbidden:
            log.error(
                "commands cannot be registered: invite the bot to the configured server with the"
                " 'bot' and 'applications.commands' scopes"
            )
            return False
        self.commands_registered = True
        log.info("commands registered", extra={"count": len(registered)})
        return True

    async def on_ready(self) -> None:
        """Also fired after some reconnects, so the callback must tolerate repetition."""
        log.info("connected to Discord", extra={"guild_visible": self._guild_visible()})
        self._on_first_ready()

    async def on_resumed(self) -> None:
        log.info("Discord session resumed")

    async def on_disconnect(self) -> None:
        log.warning("disconnected from Discord")

    async def on_guild_join(self, guild: discord.Guild) -> None:
        if guild.id == self._target.id:
            await self.register_commands()

    async def on_interaction(self, interaction: Interaction) -> None:
        """Route every button, menu and dialog by its custom ID; commands go through the tree."""
        routed = (discord.InteractionType.component, discord.InteractionType.modal_submit)
        if interaction.type in routed and self.flows is not None:
            await self.flows.on_component(interaction)

    async def on_message(self, message: discord.Message) -> None:
        """Only delivered with direct search; everything else is discarded unread."""
        if self.search is not None:
            await self.search.on_message(message)

    def without_message_content(self) -> None:
        """Connect again without the privileged intent after Discord refused it.

        discord.py has no public way to change intents once the client exists; the state's own
        intents are what the next IDENTIFY sends.
        """
        intents: discord.Intents = self._connection._intents
        intents.message_content = False
        intents.guild_messages = False

    async def on_error(self, event_method: str, /, *args: Any, **kwargs: Any) -> None:
        log.exception("event handler failed", extra={"event": event_method})

    def _guild_visible(self) -> bool:
        return self.get_guild(self._target.id) is not None

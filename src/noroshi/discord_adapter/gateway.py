"""Outgoing Discord operations that do not belong to one interaction."""

from __future__ import annotations

import logging
import math
from datetime import datetime

import aiohttp
import discord

from noroshi.application.model import Settings
from noroshi.application.ports import Alert, DeliveryError
from noroshi.discord_adapter import texts
from noroshi.storage.repository import CleanupRow

log = logging.getLogger(__name__)

NOTIFICATION_PERMISSIONS = ("view_channel", "send_messages", "embed_links", "read_message_history")
PANEL_PERMISSIONS = (*NOTIFICATION_PERMISSIONS, "pin_messages")
# Direct search: Manage Messages in the panel channel only, to remove a member's selected query.
SEARCH_PERMISSIONS = ("view_channel", "send_messages", "read_message_history", "manage_messages")
NETWORK_ERRORS = (aiohttp.ClientError, TimeoutError, OSError)


def classify(error: Exception) -> DeliveryError:
    """Turn a library error into a retry decision with a secret-free category."""
    if isinstance(error, discord.RateLimited):
        return DeliveryError("rate_limited", transient=True, retry_after=error.retry_after)
    if isinstance(error, discord.HTTPException):
        transient = error.status >= 500 or error.status == 429
        return DeliveryError(f"http_{error.status}_{error.code}", transient=transient)
    if isinstance(error, NETWORK_ERRORS):
        return DeliveryError(f"network_{type(error).__name__}", transient=True)
    return DeliveryError(f"unexpected_{type(error).__name__}", transient=False)


class DiscordGateway:
    """Alerts, administrator notices, cleanup and permission checks for the configured guild."""

    def __init__(self, client: discord.Client, guild_id: int) -> None:
        self._client = client
        self._guild_id = guild_id
        self._role_problem: int | None = None

    @property
    def guild(self) -> discord.Guild | None:
        return self._client.get_guild(self._guild_id)

    def available(self) -> bool:
        return self._client.is_ready() and not self._client.is_closed()

    def connected(self) -> bool:
        """Ready, and the gateway is answering heartbeats."""
        return self.available() and math.isfinite(self._client.latency)

    def channel(self, channel_id: int) -> discord.PartialMessageable:
        return self._client.get_partial_messageable(channel_id, guild_id=self._guild_id)

    def is_own(self, message: discord.Message) -> bool:
        return self._client.user is not None and message.author.id == self._client.user.id

    def missing_permissions(
        self, channel: discord.TextChannel, required: tuple[str, ...]
    ) -> list[str]:
        granted = channel.permissions_for(channel.guild.me)
        return [name for name in required if not getattr(granted, name)]

    def role_mentionable(self, role: discord.Role, channel_id: int | None) -> bool:
        if role.mentionable:
            return True
        channel = role.guild.get_channel(channel_id) if channel_id else None
        if channel is not None:
            return channel.permissions_for(role.guild.me).mention_everyone
        return role.guild.me.guild_permissions.mention_everyone

    def _usable_role(self, alert: Alert) -> int | None:
        """The configured role if it can be mentioned; the alert is sent without it otherwise."""
        if alert.role_id is None or self.guild is None:
            return None
        role = self.guild.get_role(alert.role_id)
        usable = role is not None and not role.is_default()
        if role is not None and usable and self.role_mentionable(role, alert.channel_id):
            self._role_problem = None
            return role.id
        if self._role_problem != alert.role_id:
            self._role_problem = alert.role_id
            log.warning("notification role cannot be mentioned; alerting without a mention")
        return None

    def setup_problems(self, settings: Settings, *, direct_search: bool = False) -> list[str]:
        """What an administrator should fix. Contains no identifiers."""
        guild = self.guild
        if guild is None:
            return ["the bot is not a member of the configured server"]
        problems = []
        for name, channel_id, required in (
            ("notification", settings.notification_channel_id, NOTIFICATION_PERMISSIONS),
            ("panel", settings.dashboard_channel_id, PANEL_PERMISSIONS),
        ):
            channel = guild.get_channel(channel_id) if channel_id else None
            if channel_id is None:
                problems.append(f"the {name} channel is not configured")
            elif not isinstance(channel, discord.TextChannel):
                problems.append(f"the {name} channel is not available")
            elif missing := self.missing_permissions(channel, required):
                problems.append(f"the {name} channel lacks permissions: {', '.join(missing)}")
        panel = guild.get_channel(settings.dashboard_channel_id or 0)
        if direct_search and isinstance(panel, discord.TextChannel):  # noqa: SIM102
            if missing := self.missing_permissions(panel, SEARCH_PERMISSIONS):
                problems.append(f"direct search lacks permissions: {', '.join(missing)}")
        if settings.notification_role_id is not None:
            role = guild.get_role(settings.notification_role_id)
            if role is None:
                problems.append("the notification role does not exist")
            elif not self.role_mentionable(role, settings.notification_channel_id):
                problems.append("the notification role cannot be mentioned")
        return problems

    async def send_alert(self, alert: Alert) -> int:
        text = texts.alert(alert)
        mentions = discord.AllowedMentions.none()
        role_id = self._usable_role(alert)
        if role_id is not None:
            text = f"{text}\n<@&{role_id}>"  # last: a preview shows the beginning
            mentions = discord.AllowedMentions(
                everyone=False, users=False, roles=[discord.Object(role_id)], replied_user=False
            )
        try:
            # Discord drops a repeated nonce for a few minutes, which makes a duplicate after an
            # ambiguous failure less likely. It is not a guarantee. It allows 25 characters, which
            # is enough for every occurrence number, but not for one with a prefix.
            message = await self.channel(alert.channel_id).send(
                text, allowed_mentions=mentions, nonce=str(alert.cycle_id)
            )
        except Exception as error:
            raise classify(error) from error
        return message.id

    async def notify_panel_problem(self, notification_channel_id: int, panel_channel: int) -> None:
        """Best effort, without mentioning anyone."""
        try:
            await self.channel(notification_channel_id).send(
                texts.panel_degraded(panel_channel), allowed_mentions=discord.AllowedMentions.none()
            )
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            log.warning(
                "administrators could not be notified", extra={"error": classify(error).category}
            )

    async def delete_member_query(self, cleanup: CleanupRow) -> bool:
        """Delete a member's selected name message, if it is still exactly that message.

        False means that it was deliberately left alone: it changed, moved or cannot be checked.
        Discord has no compare-and-delete, so an edit or pin between the check and the deletion
        is still possible; the window is one request long.
        """
        guild = self.guild
        channel = guild.get_channel(cleanup.channel_id) if guild else None
        if not isinstance(channel, discord.TextChannel):
            return False
        if self.missing_permissions(channel, SEARCH_PERMISSIONS):
            raise DeliveryError("missing_permissions", transient=False)
        try:
            message = await channel.fetch_message(cleanup.message_id)
            if (
                message.author.id != cleanup.author_id
                or message.type is not discord.MessageType.default
                or message.pinned
                or edit_time(message.edited_at) != cleanup.edited_at
            ):
                return False
            await message.delete()
        except discord.NotFound:
            return True
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            raise classify(error) from error
        return True

    async def delete_own_message(self, channel_id: int, message_id: int) -> None:
        """Delete a message this bot recorded as its own. One that is already gone is fine."""
        try:
            await self.channel(channel_id).get_partial_message(message_id).delete()
        except discord.NotFound:
            return
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            raise classify(error) from error


def edit_time(edited_at: datetime | None) -> int | None:
    """Discord's edit timestamp in milliseconds, as recorded for a query."""
    return None if edited_at is None else round(edited_at.timestamp() * 1000)

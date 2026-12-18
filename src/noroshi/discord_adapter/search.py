"""Direct name search in the panel channel (specification section 3.5).

Only new ordinary messages of members in the current panel channel are looked at, and only while
the deployment switch is on. Their text is matched in memory and dropped: it is never stored,
logged or repeated. A reply is bound to its requester, the panel generation, the source message
and the offered bosses. Its record lives in memory, so it expires on restart; the deletions it
leads to are recorded durably.
"""

from __future__ import annotations

import logging
import re
import secrets
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import discord

from noroshi.application.errors import BossGoneError
from noroshi.application.model import Actor, BossView, SearchQuery
from noroshi.application.ports import Clock
from noroshi.application.tracker import Tracker
from noroshi.discord_adapter import render, texts
from noroshi.discord_adapter.gateway import (
    NETWORK_ERRORS,
    SEARCH_PERMISSIONS,
    DiscordGateway,
    classify,
)
from noroshi.discord_adapter.ids import SearchId
from noroshi.domain.limits import MAX_NAME_LENGTH
from noroshi.domain.names import normalize_name, rank_matches
from noroshi.storage.repository import CleanupKind

log = logging.getLogger(__name__)

REPLY_SECONDS = 120
MIN_PARTIAL = 2
MAX_SESSIONS = 200
MAX_IN_FLIGHT = 8
REMEMBERED_MESSAGES = 1000
# Links, mentions, channels, custom emoji and other markup: not a plain name.
_NOT_A_NAME = re.compile(r"https?://|www\.|discord\.gg/|<[@#:a]|@everyone|@here", re.IGNORECASE)
_COMMAND = ("/", "!")

type ShowBoss = Callable[[Any, Actor, BossView], Awaitable[None]]


class SearchStatus(StrEnum):
    DISABLED = "disabled"
    ACTIVE = "active"
    # Discord refused the Message Content intent: enable it in the Developer Portal or turn the
    # deployment switch off.
    INTENT_DENIED = "intent_denied"
    MISSING_PERMISSIONS = "missing_permissions"


def query_of(message: discord.Message, guild_id: int) -> str | None:
    """The trimmed text of a new plain message by a member, or None. The channel is checked
    separately against the current panel."""
    if message.guild is None or message.guild.id != guild_id:
        return None
    if message.author.bot or message.webhook_id is not None or message.author.system:
        return None
    if message.type is not discord.MessageType.default or message.reference is not None:
        return None
    if not isinstance(message.channel, discord.TextChannel):  # threads, DMs, voice chats
        return None
    if message.pinned or message.edited_at is not None:
        return None
    if message.attachments or message.stickers or message.embeds or message.poll:
        return None
    if message.mentions or message.role_mentions or message.mention_everyone:
        return None
    text = message.content.strip()
    if not text or len(text) > MAX_NAME_LENGTH or "\n" in text:
        return None
    if text.startswith(_COMMAND) or _NOT_A_NAME.search(text):
        return None
    return text


def find(query: str, bosses: Sequence[BossView]) -> list[BossView]:
    """Exact matches win; otherwise prefixes and substrings of at least two characters."""
    needle = normalize_name(query)
    exact = [boss for boss in bosses if boss.normalized_name == needle]
    if exact:
        return exact
    if sum(not character.isspace() for character in needle) < MIN_PARTIAL:
        return []
    return rank_matches(query, bosses, lambda boss: boss.normalized_name)


@dataclass(slots=True)
class Session:
    token: str
    requester_id: int
    channel_id: int
    generation: int
    source_id: int
    # Empty when there were too many matches to offer.
    offered: tuple[int, ...]
    expires_at: int
    reply_id: int | None = None


class DirectSearch:
    def __init__(
        self,
        tracker: Tracker,
        gateway: DiscordGateway,
        clock: Clock,
        guild_id: int,
        *,
        enabled: bool,
    ) -> None:
        self._tracker = tracker
        self._gateway = gateway
        self._clock = clock
        self._guild_id = guild_id
        self.status = SearchStatus.ACTIVE if enabled else SearchStatus.DISABLED
        self._sessions: dict[str, Session] = {}
        self._by_requester: dict[int, str] = {}
        self._seen: OrderedDict[int, None] = OrderedDict()
        self._in_flight = 0

    @property
    def enabled(self) -> bool:
        return self.status in (SearchStatus.ACTIVE, SearchStatus.MISSING_PERMISSIONS)

    def intent_denied(self) -> None:
        self.status = SearchStatus.INTENT_DENIED
        self._sessions.clear()
        self._by_requester.clear()

    # Messages

    async def on_message(self, message: discord.Message) -> None:
        """Never raises; never records what the message said."""
        if not self.enabled or self._in_flight >= MAX_IN_FLIGHT:
            return
        query = query_of(message, self._guild_id)
        if query is None or not self._first_time(message.id):
            return
        self._in_flight += 1
        try:
            await self._answer(message, query)
        except Exception as error:
            # No traceback: its frames could carry the text.
            log.warning("name message not handled", extra={"error": type(error).__name__})
        finally:
            self._in_flight -= 1

    def _first_time(self, message_id: int) -> bool:
        """Discord may deliver an event twice; answer it once."""
        if message_id in self._seen:
            return False
        self._seen[message_id] = None
        while len(self._seen) > REMEMBERED_MESSAGES:
            self._seen.popitem(last=False)
        return True

    async def _answer(self, message: discord.Message, query: str) -> None:
        settings = await self._tracker.settings()
        channel = message.channel
        if not isinstance(channel, discord.TextChannel) or (
            channel.id != settings.dashboard_channel_id
        ):
            return
        if missing := self._gateway.missing_permissions(channel, SEARCH_PERMISSIONS):
            if self.status is not SearchStatus.MISSING_PERMISSIONS:
                log.warning(
                    "direct search is unavailable in the panel channel",
                    extra={"missing": ", ".join(missing)},
                )
            self.status = SearchStatus.MISSING_PERMISSIONS
            return
        self.status = SearchStatus.ACTIVE
        found = find(query, (await self._tracker.overview()).bosses)
        if not found:
            return
        now = self._clock.now()
        self._expire(now)
        await self._supersede(message.author.id)
        offered = tuple(boss.id for boss in found) if len(found) <= render.OPTION_LIMIT else ()
        session = Session(
            secrets.token_urlsafe(12),
            message.author.id,
            channel.id,
            settings.dashboard_generation,
            message.id,
            offered,
            now + REPLY_SECONDS,
        )
        content, view = render.search_reply(found, session.token, message.author.id, now)
        try:
            sent = await channel.send(
                content,
                view=view,
                reference=message.to_reference(fail_if_not_exists=False),
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (discord.DiscordException, *NETWORK_ERRORS) as error:
            log.warning("search reply not sent", extra={"error": classify(error).category})
            return
        session.reply_id = sent.id
        self._sessions[session.token] = session
        self._by_requester[session.requester_id] = session.token
        await self._tracker.schedule_cleanup(
            channel.id, sent.id, REPLY_SECONDS, CleanupKind.SEARCH_REPLY
        )

    def _expire(self, now: int) -> None:
        for token, session in list(self._sessions.items()):
            if now >= session.expires_at:
                self._forget(token)
        while len(self._sessions) >= MAX_SESSIONS:
            self._forget(next(iter(self._sessions)))

    def _forget(self, token: str) -> Session | None:
        session = self._sessions.pop(token, None)
        if session and self._by_requester.get(session.requester_id) == token:
            del self._by_requester[session.requester_id]
        return session

    async def _supersede(self, requester_id: int) -> None:
        """One active reply per member: the older one goes, its query stays."""
        token = self._by_requester.get(requester_id)
        old = self._forget(token) if token else None
        if old and old.reply_id is not None:
            await self._tracker.schedule_cleanup(
                old.channel_id, old.reply_id, 0, CleanupKind.SEARCH_REPLY
            )

    # The reply's controls

    async def on_control(
        self, reply: Any, actor: Actor, control: SearchId, values: list[str], show: ShowBoss
    ) -> None:
        session = self._sessions.get(control.token)
        now = self._clock.now()
        if session is None or now >= session.expires_at:
            await reply.private(texts.SEARCH_GONE)
            return
        if actor.user_id != session.requester_id:
            await reply.private(texts.NOT_YOURS)
            return
        settings = await self._tracker.settings()
        current = (settings.dashboard_channel_id, settings.dashboard_generation)
        if current != (session.channel_id, session.generation):
            self._forget(session.token)
            await reply.private(texts.SEARCH_GONE)
            return
        boss_id = self._chosen(session, control, values)
        # Taken out first, so that a second click cannot open it again meanwhile.
        self._forget(session.token)
        try:
            await show(reply, actor, await self._tracker.boss(actor, boss_id))
        except BaseException:
            self._sessions[session.token] = session
            self._by_requester.setdefault(session.requester_id, session.token)
            raise
        # The requester saw the boss privately: only now may their query be removed.
        query = SearchQuery(session.source_id, session.requester_id, None, session.generation)
        await self._tracker.schedule_search_cleanup(session.channel_id, session.reply_id, query)

    @staticmethod
    def _chosen(session: Session, control: SearchId, values: list[str]) -> int:
        if not control.pick:
            if len(session.offered) != 1:
                raise BossGoneError
            return session.offered[0]
        value = values[0] if values else ""
        if not (value.isascii() and value.isdigit() and len(value) <= 19):
            raise BossGoneError
        if int(value) not in session.offered:
            raise BossGoneError
        return int(value)

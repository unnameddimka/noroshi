"""Snapshots behind the private schedule and reference pages.

Turning a page must not move the time window or reorder the rows, so every page of a view comes
from the state it was opened with. The snapshots live in memory only: they expire, belong to one
member, hold nothing that could be changed, and a restart simply asks the member to reopen.
"""

from __future__ import annotations

import secrets
from collections import OrderedDict
from dataclasses import dataclass
from enum import StrEnum

from noroshi.application.errors import RequestError
from noroshi.application.model import Actor, Overview
from noroshi.application.ports import Clock

PAGE_SECONDS = 15 * 60
MAX_SNAPSHOTS = 200


class ViewKind(StrEnum):
    NEXT = "next"
    SCHEDULE = "schedule"
    REFERENCE = "reference"


class PageGoneError(RequestError):
    """The private page expired, was dropped or belongs to someone else."""


@dataclass(frozen=True, slots=True)
class Snapshot:
    token: str
    user_id: int
    guild_id: int | None
    kind: ViewKind
    overview: Overview
    expires_at: int


class Snapshots:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._items: OrderedDict[str, Snapshot] = OrderedDict()

    def open(self, actor: Actor, kind: ViewKind, overview: Overview) -> Snapshot:
        now = self._clock.now()
        for token, item in list(self._items.items()):
            if now >= item.expires_at:
                del self._items[token]
        while len(self._items) >= MAX_SNAPSHOTS:
            self._items.popitem(last=False)
        snapshot = Snapshot(
            secrets.token_urlsafe(12),
            actor.user_id,
            actor.guild_id,
            kind,
            overview,
            now + PAGE_SECONDS,
        )
        self._items[snapshot.token] = snapshot
        return snapshot

    def get(self, actor: Actor, token: str) -> Snapshot:
        item = self._items.get(token)
        if item is None or self._clock.now() >= item.expires_at:
            raise PageGoneError
        if (item.user_id, item.guild_id) != (actor.user_id, actor.guild_id):
            raise PageGoneError
        return item

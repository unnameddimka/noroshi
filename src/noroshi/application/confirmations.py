"""Single-use confirmations that expire after 120 seconds.

They are deliberately kept in memory: after a restart the user is asked to start again.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from noroshi.application.errors import ConfirmationGoneError, NotAllowedError
from noroshi.application.model import Action, Actor, Binding, MaintenanceReset
from noroshi.domain.limits import CONFIRMATION_SECONDS
from noroshi.domain.schedule import Reason

MAX_PENDING = 1000


@dataclass(frozen=True, slots=True)
class Pending:
    user_id: int
    guild_id: int | None
    action: Action | MaintenanceReset
    binding: Binding | None
    reasons: frozenset[Reason]
    expires_at: int


class Confirmations:
    def __init__(self) -> None:
        self._pending: dict[str, Pending] = {}

    def create(
        self,
        actor: Actor,
        action: Action | MaintenanceReset,
        binding: Binding | None,
        reasons: frozenset[Reason],
        now: int,
    ) -> str:
        self._pending = {t: p for t, p in self._pending.items() if p.expires_at > now}
        while len(self._pending) >= MAX_PENDING:
            del self._pending[next(iter(self._pending))]
        token = secrets.token_urlsafe(12)
        self._pending[token] = Pending(
            actor.user_id, actor.guild_id, action, binding, reasons, now + CONFIRMATION_SECONDS
        )
        return token

    def consume(self, actor: Actor, token: str, now: int) -> Pending:
        """Return the pending action once, to the user who started it."""
        pending = self._pending.get(token)
        if pending is None:
            raise ConfirmationGoneError
        if (pending.user_id, pending.guild_id) != (actor.user_id, actor.guild_id):
            raise NotAllowedError
        del self._pending[token]
        if now >= pending.expires_at:
            raise ConfirmationGoneError
        return pending

    def peek(self, actor: Actor, token: str, now: int) -> Pending:
        """Look at a pending confirmation of this user without using it up."""
        pending = self._pending.get(token)
        if pending is None or now >= pending.expires_at:
            raise ConfirmationGoneError
        if (pending.user_id, pending.guild_id) != (actor.user_id, actor.guild_id):
            raise NotAllowedError
        return pending

    def put_back(self, token: str, pending: Pending) -> None:
        """Undo `consume` after a failure that changed nothing. The expiry is not extended."""
        self._pending[token] = pending

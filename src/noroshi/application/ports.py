"""Contracts the application needs from the outside world."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol

from noroshi.domain.delivery import is_temporary


class Clock(Protocol):
    def now(self) -> int:
        """Current UTC time in whole epoch seconds."""


class SystemClock:
    def now(self) -> int:
        return int(time.time())


@dataclass(frozen=True, slots=True)
class Alert:
    """Everything a five-minute warning needs, read from the current cycle before sending."""

    cycle_id: int
    boss_name: str
    expected_at: int
    probable: bool
    server_label: str
    channel_id: int
    role_id: int | None
    now: int
    # The game's known ordinary probability if it applies to this estimate.
    probability: int | None = None


class DeliveryError(Exception):
    """Something could not be delivered. `category` is a short, secret-free diagnostic.

    `fields` names what Discord objected to in the request, never the content.
    """

    def __init__(
        self, category: str, *, retry_after: float | None = None, fields: tuple[str, ...] = ()
    ) -> None:
        super().__init__(category)
        self.category = category
        self.transient = is_temporary(category)
        self.retry_after = retry_after
        self.fields = fields


class AlertGateway(Protocol):
    def available(self) -> bool:
        """Whether Discord is currently usable."""

    async def send_alert(self, alert: Alert) -> int:
        """Send one alert and return its message ID, or raise DeliveryError."""

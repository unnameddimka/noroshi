"""Shared test doubles. All identifiers are synthetic."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

from noroshi.application.ports import Alert, DeliveryError

GUILD = 1001
OTHER_GUILD = 1002
ADMIN = 2001
PLAYER = 2002
OTHER_PLAYER = 2003
CHANNEL = 3001
PANEL_CHANNEL = 3002
ROLE = 4001
SERVER = "テスト鯖"


def jst(text: str) -> int:
    """Epoch seconds for 'YYYY-MM-DD HH:MM[:SS]' in JST, independent of the code under test."""
    layout = "%Y-%m-%d %H:%M:%S" if text.count(":") == 2 else "%Y-%m-%d %H:%M"
    parsed = datetime.strptime(text, layout).replace(tzinfo=ZoneInfo("Asia/Tokyo"))
    return int(parsed.timestamp())


class FakeClock:
    def __init__(self, now: int | str) -> None:
        self.time = jst(now) if isinstance(now, str) else now

    def now(self) -> int:
        return self.time

    def advance(self, seconds: int) -> int:
        self.time += seconds
        return self.time

    def set(self, text: str) -> int:
        self.time = jst(text)
        return self.time


@dataclass
class FakeAlertGateway:
    """Records alerts; queue errors in `failures` to simulate outages."""

    ready: bool = True
    sent: list[Alert] = field(default_factory=list)
    attempts: int = 0
    failures: list[DeliveryError | Exception] = field(default_factory=list)
    deleted: list[tuple[int, int]] = field(default_factory=list)
    delete_attempts: int = 0
    undeletable: dict[int, DeliveryError] = field(default_factory=dict)
    # While set to an unset event, sending hangs like a slow network.
    gate: asyncio.Event | None = None

    def available(self) -> bool:
        return self.ready

    def connected(self) -> bool:
        return self.ready

    async def delete_own_message(self, channel_id: int, message_id: int) -> None:
        self.delete_attempts += 1
        if error := self.undeletable.get(message_id):
            raise error
        self.deleted.append((channel_id, message_id))

    async def send_alert(self, alert: Alert) -> int:
        self.attempts += 1
        if self.gate is not None:
            await self.gate.wait()
        if self.failures:
            raise self.failures.pop(0)
        self.sent.append(alert)
        return 9000 + len(self.sent)

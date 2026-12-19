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


# Section 3.1 of the specification: each command with its options in order, in both languages.
ALIASES: dict[str, tuple[str, dict[str, str]]] = {
    "次のボス": ("next", {}),
    "一覧": ("list", {"ページ": "page"}),
    "討伐": ("defeat", {"ボス": "boss", "討伐時刻": "defeat_time"}),
    "時刻修正": ("correct", {"ボス": "boss", "出現予定": "appearance_time"}),
    "未出現": ("missed", {"ボス": "boss"}),
    "登録": (
        "add",
        {
            "名前": "name",
            "リスポーン時間": "respawn_hours",
            "出現予定": "appearance_time",
            "討伐待機秒数": "defeat_delay_seconds",
            "初回出現時間": "initial_delay_hours",
            "リセット対象": "maintenance_included",
            "通常出現確率": "appearance_probability_percent",
        },
    ),
    "編集": (
        "edit",
        {
            "ボス": "boss",
            "名前": "name",
            "リスポーン時間": "respawn_hours",
            "討伐待機秒数": "defeat_delay_seconds",
            "デフォルトに戻す": "reset_delay",
            "初回出現時間": "initial_delay_hours",
            "初回時間を未設定に": "clear_initial_delay",
            "リセット対象": "maintenance_included",
            "通常出現確率": "appearance_probability_percent",
            "出現確率を未設定に": "clear_appearance_probability",
        },
    ),
    "削除": ("remove", {"ボス": "boss"}),
    "通知先": ("channel", {"チャンネル": "channel"}),
    "通知ロール": ("role", {"ロール": "role"}),
    "パネル": ("panel", {"チャンネル": "channel"}),
    "リセット": ("reset", {"メンテ終了日時": "maintenance_end"}),
    "ヘルプ": ("help", {}),
}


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

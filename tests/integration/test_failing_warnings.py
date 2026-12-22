"""When warnings count as failing (specification section 4.2, A64)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from noroshi.application.model import BossView
from noroshi.application.ports import DeliveryError
from noroshi.domain.delivery import is_temporary, not_accepted
from noroshi.workers import health as health_module
from tests.integration.rig import Rig
from tests.integration.test_workers import Bench
from tests.support import CHANNEL

REFUSED = "http_400_50035"


@pytest.fixture
async def bench(rig: Rig) -> Bench:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    return Bench(rig)


class Night:
    """Bosses that appear one after the other, ten minutes apart, starting at 13:00."""

    def __init__(self, bench: Bench) -> None:
        self.bench, self.rig = bench, bench.rig
        self.count = 0

    async def boss(self) -> BossView:
        minutes = 60 + 10 * self.count
        self.count += 1
        at = f"2026-12-17 {12 + minutes // 60}:{minutes % 60:02}"
        return await self.rig.add(f"B{self.count}", at, hours=24)

    async def warning(self, *errors: str) -> BossView:
        """One boss whose warning ends with `errors`; the last one is repeated until the end."""
        boss = await self.boss()
        assert boss.expected_at is not None
        self.rig.clock.time = boss.expected_at - 305
        failures = [DeliveryError(error) for error in errors]
        self.bench.gateway.failures = [*failures, *failures[-1:] * 200]
        await self.bench.play(320, step=20)
        self.bench.gateway.failures = []
        return boss

    async def failing(self) -> bool:
        await self.bench.tick()
        state = (await self.rig.tracker.overview()).warnings_failing
        assert self.bench.health.notifications_failing is state
        return state


@pytest.fixture
def night(bench: Bench) -> Night:
    return Night(bench)


@pytest.mark.parametrize(
    "error", [REFUSED, "http_403_50013", "http_404_10003", "unexpected_ValueError"]
)
async def test_a64_three_refused_warnings_in_a_row(night: Night, error: str) -> None:
    for expected in (False, False, True, True):
        await night.warning(error)
        assert await night.failing() is expected
    # Nothing is due for hours, and the state remains, also in a new process.
    night.rig.clock.advance(3600)
    assert await night.failing()
    await night.rig.restart()
    night.bench.build()
    assert await night.failing()
    # The next one that arrives ends it, at once and not only when its window closes.
    boss = await night.boss()
    assert boss.expected_at is not None
    night.rig.clock.time = boss.expected_at + 7200 - 200
    await night.rig.confirm(await night.rig.correct(boss, boss.expected_at + 7200))
    await night.bench.tick()
    assert len(night.bench.gateway.sent) == 1
    assert not await night.failing()


async def test_a64_a_success_in_between_starts_the_count_again(night: Night) -> None:
    await night.warning(REFUSED)
    await night.warning(REFUSED)
    await night.warning()
    assert len(night.bench.gateway.sent) == 1
    await night.warning(REFUSED)
    await night.warning(REFUSED)
    assert not await night.failing()
    await night.warning(REFUSED)
    assert await night.failing()


@pytest.mark.parametrize("error", ["network_OSError", "timeout", "rate_limited", "http_503_0"])
async def test_a64_a_lost_connection_does_not_count(night: Night, error: str) -> None:
    for _ in range(4):
        await night.warning(error)
    assert not await night.failing()
    await night.warning(REFUSED)
    await night.warning(REFUSED)
    await night.warning(error)  # neither a failure nor a success
    assert not await night.failing()
    await night.warning(REFUSED)
    assert await night.failing()


async def test_a64_the_last_attempt_decides(night: Night) -> None:
    for _ in range(3):
        await night.warning("http_503_0", REFUSED)
    assert await night.failing()


async def test_a64_never_attempted_warnings_do_not_count(night: Night) -> None:
    night.bench.gateway.ready = False
    for _ in range(4):
        await night.warning(REFUSED)
    assert night.bench.gateway.attempts == 0
    assert not await night.failing()


@pytest.mark.parametrize(("report_after", "counted"), [(-60, False), (5, True)])
async def test_a64_a_report_counts_only_after_the_window(
    night: Night, report_after: int, counted: bool
) -> None:
    await night.warning(REFUSED)
    await night.warning(REFUSED)
    boss = await night.boss()
    assert boss.expected_at is not None
    night.rig.clock.time = boss.expected_at - 300
    night.bench.gateway.failures = [DeliveryError(REFUSED)] * 200
    await night.bench.play(300 + report_after)
    outcome = await night.rig.defeat_now(boss)
    if not counted:
        await night.rig.confirm(outcome)
    night.rig.clock.advance(600)
    assert await night.failing() is counted


async def test_a64_without_a_channel_nothing_is_reported(night: Night) -> None:
    for _ in range(3):
        await night.warning(REFUSED)
    assert await night.failing()
    await night.rig.execute("UPDATE guild_settings SET notification_channel_id = NULL")
    assert not await night.failing()


async def test_a64_an_old_window_that_closes_late_is_still_ordered(night: Night) -> None:
    """Warnings are sorted by the end of their window, not by when they were recorded."""
    for _ in range(3):
        await night.warning(REFUSED)
    await night.warning()
    await night.rig.execute(
        "UPDATE notification_delivery SET updated_at = updated_at + 99999 WHERE status != 'sent'"
    )
    assert not await night.failing()


async def test_a64_health_reports_it_and_nothing_restarts(night: Night, tmp_path: Path) -> None:
    path = tmp_path / "health.json"
    for _ in range(3):
        await night.warning(REFUSED)
    assert await night.failing()
    health = night.bench.health
    now = night.rig.clock.now()
    health.write(path, now)
    assert health_module.problems(path, now) == [
        "warnings are not being delivered; see the log for the reason"
    ]
    # The report of an earlier release has no such entry.
    report = json.loads(path.read_text(encoding="utf-8"))
    del report["notifications_failing"]
    path.write_text(json.dumps(report), encoding="utf-8")
    assert health_module.problems(path, now) == []


async def test_a64_the_panel_is_refreshed_when_the_state_changes(night: Night) -> None:
    for _ in range(3):
        await night.warning(REFUSED)
    before = night.bench.changes
    await night.bench.tick()
    assert night.bench.changes == before  # announced when it began, not on every tick
    await night.rig.execute("UPDATE notification_delivery SET status = 'sent'")
    await night.bench.tick()
    assert night.bench.changes == before + 1


async def test_a64_one_log_entry_per_refusal(
    night: Night, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    def logged() -> int:
        found = sum(record.message == "alert not delivered" for record in caplog.records)
        caplog.clear()
        return found

    await night.warning(REFUSED)
    await night.warning(REFUSED)
    assert night.bench.gateway.attempts > 5  # retried until the window closed
    assert logged() == 1
    await night.warning("http_403_50013")
    assert logged() == 1
    await night.warning()
    await night.warning("http_403_50013")
    assert logged() == 1


@pytest.mark.parametrize(
    ("category", "temporary", "safe"),
    [
        ("http_400_50035", False, True),
        ("http_403_50013", False, True),
        ("http_404_10003", False, True),
        ("http_408_0", False, False),
        ("http_429_0", True, True),
        ("rate_limited", True, True),
        ("http_500_0", True, False),
        ("http_503_0", True, False),
        ("timeout", True, False),
        ("network_ClientConnectorError", True, True),
        ("network_ClientConnectorDNSError", True, True),
        ("network_ServerDisconnectedError", True, False),
        ("network_ConnectionResetError", True, False),
        ("missing_permissions", False, False),
        ("unexpected_ValueError", False, False),
    ],
)
def test_a19_a64_a65_meaning_of_every_category(category: str, temporary: bool, safe: bool) -> None:
    assert is_temporary(category) is temporary
    assert not_accepted(category) is safe

from __future__ import annotations

import asyncio
import contextlib
import json
import sqlite3
from pathlib import Path

import pytest

from noroshi.application.ports import Alert, DeliveryError
from noroshi.domain.schedule import State
from noroshi.storage import backup
from noroshi.workers import health as health_module
from noroshi.workers import panel as panel_module
from noroshi.workers import scheduler as scheduler_module
from noroshi.workers.health import Health
from noroshi.workers.maintenance import Maintenance
from noroshi.workers.panel import PanelWorker
from noroshi.workers.scheduler import Scheduler, WorkerFailedError, every
from tests.integration.rig import HOUR, Rig
from tests.support import CHANNEL, FakeAlertGateway, jst

DAY = 86_400


class Bench:
    """The scheduler under test, ticked by hand."""

    def __init__(self, rig: Rig) -> None:
        self.rig = rig
        self.gateway = FakeAlertGateway()
        self.changes = 0
        self.build()

    def build(self, fatal_after: float = 120) -> None:
        self.health = Health(started_at=self.rig.clock.now())
        self.scheduler = Scheduler(
            self.rig.tracker,
            self.rig.outbox,
            self.gateway,
            self.rig.clock,
            self.health,
            tick_seconds=0.01,
            on_change=self._changed,
            on_tick=lambda: None,
            panel_kept=contextlib.nullcontext,
            fatal_after=fatal_after,
        )

    def _changed(self) -> None:
        self.changes += 1

    async def tick(self) -> None:
        await self.scheduler.tick()
        await self.scheduler.drain(1)

    async def play(self, seconds: int, step: int = 5) -> None:
        """Let fake time pass with a tick every `step` seconds."""
        for _ in range(seconds // step):
            self.rig.clock.advance(step)
            await self.tick()


@pytest.fixture
async def bench(rig: Rig) -> Bench:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    return Bench(rig)


async def test_a16_alert_starts_within_one_tick_of_the_window(bench: Bench) -> None:
    await bench.rig.add()
    bench.rig.clock.set("2026-12-17 12:54:57")
    await bench.tick()
    assert bench.gateway.sent == []
    await bench.play(5)
    (alert,) = bench.gateway.sent
    assert alert.now == jst("2026-12-17 12:55:02")
    await bench.play(400)
    assert len(bench.gateway.sent) == 1


async def test_a08_a11_a27_unattended_night_stays_on_schedule(bench: Bench) -> None:
    boss = await bench.rig.add()
    await bench.play(4 * HOUR, step=7)
    view = await bench.rig.view(boss)
    # 13:00 + three rounds of one hour and thirty seconds, however late each tick was.
    assert view.expected_at == jst("2026-12-17 16:01:30")
    assert view.probable
    assert [alert.probable for alert in bench.gateway.sent] == [False, True, True, True]
    audit = await bench.rig.scalar(
        "SELECT count(*) FROM action_audit WHERE operation = 'advance' AND actor_id IS NULL"
    )
    assert audit == 3


async def test_a33_advancement_precedes_alerts(bench: Bench) -> None:
    # The next occurrence is less than five minutes away as soon as it becomes current.
    boss = await bench.rig.add(hours=0.05)
    bench.rig.clock.set("2026-12-17 13:00:30")
    await bench.tick()
    (alert,) = bench.gateway.sent
    assert alert.cycle_id == (await bench.rig.view(boss)).cycle_id
    assert alert.expected_at == jst("2026-12-17 13:03:30")


async def test_a19_failing_boss_does_not_delay_others_and_is_retried(bench: Bench) -> None:
    await bench.rig.add("A")
    await bench.rig.add("B")
    bench.gateway.failures = [DeliveryError("http_503", transient=True)]
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.tick()
    assert len(bench.gateway.sent) == 1
    await bench.play(5)
    assert {alert.boss_name for alert in bench.gateway.sent} == {"A", "B"}


async def test_a19_unexpected_error_is_contained(bench: Bench) -> None:
    await bench.rig.add("A")
    await bench.rig.add("B")
    bench.gateway.failures = [RuntimeError("bug")]
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.tick()
    assert len(bench.gateway.sent) == 1
    assert bench.health.database_ok


async def test_a19_outage_attempts_nothing_and_recovers_inside_the_window(bench: Bench) -> None:
    await bench.rig.add()
    bench.gateway.ready = False
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.play(120)
    assert bench.gateway.attempts == 0
    assert bench.health.oldest_pending_warning_at == jst("2026-12-17 12:55")
    bench.gateway.ready = True
    await bench.play(5)
    assert len(bench.gateway.sent) == 1
    await bench.play(5)
    assert bench.health.oldest_pending_warning_at is None


async def test_a18_outage_longer_than_the_window_sends_nothing_stale(bench: Bench) -> None:
    await bench.rig.add()
    bench.gateway.ready = False
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.play(360)
    bench.gateway.ready = True
    await bench.play(60)
    assert bench.gateway.sent == []


@pytest.mark.parametrize(
    ("restart_at", "expected"),
    [("2026-12-17 12:54", 1), ("2026-12-17 12:57", 1), ("2026-12-17 13:00", 0)],
)
async def test_a18_restart_around_the_window(bench: Bench, restart_at: str, expected: int) -> None:
    await bench.rig.add()
    bench.rig.clock.set(restart_at)
    await bench.rig.restart()
    bench.build()
    await bench.play(600)
    current = [a for a in bench.gateway.sent if a.expected_at == jst("2026-12-17 13:00")]
    assert len(current) == expected
    await bench.rig.restart()
    bench.build()
    await bench.play(60)
    assert len(bench.gateway.sent) == expected


async def test_slow_send_is_not_started_twice_and_does_not_block_the_tick(bench: Bench) -> None:
    await bench.rig.add("A")
    bench.gateway.gate = asyncio.Event()
    bench.rig.clock.set("2026-12-17 12:55")
    for _ in range(3):
        async with asyncio.timeout(1):
            await bench.scheduler.tick()
        await asyncio.sleep(0.02)
        bench.rig.clock.advance(60)
    assert bench.gateway.attempts == 1
    bench.gateway.gate.set()
    await bench.scheduler.drain(1)
    assert len(bench.gateway.sent) == 1


async def test_hanging_send_times_out_and_is_retried(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scheduler_module, "SEND_TIMEOUT_SECONDS", 0.02)
    boss = await bench.rig.add()
    bench.gateway.gate = asyncio.Event()
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.tick()
    row = (await bench.rig.rows("SELECT * FROM notification_delivery"))[0]
    assert (row["cycle_id"], row["status"], row["last_error"]) == (
        boss.cycle_id,
        "pending",
        "timeout",
    )
    bench.gateway.gate = None
    await bench.play(5)
    assert len(bench.gateway.sent) == 1


async def test_a20_boss_removed_while_the_alert_is_in_flight(bench: Bench) -> None:
    boss = await bench.rig.add()
    bench.gateway.gate = asyncio.Event()
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.scheduler.tick()
    await asyncio.sleep(0.02)
    await bench.rig.confirm(await bench.rig.correct(boss, "2026-12-17 18:00"))
    bench.gateway.gate.set()
    await bench.play(60)
    assert len(bench.gateway.sent) == 1
    assert (await bench.rig.view(boss)).expected_at == jst("2026-12-17 18:00")


async def test_concurrency_is_bounded(bench: Bench) -> None:
    for index in range(12):
        await bench.rig.add(f"B{index}")
    bench.gateway.gate = asyncio.Event()
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.scheduler.tick()
    async with asyncio.timeout(10):  # however busy the machine is
        while bench.gateway.attempts < scheduler_module.MAX_CONCURRENT_SENDS:
            await asyncio.sleep(0.01)
    await asyncio.sleep(0.1)  # time for one send too many
    assert bench.gateway.attempts == scheduler_module.MAX_CONCURRENT_SENDS
    bench.gateway.gate.set()
    await bench.scheduler.drain(5)
    assert len(bench.gateway.sent) == 12


@pytest.mark.parametrize("seconds", [0, 4])
async def test_a18_rev004_time_is_checked_again_right_before_sending(
    bench: Bench, monkeypatch: pytest.MonkeyPatch, seconds: int
) -> None:
    boss = await bench.rig.add()
    bench.rig.clock.set("2026-12-17 12:59:58")
    original = bench.rig.outbox.begin

    async def slow(cycle_id: int) -> Alert | None:
        alert = await original(cycle_id)
        bench.rig.clock.set(f"2026-12-17 13:00:0{seconds}")
        return alert

    monkeypatch.setattr(bench.rig.outbox, "begin", slow)
    await bench.tick()
    assert bench.gateway.attempts == 0
    monkeypatch.undo()
    await bench.play(60)
    (row,) = await bench.rig.rows(
        "SELECT status, message_id FROM notification_delivery WHERE cycle_id = ?", boss.cycle_id
    )
    assert row == {"status": "expired", "message_id": None}


async def test_rev004_remaining_time_is_taken_right_before_sending(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    await bench.rig.add()
    bench.rig.clock.set("2026-12-17 12:56")
    original = bench.rig.outbox.begin

    async def slow(cycle_id: int) -> Alert | None:
        alert = await original(cycle_id)
        bench.rig.clock.set("2026-12-17 12:58")
        return alert

    monkeypatch.setattr(bench.rig.outbox, "begin", slow)
    await bench.tick()
    (alert,) = bench.gateway.sent
    assert alert.now == jst("2026-12-17 12:58")


async def test_panel_is_requested_only_when_a_state_changes(bench: Bench) -> None:
    await bench.rig.add(delay=60)
    bench.rig.clock.set("2026-12-17 12:59:50")
    await bench.tick()
    assert bench.changes == 0
    await bench.play(10)  # the expected time is reached
    assert bench.changes == 1
    await bench.play(50)
    assert bench.changes == 1
    await bench.play(10)  # the next cycle starts
    assert bench.changes == 2


async def test_a41_temporary_messages_are_deleted_once_when_due(bench: Bench) -> None:
    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7001, 300)
    bench.rig.clock.advance(299)
    await bench.scheduler.clean_up()
    assert bench.gateway.delete_attempts == 0
    bench.rig.clock.advance(1)
    bench.gateway.ready = False
    await bench.scheduler.clean_up()
    assert bench.gateway.deleted == []
    bench.gateway.ready = True
    await bench.scheduler.clean_up()
    await bench.scheduler.clean_up()
    assert bench.gateway.deleted == [(CHANNEL, 7001)]
    assert bench.gateway.delete_attempts == 1


async def cleanup_attempts(bench: Bench, seconds: int) -> list[int]:
    """Run the cleanup worker for a while; return after how many seconds it tried to delete."""
    start, times = bench.rig.clock.now(), []
    for _ in range(seconds // 15):
        before = bench.gateway.delete_attempts
        await bench.scheduler.clean_up()
        if bench.gateway.delete_attempts > before:
            times.append(bench.rig.clock.now() - start)
        bench.rig.clock.advance(15)
    return times


async def test_a42_outages_are_retried_ever_more_rarely(
    bench: Bench, caplog: pytest.LogCaptureFixture
) -> None:
    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7001, 0)
    bench.gateway.undeletable[7001] = DeliveryError("http_503_0", transient=True)
    assert await cleanup_attempts(bench, 900) == [0, 30, 90, 210, 450]
    later = await cleanup_attempts(bench, 6 * HOUR)
    assert later[-1] - later[-2] == HOUR
    assert caplog.text.count("temporary message not deleted") == 1
    del bench.gateway.undeletable[7001]
    bench.rig.clock.advance(HOUR)
    await bench.scheduler.clean_up()
    assert bench.gateway.deleted == [(CHANNEL, 7001)]
    assert await bench.rig.rows("SELECT * FROM feedback_cleanup") == []


async def test_a42_discord_decides_the_earliest_retry(bench: Bench) -> None:
    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7001, 0)
    bench.gateway.undeletable[7001] = DeliveryError("rate_limited", transient=True, retry_after=100)
    assert await cleanup_attempts(bench, 120) == [0, 105]


async def test_a42_missing_permission_keeps_the_record_and_blocks_nothing(bench: Bench) -> None:
    for message_id in range(7001, 7031):  # more than one batch
        await bench.rig.tracker.schedule_cleanup(CHANNEL, message_id, 0)
        bench.gateway.undeletable[message_id] = DeliveryError("http_403_50001", transient=False)
    bench.rig.clock.advance(1)
    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7500, 0)
    await bench.rig.add()
    for _ in range(2):
        await bench.scheduler.clean_up()
    assert bench.gateway.deleted == [(CHANNEL, 7500)]
    assert await bench.rig.scalar("SELECT count(*) FROM feedback_cleanup") == 30
    bench.rig.clock.set("2026-12-17 12:55")
    await bench.tick()
    assert len(bench.gateway.sent) == 1


async def test_a42_hanging_deletion_is_abandoned(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def hang(*_: int) -> None:
        await asyncio.Event().wait()

    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7001, 0)
    monkeypatch.setattr(scheduler_module, "SEND_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(bench.gateway, "delete_own_message", hang)
    await bench.scheduler.clean_up()
    (row,) = await bench.rig.rows("SELECT attempts, last_error FROM feedback_cleanup")
    assert row == {"attempts": 1, "last_error": "timeout"}


async def test_a42_waiting_deletion_survives_restart_and_retention(bench: Bench) -> None:
    await bench.rig.tracker.schedule_cleanup(CHANNEL, 7001, 300)
    await bench.rig.restart()
    bench.build()
    bench.rig.clock.advance(400 * DAY)
    await bench.rig.tracker.prune(90, 7)
    await bench.scheduler.clean_up()
    assert bench.gateway.deleted == [(CHANNEL, 7001)]


async def test_a25_passing_database_trouble_is_survived(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    original, calls = bench.rig.tracker.reconcile_all, 0

    async def flaky() -> int:
        nonlocal calls
        calls += 1
        if calls <= 2:
            raise sqlite3.OperationalError("disk I/O error")
        return await original()

    monkeypatch.setattr(bench.rig.tracker, "reconcile_all", flaky)
    monkeypatch.setattr(scheduler_module.asyncio, "sleep", _no_wait(asyncio.sleep))
    task = asyncio.create_task(bench.scheduler.run())
    while calls < 4:
        await asyncio.wait([task], timeout=0.01)
        assert not task.done()
    assert bench.health.database_ok
    task.cancel()


def _no_wait(original: object) -> object:
    async def sleep(_: float) -> None:
        await original(0)  # type: ignore[operator]

    return sleep


async def test_a25_lasting_database_failure_is_fatal(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken() -> int:
        raise sqlite3.OperationalError("disk I/O error")

    bench.build(fatal_after=0)
    monkeypatch.setattr(bench.rig.tracker, "reconcile_all", broken)
    with pytest.raises(WorkerFailedError):
        await bench.scheduler.run()
    assert not bench.health.database_ok


async def test_independent_work_continues_after_a_failure() -> None:
    calls = 0

    async def work() -> None:
        nonlocal calls
        calls += 1
        raise ValueError("bug")

    task = asyncio.create_task(every(0.001, work, name="test"))
    while calls < 3:
        await asyncio.sleep(0.001)
    assert not task.done()
    task.cancel()


class FakePanel:
    def __init__(self) -> None:
        self.updates = 0
        self.fail = False

    async def publish(self) -> None:
        self.updates += 1
        if self.fail:
            self.fail = False
            raise RuntimeError("bug")


async def test_panel_updates_are_coalesced_and_periodic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(panel_module, "COALESCE_SECONDS", 0.05)
    panel, available = FakePanel(), asyncio.Event()
    worker = PanelWorker(panel, available, refresh_seconds=0.5)
    task = asyncio.create_task(worker.run())
    await asyncio.sleep(0.05)
    assert panel.updates == 0  # Discord is not ready yet
    panel.fail = True
    available.set()
    await asyncio.sleep(0.03)
    assert panel.updates == 1
    for _ in range(5):
        worker.request()
        await asyncio.sleep(0)
    await asyncio.sleep(0.2)
    assert panel.updates == 2
    async with asyncio.timeout(5):
        while panel.updates < 3:
            await asyncio.sleep(0.01)
    task.cancel()


def maintenance(rig: Rig, directory: Path, health: Health) -> Maintenance:
    return Maintenance(
        rig.tracker,
        rig.clock,
        health,
        db_path=rig.path,
        backup_dir=directory,
        backup_days=7,
        history_days=90,
        interaction_days=7,
    )


async def test_a24_one_backup_per_day_is_kept_for_a_week(rig: Rig, tmp_path: Path) -> None:
    health, directory = Health(started_at=0), tmp_path / "backups"
    work = maintenance(rig, directory, health)
    await rig.add()
    for _ in range(12 * 4):
        await work.run_once()
        rig.clock.advance(DAY // 4)
    files = sorted(directory.iterdir())
    assert len(files) == 8  # seven full days and the boundary one
    assert all(backup.verify(path) for path in files)
    assert health.last_backup_at == backup.latest_backup(directory)


async def test_backup_failure_is_reported_and_not_fatal(rig: Rig, tmp_path: Path) -> None:
    blocked = tmp_path / "blocked"
    blocked.write_text("a file, not a directory", encoding="utf-8")
    health = Health(started_at=0)
    await maintenance(rig, blocked, health).run_once()
    assert health.backup_problem
    await maintenance(rig, tmp_path / "backups", health).run_once()
    assert health.backup_problem is None


async def test_a25_health_report_explains_failures(tmp_path: Path) -> None:
    path = tmp_path / "health.json"
    assert "not readable" in health_module.problems(path, 1000)[0]
    health = Health(started_at=1000)
    health.worker_at = health.gateway_at = 1000
    health.database_ok = True
    health.write(path, 1000)
    assert health_module.problems(path, 1030) == []
    assert "seconds old" in health_module.problems(path, 1061)[0]

    health.write(path, 2000)
    stuck = health_module.problems(path, 2000)
    assert len(stuck) == 2
    health.worker_at, health.database_ok = 2000, False
    health.gateway_at = 1900  # a short outage is not a problem yet
    health.write(path, 2000)
    assert health_module.problems(path, 2000) == ["the database is not usable"]
    path.write_text(json.dumps({"updated_at": 2000}), encoding="utf-8")
    assert "not readable" in health_module.problems(path, 2000)[0]


async def test_health_write_failure_is_not_fatal(tmp_path: Path) -> None:
    Health(started_at=0).write(tmp_path / "absent" / "health.json", 0)


async def test_suspended_boss_stays_suspended_during_ticks(bench: Bench) -> None:
    boss = await bench.rig.add()
    bench.rig.clock.set("2026-12-17 13:00:10")
    await bench.rig.confirm(await bench.rig.not_appeared(boss))
    await bench.play(2 * HOUR, step=60)
    assert (await bench.rig.view(boss)).state is State.NOT_APPEARED
    assert bench.gateway.sent == []

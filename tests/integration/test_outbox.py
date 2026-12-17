from __future__ import annotations

import asyncio
import threading

import pytest

from noroshi.application.model import DeleteBoss
from noroshi.application.ports import Alert
from tests.integration.rig import Rig
from tests.support import ADMIN, CHANNEL, ROLE, SERVER, jst


async def status(rig: Rig, cycle_id: int) -> str | None:
    rows = await rig.rows("SELECT status FROM notification_delivery WHERE cycle_id = ?", cycle_id)
    return rows[0]["status"] if rows else None


async def configure(rig: Rig) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    await rig.tracker.set_notification_role(rig.admin(), ROLE)


async def test_a16_alert_is_due_from_five_minutes_before(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:54:59")
    assert await rig.outbox.due() == []
    rig.clock.set("2026-12-17 12:55:00")
    assert await rig.outbox.due() == [boss.cycle_id]
    alert = await rig.outbox.begin(boss.cycle_id)
    assert alert is not None
    assert (alert.boss_name, alert.server_label) == ("タラキン", SERVER)
    assert (alert.channel_id, alert.role_id) == (CHANNEL, ROLE)
    assert alert.expected_at == jst("2026-12-17 13:00")
    assert not alert.probable


async def test_a18_sent_alert_is_never_repeated_after_restart(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(boss.cycle_id)
    await rig.outbox.sent(boss.cycle_id, 9001)
    await rig.restart()
    assert await rig.outbox.due() == []
    assert await rig.outbox.begin(boss.cycle_id) is None


async def test_a18_unfinished_alert_is_retried_after_restart_within_the_window(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(boss.cycle_id)
    await rig.restart()
    rig.clock.set("2026-12-17 12:56")
    assert await rig.outbox.due() == [boss.cycle_id]
    rig.clock.set("2026-12-17 13:00")
    assert await rig.outbox.due() == []
    assert await rig.outbox.begin(boss.cycle_id) is None


async def test_a18_missed_window_is_recorded_and_not_replayed(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:20")
    await rig.tracker.reconcile_all()
    assert await status(rig, boss.cycle_id) == "expired"
    assert await rig.outbox.due() == []
    rig.clock.set("2026-12-17 13:55:30")
    alert = await rig.outbox.begin((await rig.view(boss)).cycle_id)
    assert alert is not None
    assert alert.probable


async def test_a19_backoff_grows_up_to_a_limit(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    waits = []
    for _ in range(5):
        assert await rig.outbox.begin(boss.cycle_id)
        await rig.outbox.failed(boss.cycle_id, "http_503", transient=True)
        wait = 0
        while not await rig.outbox.due():
            rig.clock.advance(1)
            wait += 1
        waits.append(wait)
    assert waits == [5, 10, 20, 40, 40]


async def test_a19_rate_limit_hint_is_honored(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(boss.cycle_id)
    await rig.outbox.failed(boss.cycle_id, "rate_limited", transient=True, retry_after=99.2)
    rig.clock.advance(99)
    assert await rig.outbox.due() == []
    rig.clock.advance(1)
    assert await rig.outbox.due() == [boss.cycle_id]


async def test_a19_missing_channel_keeps_tracking_and_recovers_in_window(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:56")
    assert await rig.outbox.due() == []
    assert await rig.outbox.oldest_unsent_window() == jst("2026-12-17 12:55")
    await configure(rig)
    assert await rig.outbox.due() == [boss.cycle_id]


async def test_a19_new_channel_retries_a_permanent_failure_at_once(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(boss.cycle_id)
    await rig.outbox.failed(boss.cycle_id, "forbidden", transient=False)
    assert await rig.outbox.due() == []
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL + 1)
    assert await rig.outbox.due() == [boss.cycle_id]


async def test_a20_correction_cancels_the_pending_alert(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(boss.cycle_id)
    await rig.outbox.failed(boss.cycle_id, "http_503", transient=True)
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 12:58"))
    assert await status(rig, boss.cycle_id) == "superseded"
    # The corrected estimate is already inside its own window.
    assert await rig.outbox.due() == [view.cycle_id]


async def test_a20_removal_and_defeat_cancel_the_alert(rig: Rig) -> None:
    await configure(rig)
    removed, defeated = await rig.add("A"), await rig.add("B")
    rig.clock.set("2026-12-17 12:55")
    for boss in (removed, defeated):
        await rig.outbox.begin(boss.cycle_id)
    deletion = await rig.tracker.submit(rig.admin(), DeleteBoss(removed.id))
    await rig.confirm(deletion, ADMIN, admin=True)
    await rig.confirm(await rig.defeat_now(defeated))
    for boss in (removed, defeated):
        assert await status(rig, boss.cycle_id) == "superseded"
        assert await rig.outbox.begin(boss.cycle_id) is None
    # A send that was already in flight is recorded as what it was.
    await rig.outbox.sent(removed.cycle_id, 9001)
    assert await status(rig, removed.cycle_id) == "sent"


async def test_a09_non_appearance_leaves_no_alert(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add(hours=0.1)
    rig.clock.set("2026-12-17 13:02")
    provisional = await rig.view(boss)
    assert await rig.outbox.due() == [provisional.cycle_id]
    await rig.outbox.begin(provisional.cycle_id)
    await rig.confirm(await rig.not_appeared(boss))
    assert await status(rig, provisional.cycle_id) == "superseded"
    rig.clock.advance(60)
    assert await rig.outbox.due() == []


async def test_correction_within_the_same_minute_does_not_alert_twice(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:10")
    await rig.defeat_now(boss)  # next estimate 14:00:10
    rig.clock.set("2026-12-17 13:55:20")
    current = await rig.view(boss)
    await rig.outbox.begin(current.cycle_id)
    await rig.outbox.sent(current.cycle_id, 9001)
    await rig.confirm(await rig.correct(boss, "2026-12-17 14:00"))
    assert await rig.outbox.due() == []
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:59"))
    assert await rig.outbox.due() == [view.cycle_id]


async def test_a11_alerts_of_other_bosses_are_independent(rig: Rig) -> None:
    await configure(rig)
    first, second = await rig.add("A"), await rig.add("B")
    rig.clock.set("2026-12-17 12:55")
    await rig.outbox.begin(first.cycle_id)
    await rig.outbox.failed(first.cycle_id, "forbidden", transient=False)
    assert await rig.outbox.due() == [second.cycle_id]


async def begin_after_waiting(rig: Rig, cycle_id: int, until: str) -> Alert | None:
    """Begin an attempt while the database is busy; it gets its turn at `until`."""
    release = threading.Event()
    busy = asyncio.create_task(rig.db.run(lambda _: release.wait(10)))
    await asyncio.sleep(0.02)
    beginning = asyncio.create_task(rig.outbox.begin(cycle_id))
    await asyncio.sleep(0.02)
    rig.clock.set(until)
    release.set()
    await busy
    return await beginning


@pytest.mark.parametrize("until", ["2026-12-17 13:00:00", "2026-12-17 13:00:20"])
async def test_a18_rev004_warning_that_waited_past_the_time_is_dropped(
    rig: Rig, until: str
) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:59:59")
    assert await begin_after_waiting(rig, boss.cycle_id, until) is None
    assert await status(rig, boss.cycle_id) is None  # not even an attempt
    assert await rig.outbox.due() == []


async def test_a16_rev004_warning_that_waited_within_the_window_is_current(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:55")
    alert = await begin_after_waiting(rig, boss.cycle_id, "2026-12-17 12:57")
    assert alert is not None
    assert alert.now == jst("2026-12-17 12:57")


async def test_a20_rev004_correction_made_while_waiting_wins(rig: Rig) -> None:
    await configure(rig)
    boss = await rig.add()
    rig.clock.set("2026-12-17 12:56")
    outcome = await rig.correct(boss, "2026-12-17 18:00")
    release = threading.Event()
    busy = asyncio.create_task(rig.db.run(lambda _: release.wait(10)))
    await asyncio.sleep(0.02)
    correcting = asyncio.create_task(rig.confirm(outcome))
    await asyncio.sleep(0.02)
    beginning = asyncio.create_task(rig.outbox.begin(boss.cycle_id))
    await asyncio.sleep(0.02)
    release.set()
    await busy
    await correcting
    assert await beginning is None

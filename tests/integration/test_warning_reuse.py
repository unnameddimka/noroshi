"""A46: whether a warning already sent still counts after a manual correction."""

from __future__ import annotations

import asyncio

import pytest

from noroshi.application.model import BossView, Unchanged
from noroshi.application.ports import DeliveryError
from tests.integration.rig import Rig
from tests.integration.test_workers import Bench
from tests.support import CHANNEL, jst

MESSAGE = 9001


@pytest.fixture
async def rig(rig: Rig) -> Rig:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    return rig


async def delivery(rig: Rig, cycle_id: int) -> dict[str, object] | None:
    rows = await rig.rows("SELECT * FROM notification_delivery WHERE cycle_id = ?", cycle_id)
    return rows[0] if rows else None


async def warn(rig: Rig, boss: BossView) -> None:
    assert await rig.outbox.begin(boss.cycle_id) is not None
    await rig.outbox.sent(boss.cycle_id, MESSAGE)


async def warned(rig: Rig, at: str = "2026-12-17 13:00:10") -> BossView:
    """An ordinary estimate whose warning was sent; it is 12:56 now."""
    boss = await rig.add(at=at)
    rig.clock.set("2026-12-17 12:56")
    await warn(rig, boss)
    return boss


async def warned_probable(rig: Rig) -> BossView:
    """A probable estimate of 14:00:30 whose warning was sent; it is 13:56 now."""
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:56")
    view = await rig.view(boss)
    assert view.probable
    assert view.expected_at == jst("2026-12-17 14:00:30")
    await warn(rig, view)
    return view


@pytest.mark.parametrize("seconds", ["00", "09", "11", "59"])
async def test_a46_hidden_seconds_reuse_the_sent_warning(rig: Rig, seconds: str) -> None:
    boss = await warned(rig)
    original = await delivery(rig, boss.cycle_id)
    rig.clock.advance(5)
    view = await rig.confirm(await rig.correct(boss, f"2026-12-17 13:00:{seconds}"))

    assert view.cycle_id != boss.cycle_id
    assert view.expected_at == jst(f"2026-12-17 13:00:{seconds}")  # seconds keep counting
    assert await rig.outbox.due() == []
    assert await rig.outbox.begin(view.cycle_id) is None
    inherited = await delivery(rig, view.cycle_id)
    assert inherited is not None
    assert original is not None
    assert (inherited["status"], inherited["attempts"]) == ("sent", 0)
    assert inherited["message_id"] == MESSAGE
    assert inherited["sent_at"] == original["sent_at"]
    assert await delivery(rig, boss.cycle_id) == original  # the history stays

    await rig.restart()
    assert await rig.outbox.due() == []
    assert await rig.outbox.begin(view.cycle_id) is None


async def test_a46_repeated_small_corrections_still_reuse_it(rig: Rig) -> None:
    boss = await warned(rig)
    for seconds in ("20", "30"):
        await rig.confirm(await rig.correct(boss, f"2026-12-17 13:00:{seconds}"))
        assert await rig.outbox.due() == []


@pytest.mark.parametrize("at", ["2026-12-17 12:59:59", "2026-12-17 13:01:00"])
async def test_a46_another_minute_is_warned_about_again(rig: Rig, at: str) -> None:
    boss = await warned(rig)
    view = await rig.confirm(await rig.correct(boss, at))
    assert await delivery(rig, view.cycle_id) is None
    rig.clock.set("2026-12-17 12:56:30")
    assert await rig.outbox.due() == [view.cycle_id]


async def test_a46_same_time_on_another_day_is_warned_about_again(rig: Rig) -> None:
    boss = await warned(rig)
    view = await rig.confirm(await rig.correct(boss, "2026-12-18 13:00:10"))
    assert await rig.outbox.due() == []
    rig.clock.set("2026-12-18 12:55:09")
    assert await rig.outbox.due() == []
    rig.clock.set("2026-12-18 12:55:10")
    assert await rig.outbox.due() == [view.cycle_id]


@pytest.mark.parametrize("seconds", ["30", "00", "45"])
async def test_a46_a31_confirmed_estimate_is_warned_about_again(rig: Rig, seconds: str) -> None:
    probable = await warned_probable(rig)
    original = await delivery(rig, probable.cycle_id)
    view = await rig.confirm(await rig.correct(probable, f"2026-12-17 14:00:{seconds}"))
    assert not view.probable
    assert await delivery(rig, view.cycle_id) is None
    assert await delivery(rig, probable.cycle_id) == original

    await rig.restart()
    assert await rig.outbox.due() == [view.cycle_id]
    alert = await rig.outbox.begin(view.cycle_id)
    assert alert is not None
    assert not alert.probable
    await rig.outbox.sent(view.cycle_id, MESSAGE + 1)
    await rig.restart()
    assert await rig.outbox.due() == []

    # From here on it is an ordinary estimate, so hidden seconds do not matter any more.
    await rig.confirm(await rig.correct(view, "2026-12-17 14:00:50"))
    assert await rig.outbox.due() == []


async def test_a46_a10_recovered_timer_is_warned_about_again(rig: Rig) -> None:
    boss = await warned(rig)
    rig.clock.set("2026-12-17 13:00:15")
    suspended = await rig.confirm(await rig.not_appeared(boss))
    assert suspended.suspended
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:00:40"))
    assert not view.suspended
    assert await rig.outbox.due() == [view.cycle_id]


@pytest.mark.parametrize("earlier", ["none", "unresolved", "failed", "forbidden"])
async def test_a46_only_a_successful_warning_is_reused(rig: Rig, earlier: str) -> None:
    boss = await rig.add(at="2026-12-17 13:00:10")
    rig.clock.set("2026-12-17 12:56")
    if earlier != "none":
        assert await rig.outbox.begin(boss.cycle_id) is not None
    if earlier in ("failed", "forbidden"):
        await rig.outbox.failed(boss.cycle_id, earlier, transient=earlier == "failed")
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:00"))
    assert await delivery(rig, view.cycle_id) is None
    assert await rig.outbox.due() == [view.cycle_id]  # at once, without the old waiting time


async def test_a46_expired_warning_is_not_reused(rig: Rig) -> None:
    boss = await rig.add(at="2026-12-17 13:00:10")
    rig.clock.set("2026-12-17 13:00:15")
    await rig.execute(
        "INSERT INTO notification_delivery (cycle_id, status, updated_at) VALUES (?, 'expired', ?)",
        boss.cycle_id,
        rig.clock.now(),
    )
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:00:40"))
    assert await rig.outbox.due() == [view.cycle_id]


async def test_a46_a18_window_is_respected_to_the_second(rig: Rig) -> None:
    probable = await warned_probable(rig)
    view = await rig.confirm(await rig.correct(probable, "2026-12-17 14:10:20"))
    for moment, due in (
        ("14:05:19", []),
        ("14:05:20", [view.cycle_id]),
        ("14:10:19", [view.cycle_id]),
        ("14:10:20", []),
    ):
        rig.clock.set(f"2026-12-17 {moment}")
        assert await rig.outbox.due() == due, moment
        assert (await rig.outbox.begin(view.cycle_id) is not None) == bool(due), moment
        await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)  # retry at once


async def test_a46_unchanged_estimate_keeps_its_cycle_and_warning(rig: Rig) -> None:
    boss = await warned(rig)
    before = await rig.dump()
    assert isinstance(await rig.correct(boss, boss.expected_at), Unchanged)
    assert await rig.dump() == before


async def test_a46_defeat_report_never_reuses_a_warning(rig: Rig) -> None:
    # One minute respawn: the next estimate can share the displayed minute of the old one.
    boss = await rig.add(at="2026-12-17 13:00:10", hours=1 / 60)
    rig.clock.set("2026-12-17 12:59:30")
    await warn(rig, boss)
    view = await rig.confirm(await rig.defeat_now(boss))
    assert view.expected_at == jst("2026-12-17 13:00:30")
    assert await rig.outbox.due() == [view.cycle_id]


async def test_a46_automatic_advancement_never_reuses_a_warning(rig: Rig) -> None:
    boss = await rig.add(hours=0.01, delay=1)
    rig.clock.set("2026-12-17 12:59:50")
    await warn(rig, boss)
    rig.clock.set("2026-12-17 13:00:10")
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 13:00:37")
    assert await rig.outbox.due() == [view.cycle_id]


# Through the worker that really sends


@pytest.fixture
async def bench(rig: Rig) -> Bench:
    return Bench(rig)


async def test_a46_players_get_one_new_warning_without_the_probable_label(bench: Bench) -> None:
    rig = bench.rig
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:30")
    await bench.tick()
    rig.clock.set("2026-12-17 13:56")
    await bench.tick()
    probable = await rig.view(boss)
    await rig.confirm(await rig.correct(boss, probable.expected_at))
    await bench.play(240)
    assert [alert.probable for alert in bench.gateway.sent] == [True, False]
    assert {alert.expected_at for alert in bench.gateway.sent} == {probable.expected_at}


async def test_a46_hidden_seconds_cause_no_second_message(bench: Bench) -> None:
    rig = bench.rig
    boss = await rig.add(at="2026-12-17 13:00:10")
    rig.clock.set("2026-12-17 12:56")
    await bench.tick()
    await rig.confirm(await rig.correct(boss, "2026-12-17 13:00"))
    await bench.play(235)
    assert len(bench.gateway.sent) == 1


async def test_a46_a20_correction_during_sending_is_warned_about_itself(bench: Bench) -> None:
    """The documented exception: what was already under way can still arrive."""
    rig = bench.rig
    boss = await rig.add(at="2026-12-17 13:00:10")
    bench.gateway.gate = asyncio.Event()
    rig.clock.set("2026-12-17 12:56")
    await bench.scheduler.tick()
    await asyncio.sleep(0.02)
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:00"))
    bench.gateway.gate.set()
    await bench.play(60)
    assert [alert.cycle_id for alert in bench.gateway.sent] == [boss.cycle_id, view.cycle_id]


async def test_a46_a19_failed_first_warning_is_sent_for_the_correction(bench: Bench) -> None:
    rig = bench.rig
    boss = await rig.add(at="2026-12-17 13:00:10")
    bench.gateway.failures = [DeliveryError("http_503", transient=True)]
    rig.clock.set("2026-12-17 12:56")
    await bench.tick()
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 13:00"))
    await bench.play(60)
    assert [alert.cycle_id for alert in bench.gateway.sent] == [view.cycle_id]

"""A56: the ordinary appearance probability is stored, audited and shown, and changes no timer."""

from __future__ import annotations

import json
from typing import Any

import pytest

from noroshi.application.errors import NotAllowedError
from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.schedule import Source
from tests.integration.rig import Rig
from tests.support import CHANNEL, OTHER_GUILD, jst


@pytest.mark.parametrize("percent", [0, 33, 50, 100])
async def test_a56_known_values_survive_a_restart(rig: Rig, percent: int) -> None:
    boss = await rig.add(probability=percent)
    assert boss.appearance_probability_percent == percent
    await rig.restart()
    assert (await rig.view(boss)).appearance_probability_percent == percent


async def test_a56_omitted_value_stays_unknown(rig: Rig) -> None:
    assert (await rig.add()).appearance_probability_percent is None


@pytest.mark.parametrize("percent", [-1, 101, 33.5, "33", True])
async def test_a56_other_values_are_refused(rig: Rig, percent: Any) -> None:
    boss = await rig.add("既存", probability=50)
    before = await rig.dump()
    with pytest.raises(DomainError) as refused:
        await rig.add(probability=percent)
    assert refused.value.code is Invalid.PROBABILITY
    with pytest.raises(DomainError) as refused:
        await rig.tracker.edit(rig.admin(), boss.id, probability=percent)
    assert refused.value.code is Invalid.PROBABILITY
    assert await rig.dump() == before


async def test_a56_edit_is_audited_and_conflicting_options_are_refused(rig: Rig) -> None:
    boss = await rig.add()
    with pytest.raises(DomainError) as refused:
        await rig.tracker.edit(rig.admin(), boss.id, probability=50, clear_probability=True)
    assert refused.value.code is Invalid.PROBABILITY_CONFLICT
    values: list[int | None] = [None]
    for options in ({"probability": 0}, {"probability": 33}, {"clear_probability": True}):
        _, after = await rig.tracker.edit(rig.admin(), boss.id, **options)
        values.append(after.appearance_probability_percent)
    assert values == [None, 0, 33, None]
    audit = await rig.rows("SELECT * FROM action_audit WHERE operation = 'edit' ORDER BY id")
    key = "appearance_probability_percent"
    recorded = [
        (json.loads(r["before_json"])[key], json.loads(r["after_json"])[key]) for r in audit
    ]
    assert recorded == [(None, 0), (0, 33), (33, None)]


async def test_a56_only_administrators_of_this_guild_may_set_it(rig: Rig) -> None:
    boss = await rig.add(probability=50)
    before = await rig.dump()
    with pytest.raises(NotAllowedError):
        await rig.tracker.edit(rig.actor(), boss.id, probability=1)
    with pytest.raises(NotAllowedError):
        await rig.tracker.edit(rig.actor(admin=True, guild=OTHER_GUILD), boss.id, probability=1)
    assert await rig.dump() == before


async def test_a56_unchanged_value_changes_nothing(rig: Rig) -> None:
    boss = await rig.add(probability=50)
    before = await rig.dump()
    old, new = await rig.tracker.edit(rig.admin(), boss.id, probability=50)
    assert old == new
    after = await rig.dump()
    assert (after["bosses"], after["cycles"]) == (before["bosses"], before["cycles"])


@pytest.mark.parametrize("warned", [False, True])
async def test_a56_edit_moves_neither_the_timer_nor_its_warning(rig: Rig, warned: bool) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    boss = await rig.add(probability=10)
    rig.clock.set("2026-12-17 12:56")
    if warned:
        assert await rig.outbox.begin(boss.cycle_id)
        await rig.outbox.sent(boss.cycle_id, 9001)
    before = await rig.dump()
    due = await rig.outbox.due()
    _, after = await rig.tracker.edit(rig.admin(), boss.id, probability=0)
    assert (after.cycle_id, after.expected_at, after.effective_delay_seconds) == (
        boss.cycle_id,
        boss.expected_at,
        boss.effective_delay_seconds,
    )
    later = await rig.dump()
    for table in ("cycles", "notification_delivery", "guild_settings"):
        assert later[table] == before[table]
    assert await rig.outbox.due() == due == ([] if warned else [boss.cycle_id])


async def test_a56_a57_value_applies_only_to_ordinary_respawns(rig: Rig) -> None:
    """Every way an estimate can come about, ending with the first one after maintenance."""
    boss = await rig.add(probability=33, initial=1)
    seen = []

    async def note() -> None:
        view = await rig.view(boss)
        assert view.appearance_probability_percent == 33  # the catalog keeps it throughout
        seen.append((view.source, view.occurrence_probability))

    await note()
    await rig.correct(boss, "2026-12-17 12:30")
    await rig.confirm(await rig.correct(boss, "2026-12-17 12:31"))
    await note()
    rig.clock.set("2026-12-17 12:31:30")
    await rig.tracker.reconcile_all()
    await note()
    rig.clock.set("2026-12-17 13:31:40")
    await rig.defeat_now(boss)
    await note()
    rig.clock.set("2026-12-17 14:00")
    await rig.reset("2026-12-17 13:50")
    await note()
    rig.clock.set("2026-12-17 14:50:10")
    await rig.defeat_now(boss)
    await note()
    assert seen == [
        (Source.INITIAL, None),
        (Source.MANUAL_ESTIMATE, None),
        (Source.ASSUMED_DEFEAT, 33),
        (Source.REPORTED_DEFEAT, 33),
        (Source.MAINTENANCE_RESET, None),
        (Source.REPORTED_DEFEAT, 33),
    ]


async def test_a56_a60_warning_carries_the_applicable_value(rig: Rig) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    boss = await rig.add(probability=0)
    rig.clock.set("2026-12-17 12:56")
    first = await rig.outbox.begin(boss.cycle_id)
    assert first is not None
    assert first.probability is None  # an initial estimate
    rig.clock.set("2026-12-17 13:00:10")
    await rig.defeat_now(boss)
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 14:00:10")
    rig.clock.set("2026-12-17 13:56")
    second = await rig.outbox.begin(view.cycle_id)
    assert second is not None
    assert second.probability == 0  # zero is a known value

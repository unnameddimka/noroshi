"""Pending actions across automatic advancement and human changes (A33, A37, A38)."""

from __future__ import annotations

import asyncio

import pytest

from noroshi.application.errors import BossGoneError, ConfirmationGoneError, StaleActionError
from noroshi.application.model import BossView, Committed, ConfirmationNeeded, DeleteBoss
from noroshi.domain.schedule import Reason, State
from tests.integration.rig import HOUR, Rig
from tests.support import ADMIN, PLAYER, jst


async def test_a37_selection_made_before_the_fight_survives_the_advance(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    shown = (await rig.view(boss)).binding
    rig.clock.set("2026-12-17 13:03")
    await rig.tracker.reconcile_all()
    outcome = await rig.defeat_now(boss, binding=shown)
    assert isinstance(outcome, Committed)
    assert outcome.boss.expected_at == jst("2026-12-17 15:03")


async def test_a37_confirmation_survives_and_keeps_its_target(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    rig.clock.set("2026-12-17 13:00:20")
    outcome = await rig.not_appeared(boss)
    rig.clock.set("2026-12-17 13:00:40")
    await rig.tracker.reconcile_all()
    view = await rig.confirm(outcome)
    assert view.state is State.NOT_APPEARED
    assert view.cycle_id == boss.cycle_id


async def test_a37_correction_survives_with_its_frozen_time(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    rig.clock.set("2026-12-17 13:00:20")
    outcome = await rig.correct(boss, "2026-12-17 14:30")
    rig.clock.set("2026-12-17 13:00:40")
    await rig.tracker.reconcile_all()
    view = await rig.confirm(outcome)
    assert view.expected_at == jst("2026-12-17 14:30")
    assert not view.probable


async def test_a37_unacknowledged_condition_requires_confirmation(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    binding = (await rig.view(boss)).binding
    rig.clock.set("2026-12-17 13:05")
    await rig.tracker.reconcile_all()
    outcome = await rig.defeat_at(boss, "2026-12-17 12:55", binding=binding)
    assert isinstance(outcome, ConfirmationNeeded)
    assert outcome.reasons == {Reason.EARLY_DEFEAT}
    assert outcome.binding.occurrence_id == binding.occurrence_id
    assert (await rig.confirm(outcome)).expected_at == jst("2026-12-17 14:55")


async def test_a37_expiry_is_not_extended_by_the_advance(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:20")
    outcome = await rig.not_appeared(boss)
    assert isinstance(outcome, ConfirmationNeeded)
    rig.clock.advance(120)
    await rig.tracker.reconcile_all()
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm(rig.actor(), outcome.token)


@pytest.mark.parametrize("change", ["defeat", "correct", "edit", "non_appearance"])
async def test_a38_intervening_human_change_invalidates(rig: Rig, change: str) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:10")
    binding = (await rig.view(boss)).binding
    if change == "defeat":
        await rig.defeat_now(boss)  # by the same player
    elif change == "correct":
        await rig.confirm(await rig.correct(boss, "2026-12-17 13:30"))
    elif change == "edit":
        await rig.tracker.edit(rig.admin(), boss.id, name="改名")
    else:
        await rig.confirm(await rig.not_appeared(boss))
    state = await rig.dump()
    with pytest.raises(StaleActionError) as caught:
        await rig.defeat_now(boss, binding=binding)
    assert caught.value.boss == await rig.view(boss)
    assert await rig.dump() == state


async def test_a38_unchanged_edit_is_not_an_intervening_change(rig: Rig) -> None:
    boss = await rig.add()
    binding = (await rig.view(boss)).binding
    await rig.tracker.edit(rig.admin(), boss.id, name=boss.name)
    rig.clock.set("2026-12-17 13:00:10")
    assert isinstance(await rig.defeat_now(boss, binding=binding), Committed)


async def test_a38_deletion_invalidates(rig: Rig) -> None:
    boss = await rig.add()
    binding = (await rig.view(boss)).binding
    deletion = await rig.tracker.submit(rig.admin(), DeleteBoss(boss.id))
    await rig.confirm(deletion, ADMIN, admin=True)
    with pytest.raises(BossGoneError):
        await rig.defeat_now(boss, binding=binding)


@pytest.mark.parametrize("stepwise", [True, False], ids=["one by one", "compact catch-up"])
async def test_a38_advancing_beyond_the_occurrence_invalidates(rig: Rig, stepwise: bool) -> None:
    boss = await rig.add()
    binding = (await rig.view(boss)).binding
    rig.clock.set("2026-12-17 13:00:30")
    for _ in range(2):
        if stepwise:
            await rig.tracker.reconcile_all()
        rig.clock.advance(HOUR + 30)
    with pytest.raises(StaleActionError):
        await rig.defeat_now(boss, binding=binding)


async def test_a38_non_appearance_is_never_retargeted(rig: Rig) -> None:
    boss = await rig.add(hours=1 / 60)
    rig.clock.set("2026-12-17 13:00:10")
    outcome = await rig.not_appeared(boss)
    assert isinstance(outcome, ConfirmationNeeded)
    rig.clock.set("2026-12-17 13:02:05")  # two advances later, but within 120 seconds
    with pytest.raises(StaleActionError):
        await rig.tracker.confirm(rig.actor(), outcome.token)
    assert (await rig.view(boss)).state is not State.NOT_APPEARED


async def report_from_card(rig: Rig, card: BossView, opened: int) -> ConfirmationNeeded:
    """Press the non-appearance button of a card that was opened at `opened`."""
    outcome = await rig.not_appeared(card, binding=card.non_appearance_binding(opened))
    assert isinstance(outcome, ConfirmationNeeded)
    return outcome


@pytest.mark.parametrize(
    ("hours", "pressed"),
    [
        (12, "2026-12-17 13:00:20"),  # not advanced yet
        (12, "2026-12-17 13:00:30"),  # advanced at this very moment
        (12, "2026-12-18 01:00:29"),  # the next occurrence is still ahead
        (12, "2026-12-18 01:00:30"),  # the next occurrence has elapsed as well
        (12, "2026-12-18 01:00:59"),
        (0.01, "2026-12-17 13:01:10"),  # Review 001: the next occurrence elapsed at 13:01:06
    ],
)
async def test_a37_rev001_card_keeps_its_occurrence(rig: Rig, hours: float, pressed: str) -> None:
    boss = await rig.add(hours=hours)
    opened = rig.clock.set("2026-12-17 13:00:10")
    card = await rig.view(boss)
    rig.clock.set(pressed)
    outcome = await report_from_card(rig, card, opened)
    assert outcome.target_at == jst("2026-12-17 13:00")
    view = await rig.confirm(outcome)
    assert view.state is State.NOT_APPEARED
    assert (view.cycle_id, view.expected_at) == (card.cycle_id, jst("2026-12-17 13:00"))


@pytest.mark.parametrize("hours", [12, 0.01])
async def test_a38_rev001_card_is_refused_beyond_its_occurrence(rig: Rig, hours: float) -> None:
    boss = await rig.add(hours=hours)
    opened = rig.clock.set("2026-12-17 13:00:10")
    card = await rig.view(boss)
    rig.clock.set("2026-12-18 01:01:00" if hours == 12 else "2026-12-17 13:01:36")
    with pytest.raises(StaleActionError):
        await report_from_card(rig, card, opened)
    assert (await rig.view(boss)).state is not State.NOT_APPEARED


async def test_a38_rev001_card_of_a_provisional_time_keeps_the_elapsed_one(rig: Rig) -> None:
    """While the next time is ahead, the report concerns the occurrence before it, and still does
    when the button is pressed after that next time."""
    boss = await rig.add()
    opened = rig.clock.set("2026-12-17 13:20")
    card = await rig.view(boss)
    assert card.expected_at == jst("2026-12-17 14:00:30")
    for pressed in ("2026-12-17 13:21", "2026-12-17 14:00:40"):
        rig.clock.set(pressed)
        outcome = await report_from_card(rig, card, opened)
        assert outcome.target_at == jst("2026-12-17 13:00")
    rig.clock.set("2026-12-17 14:01:00")
    with pytest.raises(StaleActionError):
        await rig.tracker.confirm(rig.actor(), outcome.token)
    with pytest.raises(StaleActionError):
        await report_from_card(rig, card, opened)


async def test_rev001_new_report_concerns_the_latest_elapsed_occurrence(rig: Rig) -> None:
    boss = await rig.add()
    for now, target in (
        ("2026-12-17 13:20", "2026-12-17 13:00"),
        ("2026-12-17 14:00:40", "2026-12-17 14:00:30"),
    ):
        rig.clock.set(now)
        outcome = await rig.not_appeared(boss)
        assert isinstance(outcome, ConfirmationNeeded)
        assert outcome.target_at == jst(target)


async def test_deletion_confirmation_keeps_the_strict_revision_check(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:20")
    deletion = await rig.tracker.submit(rig.admin(), DeleteBoss(boss.id))
    assert isinstance(deletion, ConfirmationNeeded)
    rig.clock.set("2026-12-17 13:00:40")
    await rig.tracker.reconcile_all()
    with pytest.raises(StaleActionError):
        await rig.tracker.confirm(rig.admin(), deletion.token)


async def test_a33_report_before_the_deadline_prevents_the_advance(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:29")
    await rig.defeat_now(boss)
    rig.clock.set("2026-12-17 13:00:35")
    assert await rig.tracker.reconcile_all() == 0
    assert not (await rig.view(boss)).probable


async def test_a15_a33_concurrent_reports_and_worker_commit_exactly_one(rig: Rig) -> None:
    boss = await rig.add()
    binding = (await rig.view(boss)).binding
    rig.clock.set("2026-12-17 13:00:30")
    results = await asyncio.gather(
        *(rig.defeat_now(boss, binding=binding) for _ in range(5)),
        *(rig.tracker.reconcile_all() for _ in range(5)),
        return_exceptions=True,
    )
    assert sum(isinstance(result, Committed) for result in results) == 1
    assert sum(isinstance(result, StaleActionError) for result in results) == 4
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 14:00:30")
    assert not view.probable
    assert view.human_revision == boss.human_revision + 1
    audit = await rig.rows("SELECT operation, actor_id FROM action_audit ORDER BY id")
    assert audit.count({"operation": "defeat", "actor_id": PLAYER}) == 1
    assert sum(row["operation"] == "advance" for row in audit) <= 1

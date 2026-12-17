from __future__ import annotations

from typing import Any

import pytest

from noroshi.application.errors import BossGoneError, ConfirmationGoneError, NotAllowedError
from noroshi.application.model import (
    Committed,
    ConfirmationNeeded,
    DeleteBoss,
    Duplicate,
    Unchanged,
)
from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.schedule import Reason, State
from tests.integration.rig import HOUR, Rig
from tests.support import ADMIN, OTHER_GUILD, OTHER_PLAYER, PLAYER, jst


async def test_a02_registration_is_durable(rig: Rig) -> None:
    boss = await rig.add("ﾀﾗｷﾝ", "2026-12-17 13:00", hours=1.5)
    await rig.restart()
    stored = await rig.view(boss)
    assert stored.name == "ﾀﾗｷﾝ"
    assert stored.respawn_seconds == 5400
    assert stored.expected_at == jst("2026-12-17 13:00")
    assert stored.state is State.EXPECTED
    assert not stored.probable


@pytest.mark.parametrize("name", ["タラキン", "ﾀﾗｷﾝ", " タラキン "])
async def test_a03_normalized_duplicate_is_rejected_without_mutation(rig: Rig, name: str) -> None:
    await rig.add("タラキン")
    before = await rig.dump()
    with pytest.raises(DomainError) as caught:
        await rig.add(name)
    assert caught.value.code is Invalid.NAME_DUPLICATE
    assert await rig.dump() == before


async def test_a06_defeat_now(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:17")
    outcome = await rig.defeat_now(boss)
    assert isinstance(outcome, Committed)
    assert outcome.boss.expected_at == jst("2026-12-17 14:00:17")
    assert outcome.boss.cycle_id != boss.cycle_id
    assert not outcome.boss.probable
    assert outcome.boss.last_defeat_at == jst("2026-12-17 13:00:17")


async def test_a07_past_defeat_uses_the_entered_time(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    rig.clock.set("2026-12-17 13:20")
    outcome = await rig.defeat_at(boss, "2026-12-17 13:05")
    assert isinstance(outcome, Committed)
    assert outcome.boss.expected_at == jst("2026-12-17 15:05")


async def test_a08_a27_assumed_defeat_is_exact_and_kept_apart_from_reports(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:29")
    assert (await rig.view(boss)).state is State.POSSIBLY_APPEARED
    rig.clock.set("2026-12-17 13:00:47")
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 14:00:30")
    assert view.probable
    assert view.last_defeat_at is None
    cycle = (await rig.rows("SELECT * FROM cycles WHERE id = ?", view.cycle_id))[0]
    assert cycle["assumed_defeat_at"] == jst("2026-12-17 13:00:30")
    assert cycle["reported_defeat_at"] is None


async def test_a11_probable_flag_survives_consecutive_cycles_per_boss(rig: Rig) -> None:
    boss = await rig.add("A")
    suspended = await rig.add("B")
    rig.clock.set("2026-12-17 13:00:10")
    await rig.confirm(await rig.not_appeared(suspended))
    for _ in range(3):
        rig.clock.advance(HOUR + 30)
        await rig.tracker.reconcile_all()
        assert (await rig.view(boss)).probable
    other = await rig.view(suspended)
    assert other.state is State.NOT_APPEARED
    assert other.expected_at == jst("2026-12-17 13:00")


async def test_a09_non_appearance_before_advancement(rig: Rig) -> None:
    boss = await rig.add()
    with pytest.raises(DomainError) as early:
        await rig.not_appeared(boss)
    assert early.value.code is Invalid.NOT_YET_EXPECTED
    rig.clock.set("2026-12-17 13:00:05")
    outcome = await rig.not_appeared(boss)
    assert isinstance(outcome, ConfirmationNeeded)
    assert outcome.target_at == jst("2026-12-17 13:00")
    view = await rig.confirm(outcome)
    assert view.state is State.NOT_APPEARED
    rig.clock.advance(10 * HOUR)
    await rig.restart()
    assert (await rig.view(boss)).state is State.NOT_APPEARED
    with pytest.raises(DomainError) as again:
        await rig.not_appeared(boss)
    assert again.value.code is Invalid.ALREADY_SUSPENDED


async def test_a09_non_appearance_after_advancement_targets_the_elapsed_one(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:10")
    provisional = await rig.view(boss)
    outcome = await rig.not_appeared(boss)
    assert isinstance(outcome, ConfirmationNeeded)
    assert outcome.target_at == jst("2026-12-17 13:00")
    view = await rig.confirm(outcome)
    assert view.state is State.NOT_APPEARED
    assert view.cycle_id == boss.cycle_id
    assert view.expected_at == jst("2026-12-17 13:00")
    row = (await rig.rows("SELECT * FROM cycles WHERE id = ?", boss.cycle_id))[0]
    assert row["non_appearance_at"] == jst("2026-12-17 13:10")
    assert row["non_appearance_actor_id"] == PLAYER
    old = (await rig.rows("SELECT * FROM cycles WHERE id = ?", provisional.cycle_id))[0]
    assert old["superseded_reason"] == "non_appearance"


async def test_a10_recovery_by_defeat_or_estimate(rig: Rig) -> None:
    first, second = await rig.add("A"), await rig.add("B")
    rig.clock.set("2026-12-17 13:00:05")
    for boss in (first, second):
        await rig.confirm(await rig.not_appeared(boss))
    rig.clock.set("2026-12-17 13:30")
    outcome = await rig.defeat_now(first)
    assert isinstance(outcome, Committed)
    assert outcome.boss.state is State.EXPECTED
    assert outcome.boss.expected_at == jst("2026-12-17 14:30")
    view = await rig.confirm(await rig.correct(second, "2026-12-17 15:00"))
    assert view.state is State.EXPECTED
    assert view.expected_at == jst("2026-12-17 15:00")
    assert view.last_defeat_at is None


async def test_a12_edit_keeps_the_estimate_and_applies_later(rig: Rig) -> None:
    boss = await rig.add()
    before, after = await rig.tracker.edit(rig.admin(), boss.id, name="新しい名前", respawn=7200)
    assert (before.name, after.name) == ("タラキン", "新しい名前")
    assert after.expected_at == boss.expected_at
    assert after.cycle_id == boss.cycle_id
    rig.clock.set("2026-12-17 13:00:30")
    assert (await rig.view(boss)).expected_at == jst("2026-12-17 15:00:30")


async def test_a13_only_administrators_change_definitions_and_settings(rig: Rig) -> None:
    boss = await rig.add()
    before = await rig.dump()
    tracker, player = rig.tracker, rig.actor
    for call in (
        tracker.register(player(), "X", 60, jst("2026-12-17 13:00"), None),
        tracker.edit(player(), boss.id, name="X"),
        tracker.submit(player(), DeleteBoss(boss.id)),
        tracker.set_notification_channel(player(), 1),
        tracker.set_notification_role(player(), None),
        tracker.set_dashboard(player(), 1, 1, 1),
    ):
        with pytest.raises(NotAllowedError):
            await call
    assert await rig.dump() == before


async def test_a13_permission_is_rechecked_when_confirming(rig: Rig) -> None:
    boss = await rig.add()
    outcome = await rig.tracker.submit(rig.admin(), DeleteBoss(boss.id))
    assert isinstance(outcome, ConfirmationNeeded)
    with pytest.raises(NotAllowedError):
        await rig.tracker.confirm(rig.actor(ADMIN, admin=False), outcome.token)
    assert (await rig.view(boss)).id == boss.id


@pytest.mark.parametrize("guild", [None, OTHER_GUILD])
async def test_a23_other_guilds_and_direct_messages_are_refused(
    rig: Rig, guild: int | None
) -> None:
    boss = await rig.add()
    actor = rig.actor(ADMIN, admin=True, guild=guild)
    for call in (
        rig.tracker.search(actor, ""),
        rig.tracker.boss(actor, boss.id),
        rig.tracker.submit(actor, DeleteBoss(boss.id)),
        rig.tracker.edit(actor, boss.id, name="X"),
    ):
        with pytest.raises(NotAllowedError):
            await call


async def test_a23_hostile_text_is_only_data(rig: Rig) -> None:
    name = "'; DROP TABLE bosses; -- @everyone"
    boss = await rig.add(name)
    assert (await rig.view(boss)).name == name
    assert [b.id for b in await rig.tracker.search(rig.actor(), "'; drop")] == [boss.id]
    assert await rig.tracker.search(rig.actor(), "%") == []


async def test_a14_cancel_and_expiry_change_nothing(rig: Rig) -> None:
    boss = await rig.add()
    before = await rig.dump()
    cancelled = await rig.correct(boss, "2026-12-17 18:00")
    assert isinstance(cancelled, ConfirmationNeeded)
    await rig.tracker.cancel(rig.actor(), cancelled.token)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm(rig.actor(), cancelled.token)

    expired = await rig.correct(boss, "2026-12-17 18:00")
    assert isinstance(expired, ConfirmationNeeded)
    rig.clock.advance(120)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm(rig.actor(), expired.token)
    assert await rig.dump() == before


async def test_a14_confirmation_belongs_to_its_user_and_is_single_use(rig: Rig) -> None:
    boss = await rig.add()
    outcome = await rig.correct(boss, "2026-12-17 18:00")
    assert isinstance(outcome, ConfirmationNeeded)
    with pytest.raises(NotAllowedError):
        await rig.tracker.confirm(rig.actor(OTHER_PLAYER), outcome.token)
    rig.clock.advance(119)
    await rig.confirm(outcome)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm(rig.actor(), outcome.token)


async def test_a15_duplicate_interaction_is_applied_once(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:10")
    actor = rig.actor()
    assert isinstance(await rig.defeat_now(boss, actor=actor), Committed)
    state = await rig.dump()
    rig.clock.advance(60)
    assert isinstance(await rig.defeat_now(boss, actor=actor), Duplicate)
    await rig.restart()
    assert isinstance(await rig.defeat_now(boss, actor=actor), Duplicate)
    assert await rig.dump() == state


async def test_a15_second_report_of_the_same_kill_needs_confirmation(rig: Rig) -> None:
    boss = await rig.add()
    rig.clock.set("2026-12-17 13:00:10")
    await rig.defeat_now(boss)
    rig.clock.advance(5)
    outcome = await rig.defeat_now(boss)
    assert isinstance(outcome, ConfirmationNeeded)
    assert outcome.reasons == {Reason.EARLY_DEFEAT}


async def test_a28_delay_override_applies_to_new_cycles_only(rig: Rig) -> None:
    boss = await rig.add()
    _, after = await rig.tracker.edit(rig.admin(), boss.id, delay=600)
    assert (after.effective_delay_seconds, after.cycle_delay_seconds) == (600, 30)
    rig.clock.set("2026-12-17 13:00:30")
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 14:00:30")
    assert view.cycle_delay_seconds == 600
    _, cleared = await rig.tracker.edit(rig.admin(), boss.id, reset_delay=True)
    assert cleared.delay_override_seconds is None
    assert (cleared.effective_delay_seconds, cleared.cycle_delay_seconds) == (30, 600)
    rig.clock.set("2026-12-17 14:10:29")
    assert (await rig.view(boss)).cycle_id == view.cycle_id
    rig.clock.set("2026-12-17 14:10:30")
    assert (await rig.view(boss)).expected_at == jst("2026-12-17 15:10:30")


async def test_a28_changed_global_default_keeps_the_running_deadline(rig: Rig) -> None:
    boss = await rig.add()
    await rig.restart(default_delay=300)
    rig.clock.set("2026-12-17 13:00:30")
    view = await rig.view(boss)
    assert view.expected_at == jst("2026-12-17 14:00:30")
    assert view.cycle_delay_seconds == 300


@pytest.mark.parametrize(
    ("values", "code"),
    [
        ({"delay": 0}, Invalid.DELAY),
        ({"delay": -1}, Invalid.DELAY),
        ({"delay": 60, "reset_delay": True}, Invalid.DELAY_CONFLICT),
        ({}, Invalid.NOTHING_TO_EDIT),
        ({"name": "別のボス"}, Invalid.NAME_DUPLICATE),
    ],
)
async def test_a28_invalid_edits_are_rejected(
    rig: Rig, values: dict[str, Any], code: Invalid
) -> None:
    boss = await rig.add()
    await rig.add("別のボス")
    before = await rig.dump()
    with pytest.raises(DomainError) as caught:
        await rig.tracker.edit(rig.admin(), boss.id, **values)
    assert caught.value.code is code
    assert await rig.dump() == before


async def test_a29_a34_long_downtime_is_compact_and_stays_reportable(rig: Rig) -> None:
    boss = await rig.add(hours=1 / HOUR, delay=1)
    await rig.restart()
    rig.clock.set("2027-12-17 13:00")
    rows_before = await rig.scalar("SELECT count(*) FROM cycles")
    view = await rig.view(boss)
    assert await rig.scalar("SELECT count(*) FROM cycles") == rows_before + 2
    assert await rig.scalar("SELECT count(*) FROM action_audit WHERE operation = 'advance'") == 1
    assert view.probable
    assert view.basis_expected_at == view.expected_at - 2
    state = await rig.dump()
    await rig.tracker.reconcile_all()
    await rig.restart()
    await rig.tracker.reconcile_all()
    assert await rig.dump() == state
    assert (await rig.confirm(await rig.not_appeared(boss))).state is State.NOT_APPEARED


async def test_a30_late_report_replaces_the_provisional_estimate(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    rig.clock.set("2026-12-17 13:06")
    assert (await rig.view(boss)).probable
    outcome = await rig.defeat_now(boss)
    assert isinstance(outcome, Committed)
    assert outcome.boss.expected_at == jst("2026-12-17 15:06")
    assert not outcome.boss.probable


async def test_a30_backdated_report_still_needs_confirmation(rig: Rig) -> None:
    boss = await rig.add(hours=2)
    rig.clock.set("2026-12-17 13:06")
    outcome = await rig.defeat_at(boss, "2026-12-17 12:50")
    assert isinstance(outcome, ConfirmationNeeded)
    assert outcome.reasons == {Reason.EARLY_DEFEAT}
    assert (await rig.confirm(outcome)).expected_at == jst("2026-12-17 14:50")


async def test_defeat_long_ago_is_caught_up_and_marked_probable(rig: Rig) -> None:
    boss = await rig.add(at="2026-12-17 13:00")
    rig.clock.set("2026-12-17 12:30")
    view = await rig.confirm(await rig.defeat_at(boss, "2026-12-17 11:00"))
    assert view.probable
    assert view.expected_at == jst("2026-12-17 13:00:30")
    assert view.last_defeat_at == jst("2026-12-17 11:00")


async def test_a31_equal_estimate_resets_only_probable_or_suspended(rig: Rig) -> None:
    boss = await rig.add()
    before = await rig.dump()
    assert isinstance(await rig.correct(boss, boss.expected_at), Unchanged)
    assert await rig.dump() == before

    rig.clock.set("2026-12-17 13:10")
    probable = await rig.view(boss)
    view = await rig.confirm(await rig.correct(boss, probable.expected_at))
    assert view.expected_at == probable.expected_at
    assert not view.probable
    assert view.cycle_id != probable.cycle_id
    assert await rig.scalar("SELECT count(*) FROM cycles WHERE reported_defeat_at NOT NULL") == 0


async def test_a31_past_correction_catches_up(rig: Rig) -> None:
    boss = await rig.add(at="2026-12-17 18:00")
    view = await rig.confirm(await rig.correct(boss, "2026-12-17 10:00"))
    assert view.probable
    # 10:00 and 11:00:30 have passed with their 30-second waits.
    assert view.expected_at == jst("2026-12-17 12:01")


async def test_removed_boss_is_untracked_audited_and_its_name_is_free(rig: Rig) -> None:
    boss = await rig.add()
    outcome = await rig.tracker.submit(rig.admin(), DeleteBoss(boss.id))
    await rig.confirm(outcome, ADMIN, admin=True)
    for call in (rig.view(boss), rig.defeat_now(boss)):
        with pytest.raises(BossGoneError):
            await call
    operations = [row["operation"] for row in await rig.rows("SELECT operation FROM action_audit")]
    assert operations == ["register", "delete"]
    assert (await rig.add()).id != boss.id


async def test_database_failure_rolls_back_the_whole_change(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    boss = await rig.add()
    outcome = await rig.correct(boss, "2026-12-17 18:00")
    assert isinstance(outcome, ConfirmationNeeded)
    before = await rig.dump()

    def fail(*_: object, **__: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr("noroshi.storage.repository.Repository.mark_processed", fail)
        with pytest.raises(OSError, match="disk full"):
            await rig.tracker.confirm(rig.actor(), outcome.token)
    assert await rig.dump() == before
    # Nothing was applied, so the same confirmation may be tried again before it expires.
    assert (await rig.confirm(outcome)).expected_at == jst("2026-12-17 18:00")


async def test_one_failing_boss_does_not_stop_the_others(rig: Rig) -> None:
    broken, healthy = await rig.add("A"), await rig.add("B")
    await rig.execute("UPDATE bosses SET respawn_seconds = ? WHERE id = ?", 2**40, broken.id)
    rig.clock.set("2026-12-17 13:05")
    assert await rig.tracker.reconcile_all() == 1
    overview = await rig.tracker.overview()
    assert {b.id: b.probable for b in overview.bosses} == {broken.id: False, healthy.id: True}


async def test_settings_survive_restart_and_redeploy(rig: Rig) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), 3001)
    await rig.tracker.set_notification_role(rig.admin(), 4001)
    await rig.restart()
    await rig.tracker.ensure_guild("別サーバー")
    settings = await rig.tracker.settings()
    assert settings.server_label == "別サーバー"
    assert settings.notification_channel_id == 3001
    assert settings.notification_role_id == 4001


async def test_retention_keeps_current_state_and_reportable_occurrence(rig: Rig) -> None:
    boss = await rig.add()
    for _ in range(4):
        rig.clock.advance(HOUR + 60)
        await rig.tracker.reconcile_all()
    current = await rig.view(boss)
    rig.clock.advance(60)
    assert await rig.tracker.prune(0, 0) > 0
    kept = {row["id"] for row in await rig.rows("SELECT id FROM cycles")}
    assert kept == {current.cycle_id, current.basis_cycle_id}
    assert await rig.tracker.prune(0, 0) == 0
    assert await rig.view(boss) == current
    assert (await rig.confirm(await rig.not_appeared(boss))).cycle_id == current.basis_cycle_id

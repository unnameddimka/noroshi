"""A47–A49 and A55: maintenance reset through the shared application handlers."""

from __future__ import annotations

from typing import Any

import pytest

from noroshi.application.errors import ConfirmationGoneError, NotAllowedError, StaleActionError
from noroshi.application.model import (
    BossView,
    ConfirmationNeeded,
    DeleteBoss,
    ResetApplied,
    ResetCategory,
    ResetPreview,
)
from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.schedule import Reason, Source, State
from noroshi.storage.repository import Repository
from tests.integration.rig import HOUR, Rig
from tests.support import ADMIN, CHANNEL, OTHER_PLAYER, jst

# It is 12:00 when each test starts; maintenance ended at 11:00.
M = "2026-12-17 11:00"
MESSAGE = 9001


def categories(result: ResetPreview | ResetApplied) -> dict[str, ResetCategory]:
    return {entry.boss.name: entry.category for entry in result.entries}


async def by_name(rig: Rig) -> dict[str, BossView]:
    return {boss.name: boss for boss in (await rig.tracker.overview()).bosses}


async def cycles_of(rig: Rig, boss: BossView) -> list[dict[str, Any]]:
    return await rig.rows("SELECT * FROM cycles WHERE boss_id = ? ORDER BY id", boss.id)


@pytest.fixture
async def catalog(rig: Rig) -> dict[str, BossView]:
    """One boss of every kind, with ordinary estimates set before the maintenance."""
    await rig.add("ゼロ", at="2026-12-17 14:00", hours=6, initial=0)
    await rig.add("小数", at="2026-12-17 14:00", hours=6, initial=1.5)
    await rig.add("不明", at="2026-12-17 14:00", hours=6)
    await rig.add("対象外", at="2026-12-17 14:00", hours=6, initial=1, included=False)
    after = await rig.add("報告済み", at="2026-12-17 14:00", hours=6, initial=1)
    before = await rig.add("前の討伐", at="2026-12-17 14:00", hours=6, initial=2)
    await rig.confirm(await rig.defeat_at(after, "2026-12-17 11:30"))
    await rig.confirm(await rig.defeat_at(before, "2026-12-17 10:00"))
    return await by_name(rig)


async def test_a47_preview_classifies_every_boss_and_changes_nothing(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    before = await rig.dump()
    preview = await rig.preview(M)
    assert await rig.dump() == before
    assert preview.token
    assert preview.maintenance_end == jst(M)
    assert categories(preview) == {
        "ゼロ": ResetCategory.REINITIALIZED,
        "小数": ResetCategory.REINITIALIZED,
        "前の討伐": ResetCategory.REINITIALIZED,
        "不明": ResetCategory.UNRESOLVED,
        "報告済み": ResetCategory.PRESERVED,
        "対象外": ResetCategory.EXCLUDED,
    }
    first = {entry.boss.name: entry.first_at for entry in preview.entries}
    assert first["ゼロ"] == jst(M)  # known zero is not unknown
    assert first["小数"] == jst("2026-12-17 12:30")
    assert first["前の討伐"] == jst("2026-12-17 13:00")
    assert first["不明"] is None
    # The preview shows the old values.
    assert {entry.boss.expected_at for entry in preview.entries} == {
        jst("2026-12-17 14:00"),
        jst("2026-12-17 17:30"),
        jst("2026-12-17 16:00"),
    }


async def test_a47_applied_reset_uses_m_plus_i_and_keeps_skipped_timers(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    skipped = {name: await cycles_of(rig, catalog[name]) for name in ("報告済み", "対象外")}
    applied = await rig.reset(M)
    assert not applied.duplicate
    after = await by_name(rig)

    # Elapsed M + 0 is caught up provisionally with the ordinary rules: T + D + R.
    zero = after["ゼロ"]
    assert zero.expected_at == jst("2026-12-17 17:00:30")
    assert zero.probable
    assert zero.basis_expected_at == jst(M)
    small = after["小数"]
    assert (small.expected_at, small.probable, small.state) == (
        jst("2026-12-17 12:30"),
        False,
        State.EXPECTED,
    )
    assert after["前の討伐"].expected_at == jst("2026-12-17 13:00")
    unknown = after["不明"]
    assert (unknown.state, unknown.expected_at, unknown.probable) == (State.UNRESOLVED, None, False)
    for name in ("ゼロ", "小数", "前の討伐", "不明"):
        assert after[name].maintenance_anchor == jst(M)
        assert after[name].human_revision == catalog[name].human_revision + 1
    # Skipped bosses: untouched, including their history.
    for name, rows in skipped.items():
        assert await cycles_of(rig, catalog[name]) == rows
        assert after[name] == catalog[name]
    # No defeat was invented.
    for name in after:
        assert after[name].last_defeat_at == catalog[name].last_defeat_at
    resets = await rig.rows("SELECT * FROM cycles WHERE source = ?", Source.MAINTENANCE_RESET)
    assert len(resets) == 4
    assert {row["reported_defeat_at"] for row in resets} == {None}
    assert {row["probable"] for row in resets} == {0}


async def test_a47_reset_is_recorded_durably(rig: Rig, catalog: dict[str, BossView]) -> None:
    await rig.reset(M)
    (reset,) = await rig.rows("SELECT * FROM maintenance_resets")
    assert (reset["maintenance_end"], reset["actor_id"]) == (jst(M), ADMIN)
    assert '"excluded": [' in reset["summary_json"]
    audit = await rig.rows(
        "SELECT * FROM action_audit WHERE operation LIKE 'maintenance_reset%' ORDER BY id"
    )
    assert [row["operation"] for row in audit] == ["maintenance_reset"] * 4 + [
        "maintenance_reset_applied"
    ]
    assert {row["actor_id"] for row in audit} == {ADMIN}
    assert all(row["before_json"] and row["after_json"] for row in audit[:4])


async def test_a47_only_administrators_reset(rig: Rig, catalog: dict[str, BossView]) -> None:
    with pytest.raises(NotAllowedError):
        await rig.preview(M, rig.actor())
    preview = await rig.preview(M)
    with pytest.raises(NotAllowedError):
        await rig.tracker.confirm_reset(rig.actor(), preview.token)
    # Another administrator cannot confirm somebody else's preview.
    with pytest.raises(NotAllowedError):
        await rig.tracker.confirm_reset(rig.actor(OTHER_PLAYER, admin=True), preview.token)
    with pytest.raises(NotAllowedError):
        await rig.preview(M, rig.actor(guild=None, admin=True))
    assert await rig.rows("SELECT * FROM maintenance_resets") == []


async def test_a47_future_maintenance_end_is_refused(rig: Rig) -> None:
    # Parsing refuses it for players; the application refuses a future instant just the same.
    await rig.add(initial=1)
    with pytest.raises(DomainError) as raised:
        await rig.preview("2026-12-17 12:01")
    assert raised.value.code is Invalid.MAINTENANCE_IN_FUTURE


async def test_a49_older_anchor_is_refused(rig: Rig, catalog: dict[str, BossView]) -> None:
    await rig.reset(M)
    with pytest.raises(DomainError) as raised:
        await rig.preview("2026-12-17 10:59")
    assert raised.value.code is Invalid.MAINTENANCE_BEFORE_LAST


async def test_a49_same_anchor_again_is_a_no_op_even_after_restart(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.reset(M)
    recovered = (await by_name(rig))["不明"]
    await rig.confirm(await rig.correct(recovered, "2026-12-17 15:00"))
    before = await rig.dump()
    await rig.restart()
    again = await rig.preview(M)
    assert again.already_applied
    assert not again.token
    assert await rig.dump() == before
    assert (await by_name(rig))["不明"].expected_at == jst("2026-12-17 15:00")
    # A later maintenance is a new reset.
    rig.clock.advance(HOUR)
    assert (await rig.preview("2026-12-17 12:30")).token


async def test_a49_two_administrators_confirm_the_same_anchor_once(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    first = await rig.preview(M)
    second_admin = rig.actor(OTHER_PLAYER, admin=True)
    second = await rig.tracker.preview_reset(second_admin, jst(M))
    applied = await rig.tracker.confirm_reset(rig.admin(), first.token)
    assert isinstance(applied, ResetApplied)
    assert not applied.duplicate
    state = await rig.dump()
    repeated = await rig.tracker.confirm_reset(rig.actor(OTHER_PLAYER, admin=True), second.token)
    assert isinstance(repeated, ResetApplied)
    assert repeated.duplicate
    assert await rig.dump() == state


async def test_a49_newer_reset_meanwhile_refuses_the_older_confirmation(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    second_admin = rig.actor(OTHER_PLAYER, admin=True)
    older = await rig.tracker.preview_reset(second_admin, jst("2026-12-17 10:00"))
    await rig.reset(M)
    state = await rig.dump()
    with pytest.raises(DomainError) as raised:
        await rig.tracker.confirm_reset(rig.actor(OTHER_PLAYER, admin=True), older.token)
    assert raised.value.code is Invalid.MAINTENANCE_BEFORE_LAST
    assert await rig.dump() == state


async def test_a49_cancelled_or_expired_reset_changes_nothing(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    before = await rig.dump()
    preview = await rig.preview(M)
    await rig.tracker.cancel(rig.admin(), preview.token)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm_reset(rig.admin(), preview.token)
    preview = await rig.preview(M)
    rig.clock.advance(120)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm_reset(rig.admin(), preview.token)
    preview = await rig.preview(M)
    await rig.restart()
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm_reset(rig.admin(), preview.token)
    assert await rig.dump() == before


async def test_a49_a_reset_token_is_not_a_player_confirmation(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    preview = await rig.preview(M)
    with pytest.raises(ConfirmationGoneError):
        await rig.tracker.confirm(rig.admin(), preview.token)
    # It stays usable for what it was made for.
    assert isinstance(await rig.tracker.confirm_reset(rig.admin(), preview.token), ResetApplied)


@pytest.mark.parametrize("change", ["defeat", "add", "exclude", "delay", "delete"])
async def test_a49_changes_after_the_preview_require_a_new_confirmation(
    rig: Rig, catalog: dict[str, BossView], change: str
) -> None:
    preview = await rig.preview(M)
    small = catalog["小数"]
    match change:
        case "defeat":
            await rig.confirm(await rig.defeat_now(small))
        case "add":
            await rig.add("新しいボス", initial=1)
        case "exclude":
            await rig.tracker.edit(rig.admin(), small.id, included=False)
        case "delay":
            await rig.tracker.edit(rig.admin(), small.id, initial_delay=HOUR)
        case "delete":
            removal = await rig.tracker.submit(rig.admin(), DeleteBoss(small.id))
            await rig.confirm(removal, ADMIN, admin=True)
    state = await rig.dump()
    refreshed = await rig.tracker.confirm_reset(rig.admin(), preview.token)
    assert isinstance(refreshed, ResetPreview)
    assert refreshed.refreshed
    assert refreshed.token
    assert await rig.dump() == state
    applied = await rig.tracker.confirm_reset(rig.admin(), refreshed.token)
    assert isinstance(applied, ResetApplied)


@pytest.mark.parametrize("wait", [60, 110])
async def test_a49_automatic_advancement_requires_a_new_confirmation(
    rig: Rig, catalog: dict[str, BossView], wait: int
) -> None:
    """REV-009: the preview shows the old estimate, so a changed one must be confirmed again."""
    elapsed = await rig.add("自動", at="2026-12-17 12:00", initial=1)
    preview = await rig.preview(M)
    (shown,) = [entry.boss for entry in preview.entries if entry.boss.id == elapsed.id]
    assert shown.expected_at == jst("2026-12-17 12:00")
    rig.clock.advance(wait)  # 12:00 + 30 s passes without a report
    await rig.tracker.reconcile_all()
    advanced = await rig.view(elapsed)
    assert advanced.revision > elapsed.revision
    assert advanced.human_revision == elapsed.human_revision
    state = await rig.dump()
    refreshed = await rig.tracker.confirm_reset(rig.admin(), preview.token)
    assert isinstance(refreshed, ResetPreview)
    assert refreshed.refreshed
    assert refreshed.token
    assert refreshed.token != preview.token
    assert await rig.dump() == state
    (shown,) = [entry.boss for entry in refreshed.entries if entry.boss.id == elapsed.id]
    assert (shown.expected_at, shown.probable) == (advanced.expected_at, True)
    applied = await rig.tracker.confirm_reset(rig.admin(), refreshed.token)
    assert isinstance(applied, ResetApplied)
    assert categories(applied)["自動"] is ResetCategory.REINITIALIZED
    rows = await cycles_of(rig, elapsed)
    assert any(row["source"] == Source.MAINTENANCE_RESET for row in rows)


async def test_a49_advancement_during_the_confirmation_window_is_caught(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    """The confirmation itself catches up first; an advancement it causes also refreshes."""
    await rig.add("自動", at="2026-12-17 12:00", initial=1)
    preview = await rig.preview(M)
    rig.clock.advance(60)  # nothing reconciled in between
    refreshed = await rig.tracker.confirm_reset(rig.admin(), preview.token)
    assert isinstance(refreshed, ResetPreview)
    assert refreshed.refreshed


async def test_a49_unchanged_state_is_applied_at_once(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    preview = await rig.preview(M)
    rig.clock.advance(60)  # time passes, but no boss changes
    await rig.tracker.reconcile_all()
    assert isinstance(await rig.tracker.confirm_reset(rig.admin(), preview.token), ResetApplied)


async def test_a49_failure_inside_the_transaction_applies_nothing(
    rig: Rig, catalog: dict[str, BossView], monkeypatch: pytest.MonkeyPatch
) -> None:
    before = await rig.dump()
    preview = await rig.preview(M)
    original = Repository.change_boss
    calls = []

    def flaky(self: Repository, *args: Any, **kwargs: Any) -> None:
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("disk full")
        original(self, *args, **kwargs)

    monkeypatch.setattr(Repository, "change_boss", flaky)
    with pytest.raises(RuntimeError):
        await rig.tracker.confirm_reset(rig.admin(), preview.token)
    monkeypatch.setattr(Repository, "change_boss", original)
    assert await rig.dump() == before
    assert await rig.rows("SELECT * FROM maintenance_resets") == []
    # Nothing was applied, so the same confirmation can be tried again.
    assert isinstance(await rig.tracker.confirm_reset(rig.admin(), preview.token), ResetApplied)


async def test_a49_pending_player_actions_from_before_the_reset_are_stale(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    small = catalog["小数"]
    early = await rig.defeat_now(small)  # 12:00 is before 14:00: needs confirmation
    assert isinstance(early, ConfirmationNeeded)
    correction = await rig.correct(small, "2026-12-17 18:00")
    await rig.reset(M)
    for pending in (early, correction):
        assert isinstance(pending, ConfirmationNeeded)
        with pytest.raises(StaleActionError):
            await rig.tracker.confirm(rig.actor(), pending.token)
    with pytest.raises(StaleActionError):
        await rig.defeat_now(small, binding=small.binding)


async def test_a49_defeats_before_the_applied_maintenance_are_refused(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.reset(M)
    after = await by_name(rig)
    with pytest.raises(DomainError) as raised:
        await rig.defeat_at(after["小数"], "2026-12-17 10:59")
    assert raised.value.code is Invalid.DEFEAT_BEFORE_MAINTENANCE
    # At the maintenance end itself it is accepted, and so is any time for a skipped boss.
    done = await rig.defeat_at(after["小数"], M)
    if isinstance(done, ConfirmationNeeded):
        await rig.confirm(done)
    assert (await by_name(rig))["小数"].last_defeat_at == jst(M)
    excluded = await rig.defeat_at(after["対象外"], "2026-12-17 09:00")
    assert isinstance(excluded, ConfirmationNeeded)
    assert excluded.reasons == {Reason.EARLY_DEFEAT}


async def test_a47_a_suspended_boss_is_reinitialized(rig: Rig) -> None:
    boss = await rig.add(at="2026-12-17 11:30", initial=2)
    await rig.confirm(await rig.not_appeared(boss))
    assert (await rig.view(boss)).state is State.NOT_APPEARED
    await rig.reset(M)
    view = await rig.view(boss)
    assert (view.state, view.expected_at) == (State.EXPECTED, jst("2026-12-17 13:00"))


async def test_a47_nothing_to_change_does_not_record_an_anchor(rig: Rig) -> None:
    await rig.add(included=False)
    preview = await rig.preview(M)
    assert not preview.token
    assert not preview.changes
    assert not preview.already_applied
    # The anchor was not advanced: an earlier maintenance end is still accepted.
    assert not (await rig.preview("2026-12-17 10:00")).already_applied


# A48: what happens after the reset


async def test_a48_reinitialized_timers_follow_the_ordinary_rules(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.reset(M)
    small = (await by_name(rig))["小数"]
    rig.clock.set("2026-12-17 12:30:30")
    await rig.restart()
    view = await rig.view(small)
    # 12:30 was not reported: assumed defeat at 12:30:30, next at 18:30:30, probable.
    assert (view.expected_at, view.probable) == (jst("2026-12-17 18:30:30"), True)
    reported = await rig.defeat_now(view)
    assert not isinstance(reported, ConfirmationNeeded)
    view = await rig.view(small)
    assert (view.expected_at, view.probable) == (jst("2026-12-17 18:30:30"), False)


async def test_a48_unresolved_never_advances_or_warns(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    await rig.reset(M)
    unknown = (await by_name(rig))["不明"]
    rows = await cycles_of(rig, unknown)
    for _ in range(5):
        rig.clock.advance(7 * 3600)
        await rig.tracker.reconcile_all()
        assert unknown.cycle_id not in await rig.outbox.due()
    assert await cycles_of(rig, unknown) == rows
    view = await rig.view(unknown)
    assert (view.state, view.expected_at) == (State.UNRESOLVED, None)
    with pytest.raises(DomainError) as raised:
        await rig.not_appeared(view)
    assert raised.value.code is Invalid.NO_ESTIMATE


async def test_a48_unresolved_recovers_from_the_stored_anchor(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.reset(M)
    unknown = (await by_name(rig))["不明"]
    rig.clock.set("2026-12-17 16:00")  # long after the maintenance
    before, after = await rig.tracker.edit(rig.admin(), unknown.id, initial_delay=6 * HOUR)
    assert before.unresolved
    assert (after.state, after.expected_at, after.probable) == (
        State.EXPECTED,
        jst("2026-12-17 17:00"),
        False,
    )
    rows = await cycles_of(rig, unknown)
    assert rows[-1]["source"] == Source.MAINTENANCE_RESET
    assert rows[-1]["reset_id"] == rows[-2]["reset_id"]
    assert after.initial_delay_seconds == 6 * HOUR


async def test_a48_elapsed_recovery_is_caught_up(rig: Rig, catalog: dict[str, BossView]) -> None:
    await rig.reset(M)
    unknown = (await by_name(rig))["不明"]
    rig.clock.set("2026-12-17 16:00")
    _, after = await rig.tracker.edit(rig.admin(), unknown.id, initial_delay=HOUR)
    # 12:00 elapsed unreported: 12:00:30 + 6 h.
    assert (after.expected_at, after.probable) == (jst("2026-12-17 18:00:30"), True)


@pytest.mark.parametrize(
    ("start", "change", "delay"),
    [
        (None, {"delay": 120}, 120),
        (90, {"delay": 120}, 120),
        (90, {"reset_delay": True}, 30),
        (90, {}, 90),
        (None, {}, 30),
    ],
)
@pytest.mark.parametrize(
    ("now", "elapsed"), [("2026-12-17 11:30", False), ("2026-12-17 16:00", True)]
)
async def test_a48_recovery_uses_the_reporting_delay_of_the_same_edit(
    rig: Rig,
    start: int | None,
    change: dict[str, Any],
    delay: int,
    now: str,
    elapsed: bool,
) -> None:
    """REV-008: the new cycle takes D as it is after the edit, also when it is caught up."""
    unknown = await rig.add("不明", at="2026-12-17 14:00", hours=6, delay=start)
    await rig.reset(M)
    rig.clock.set(now)
    _, after = await rig.tracker.edit(rig.admin(), unknown.id, initial_delay=HOUR, **change)
    assert after.effective_delay_seconds == delay
    assert after.cycle_delay_seconds == delay
    rows = await cycles_of(rig, unknown)
    (first,) = [
        row
        for row in rows
        if row["source"] == Source.MAINTENANCE_RESET and row["expected_at"] is not None
    ]
    assert first["delay_seconds"] == delay
    if elapsed:
        # 12:00 passed unreported: assumed at 12:00 + D, then 6 hours.
        assert (after.expected_at, after.probable) == (jst("2026-12-17 18:00") + delay, True)
    else:
        assert (after.expected_at, after.probable) == (jst("2026-12-17 12:00"), False)


async def test_a48_unresolved_recovers_by_defeat_or_correction(
    rig: Rig, catalog: dict[str, BossView]
) -> None:
    await rig.reset(M)
    unknown = (await by_name(rig))["不明"]
    killed = await rig.defeat_at(unknown, "2026-12-17 11:40")
    assert not isinstance(killed, ConfirmationNeeded)  # nothing to be early against
    view = await rig.view(unknown)
    assert (view.state, view.expected_at) == (State.EXPECTED, jst("2026-12-17 17:40"))

    rig.clock.advance(60)
    await rig.reset("2026-12-17 11:50")
    unknown = (await by_name(rig))["不明"]
    assert unknown.unresolved
    correction = await rig.correct(unknown, "2026-12-17 15:00")
    assert isinstance(correction, ConfirmationNeeded)
    assert correction.reasons == {Reason.CORRECTION}
    view = await rig.confirm(correction)
    assert (view.state, view.expected_at) == (State.EXPECTED, jst("2026-12-17 15:00"))


async def test_a50_edits_never_move_a_valid_estimate(rig: Rig) -> None:
    boss = await rig.add(initial=1)
    _, cleared = await rig.tracker.edit(rig.admin(), boss.id, clear_initial_delay=True)
    _, excluded = await rig.tracker.edit(rig.admin(), boss.id, included=False)
    _, zero = await rig.tracker.edit(rig.admin(), boss.id, initial_delay=0)
    assert cleared.initial_delay_seconds is None
    assert not excluded.maintenance_included
    assert zero.initial_delay_seconds == 0
    for view in (cleared, excluded, zero):
        assert (view.cycle_id, view.expected_at) == (boss.cycle_id, boss.expected_at)
    with pytest.raises(DomainError) as raised:
        await rig.tracker.edit(rig.admin(), boss.id, initial_delay=0, clear_initial_delay=True)
    assert raised.value.code is Invalid.INITIAL_DELAY_CONFLICT
    with pytest.raises(DomainError) as raised:
        await rig.tracker.edit(rig.admin(), boss.id, initial_delay=-1)
    assert raised.value.code is Invalid.INITIAL_DELAY
    with pytest.raises(NotAllowedError):
        await rig.tracker.edit(rig.actor(), boss.id, included=True)


# A55: warnings


async def test_a55_warning_eligibility_after_a_reset(rig: Rig) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    rig.clock.set("2026-12-17 12:56")
    inside = await rig.add("窓の中", at="2026-12-17 12:58", initial=1)
    outside = await rig.add("窓の外", at="2026-12-17 12:58", initial=2)
    now_due = await rig.add("ゼロ", at="2026-12-17 12:58", hours=6, initial=0)
    unknown = await rig.add("不明", at="2026-12-17 12:58")
    kept = await rig.add("報告済み", at="2026-12-17 12:58", initial=1)
    for boss in (inside, outside, now_due, unknown, kept):
        assert await rig.outbox.begin(boss.cycle_id) is not None
        await rig.outbox.sent(boss.cycle_id, MESSAGE)
    killed = await rig.defeat_at(kept, "2026-12-17 12:00")
    if isinstance(killed, ConfirmationNeeded):
        await rig.confirm(killed)
    kept = await rig.view(kept)
    assert await rig.outbox.begin(kept.cycle_id) is not None  # 13:00, an attempt is under way
    kept_delivery = await rig.rows(
        "SELECT * FROM notification_delivery WHERE cycle_id = ?", kept.cycle_id
    )

    await rig.reset("2026-12-17 12:00")  # 窓の中: 13:00, inside the window opened at 12:55
    after = await by_name(rig)
    # The old warnings were sent, but the new cycles do not inherit them.
    assert after["窓の中"].cycle_id in await rig.outbox.due()
    assert after["窓の外"].cycle_id not in await rig.outbox.due()
    # 12:00 + 0 has elapsed: no five-minute warning for it.
    assert after["ゼロ"].cycle_id not in await rig.outbox.due()
    assert after["不明"].cycle_id not in await rig.outbox.due()
    assert after["報告済み"].cycle_id == kept.cycle_id
    assert (
        await rig.rows("SELECT * FROM notification_delivery WHERE cycle_id = ?", kept.cycle_id)
        == kept_delivery
    )
    alert = await rig.outbox.begin(after["窓の中"].cycle_id)
    assert alert is not None
    assert (alert.expected_at, alert.probable) == (jst("2026-12-17 13:00"), False)
    await rig.outbox.sent(after["窓の中"].cycle_id, MESSAGE)
    # The window of 窓の外 opens at 13:55.
    rig.clock.set("2026-12-17 13:55")
    assert after["窓の外"].cycle_id in await rig.outbox.due()
    # Repeating the same reset creates nothing new to warn about.
    preview = await rig.preview("2026-12-17 12:00")
    assert preview.already_applied
    assert await rig.outbox.due() == [after["窓の外"].cycle_id]


async def test_a55_pending_warning_of_the_old_cycle_is_superseded(rig: Rig) -> None:
    await rig.tracker.set_notification_channel(rig.admin(), CHANNEL)
    rig.clock.set("2026-12-17 12:56")
    boss = await rig.add(at="2026-12-17 12:58", initial=3)
    assert await rig.outbox.due() == [boss.cycle_id]
    assert await rig.outbox.begin(boss.cycle_id) is not None  # in flight, result unknown
    await rig.reset("2026-12-17 12:00")
    (row,) = await rig.rows(
        "SELECT status FROM notification_delivery WHERE cycle_id = ?", boss.cycle_id
    )
    assert row["status"] == "superseded"
    assert await rig.outbox.due() == []
    assert await rig.outbox.begin(boss.cycle_id) is None

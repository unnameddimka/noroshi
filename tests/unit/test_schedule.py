from __future__ import annotations

import random
from dataclasses import dataclass

import pytest

from noroshi.domain.errors import DomainError, Invalid, ScheduleOverflowError
from noroshi.domain.limits import MAX_INSTANT
from noroshi.domain.ordering import chronological
from noroshi.domain.schedule import (
    Advance,
    Occurrence,
    Reason,
    State,
    after_defeat,
    after_maintenance,
    alert_due,
    catch_up,
    defeat_reasons,
    non_appearance_target,
    state_of,
)
from noroshi.domain.timeinput import DefeatTime
from tests.support import jst

T = jst("2026-12-17 20:00")


def oracle(expected: int, first: int, delay: int, respawn: int, now: int) -> Advance | None:
    """The specification's rule applied one transition at a time."""
    count, current, wait, basis = 0, expected, first, None
    while now >= current + wait:
        basis = Occurrence(current, current + wait)
        current, wait, count = current + wait + respawn, delay, count + 1
    return Advance(current, basis, count) if basis else None


def test_a06_a07_next_estimate_is_defeat_plus_interval() -> None:
    assert after_defeat(T + 17, 5400) == T + 17 + 5400


def test_a08_a27_no_advance_before_the_deadline() -> None:
    assert state_of(T, False, T - 1) is State.EXPECTED
    assert state_of(T, False, T) is State.POSSIBLY_APPEARED
    assert state_of(T, True, T - 1) is State.NOT_APPEARED
    assert catch_up(T, 30, 30, 3600, T + 29) is None


@pytest.mark.parametrize("late", [0, 1, 5, 3599])
def test_a27_advance_uses_the_deadline_not_the_worker_time(late: int) -> None:
    advance = catch_up(T, 30, 30, 3600, T + 30 + late)
    assert advance == Advance(T + 30 + 3600, Occurrence(T, T + 30), 1)


def test_a29_deadline_equality_advances_every_time() -> None:
    period = 3630
    for n in range(1, 6):
        advance = catch_up(T, 30, 30, 3600, T + 30 + (n - 1) * period)
        assert advance is not None
        assert advance.count == n
        assert advance.expected_at == T + n * period


def test_a28_a29_first_cycle_keeps_its_own_delay() -> None:
    advance = catch_up(T, 100, 10, 60, T + 100 + 60 + 10)
    assert advance == Advance(T + 100 + 60 + 10 + 60, Occurrence(T + 160, T + 170), 2)


def test_a29_matches_repeated_transitions() -> None:
    rng = random.Random(20261217)
    for _ in range(20_000):
        first, delay, respawn = (rng.randint(1, 40) for _ in range(3))
        now = T + rng.randint(-50, 1500)
        assert catch_up(T, first, delay, respawn, now) == oracle(T, first, delay, respawn, now)


def test_a29_repeated_reconciliation_at_the_same_time_is_idempotent() -> None:
    rng = random.Random(7)
    for _ in range(2_000):
        first, delay, respawn = (rng.randint(1, 300) for _ in range(3))
        now = T + rng.randint(0, 100_000)
        advance = catch_up(T, first, delay, respawn, now)
        if advance:
            assert catch_up(advance.expected_at, delay, delay, respawn, now) is None


def test_a34_long_gap_with_the_shortest_cycle_is_exact() -> None:
    years = 50 * 365 * 86_400
    advance = catch_up(T, 1, 1, 1, T + years)
    assert advance is not None
    assert advance.count == years // 2 + (years % 2)
    assert T + years < advance.expected_at + 1
    assert advance.basis.expected_at == advance.expected_at - 2


def test_a03_a34_overflow_is_rejected() -> None:
    with pytest.raises(ScheduleOverflowError):
        after_defeat(MAX_INSTANT - 10, 10)
    with pytest.raises(ScheduleOverflowError):
        catch_up(MAX_INSTANT - 100, 30, 30, 3600, MAX_INSTANT - 60)


def test_a09_non_appearance_targets_the_relevant_occurrence() -> None:
    assert non_appearance_target(T, None, False, T) is True
    assert non_appearance_target(T, T - 3630, False, T) is True
    assert non_appearance_target(T, T - 3630, False, T - 1) is False
    with pytest.raises(DomainError) as early:
        non_appearance_target(T, None, False, T - 1)
    assert early.value.code is Invalid.NOT_YET_EXPECTED
    with pytest.raises(DomainError) as again:
        non_appearance_target(T, None, True, T)
    assert again.value.code is Invalid.ALREADY_SUSPENDED


def now_report(instant: int) -> DefeatTime:
    return DefeatTime(instant, manual=False)


def manual(text: str) -> DefeatTime:
    return DefeatTime(jst(text), manual=True)


NEXT = T + 3630  # provisional estimate after the occurrence at T


@pytest.mark.parametrize(
    ("defeat", "expected_at", "basis", "last", "reasons"),
    [
        # Ordinary reports.
        (now_report(T), T, None, None, set()),
        (now_report(T - 1), T, None, None, {Reason.EARLY_DEFEAT}),
        (now_report(T + 60), T, None, T - 7200, set()),
        # A30: late report after automatic advancement.
        (now_report(T + 600), NEXT, T, None, set()),
        (manual("2026-12-17 20:05"), NEXT, T, T - 7200, set()),
        (now_report(T - 1), NEXT, T, None, {Reason.EARLY_DEFEAT}),
        # The late-report exception does not waive the last-defeat condition.
        (now_report(T + 600), NEXT, T, T + 600, {Reason.NOT_AFTER_LAST_DEFEAT}),
        # A second report while a cycle based on an actual defeat is running.
        (now_report(T + 60), T + 3600, None, T, {Reason.EARLY_DEFEAT}),
        (
            manual("2026-12-17 19:00"),
            T + 3600,
            None,
            T,
            {Reason.EARLY_DEFEAT, Reason.NOT_AFTER_LAST_DEFEAT},
        ),
        # A40: manual times compare by minute.
        (manual("2026-12-17 20:00"), T + 45, None, None, set()),
        (manual("2026-12-17 19:59"), T + 45, None, None, {Reason.EARLY_DEFEAT}),
        (manual("2026-12-17 20:00"), NEXT, T + 45, None, set()),
        (manual("2026-12-17 20:00"), T, None, T + 10, {Reason.NOT_AFTER_LAST_DEFEAT}),
        (manual("2026-12-17 20:01"), T, None, T + 10, set()),
        # A40: "now" compares by second.
        (now_report(T + 44), T + 45, None, None, {Reason.EARLY_DEFEAT}),
        (now_report(T + 45), T + 45, None, None, set()),
        (now_report(T + 10), T, None, T + 10, {Reason.NOT_AFTER_LAST_DEFEAT}),
        (now_report(T + 11), T, None, T + 10, set()),
        (now_report(T + 44), NEXT, T + 45, None, {Reason.EARLY_DEFEAT}),
    ],
)
def test_a30_a40_confirmation_conditions(
    defeat: DefeatTime, expected_at: int, basis: int | None, last: int | None, reasons: set[Reason]
) -> None:
    assert defeat_reasons(defeat, expected_at, basis, last) == reasons


def test_a16_a18_warning_window_is_half_open() -> None:
    assert not alert_due(T, T - 301)
    assert alert_due(T, T - 300)
    assert alert_due(T, T - 1)
    assert not alert_due(T, T)


@dataclass(frozen=True)
class Boss:
    normalized_name: str
    expected_at: int | None
    state: State
    id: int = 0


def test_a51_chronological_sections_and_ties() -> None:
    overdue = Boss("a", T - 60, State.POSSIBLY_APPEARED)
    older = Boss("z", T - 120, State.POSSIBLY_APPEARED)
    suspended = Boss("b", T + 60, State.NOT_APPEARED)
    unresolved = Boss("a", None, State.UNRESOLVED, id=9)
    unresolved_twin = Boss("a", None, State.UNRESOLVED, id=3)
    later = Boss("c", T + 120, State.EXPECTED)
    tie = Boss("d", T + 90, State.EXPECTED)
    first = Boss("c2", T + 90, State.EXPECTED)
    same_name = Boss("c2", T + 90, State.EXPECTED, id=-1)
    everything = [later, suspended, unresolved, tie, overdue, first, older, same_name]
    everything.append(unresolved_twin)
    assert chronological(everything) == (
        [same_name, first, tie, later],
        [older, overdue],
        [unresolved_twin, unresolved, suspended],
    )


def test_a47_unresolved_has_no_estimate_progression_or_warning() -> None:
    assert state_of(None, False, T) is State.UNRESOLVED
    assert state_of(None, True, T) is State.NOT_APPEARED
    assert not alert_due(None, T)
    with pytest.raises(DomainError) as raised:
        non_appearance_target(None, None, False, T)
    assert raised.value.code is Invalid.NO_ESTIMATE
    # Nothing can be early without an estimate; the last-defeat check remains.
    assert defeat_reasons(DefeatTime(T, manual=False), None, None, None) == frozenset()
    assert defeat_reasons(DefeatTime(T, manual=True), None, None, T + 10) == {
        Reason.NOT_AFTER_LAST_DEFEAT
    }


def test_a47_first_estimate_after_maintenance_is_m_plus_i() -> None:
    assert after_maintenance(T, 0) == T
    assert after_maintenance(T, 5400) == T + 5400
    assert after_maintenance(T, None) is None
    with pytest.raises(ScheduleOverflowError):
        after_maintenance(MAX_INSTANT - 10, 10)

"""Cycle states, transitions and catch-up arithmetic (specification sections 2 to 2.2)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, StrEnum

from noroshi.domain.errors import DomainError, Invalid, ScheduleOverflowError
from noroshi.domain.limits import NOTICE_SECONDS
from noroshi.domain.timeinput import DefeatTime, in_range, to_minute


class State(Enum):
    EXPECTED = "expected"
    POSSIBLY_APPEARED = "possibly_appeared"
    NOT_APPEARED = "not_appeared"
    # After a maintenance reset without a known initial delay: no estimate at all.
    UNRESOLVED = "unresolved"


class Source(StrEnum):
    INITIAL = "initial"
    REPORTED_DEFEAT = "reported_defeat"
    MANUAL_ESTIMATE = "manual_estimate"
    ASSUMED_DEFEAT = "assumed_defeat"
    MAINTENANCE_RESET = "maintenance_reset"


class Reason(StrEnum):
    """Why an action must be confirmed before it is applied."""

    EARLY_DEFEAT = "early_defeat"
    NOT_AFTER_LAST_DEFEAT = "not_after_last_defeat"
    CORRECTION = "correction"
    NON_APPEARANCE = "non_appearance"
    DELETION = "deletion"


@dataclass(frozen=True, slots=True)
class Occurrence:
    """An elapsed occurrence that was advanced on an assumed, never confirmed, defeat."""

    expected_at: int
    assumed_defeat_at: int


@dataclass(frozen=True, slots=True)
class Advance:
    """Result of catching up: the new estimate and the occurrence it is based on."""

    expected_at: int
    basis: Occurrence
    count: int


def checked(instant: int) -> int:
    if not in_range(instant):
        raise ScheduleOverflowError
    return instant


def state_of(expected_at: int | None, suspended: bool, now: int) -> State:
    if suspended:
        return State.NOT_APPEARED
    if expected_at is None:
        return State.UNRESOLVED
    return State.EXPECTED if now < expected_at else State.POSSIBLY_APPEARED


def after_defeat(defeat_at: int, respawn: int) -> int:
    return checked(defeat_at + respawn)


def catch_up(
    expected_at: int, first_delay: int, delay: int, respawn: int, now: int
) -> Advance | None:
    """Advance an unconfirmed cycle through `now` in constant time.

    The current cycle keeps the delay it was created with (`first_delay`); later cycles use the
    current `delay`. Equality with a deadline advances. Returns None when nothing is due.
    """
    deadline = expected_at + first_delay
    if now < deadline:
        return None
    first = deadline + respawn
    period = delay + respawn
    extra = (now - (first + delay)) // period + 1 if now >= first + delay else 0
    if extra == 0:
        basis = Occurrence(expected_at, deadline)
    else:
        previous = first + (extra - 1) * period
        basis = Occurrence(previous, previous + delay)
    return Advance(checked(first + extra * period), basis, extra + 1)


def non_appearance_target(
    expected_at: int | None, basis_expected_at: int | None, suspended: bool, now: int
) -> bool:
    """Which occurrence a non-appearance report concerns: True for the current cycle, False for
    the automatically advanced occurrence it is based on. Raises when neither has elapsed."""
    if suspended:
        raise DomainError(Invalid.ALREADY_SUSPENDED)
    if expected_at is None:
        raise DomainError(Invalid.NO_ESTIMATE)
    if now >= expected_at:
        return True
    if basis_expected_at is not None:
        return False
    raise DomainError(Invalid.NOT_YET_EXPECTED)


def defeat_reasons(
    defeat: DefeatTime,
    expected_at: int | None,
    basis_expected_at: int | None,
    last_defeat_at: int | None,
) -> frozenset[Reason]:
    """Confirmation conditions for a defeat report.

    Manually entered times are compared by calendar minute, "now" reports by second. A report at
    or after the latest automatically advanced occurrence is late, not early, even though the
    provisional next estimate is still ahead. Without an estimate nothing can be early.
    """

    def precise(instant: int) -> int:
        return to_minute(instant) if defeat.manual else instant

    killed = precise(defeat.instant)
    reasons = set()
    late_report = basis_expected_at is not None and killed >= precise(basis_expected_at)
    early = expected_at is not None and killed < precise(expected_at)
    if early and not late_report:
        reasons.add(Reason.EARLY_DEFEAT)
    if last_defeat_at is not None and killed <= precise(last_defeat_at):
        reasons.add(Reason.NOT_AFTER_LAST_DEFEAT)
    return frozenset(reasons)


def alert_due(expected_at: int | None, now: int) -> bool:
    """Whether `now` lies in the warning window [T - 300, T). Never without an estimate."""
    if expected_at is None:
        return False
    return expected_at - NOTICE_SECONDS <= now < expected_at


def after_maintenance(maintenance_end: int, initial_delay: int | None) -> int | None:
    """First estimate after a maintenance reset: M + I. Unknown delay means no estimate."""
    if initial_delay is None:
        return None
    return checked(maintenance_end + initial_delay)

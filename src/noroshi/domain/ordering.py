"""Presentation order of tracked bosses."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from noroshi.domain.schedule import State


class Tracked(Protocol):
    @property
    def id(self) -> int: ...
    @property
    def state(self) -> State: ...
    @property
    def expected_at(self) -> int | None: ...
    @property
    def normalized_name(self) -> str: ...


def within[T: Tracked](upcoming: Iterable[T], now: int, seconds: int) -> tuple[list[T], list[T]]:
    """Split future bosses into those that appear after `now` and by `now + seconds`, inclusive,
    and the later ones. The order is kept."""
    inside: list[T] = []
    later: list[T] = []
    for boss in upcoming:
        if boss.expected_at is not None and now < boss.expected_at:
            (inside if boss.expected_at <= now + seconds else later).append(boss)
    return inside, later


def chronological[T: Tracked](bosses: Iterable[T]) -> tuple[list[T], list[T], list[T]]:
    """Upcoming bosses by appearance time; elapsed ones awaiting a report, also by time; and
    suspended or unresolved ones, which have no usable time, by name. Ties by name, then ID."""
    upcoming: list[T] = []
    awaiting: list[T] = []
    inactive: list[T] = []
    for boss in bosses:
        if boss.state is State.EXPECTED:
            upcoming.append(boss)
        elif boss.state is State.POSSIBLY_APPEARED:
            awaiting.append(boss)
        else:
            inactive.append(boss)

    def by_time(boss: T) -> tuple[int, str, int]:
        return (boss.expected_at or 0, boss.normalized_name, boss.id)

    upcoming.sort(key=by_time)
    awaiting.sort(key=by_time)
    inactive.sort(key=lambda boss: (boss.normalized_name, boss.id))
    return upcoming, awaiting, inactive

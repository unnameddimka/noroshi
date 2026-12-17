"""Presentation order of tracked bosses."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from noroshi.domain.schedule import State


class Tracked(Protocol):
    @property
    def state(self) -> State: ...
    @property
    def expected_at(self) -> int: ...
    @property
    def normalized_name(self) -> str: ...


def split_by_outlook[T: Tracked](bosses: Iterable[T]) -> tuple[list[T], list[T]]:
    """Upcoming bosses by appearance time, and separately those whose outcome is unresolved."""
    ordered = sorted(bosses, key=lambda boss: (boss.expected_at, boss.normalized_name))
    upcoming = [boss for boss in ordered if boss.state is State.EXPECTED]
    unresolved = [boss for boss in ordered if boss.state is not State.EXPECTED]
    return upcoming, unresolved

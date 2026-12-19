"""The game's ordinary appearance probability: a supplied value for players, never a forecast."""

from __future__ import annotations

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.schedule import Source

# Estimates that follow a defeat, reported or assumed, by the ordinary respawn interval. An
# initial, manual or first post-maintenance estimate says nothing about the ordinary probability.
ORDINARY_SOURCES = frozenset({Source.REPORTED_DEFEAT, Source.ASSUMED_DEFEAT})


def validate_probability(percent: object) -> int:
    """A whole percentage from 0 to 100. Zero is a known value; nothing is rounded."""
    if isinstance(percent, bool) or not isinstance(percent, int) or not 0 <= percent <= 100:
        raise DomainError(Invalid.PROBABILITY)
    return percent


def applicable_probability(percent: int | None, source: Source) -> int | None:
    """The known value if it applies to an estimate of this source, otherwise None."""
    return percent if source in ORDINARY_SOURCES else None

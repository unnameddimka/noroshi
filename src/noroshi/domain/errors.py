"""Rule violations. Codes are stable; Japanese wording belongs to the presentation layer."""

from __future__ import annotations

from enum import StrEnum


class Invalid(StrEnum):
    TIME_FORMAT = "time_format"
    TIME_RANGE = "time_range"
    DEFEAT_IN_FUTURE = "defeat_in_future"
    INTERVAL = "interval"
    DELAY = "delay"
    DELAY_CONFLICT = "delay_conflict"
    NAME_EMPTY = "name_empty"
    NAME_TOO_LONG = "name_too_long"
    NAME_CHARACTERS = "name_characters"
    NAME_DUPLICATE = "name_duplicate"
    NOTHING_TO_EDIT = "nothing_to_edit"
    NOT_YET_EXPECTED = "not_yet_expected"
    ALREADY_SUSPENDED = "already_suspended"
    NO_ESTIMATE = "no_estimate"
    INITIAL_DELAY = "initial_delay"
    INITIAL_DELAY_CONFLICT = "initial_delay_conflict"
    PROBABILITY = "probability"
    PROBABILITY_CONFLICT = "probability_conflict"
    MAINTENANCE_FORMAT = "maintenance_format"
    MAINTENANCE_IN_FUTURE = "maintenance_in_future"
    MAINTENANCE_BEFORE_LAST = "maintenance_before_last"
    DEFEAT_BEFORE_MAINTENANCE = "defeat_before_maintenance"


class DomainError(Exception):
    """Input or request that the rules reject. Nothing was changed."""

    def __init__(self, code: Invalid) -> None:
        super().__init__(code.value)
        self.code = code


class ScheduleOverflowError(DomainError):
    """A calculated instant would leave the supported range."""

    def __init__(self) -> None:
        super().__init__(Invalid.TIME_RANGE)

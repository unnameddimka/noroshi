"""JST input and output. Instants are UTC epoch seconds everywhere else."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import Enum
from zoneinfo import ZoneInfo

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.limits import MAX_INSTANT, MIN_INSTANT
from noroshi.domain.names import normalize_input

JST = ZoneInfo("Asia/Tokyo")

# HH:MM, or the same four digits without the colon for quick typing on a phone. Nothing else:
# a shortened or longer number could only be guessed at.
_FULL = re.compile(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):?(\d{2})", re.ASCII)
_SHORT = re.compile(r"(\d{2}):?(\d{2})", re.ASCII)


class TimePurpose(Enum):
    DEFEAT = "defeat"
    APPEARANCE = "appearance"


@dataclass(frozen=True, slots=True)
class DefeatTime:
    """A resolved defeat instant. `manual` selects minute precision for confirmations only."""

    instant: int
    manual: bool


def in_range(instant: int) -> bool:
    return MIN_INSTANT <= instant < MAX_INSTANT


def _instant(day: date, at: time) -> int:
    return int(datetime.combine(day, at, JST).timestamp())


def parse_jst(text: str, received_at: int, purpose: TimePurpose) -> int:
    """Resolve full or short JST input once, relative to when the input was received.

    Short defeat times are the latest match not later than `received_at`; short appearance
    times are the earliest match strictly later than it.
    """
    cleaned = normalize_input(text)
    try:
        if full := _FULL.fullmatch(cleaned):
            year, month, day, hour, minute = map(int, full.groups())
            instant = _instant(date(year, month, day), time(hour, minute))
        elif short := _SHORT.fullmatch(cleaned):
            hour, minute = map(int, short.groups())
            at = time(hour, minute)
            today = datetime.fromtimestamp(received_at, JST).date()
            instant = _instant(today, at)
            if purpose is TimePurpose.DEFEAT and instant > received_at:
                instant = _instant(today - timedelta(days=1), at)
            elif purpose is TimePurpose.APPEARANCE and instant <= received_at:
                instant = _instant(today + timedelta(days=1), at)
        else:
            raise DomainError(Invalid.TIME_FORMAT)
    except (ValueError, OverflowError):
        raise DomainError(Invalid.TIME_FORMAT) from None
    if not in_range(instant):
        raise DomainError(Invalid.TIME_RANGE)
    if purpose is TimePurpose.DEFEAT and instant > received_at:
        raise DomainError(Invalid.DEFEAT_IN_FUTURE)
    return instant


def parse_maintenance_end(text: str, received_at: int) -> int:
    """The actual end of maintenance: full JST date and time only, not in the future."""
    if not _FULL.fullmatch(normalize_input(text)):
        raise DomainError(Invalid.MAINTENANCE_FORMAT)
    instant = parse_jst(text, received_at, TimePurpose.APPEARANCE)
    if instant > received_at:
        raise DomainError(Invalid.MAINTENANCE_IN_FUTURE)
    return instant


def format_jst(instant: int) -> str:
    """'YYYY/MM/DD HH:MM JST'. Seconds are kept internally but not shown."""
    moment = datetime.fromtimestamp(instant, UTC).astimezone(JST)
    return f"{moment:%Y/%m/%d %H:%M} JST"


def to_minute(instant: int) -> int:
    """Truncate to the calendar minute (JST is a whole number of hours from UTC)."""
    return instant - instant % 60

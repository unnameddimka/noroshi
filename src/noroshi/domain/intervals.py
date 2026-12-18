"""Respawn interval and assumed-defeat delay validation."""

from __future__ import annotations

import re
from decimal import Decimal

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.limits import MAX_DELAY_SECONDS, MAX_INITIAL_DELAY_SECONDS, MAX_RESPAWN_SECONDS
from noroshi.domain.names import normalize_input

_DECIMAL_HOURS = re.compile(r"\d{1,6}(\.\d{1,10})?", re.ASCII)


def parse_respawn_hours(text: str) -> int:
    """Positive decimal hours that resolve to whole seconds, returned in seconds."""
    cleaned = normalize_input(text)
    if not _DECIMAL_HOURS.fullmatch(cleaned):
        raise DomainError(Invalid.INTERVAL)
    seconds = Decimal(cleaned) * 3600
    if seconds != seconds.to_integral_value() or not 1 <= seconds <= MAX_RESPAWN_SECONDS:
        raise DomainError(Invalid.INTERVAL)
    return int(seconds)


def parse_initial_delay_hours(text: str) -> int:
    """Non-negative decimal hours that resolve to whole seconds; zero is a known value."""
    cleaned = normalize_input(text)
    if not _DECIMAL_HOURS.fullmatch(cleaned):
        raise DomainError(Invalid.INITIAL_DELAY)
    seconds = Decimal(cleaned) * 3600
    if seconds != seconds.to_integral_value() or not 0 <= seconds <= MAX_INITIAL_DELAY_SECONDS:
        raise DomainError(Invalid.INITIAL_DELAY)
    return int(seconds)


def format_hours(seconds: int) -> str:
    """Shortest exact decimal hours, or hours/minutes/seconds when that needs over four decimals."""
    if seconds * 10_000 % 3600 == 0:
        return f"{format((Decimal(seconds) / 3600).normalize(), 'f')}時間"
    whole, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    parts = [(whole, "時間"), (minutes, "分"), (secs, "秒")]
    return "".join(f"{value}{unit}" for value, unit in parts if value)


def validate_delay(seconds: int) -> int:
    if not 1 <= seconds <= MAX_DELAY_SECONDS:
        raise DomainError(Invalid.DELAY)
    return seconds


def validate_initial_delay(seconds: int) -> int:
    if not 0 <= seconds <= MAX_INITIAL_DELAY_SECONDS:
        raise DomainError(Invalid.INITIAL_DELAY)
    return seconds

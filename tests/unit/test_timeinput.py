from __future__ import annotations

import pytest

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.limits import MAX_INSTANT, MIN_INSTANT
from noroshi.domain.timeinput import (
    TimePurpose,
    format_jst,
    parse_jst,
    parse_maintenance_end,
    to_minute,
)
from tests.support import jst

DEFEAT = TimePurpose.DEFEAT
APPEARANCE = TimePurpose.APPEARANCE


def test_range_limits_are_jst_calendar_boundaries() -> None:
    assert jst("2000-01-01 00:00") == MIN_INSTANT
    assert jst("2999-12-31 23:59") + 60 == MAX_INSTANT


@pytest.mark.parametrize(
    ("now", "text", "purpose", "expected"),
    [
        # Examples from the specification.
        ("2026-12-17 00:15", "23:50", DEFEAT, "2026-12-16 23:50"),
        ("2026-12-17 00:15", "23:50", APPEARANCE, "2026-12-17 23:50"),
        ("2026-12-17 20:00:00", "20:00", DEFEAT, "2026-12-17 20:00"),
        ("2026-12-17 20:00:00", "20:00", APPEARANCE, "2026-12-18 20:00"),
        # Second boundaries around the same minute.
        ("2026-12-17 19:59:59", "20:00", DEFEAT, "2026-12-16 20:00"),
        ("2026-12-17 19:59:59", "20:00", APPEARANCE, "2026-12-17 20:00"),
        ("2026-12-17 20:00:30", "20:00", DEFEAT, "2026-12-17 20:00"),
        ("2026-12-17 20:00:30", "20:00", APPEARANCE, "2026-12-18 20:00"),
        # Midnight, month and year rollover.
        ("2026-12-17 00:00:00", "00:00", DEFEAT, "2026-12-17 00:00"),
        ("2026-12-17 00:00:00", "00:00", APPEARANCE, "2026-12-18 00:00"),
        ("2026-12-31 23:59", "00:05", APPEARANCE, "2027-01-01 00:05"),
        ("2027-01-01 00:01", "23:59", DEFEAT, "2026-12-31 23:59"),
        ("2028-02-28 23:30", "01:00", APPEARANCE, "2028-02-29 01:00"),
        # Full form.
        ("2026-12-17 12:00", "2026-12-01 08:30", DEFEAT, "2026-12-01 08:30"),
        ("2026-12-17 12:00", "2026-12-25 08:30", APPEARANCE, "2026-12-25 08:30"),
        ("2026-12-17 12:00", "2026-12-01 08:30", APPEARANCE, "2026-12-01 08:30"),
        ("2026-12-17 12:00", "2026-12-17 12:00", DEFEAT, "2026-12-17 12:00"),
        # Full-width input from a Japanese keyboard.
        ("2026-12-17 12:00", " ２１：０５ ", APPEARANCE, "2026-12-17 21:05"),
    ],
)
def test_a39_a61_input_resolves_to_the_specified_instant(
    now: str, text: str, purpose: TimePurpose, expected: str
) -> None:
    assert parse_jst(text, jst(now), purpose) == jst(expected)
    # Without the colon it is the same time, also typed with full-width digits.
    assert parse_jst(text.replace(":", "").replace("：", ""), jst(now), purpose) == jst(expected)


@pytest.mark.parametrize("purpose", list(TimePurpose))
@pytest.mark.parametrize(
    "text",
    [
        "",
        "now",
        "24:00",
        "12:60",
        "9:05",
        "905",
        "12 05",
        "01205",
        "120500",
        "2460",
        "1260",
        "2026-12-17 905",
        "2026-12-17 2400",
        "20261217 1205",
        "202612171205",
        "12:05:30",
        "12:05 JST",
        "-1:00",
        "2026-13-01 10:00",
        "2026-02-30 10:00",
        "2026/12/17 10:00",
        "2026-12-17",
        "2026-12-17T10:00",
        "2026-12-17 24:00",
        "0000-01-01 00:00",
        "12:05\n12:06",
        "٠١:٠٠",
    ],
)
def test_a03_a39_malformed_time_is_rejected(text: str, purpose: TimePurpose) -> None:
    with pytest.raises(DomainError) as caught:
        parse_jst(text, jst("2026-12-17 12:00"), purpose)
    assert caught.value.code is Invalid.TIME_FORMAT


@pytest.mark.parametrize("text", ["1999-12-31 23:59", "3000-01-01 00:00", "9999-12-31 23:59"])
def test_a03_time_outside_the_supported_range_is_rejected(text: str) -> None:
    with pytest.raises(DomainError) as caught:
        parse_jst(text, jst("2026-12-17 12:00"), APPEARANCE)
    assert caught.value.code is Invalid.TIME_RANGE


def test_a39_future_defeat_is_rejected_with_second_precision() -> None:
    assert parse_jst("2026-12-17 12:01", jst("2026-12-17 12:01:00"), DEFEAT)
    with pytest.raises(DomainError) as caught:
        parse_jst("2026-12-17 12:01", jst("2026-12-17 12:00:59"), DEFEAT)
    assert caught.value.code is Invalid.DEFEAT_IN_FUTURE


def test_a02_display_is_jst_to_the_minute() -> None:
    assert format_jst(jst("2026-12-23 20:00:45")) == "2026/12/23 20:00 JST"
    assert format_jst(0) == "1970/01/01 09:00 JST"


def test_to_minute_truncates() -> None:
    assert to_minute(jst("2026-12-23 20:00:59")) == jst("2026-12-23 20:00")
    assert to_minute(jst("2026-12-23 20:00:00")) == jst("2026-12-23 20:00")


@pytest.mark.parametrize(
    ("now", "text", "expected"),
    [
        ("2026-12-23 16:00", "2026-12-23 15:00", "2026-12-23 15:00"),
        ("2026-12-23 15:00:00", "2026-12-23 15:00", "2026-12-23 15:00"),  # exactly now
        ("2026-12-23 16:00", "２０２６－１２－２３　１５：００", "2026-12-23 15:00"),
        ("2027-01-05 09:00", "2026-12-23 15:00", "2026-12-23 15:00"),  # long ago is allowed
        ("2026-12-23 16:00", "2026-12-23 1500", "2026-12-23 15:00"),
    ],
)
def test_a47_maintenance_end_is_a_full_past_jst_time(now: str, text: str, expected: str) -> None:
    assert parse_maintenance_end(text, jst(now)) == jst(expected)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("15:00", Invalid.MAINTENANCE_FORMAT),  # the date is required
        ("1500", Invalid.MAINTENANCE_FORMAT),
        ("2026-12-23 150", Invalid.MAINTENANCE_FORMAT),
        ("2026-12-23 1601", Invalid.MAINTENANCE_IN_FUTURE),
        ("2026-12-23", Invalid.MAINTENANCE_FORMAT),
        ("2026/12/23 15:00", Invalid.MAINTENANCE_FORMAT),
        ("", Invalid.MAINTENANCE_FORMAT),
        ("2026-12-23 16:01", Invalid.MAINTENANCE_IN_FUTURE),
        ("2026-02-30 15:00", Invalid.TIME_FORMAT),
        ("1999-12-31 23:59", Invalid.TIME_RANGE),
    ],
)
def test_a47_invalid_maintenance_end_is_refused(text: str, code: Invalid) -> None:
    with pytest.raises(DomainError) as raised:
        parse_maintenance_end(text, jst("2026-12-23 16:00:30"))
    assert raised.value.code is code

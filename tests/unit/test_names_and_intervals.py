from __future__ import annotations

import pytest

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.intervals import (
    format_hours,
    parse_initial_delay_hours,
    parse_respawn_hours,
    validate_delay,
    validate_initial_delay,
)
from noroshi.domain.names import normalize_name, rank_matches, validate_name


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("1", 3600),
        ("1.5", 5400),
        ("0.25", 900),
        ("12.0", 43200),
        ("0.1", 360),
        ("２．５", 9000),
        ("8760", 31536000),
        ("0.0125", 45),
        ("1.1", 3960),
    ],
)
def test_a02_fractional_hours_resolve_to_whole_seconds(text: str, seconds: int) -> None:
    assert parse_respawn_hours(text) == seconds


@pytest.mark.parametrize(
    "text",
    [
        "0",
        "0.0",
        "-1",
        "+1",
        "nan",
        "inf",
        "-inf",
        "1e3",
        "",
        "abc",
        "1,5",
        "0.0001",
        "0.3333",
        "8760.5",
        "999999",
        "1" * 400,
        "0." + "0" * 400 + "1",
        "1.5h",
    ],
)
def test_a03_invalid_interval_is_rejected(text: str) -> None:
    with pytest.raises(DomainError) as caught:
        parse_respawn_hours(text)
    assert caught.value.code is Invalid.INTERVAL


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (3600, "1時間"),
        (5400, "1.5時間"),
        (36000, "10時間"),
        (45, "0.0125時間"),
        (1, "1秒"),
        (3601, "1時間1秒"),
        (1200, "20分"),
        (900, "0.25時間"),
    ],
)
def test_interval_display_is_exact(seconds: int, text: str) -> None:
    assert format_hours(seconds) == text


@pytest.mark.parametrize("seconds", [0, -1, 86_401, 10**30])
def test_a28_invalid_delay_is_rejected(seconds: int) -> None:
    with pytest.raises(DomainError) as caught:
        validate_delay(seconds)
    assert caught.value.code is Invalid.DELAY


def test_a28_valid_delay_bounds() -> None:
    assert validate_delay(1) == 1
    assert validate_delay(86_400) == 86_400


def test_names_normalize_for_matching_but_keep_display() -> None:
    assert validate_name("  ﾀﾗｷﾝ ") == "ﾀﾗｷﾝ"
    assert normalize_name("ﾀﾗｷﾝ") == normalize_name("タラキン")
    assert normalize_name("ＡＮＴＨＡＲＡＳ") == normalize_name("Antharas")


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("", Invalid.NAME_EMPTY),
        ("　 ", Invalid.NAME_EMPTY),
        ("a\nb", Invalid.NAME_CHARACTERS),
        ("a\x00", Invalid.NAME_CHARACTERS),
        ("a‮b", Invalid.NAME_CHARACTERS),
        ("​", Invalid.NAME_CHARACTERS),
        ("あ" * 81, Invalid.NAME_TOO_LONG),
    ],
)
def test_a03_invalid_name_is_rejected(name: str, code: Invalid) -> None:
    with pytest.raises(DomainError) as caught:
        validate_name(name)
    assert caught.value.code is code


def test_name_limit_counts_code_points() -> None:
    assert validate_name("あ" * 80)


def test_a04_search_ranks_exact_then_prefix_then_substring() -> None:
    names = [normalize_name(n) for n in ["赤タラキン", "タラキン改", "タラキン", "オルフェン"]]
    assert rank_matches("ﾀﾗｷﾝ", names, key=str) == ["タラキン", "タラキン改", "赤タラキン"]
    assert rank_matches("なし", names, key=str) == []
    assert len(rank_matches("", names, key=str)) == 4


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("0", 0), ("0.0", 0), ("０", 0), ("1.5", 5400), ("0.0125", 45), ("8760", 31_536_000)],
)
def test_a47_initial_delay_accepts_zero_and_fractions(text: str, seconds: int) -> None:
    assert parse_initial_delay_hours(text) == seconds
    assert validate_initial_delay(seconds) == seconds


@pytest.mark.parametrize("text", ["-1", "-0", "abc", "", "1e3", "nan", "inf", "0.0001", "8760.1"])
def test_a47_invalid_initial_delay_is_refused(text: str) -> None:
    with pytest.raises(DomainError) as raised:
        parse_initial_delay_hours(text)
    assert raised.value.code is Invalid.INITIAL_DELAY

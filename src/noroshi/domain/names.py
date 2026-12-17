"""Boss name validation, normalization and search ranking."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Iterable

from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.limits import MAX_NAME_LENGTH


def normalize_input(text: str) -> str:
    """Fold full-width digits and punctuation typed with a Japanese IME, then trim."""
    return unicodedata.normalize("NFKC", text).strip()


def normalize_name(name: str) -> str:
    """Key for matching and uniqueness. The display spelling is stored separately."""
    return unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", name).casefold()).strip()


def validate_name(name: str) -> str:
    """Return the trimmed display name, or raise."""
    display = name.strip()
    # Cc: control, Cf: invisible formatting (bidi overrides, zero-width), Cs: lone surrogates,
    # Zl/Zp: line and paragraph separators.
    if any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in display):
        raise DomainError(Invalid.NAME_CHARACTERS)
    if not normalize_name(display):
        raise DomainError(Invalid.NAME_EMPTY)
    if len(display) > MAX_NAME_LENGTH:
        raise DomainError(Invalid.NAME_TOO_LONG)
    return display


def rank_matches[T](query: str, items: Iterable[T], key: Callable[[T], str]) -> list[T]:
    """Exact matches, then prefix, then substring; `key` returns the normalized name."""
    needle = normalize_name(query)
    ranked: list[tuple[int, str, T]] = []
    for item in items:
        name = key(item)
        if name == needle:
            rank = 0
        elif name.startswith(needle):
            rank = 1
        elif needle in name:
            rank = 2
        else:
            continue
        ranked.append((rank, name, item))
    ranked.sort(key=lambda entry: entry[:2])
    return [item for _, _, item in ranked]

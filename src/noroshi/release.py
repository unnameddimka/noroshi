"""The release notes that belong to this version of the program."""

from __future__ import annotations

import re
from typing import Final

# The newest file in doc/release-notes and doc/ja/release-notes, without its extension: a date,
# with -2, -3 and so on if there is more than one on a day. Changing it makes the bot announce the
# update once, so change it only together with new notes. They have to be on the main branch
# before the image is built, because the announcement links to them there.
RELEASE_NOTES: Final = "2026-12-22"

_FORMAT = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})(?:-([1-9][0-9]{0,2}))?")


def order(identifier: str) -> tuple[str, int]:
    """Sorts identifiers by age. Raises ValueError if it is not one."""
    match = _FORMAT.fullmatch(identifier)
    if match is None:
        raise ValueError("not a release identifier")
    return match[1], int(match[2] or 1)


def notes_url(identifier: str) -> str:
    """The Japanese notes, which anyone can read without an account."""
    return f"https://github.com/unnameddimka/noroshi/blob/main/doc/ja/release-notes/{identifier}.md"

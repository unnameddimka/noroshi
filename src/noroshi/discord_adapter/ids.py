"""Versioned component and modal identifiers.

Everything a control needs is encoded in its custom ID, so controls keep working after a restart
and no per-message state is kept. The first field is the format version: change it whenever the
meaning of the fields changes, and old controls are then rejected instead of misread.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from noroshi.application.model import Binding

VERSION = "n1"
MAX_CUSTOM_ID = 100


class PanelControl(StrEnum):
    SELECT = "select"
    FIND = "find"
    SCHEDULE = "all"
    LIST = "list"
    HELP = "help"
    RESET = "reset"


class Verb(StrEnum):
    DEFEAT_NOW = "now"
    DEFEAT_AT = "at"
    CORRECT = "fix"
    NOT_APPEARED = "none"


@dataclass(frozen=True, slots=True)
class PanelId:
    """A control on the shared panel of one generation."""

    generation: int
    control: PanelControl


@dataclass(frozen=True, slots=True)
class PanelRowId:
    """The button of one boss on the shared panel of one generation."""

    generation: int
    boss_id: int


@dataclass(frozen=True, slots=True)
class PageId:
    """Another page of a private schedule or reference; the token names its snapshot."""

    token: str
    page: int


@dataclass(frozen=True, slots=True)
class PageRowId:
    """The button of one boss on a private schedule or reference page."""

    token: str
    boss_id: int


@dataclass(frozen=True, slots=True)
class UpcomingRowId:
    """The button of one boss on the upcoming-boss list; `upcoming.py` seals and opens it."""

    sealed: str


@dataclass(frozen=True, slots=True)
class PickerPageId:
    page: int


@dataclass(frozen=True, slots=True)
class PickerSelectId:
    """The private boss selector."""


@dataclass(frozen=True, slots=True)
class PickerSearchId:
    """The button that opens the search dialog, and the dialog itself."""


@dataclass(frozen=True, slots=True)
class ActionId:
    """A button or time dialog for one boss, bound to its user and to what was shown.

    A binding with an instant belongs to a card that was opened from the upcoming-boss list: every
    action, and the card that is shown again after a typing error, stays with that occurrence.
    """

    verb: Verb
    user_id: int
    binding: Binding


@dataclass(frozen=True, slots=True)
class ConfirmId:
    token: str
    accept: bool


@dataclass(frozen=True, slots=True)
class ResetDialogId:
    """The dialog that asks an administrator for the maintenance end."""


@dataclass(frozen=True, slots=True)
class ResetConfirmId:
    """Confirm or cancel a previewed maintenance reset."""

    token: str
    accept: bool


@dataclass(frozen=True, slots=True)
class ResetPageId:
    """One page of the details of a previewed maintenance reset."""

    token: str
    page: int


@dataclass(frozen=True, slots=True)
class SearchId:
    """The open button or the selector of a temporary reply to a name typed in the panel channel.

    The token refers to the reply's in-memory record, which binds requester, panel generation,
    source message and offered bosses; it does not survive a restart.
    """

    token: str
    pick: bool


type ControlId = (
    PanelId
    | PanelRowId
    | PageId
    | PageRowId
    | UpcomingRowId
    | PickerPageId
    | PickerSelectId
    | PickerSearchId
    | ActionId
    | ConfirmId
    | ResetDialogId
    | ResetConfirmId
    | ResetPageId
    | SearchId
)

_NUMBER = r"\d{1,19}"
_ACTION = rf"(now|at|fix|none):({_NUMBER}):({_NUMBER}):({_NUMBER}):({_NUMBER}):({_NUMBER})"
_PATTERNS = {
    "panel": re.compile(rf"({_NUMBER}):(select|find|all|list|help|reset)", re.ASCII),
    "row": re.compile(rf"({_NUMBER}):({_NUMBER})", re.ASCII),
    "view": re.compile(r"(\d{1,6}):([\w-]{8,40})", re.ASCII),
    "open": re.compile(rf"({_NUMBER}):([\w-]{{8,40}})", re.ASCII),
    "next": re.compile(r"([\w-]{86})", re.ASCII),
    "page": re.compile(r"(\d{1,6})", re.ASCII),
    "pick": re.compile(r"(boss)"),
    "search": re.compile(r"(boss)"),
    "act": re.compile(_ACTION, re.ASCII),
    "one": re.compile(rf"{_ACTION}:({_NUMBER})", re.ASCII),
    "confirm": re.compile(r"(yes|no):([\w-]{8,40})", re.ASCII),
    "maint": re.compile(r"(end)"),
    "reset": re.compile(r"(yes|no):([\w-]{8,40})", re.ASCII),
    "qs": re.compile(r"(open|pick):([\w-]{8,40})", re.ASCII),
    "rpage": re.compile(r"(\d{1,3}):([\w-]{8,40})", re.ASCII),
}


def encode(control: ControlId) -> str:
    match control:
        case PanelId(generation, name):
            body = f"panel:{generation}:{name}"
        case PanelRowId(generation, boss_id):
            body = f"row:{generation}:{boss_id}"
        case PageId(token, page):
            body = f"view:{page}:{token}"
        case PageRowId(token, boss_id):
            body = f"open:{boss_id}:{token}"
        case UpcomingRowId(sealed):
            body = f"next:{sealed}"
        case PickerPageId(page):
            body = f"page:{page}"
        case PickerSelectId():
            body = "pick:boss"
        case PickerSearchId():
            body = "search:boss"
        case ActionId(verb, user_id, b):
            fields = [verb, user_id, b.boss_id, b.occurrence_id, b.revision, b.human_revision]
            kind = "act"
            if b.expected_at is not None:
                kind = "one"
                fields.append(b.expected_at)
            body = ":".join([kind, *map(str, fields)])
        case ConfirmId(token, accept):
            body = f"confirm:{'yes' if accept else 'no'}:{token}"
        case ResetDialogId():
            body = "maint:end"
        case ResetConfirmId(token, accept):
            body = f"reset:{'yes' if accept else 'no'}:{token}"
        case ResetPageId(token, page):
            body = f"rpage:{page}:{token}"
        case SearchId(token, pick):
            body = f"qs:{'pick' if pick else 'open'}:{token}"
    return f"{VERSION}:{body}"


def decode(custom_id: str) -> ControlId | None:
    """Parse a custom ID; None for anything this version did not produce."""
    version, _, rest = custom_id.partition(":")
    kind, _, body = rest.partition(":")
    pattern = _PATTERNS.get(kind)
    match = pattern.fullmatch(body) if pattern and version == VERSION else None
    if match is None:
        return None
    fields = match.groups()
    match kind:
        case "panel":
            return PanelId(int(fields[0]), PanelControl(fields[1]))
        case "row":
            return PanelRowId(int(fields[0]), int(fields[1]))
        case "view":
            return PageId(fields[1], int(fields[0]))
        case "open":
            return PageRowId(fields[1], int(fields[0]))
        case "next":
            return UpcomingRowId(fields[0])
        case "page":
            return PickerPageId(int(fields[0]))
        case "pick":
            return PickerSelectId()
        case "search":
            return PickerSearchId()
        case "act" | "one":
            user_id, *binding = map(int, fields[1:])
            return ActionId(Verb(fields[0]), user_id, Binding(*binding))
        case "maint":
            return ResetDialogId()
        case "reset":
            return ResetConfirmId(fields[1], fields[0] == "yes")
        case "rpage":
            return ResetPageId(fields[1], int(fields[0]))
        case "qs":
            return SearchId(fields[1], fields[0] == "pick")
        case _:
            return ConfirmId(fields[1], fields[0] == "yes")

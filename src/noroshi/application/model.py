"""Requests, results and views exchanged with the presentation layer."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from noroshi.domain.probability import applicable_probability
from noroshi.domain.schedule import Reason, Source, State
from noroshi.domain.timeinput import DefeatTime
from noroshi.storage.repository import Settings as Settings


@dataclass(frozen=True, slots=True)
class Actor:
    """Who triggered an interaction, with permissions as Discord reported them for it."""

    user_id: int
    guild_id: int | None
    is_admin: bool
    interaction_id: int


@dataclass(frozen=True, slots=True)
class Binding:
    """What a pending action was based on: the occurrence, and the record when it was shown.

    `expected_at` is set when the action must stay with that one occurrence for good, as from the
    upcoming-boss list: the occurrence then also has to be the one at that instant.
    """

    boss_id: int
    occurrence_id: int
    revision: int
    human_revision: int
    expected_at: int | None = None


@dataclass(frozen=True, slots=True)
class BossView:
    id: int
    name: str
    normalized_name: str
    respawn_seconds: int
    delay_override_seconds: int | None
    effective_delay_seconds: int
    cycle_delay_seconds: int
    cycle_id: int
    expected_at: int | None
    probable: bool
    state: State
    basis_cycle_id: int | None
    basis_expected_at: int | None
    last_defeat_at: int | None
    revision: int
    human_revision: int
    initial_delay_seconds: int | None
    maintenance_included: bool
    maintenance_anchor: int | None
    # How the current estimate came about.
    source: Source
    # The catalog's ordinary appearance probability; None if unknown.
    appearance_probability_percent: int | None

    @property
    def occurrence_probability(self) -> int | None:
        """The known probability if it applies to the current estimate (specification section 2)."""
        return applicable_probability(self.appearance_probability_percent, self.source)

    @property
    def suspended(self) -> bool:
        return self.state is State.NOT_APPEARED

    @property
    def unresolved(self) -> bool:
        """Initialized by a maintenance reset without a known initial delay: no estimate."""
        return self.state is State.UNRESOLVED

    @property
    def binding(self) -> Binding:
        return Binding(self.id, self.cycle_id, self.revision, self.human_revision)

    def instant_of(self, occurrence_id: int) -> int | None:
        """When an occurrence that is still open for a report was expected."""
        if occurrence_id == self.cycle_id:
            return self.expected_at
        return self.basis_expected_at if occurrence_id == self.basis_cycle_id else None

    def non_appearance_binding(self, now: int) -> Binding:
        """Ties a non-appearance report to the occurrence it would concern at this moment: the
        current one once it has elapsed, otherwise the elapsed one it was calculated from."""
        elapsed = self.expected_at is None or now >= self.expected_at
        if not elapsed and self.basis_cycle_id is not None:
            return replace(self.binding, occurrence_id=self.basis_cycle_id)
        return self.binding


@dataclass(frozen=True, slots=True)
class Overview:
    """All bosses in chronological sections (specification section 3.2)."""

    now: int
    settings: Settings
    upcoming: list[BossView]
    # Elapsed estimates waiting for a report, by estimate.
    awaiting: list[BossView]
    # Suspended and unresolved bosses, which have no usable time, by name.
    inactive: list[BossView]
    # Warnings are refused time after time; players must not rely on them.
    warnings_failing: bool = False

    @property
    def unresolved(self) -> list[BossView]:
        """Everything that is not upcoming."""
        return [*self.awaiting, *self.inactive]

    @property
    def bosses(self) -> list[BossView]:
        return [*self.upcoming, *self.awaiting, *self.inactive]


@dataclass(frozen=True, slots=True)
class ReportDefeat:
    boss_id: int
    at: DefeatTime


@dataclass(frozen=True, slots=True)
class CorrectEstimate:
    boss_id: int
    expected_at: int


@dataclass(frozen=True, slots=True)
class ReportNonAppearance:
    """`occurrence_id` is filled in by the first evaluation and never changes afterwards."""

    boss_id: int
    occurrence_id: int | None = None


@dataclass(frozen=True, slots=True)
class DeleteBoss:
    boss_id: int


type Action = ReportDefeat | CorrectEstimate | ReportNonAppearance | DeleteBoss


@dataclass(frozen=True, slots=True)
class Committed:
    """The change is durable. `boss` is the state after it, or the last state when deleted."""

    action: Action
    previous: BossView
    boss: BossView


@dataclass(frozen=True, slots=True)
class ConfirmationNeeded:
    action: Action
    boss: BossView
    reasons: frozenset[Reason]
    binding: Binding
    # New estimate for defeats and corrections, before any catch-up.
    proposed_at: int | None = None
    # The occurrence a non-appearance report would be recorded against.
    target_at: int | None = None
    target_probable: bool = False
    # Identifies the stored confirmation; filled in once it has been created.
    token: str = ""


@dataclass(frozen=True, slots=True)
class Unchanged:
    boss: BossView


@dataclass(frozen=True, slots=True)
class Duplicate:
    """This Discord interaction was already applied; nothing was changed again."""

    boss: BossView | None


type Outcome = Committed | ConfirmationNeeded | Unchanged | Duplicate


# Maintenance reset (specification section 2.3)


class ResetCategory(StrEnum):
    REINITIALIZED = "reinitialized"
    UNRESOLVED = "unresolved"
    PRESERVED = "preserved"
    EXCLUDED = "excluded"

    @property
    def changes(self) -> bool:
        return self in (ResetCategory.REINITIALIZED, ResetCategory.UNRESOLVED)


@dataclass(frozen=True, slots=True)
class ResetEntry:
    """One boss in a reset: how it is treated, its state before, and the first estimate."""

    category: ResetCategory
    boss: BossView
    first_at: int | None = None


@dataclass(frozen=True, slots=True)
class MaintenanceReset:
    """What an administrator confirms: the anchor, and the state the preview was computed from.

    `fingerprint` holds the guild's last anchor and every active boss with its revisions,
    current cycle and the values the preview shows. Any change, also automatic advancement,
    addition or removal, makes the confirmation refresh the preview (specification section 2.3).
    """

    maintenance_end: int
    fingerprint: tuple[int | None, tuple[tuple[int | bool | None, ...], ...]]


@dataclass(frozen=True, slots=True)
class ResetPreview:
    """Categories of every active boss. A token exists only when something would change."""

    maintenance_end: int
    entries: list[ResetEntry]
    already_applied: bool = False
    # Set when a confirmation was refused because the state had changed since the preview.
    refreshed: bool = False
    token: str = ""

    def of(self, category: ResetCategory) -> list[ResetEntry]:
        return [entry for entry in self.entries if entry.category is category]

    @property
    def changes(self) -> list[ResetEntry]:
        return [entry for entry in self.entries if entry.category.changes]


@dataclass(frozen=True, slots=True)
class ResetApplied:
    """The reset is durable. `entries` hold the state after it; `duplicate` means no change."""

    maintenance_end: int
    entries: list[ResetEntry]
    duplicate: bool = False

    def of(self, category: ResetCategory) -> list[ResetEntry]:
        return [entry for entry in self.entries if entry.category is category]


@dataclass(frozen=True, slots=True)
class SearchQuery:
    """The identity of a member's name message that may be deleted once they opened a boss."""

    message_id: int
    author_id: int
    edited_at: int | None
    generation: int

"""Requests, results and views exchanged with the presentation layer."""

from __future__ import annotations

from dataclasses import dataclass, replace

from noroshi.domain.schedule import Reason, State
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
    """What a pending action was based on: the occurrence, and the record when it was shown."""

    boss_id: int
    occurrence_id: int
    revision: int
    human_revision: int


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
    expected_at: int
    probable: bool
    state: State
    basis_cycle_id: int | None
    basis_expected_at: int | None
    last_defeat_at: int | None
    revision: int
    human_revision: int

    @property
    def suspended(self) -> bool:
        return self.state is State.NOT_APPEARED

    @property
    def binding(self) -> Binding:
        return Binding(self.id, self.cycle_id, self.revision, self.human_revision)

    def non_appearance_binding(self, now: int) -> Binding:
        """Ties a non-appearance report to the occurrence it would concern at this moment: the
        current one once it has elapsed, otherwise the elapsed one it was calculated from."""
        if now < self.expected_at and self.basis_cycle_id is not None:
            return replace(self.binding, occurrence_id=self.basis_cycle_id)
        return self.binding


@dataclass(frozen=True, slots=True)
class Overview:
    now: int
    settings: Settings
    upcoming: list[BossView]
    unresolved: list[BossView]

    @property
    def bosses(self) -> list[BossView]:
        return [*self.upcoming, *self.unresolved]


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

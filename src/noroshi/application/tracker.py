"""Boss tracking use cases. Each runs as one serialized unit of work on the database thread."""

from __future__ import annotations

import logging
import math
import sqlite3
from dataclasses import replace

from noroshi.application.confirmations import Confirmations
from noroshi.application.errors import (
    BossGoneError,
    ConfirmationGoneError,
    DashboardChangedError,
    NotAllowedError,
    RequestError,
    StaleActionError,
)
from noroshi.application.model import (
    Action,
    Actor,
    Binding,
    BossView,
    Committed,
    ConfirmationNeeded,
    CorrectEstimate,
    DeleteBoss,
    Duplicate,
    MaintenanceReset,
    Outcome,
    Overview,
    ReportDefeat,
    ReportNonAppearance,
    ResetApplied,
    ResetCategory,
    ResetEntry,
    ResetPreview,
    SearchQuery,
    Unchanged,
)
from noroshi.application.ports import Clock
from noroshi.domain.errors import DomainError, Invalid
from noroshi.domain.intervals import validate_delay, validate_initial_delay
from noroshi.domain.names import normalize_name, rank_matches, validate_name
from noroshi.domain.ordering import chronological
from noroshi.domain.probability import validate_probability
from noroshi.domain.schedule import (
    Reason,
    Source,
    after_defeat,
    after_maintenance,
    catch_up,
    defeat_reasons,
    non_appearance_target,
    state_of,
)
from noroshi.domain.timeinput import to_minute
from noroshi.storage.database import Database, transaction
from noroshi.storage.repository import (
    BossRow,
    CleanupKind,
    CleanupRow,
    CycleRow,
    Repository,
    Settings,
)

log = logging.getLogger(__name__)

PRUNE_BATCH = 500
CLEANUP_BATCH = 20
FIRST_CLEANUP_RETRY_SECONDS = 30
MAX_CLEANUP_RETRY_SECONDS = 3600


class Tracker:
    def __init__(self, database: Database, clock: Clock, guild_id: int, default_delay: int) -> None:
        self._db = database
        self._clock = clock
        self._guild_id = guild_id
        self._default_delay = default_delay
        self._confirmations = Confirmations()

    # Reading

    async def overview(self) -> Overview:
        """Reconcile everything that is due and return the authoritative state."""
        now = self._clock.now()
        return await self._db.run(lambda db: self._overview(db, now))

    async def boss(self, actor: Actor, boss_id: int) -> BossView:
        self.authorize(actor)
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> BossView:
            self._reconcile(db, boss_id, now)
            return self._view(self._repo(db), boss_id, now)

        return await self._db.run(work)

    async def shown_occurrence(self, actor: Actor, shown: Binding) -> BossView:
        """The boss, if the occurrence that a list showed a while ago is still open for a report.

        It has to be the current one, or the latest one that was advanced automatically, at the
        same instant. Changes of the definition do not matter here: reports, corrections and
        resets are told from them because they replace the occurrence or suspend the boss. Raises
        StaleActionError otherwise, and never chooses another occurrence.
        """
        boss = await self.boss(actor, shown.boss_id)
        # Revisions only ever grow, except if an older database was restored.
        restored = boss.revision < shown.revision or boss.human_revision < shown.human_revision
        instant = boss.instant_of(shown.occurrence_id)
        if boss.suspended or restored or instant is None or instant != shown.expected_at:
            raise StaleActionError(boss)
        return boss

    async def still_bound(self, actor: Actor, binding: Binding) -> BossView:
        """The boss, if an action with this binding would still be accepted."""
        boss = await self.boss(actor, binding.boss_id)
        self._check_binding(boss, binding, strict=False)
        return boss

    async def search(self, actor: Actor, query: str) -> list[BossView]:
        """Matching bosses, best first."""
        self.authorize(actor)
        return rank_matches(
            query, (await self.overview()).bosses, lambda boss: boss.normalized_name
        )

    async def settings(self) -> Settings:
        return await self._db.run(lambda db: self._repo(db).settings())

    # Player actions and deletion

    async def submit(
        self,
        actor: Actor,
        action: Action,
        binding: Binding | None = None,
        acknowledged: frozenset[Reason] = frozenset(),
    ) -> Outcome:
        """Apply an action, or describe what has to be confirmed first.

        `binding` ties the action to what the player saw. Without it the action is evaluated
        against the current state, as for a slash command that is executed at once.
        """
        self.authorize(actor, admin=isinstance(action, DeleteBoss))
        now = self._clock.now()
        outcome = await self._db.run(
            lambda db: self._submit(db, actor, action, binding, acknowledged, now)
        )
        if isinstance(outcome, ConfirmationNeeded):
            token = self._confirmations.create(
                actor, outcome.action, outcome.binding, outcome.reasons, now
            )
            return replace(outcome, token=token)
        return outcome

    async def confirm(self, actor: Actor, token: str) -> Outcome:
        self.authorize(actor)
        pending = self._confirmations.consume(actor, token, self._clock.now())
        if isinstance(pending.action, MaintenanceReset):
            self._confirmations.put_back(token, pending)
            raise ConfirmationGoneError
        try:
            return await self.submit(actor, pending.action, pending.binding, pending.reasons)
        except (RequestError, DomainError):
            raise
        except Exception:
            self._confirmations.put_back(token, pending)
            raise

    async def cancel(self, actor: Actor, token: str) -> None:
        self.authorize(actor)
        self._confirmations.consume(actor, token, self._clock.now())

    # Boss definitions (administrators)

    async def register(
        self,
        actor: Actor,
        name: str,
        respawn: int,
        expected_at: int,
        delay: int | None,
        *,
        initial_delay: int | None = None,
        included: bool = True,
        probability: int | None = None,
    ) -> BossView:
        self.authorize(actor, admin=True)
        display = validate_name(name)
        normalized = normalize_name(display)
        override = None if delay is None else validate_delay(delay)
        initial = None if initial_delay is None else validate_initial_delay(initial_delay)
        percent = None if probability is None else validate_probability(probability)
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> BossView:
            repo = self._repo(db)
            with transaction(db):
                if repo.already_processed(actor.interaction_id):
                    for boss in repo.bosses():
                        if boss.normalized_name == normalized:
                            return self._view(repo, boss.id, now)
                    raise BossGoneError
                if repo.name_taken(normalized):
                    raise DomainError(Invalid.NAME_DUPLICATE)
                boss_id = repo.insert_boss(
                    display,
                    normalized,
                    respawn,
                    override,
                    now,
                    initial_delay=initial,
                    included=included,
                    probability=percent,
                )
                cycle = repo.insert_cycle(
                    boss_id, expected_at, Source.INITIAL, override or self._default_delay, now
                )
                repo.set_first_cycle(boss_id, cycle.id)
                self._record(repo, actor, "register", None, self._view(repo, boss_id, now), now)
                self._advance(repo, boss_id, now)
                return self._view(repo, boss_id, now)

        return await self._db.run(work)

    async def edit(
        self,
        actor: Actor,
        boss_id: int,
        *,
        name: str | None = None,
        respawn: int | None = None,
        delay: int | None = None,
        reset_delay: bool = False,
        initial_delay: int | None = None,
        clear_initial_delay: bool = False,
        included: bool | None = None,
        probability: int | None = None,
        clear_probability: bool = False,
    ) -> tuple[BossView, BossView]:
        """Change a definition; return before and after.

        An existing estimate never moves. The one exception is an unresolved boss: a known
        initial delay initializes it from the maintenance end stored for it, as the reset would
        have done.
        """
        self.authorize(actor, admin=True)
        if delay is not None and reset_delay:
            raise DomainError(Invalid.DELAY_CONFLICT)
        if initial_delay is not None and clear_initial_delay:
            raise DomainError(Invalid.INITIAL_DELAY_CONFLICT)
        if probability is not None and clear_probability:
            raise DomainError(Invalid.PROBABILITY_CONFLICT)
        wanted: dict[str, int | str | None] = {}
        if name is not None:
            wanted["name"] = validate_name(name)
            wanted["normalized_name"] = normalize_name(name)
        if respawn is not None:
            wanted["respawn_seconds"] = respawn
        if delay is not None or reset_delay:
            wanted["delay_override_seconds"] = None if delay is None else validate_delay(delay)
        if initial_delay is not None or clear_initial_delay:
            wanted["initial_delay_seconds"] = (
                None if initial_delay is None else validate_initial_delay(initial_delay)
            )
        if included is not None:
            wanted["maintenance_included"] = included
        if probability is not None or clear_probability:
            wanted["appearance_probability_percent"] = (
                None if probability is None else validate_probability(probability)
            )
        if not wanted:
            raise DomainError(Invalid.NOTHING_TO_EDIT)
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> tuple[BossView, BossView]:
            self._reconcile(db, boss_id, now)
            repo = self._repo(db)
            with transaction(db):
                boss, cycle = self._load(repo, boss_id)
                before = self._to_view(boss, cycle, now)
                changed = {k: v for k, v in wanted.items() if getattr(boss, k) != v}
                if not changed or repo.already_processed(actor.interaction_id):
                    return before, before
                if "normalized_name" in changed and repo.name_taken(
                    str(changed["normalized_name"]), boss_id
                ):
                    raise DomainError(Invalid.NAME_DUPLICATE)
                initial = changed.get("initial_delay_seconds")
                values: dict[str, int | str | None] = {
                    k: int(v) if isinstance(v, bool) else v for k, v in changed.items()
                }
                if (
                    before.unresolved
                    and isinstance(initial, int)
                    and boss.maintenance_anchor is not None
                ):
                    # The new cycle takes the reporting delay as it is after this edit.
                    override = boss.delay_override_seconds
                    if "delay_override_seconds" in wanted:
                        override = delay if delay is None else validate_delay(delay)
                    edited = replace(boss, delay_override_seconds=override)
                    first = repo.insert_cycle(
                        boss.id,
                        after_maintenance(boss.maintenance_anchor, initial),
                        Source.MAINTENANCE_RESET,
                        self._delay(edited),
                        now,
                        reset_id=cycle.reset_id,
                    )
                    self._retire(repo, cycle, "initial_delay", first.id, now)
                    values["current_cycle_id"] = first.id
                repo.change_boss(boss, now, human=True, **values)
                self._advance(repo, boss_id, now)
                after = self._view(repo, boss_id, now)
                self._record(repo, actor, "edit", before, after, now)
                return before, after

        return await self._db.run(work)

    # Maintenance reset (administrators)

    async def preview_reset(self, actor: Actor, maintenance_end: int) -> ResetPreview:
        """Classify every active boss for a reset at `maintenance_end`; nothing is changed."""
        self.authorize(actor, admin=True)
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> tuple[ResetPreview, MaintenanceReset | None]:
            self._reconcile_all(db, now)
            return self._reset_plan(self._repo(db), maintenance_end, now)

        preview, pending = await self._db.run(work)
        return self._offer_reset(actor, preview, pending, now)

    async def confirm_reset(self, actor: Actor, token: str) -> ResetPreview | ResetApplied:
        """Apply a previewed reset in one transaction, or refresh the preview if anything that
        matters has changed since; then nothing is applied and a new confirmation is needed."""
        self.authorize(actor, admin=True)
        now = self._clock.now()
        pending = self._confirmations.consume(actor, token, now)
        reset = pending.action
        if not isinstance(reset, MaintenanceReset):
            self._confirmations.put_back(token, pending)
            raise ConfirmationGoneError

        def work(
            db: sqlite3.Connection,
        ) -> tuple[ResetPreview | ResetApplied, MaintenanceReset | None]:
            repo = self._repo(db)
            if repo.already_processed(actor.interaction_id):
                return ResetApplied(reset.maintenance_end, [], duplicate=True), None
            self._reconcile_all(db, now)
            with transaction(db):
                preview, current = self._reset_plan(repo, reset.maintenance_end, now)
                if preview.already_applied:
                    repo.mark_processed(actor.interaction_id, "maintenance_reset", now)
                    return ResetApplied(reset.maintenance_end, [], duplicate=True), None
                if current != reset:
                    return replace(preview, refreshed=True), current
                return self._apply_reset(repo, actor, preview, now), None

        try:
            result, fresh = await self._db.run(work)
        except (RequestError, DomainError):
            raise
        except Exception:
            self._confirmations.put_back(token, pending)
            raise
        if isinstance(result, ResetPreview):
            return self._offer_reset(actor, result, fresh, now)
        return result

    async def pending_reset(self, actor: Actor, token: str) -> ResetPreview:
        """The current preview of a reset that is waiting for confirmation, which stays usable.

        If the state has changed meanwhile, confirming it gives a fresh preview instead.
        """
        self.authorize(actor, admin=True)
        now = self._clock.now()
        reset = self._confirmations.peek(actor, token, now).action
        if not isinstance(reset, MaintenanceReset):
            raise ConfirmationGoneError

        def work(db: sqlite3.Connection) -> ResetPreview:
            self._reconcile_all(db, now)
            return self._reset_plan(self._repo(db), reset.maintenance_end, now)[0]

        return replace(await self._db.run(work), token=token)

    def _offer_reset(
        self, actor: Actor, preview: ResetPreview, pending: MaintenanceReset | None, now: int
    ) -> ResetPreview:
        if pending is None:
            return preview
        token = self._confirmations.create(actor, pending, None, frozenset(), now)
        return replace(preview, token=token)

    # Settings

    async def ensure_guild(self, server_label: str) -> None:
        """Apply the deployment's server label. Other persisted settings are never touched."""
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> bool:
            repo = self._repo(db)
            with transaction(db):
                changed = repo.ensure_guild(server_label, now)
                if changed:
                    repo.audit("server_label", now, after={"server_label": server_label})
                return changed

        if await self._db.run(work):
            log.info("server label updated from deployment configuration")

    async def set_notification_channel(self, actor: Actor, channel_id: int) -> None:
        await self._change_settings(
            actor, "notification_channel", {"notification_channel_id": channel_id}
        )

    async def set_notification_role(self, actor: Actor, role_id: int | None) -> None:
        await self._change_settings(actor, "notification_role", {"notification_role_id": role_id})

    async def set_dashboard(
        self, actor: Actor, channel_id: int, message_id: int, generation: int
    ) -> bool:
        """Make a newly posted panel the active one, unless another was activated meanwhile.

        False means that this interaction was handled before and nothing was changed.
        """
        values: dict[str, int | None] = {
            "dashboard_channel_id": channel_id,
            "dashboard_message_id": message_id,
            "dashboard_generation": generation,
        }
        return await self._change_settings(actor, "dashboard", values)

    async def already_handled(self, actor: Actor) -> bool:
        """Whether this very interaction has changed something before (a repeated delivery)."""
        return await self._db.run(lambda db: self._repo(db).already_processed(actor.interaction_id))

    async def _change_settings(
        self, actor: Actor, operation: str, values: dict[str, int | None]
    ) -> bool:
        self.authorize(actor, admin=True)
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> bool:
            repo = self._repo(db)
            with transaction(db):
                if repo.already_processed(actor.interaction_id):
                    return False
                current = repo.settings()
                generation = values.get("dashboard_generation")
                if generation is not None and generation != current.dashboard_generation + 1:
                    raise DashboardChangedError
                if values.get("dashboard_message_id") in repo.cleanup_ids():
                    raise DashboardChangedError  # see retire_panel_copy
                repo.update_settings(now, **values)
                if "notification_channel_id" in values:
                    # A valid channel may rescue warnings whose window is still open.
                    repo.retry_pending_now(now)
                repo.audit(
                    operation,
                    now,
                    actor_id=actor.user_id,
                    interaction_id=actor.interaction_id,
                    before={name: getattr(current, name) for name in values},
                    after=values,
                )
                repo.mark_processed(actor.interaction_id, operation, now)
                return True

        return await self._db.run(work)

    async def replace_dashboard_message(
        self, channel_id: int, old_message_id: int, message_id: int, generation: int
    ) -> bool:
        """Make a replacement in the same channel the active panel; False if another was activated
        meanwhile or the replacement is itself waiting to be deleted.

        The generation stays when a deleted message is posted again. A new generation means that
        the old message still exists in a format that cannot be edited any more: its removal is
        recorded together with the switch, so that an interruption cannot leave it behind.
        """
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> bool:
            repo = self._repo(db)
            with transaction(db):
                current = repo.settings()
                previous = current.dashboard_generation
                if (current.dashboard_channel_id, current.dashboard_message_id) != (
                    channel_id,
                    old_message_id,
                ) or generation not in (previous, previous + 1):
                    return False
                if message_id in repo.cleanup_ids():  # see retire_panel_copy
                    return False
                values = {"dashboard_message_id": message_id, "dashboard_generation": generation}
                repo.update_settings(now, **values)
                operation = "dashboard_recreated"
                if generation != previous:
                    operation = "dashboard_replaced"
                    repo.schedule_cleanup(channel_id, old_message_id, now, CleanupKind.FEEDBACK)
                repo.audit(
                    operation,
                    now,
                    before={name: getattr(current, name) for name in values},
                    after=values,
                )
                return True

        return await self._db.run(work)

    async def retire_panel_copy(self, channel_id: int, message_id: int) -> bool:
        """Record a copy of the panel for deletion; False if it is the active panel.

        This is final. A deletion can be under way or be repeated at any time, also after a
        restart, so a recorded message never becomes the active panel again.
        """
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> bool:
            repo = self._repo(db)
            with transaction(db):
                if repo.settings().dashboard_message_id == message_id:
                    return False
                repo.schedule_cleanup(channel_id, message_id, now, CleanupKind.FEEDBACK)
                return True

        return await self._db.run(work)

    async def retired_messages(self) -> frozenset[int]:
        """The messages that are recorded for deletion and not known to be deleted yet."""
        return await self._db.run(lambda db: self._repo(db).cleanup_ids())

    # Background work

    async def reconcile_all(self) -> int:
        """Advance every boss that is due; a failing boss does not stop the others."""
        now = self._clock.now()
        return await self._db.run(lambda db: self._reconcile_all(db, now))

    async def schedule_cleanup(
        self,
        channel_id: int,
        message_id: int,
        after_seconds: int,
        kind: CleanupKind = CleanupKind.FEEDBACK,
    ) -> None:
        delete_at = self._clock.now() + after_seconds

        def work(db: sqlite3.Connection) -> None:
            with transaction(db):
                self._repo(db).schedule_cleanup(channel_id, message_id, delete_at, kind)

        await self._db.run(work)

    async def schedule_search_cleanup(
        self, channel_id: int, reply_id: int | None, query: SearchQuery
    ) -> None:
        """After the requester opened a boss: remove the reply now and their query after checks."""
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> None:
            repo = self._repo(db)
            with transaction(db):
                if reply_id is not None:
                    repo.schedule_cleanup(channel_id, reply_id, now, CleanupKind.SEARCH_REPLY)
                repo.schedule_cleanup(
                    channel_id,
                    query.message_id,
                    now,
                    CleanupKind.SEARCH_QUERY,
                    author_id=query.author_id,
                    edited_at=query.edited_at,
                    generation=query.generation,
                )

        await self._db.run(work)

    async def due_cleanups(self) -> list[CleanupRow]:
        now = self._clock.now()
        return await self._db.run(lambda db: self._repo(db).due_cleanups(now, CLEANUP_BATCH))

    async def finish_cleanup(self, message_id: int) -> None:
        def work(db: sqlite3.Connection) -> None:
            with transaction(db):
                self._repo(db).finish_cleanup(message_id)

        await self._db.run(work)

    async def postpone_cleanup(
        self, cleanup: CleanupRow, category: str, *, transient: bool, retry_after: float | None
    ) -> None:
        """Try again later, ever more rarely. The record stays until the message is gone."""
        wait = MAX_CLEANUP_RETRY_SECONDS
        if transient:
            wait = min(wait, FIRST_CLEANUP_RETRY_SECONDS * 2 ** min(cleanup.attempts, 10))
            wait = max(wait, math.ceil(retry_after or 0))
        next_attempt_at = self._clock.now() + wait

        def work(db: sqlite3.Connection) -> None:
            with transaction(db):
                self._repo(db).postpone_cleanup(cleanup.message_id, next_attempt_at, category)

        await self._db.run(work)

    async def prune(self, history_days: int, interaction_days: int) -> int:
        """Delete one bounded batch of expired history and return how many rows went."""
        now = self._clock.now()

        def work(db: sqlite3.Connection) -> int:
            with transaction(db):
                return self._repo(db).prune(
                    now, now - history_days * 86_400, now - interaction_days * 86_400, PRUNE_BATCH
                )

        return await self._db.run(work)

    # Internals: everything below except authorize() runs on the database thread

    def authorize(self, actor: Actor, *, admin: bool = False) -> None:
        if actor.guild_id != self._guild_id or (admin and not actor.is_admin):
            raise NotAllowedError

    def _repo(self, db: sqlite3.Connection) -> Repository:
        return Repository(db, self._guild_id)

    def _delay(self, boss: BossRow) -> int:
        return boss.delay_override_seconds or self._default_delay

    def _load(self, repo: Repository, boss_id: int) -> tuple[BossRow, CycleRow]:
        boss = repo.boss(boss_id)
        cycle = repo.cycle(boss.current_cycle_id) if boss else None
        if boss is None or cycle is None:
            raise BossGoneError
        return boss, cycle

    def _view(self, repo: Repository, boss_id: int, now: int) -> BossView:
        return self._to_view(*self._load(repo, boss_id), now)

    def _to_view(self, boss: BossRow, cycle: CycleRow, now: int) -> BossView:
        return BossView(
            id=boss.id,
            name=boss.name,
            normalized_name=boss.normalized_name,
            respawn_seconds=boss.respawn_seconds,
            delay_override_seconds=boss.delay_override_seconds,
            effective_delay_seconds=self._delay(boss),
            cycle_delay_seconds=cycle.delay_seconds,
            cycle_id=cycle.id,
            expected_at=cycle.expected_at,
            probable=cycle.probable,
            state=state_of(cycle.expected_at, boss.suspended, now),
            # A suspended boss has no running provisional chain.
            basis_cycle_id=None if boss.suspended else cycle.basis_cycle_id,
            basis_expected_at=None if boss.suspended else cycle.basis_expected_at,
            last_defeat_at=boss.last_defeat_at,
            revision=boss.revision,
            human_revision=boss.human_revision,
            initial_delay_seconds=boss.initial_delay_seconds,
            maintenance_included=boss.maintenance_included,
            maintenance_anchor=boss.maintenance_anchor,
            source=cycle.source,
            appearance_probability_percent=boss.appearance_probability_percent,
        )

    def _overview(self, db: sqlite3.Connection, now: int) -> Overview:
        self._reconcile_all(db, now)
        repo = self._repo(db)
        views = [self._view(repo, boss.id, now) for boss in repo.bosses()]
        settings = repo.settings()
        # Without a channel no warnings are expected, so none can fail.
        failing = settings.notification_channel_id is not None and repo.warnings_failing(now)
        return Overview(now, settings, *chronological(views), warnings_failing=failing)

    def _reconcile_all(self, db: sqlite3.Connection, now: int) -> int:
        advanced = 0
        for boss in self._repo(db).bosses():
            try:
                advanced += self._reconcile(db, boss.id, now)
            except (DomainError, RequestError):
                log.exception("boss could not be advanced", extra={"boss_id": boss.id})
        return advanced

    def _reconcile(self, db: sqlite3.Connection, boss_id: int, now: int) -> bool:
        with transaction(db):
            return self._advance(self._repo(db), boss_id, now)

    def _advance(self, repo: Repository, boss_id: int, now: int) -> bool:
        """Catch up one boss inside the caller's transaction. Assumes, never reports, defeats."""
        boss, cycle = self._load(repo, boss_id)
        if boss.suspended or cycle.expected_at is None:
            return False
        delay = self._delay(boss)
        step = catch_up(cycle.expected_at, cycle.delay_seconds, delay, boss.respawn_seconds, now)
        if step is None:
            return False
        basis = cycle
        if step.count > 1:
            # Only the latest skipped occurrence stays addressable for a late report.
            basis = repo.insert_cycle(
                boss.id,
                step.basis.expected_at,
                Source.ASSUMED_DEFEAT,
                delay,
                now,
                assumed_defeat_at=step.basis.expected_at - boss.respawn_seconds,
            )
        new = repo.insert_cycle(
            boss.id,
            step.expected_at,
            Source.ASSUMED_DEFEAT,
            delay,
            now,
            assumed_defeat_at=step.basis.assumed_defeat_at,
            basis=basis,
        )
        for finished in {cycle.id, basis.id}:
            repo.supersede(finished, "assumed_defeat", new.id, now)
        repo.close_delivery(cycle.id, "expired", now, create=True)
        repo.change_boss(boss, now, human=False, current_cycle_id=new.id)
        repo.audit(
            "advance",
            now,
            boss_id=boss.id,
            cycle_id=new.id,
            before={"expected_at": cycle.expected_at, "probable": cycle.probable},
            after={
                "expected_at": new.expected_at,
                "probable": True,
                "advances": step.count,
                "last_occurrence_at": step.basis.expected_at,
                "assumed_defeat_at": step.basis.assumed_defeat_at,
                "first_delay_seconds": cycle.delay_seconds,
                "delay_seconds": delay,
                "respawn_seconds": boss.respawn_seconds,
            },
        )
        return True

    def _submit(
        self,
        db: sqlite3.Connection,
        actor: Actor,
        action: Action,
        binding: Binding | None,
        acknowledged: frozenset[Reason],
        now: int,
    ) -> Outcome:
        repo = self._repo(db)
        if repo.already_processed(actor.interaction_id):
            boss = repo.boss(action.boss_id)
            return Duplicate(self._view(repo, boss.id, now) if boss else None)
        # Committed separately so that what a confirmation shows is already durable.
        self._reconcile(db, action.boss_id, now)
        with transaction(db):
            before = self._view(repo, action.boss_id, now)
            if binding is not None:
                self._check_binding(before, binding, strict=isinstance(action, DeleteBoss))
            if (
                isinstance(action, CorrectEstimate)
                and action.expected_at == before.expected_at
                and not before.probable
                and not before.suspended
            ):
                return Unchanged(before)
            needed = self._evaluate(repo, action, before, binding, now)
            if needed.reasons - acknowledged:
                return needed
            self._apply(repo, actor, needed.action, before, now)
            if isinstance(action, DeleteBoss):
                return Committed(action, before, before)
            self._advance(repo, action.boss_id, now)
            return Committed(needed.action, before, self._view(repo, action.boss_id, now))

    def _check_binding(self, boss: BossView, binding: Binding, *, strict: bool) -> None:
        """Tolerate automatic advancement of the same occurrence, and nothing else.

        `strict` is for administrative actions, where any change of the record counts.
        """
        unchanged = boss.revision == binding.revision
        only_automatic = boss.human_revision == binding.human_revision
        eligible = binding.occurrence_id in (boss.cycle_id, boss.basis_cycle_id)
        if binding.expected_at is not None:
            eligible = boss.instant_of(binding.occurrence_id) == binding.expected_at
        if not (only_automatic and eligible and (unchanged or not strict)):
            raise StaleActionError(boss)

    def _evaluate(
        self, repo: Repository, action: Action, boss: BossView, binding: Binding | None, now: int
    ) -> ConfirmationNeeded:
        """Conditions that apply to the action in the current state, and what to show for them."""
        bound = boss.binding
        if binding is not None:
            bound = replace(
                bound, occurrence_id=binding.occurrence_id, expected_at=binding.expected_at
            )
        match action:
            case ReportDefeat(at=at):
                if boss.maintenance_anchor is not None and at.instant < boss.maintenance_anchor:
                    raise DomainError(Invalid.DEFEAT_BEFORE_MAINTENANCE)
                reasons = defeat_reasons(
                    at, boss.expected_at, boss.basis_expected_at, boss.last_defeat_at
                )
                proposed = after_defeat(at.instant, boss.respawn_seconds)
                return ConfirmationNeeded(action, boss, reasons, bound, proposed_at=proposed)
            case CorrectEstimate(expected_at=expected_at):
                reasons = frozenset({Reason.CORRECTION})
                return ConfirmationNeeded(action, boss, reasons, bound, proposed_at=expected_at)
            case ReportNonAppearance(occurrence_id=target_id):
                current = non_appearance_target(
                    boss.expected_at, boss.basis_expected_at, boss.suspended, now
                )
                if target_id is None:
                    if (
                        not current
                        and binding is not None
                        and binding.occurrence_id == boss.cycle_id
                    ):
                        # Bound to the estimate ahead: its predecessor is not what was meant.
                        raise DomainError(Invalid.NOT_YET_EXPECTED)
                    # What the player saw stays the target, even if the next one has elapsed too.
                    bound_to_basis = (
                        binding is not None and binding.occurrence_id == boss.basis_cycle_id
                    )
                    target_id = (
                        boss.cycle_id if current and not bound_to_basis else boss.basis_cycle_id
                    )
                target = repo.cycle(target_id)
                if target is None or target.id not in (boss.cycle_id, boss.basis_cycle_id):
                    raise StaleActionError(boss)
                return ConfirmationNeeded(
                    ReportNonAppearance(boss.id, target.id),
                    boss,
                    frozenset({Reason.NON_APPEARANCE}),
                    replace(bound, occurrence_id=target.id),
                    target_at=target.expected_at,
                    target_probable=target.probable,
                )
            case DeleteBoss():
                return ConfirmationNeeded(action, boss, frozenset({Reason.DELETION}), bound)

    def _apply(
        self, repo: Repository, actor: Actor, action: Action, before: BossView, now: int
    ) -> None:
        boss, cycle = self._load(repo, action.boss_id)
        match action:
            case ReportDefeat(at=at):
                operation = "defeat"
                new = repo.insert_cycle(
                    boss.id,
                    after_defeat(at.instant, boss.respawn_seconds),
                    Source.REPORTED_DEFEAT,
                    self._delay(boss),
                    now,
                    reported_defeat_at=at.instant,
                )
                self._retire(repo, cycle, "reported_defeat", new.id, now)
                repo.change_boss(
                    boss,
                    now,
                    human=True,
                    current_cycle_id=new.id,
                    suspended=0,
                    last_defeat_at=at.instant,
                )
            case CorrectEstimate(expected_at=expected_at):
                operation = "correct"
                new = repo.insert_cycle(
                    boss.id, expected_at, Source.MANUAL_ESTIMATE, self._delay(boss), now
                )
                same_minute = cycle.expected_at is not None and to_minute(expected_at) == to_minute(
                    cycle.expected_at
                )
                if same_minute and not cycle.probable and not boss.suspended:
                    # Players see no difference, so a warning already sent still holds.
                    repo.copy_sent_delivery(cycle.id, new.id, now)
                self._retire(repo, cycle, "manual_estimate", new.id, now)
                repo.change_boss(boss, now, human=True, current_cycle_id=new.id, suspended=0)
            case ReportNonAppearance(occurrence_id=occurrence_id):
                operation = "non_appearance"
                if occurrence_id is None:
                    raise RuntimeError("non-appearance must target an occurrence")
                if occurrence_id != cycle.id:
                    self._retire(repo, cycle, "non_appearance", None, now)
                repo.mark_not_appeared(occurrence_id, actor.user_id, now)
                repo.close_delivery(occurrence_id, "expired", now, create=False)
                repo.change_boss(boss, now, human=True, current_cycle_id=occurrence_id, suspended=1)
            case DeleteBoss():
                self._retire(repo, cycle, "deleted", None, now)
                repo.change_boss(boss, now, human=True, current_cycle_id=None, deleted_at=now)
                self._record(repo, actor, "delete", before, None, now)
                return
        self._record(repo, actor, operation, before, self._view(repo, boss.id, now), now)

    def _reset_plan(
        self, repo: Repository, maintenance_end: int, now: int
    ) -> tuple[ResetPreview, MaintenanceReset | None]:
        """Categories for a reset at `maintenance_end`, and what a confirmation binds to.

        No confirmation is possible for an anchor that was already applied or when nothing would
        change. An anchor older than the last applied one is refused.
        """
        if maintenance_end > now:
            raise DomainError(Invalid.MAINTENANCE_IN_FUTURE)
        last = repo.last_reset_anchor()
        if last is not None and maintenance_end < last:
            raise DomainError(Invalid.MAINTENANCE_BEFORE_LAST)
        bosses = [self._view(repo, boss.id, now) for boss in repo.bosses()]
        entries = []
        for boss in bosses:
            if not boss.maintenance_included:
                entries.append(ResetEntry(ResetCategory.EXCLUDED, boss))
            elif boss.last_defeat_at is not None and boss.last_defeat_at >= maintenance_end:
                entries.append(ResetEntry(ResetCategory.PRESERVED, boss))
            elif boss.initial_delay_seconds is None:
                entries.append(ResetEntry(ResetCategory.UNRESOLVED, boss))
            else:
                first = after_maintenance(maintenance_end, boss.initial_delay_seconds)
                entries.append(ResetEntry(ResetCategory.REINITIALIZED, boss, first))
        order = list(ResetCategory)
        entries.sort(key=lambda e: (order.index(e.category), e.boss.normalized_name, e.boss.id))
        preview = ResetPreview(maintenance_end, entries, already_applied=last == maintenance_end)
        if preview.already_applied or not preview.changes:
            return preview, None
        state = sorted(
            (
                boss.id,
                boss.revision,
                boss.human_revision,
                boss.cycle_id,
                boss.expected_at,
                boss.probable,
                boss.suspended,
            )
            for boss in bosses
        )
        fingerprint = (last, tuple(state))
        return preview, MaintenanceReset(maintenance_end, fingerprint)

    def _apply_reset(
        self, repo: Repository, actor: Actor, preview: ResetPreview, now: int
    ) -> ResetApplied:
        """Reinitialize the changed bosses inside the caller's transaction."""
        anchor = preview.maintenance_end
        summary = {
            category.value: [entry.boss.id for entry in preview.of(category)]
            for category in ResetCategory
        }
        reset_id = repo.insert_reset(anchor, actor.user_id, actor.interaction_id, now, summary)
        results = []
        for entry in preview.entries:
            if not entry.category.changes:
                results.append(entry)
                continue
            boss, cycle = self._load(repo, entry.boss.id)
            new = repo.insert_cycle(
                boss.id,
                entry.first_at,
                Source.MAINTENANCE_RESET,
                self._delay(boss),
                now,
                reset_id=reset_id,
            )
            self._retire(repo, cycle, "maintenance_reset", new.id, now)
            repo.change_boss(
                boss,
                now,
                human=True,
                current_cycle_id=new.id,
                suspended=0,
                maintenance_anchor=anchor,
            )
            self._advance(repo, boss.id, now)
            after = self._view(repo, boss.id, now)
            self._audit(repo, actor, "maintenance_reset", entry.boss, after, now)
            results.append(replace(entry, boss=after))
        repo.audit(
            "maintenance_reset_applied",
            now,
            actor_id=actor.user_id,
            interaction_id=actor.interaction_id,
            after={"reset_id": reset_id, "maintenance_end": anchor, **summary},
        )
        repo.mark_processed(actor.interaction_id, "maintenance_reset", now)
        return ResetApplied(anchor, results)

    def _retire(
        self, repo: Repository, cycle: CycleRow, reason: str, by: int | None, now: int
    ) -> None:
        repo.supersede(cycle.id, reason, by, now)
        repo.close_delivery(cycle.id, "superseded", now, create=False)

    def _record(
        self,
        repo: Repository,
        actor: Actor,
        operation: str,
        before: BossView | None,
        after: BossView | None,
        now: int,
    ) -> None:
        """Write the audit entry and the idempotency record in the same transaction."""
        self._audit(repo, actor, operation, before, after, now)
        repo.mark_processed(actor.interaction_id, operation, now)

    def _audit(
        self,
        repo: Repository,
        actor: Actor,
        operation: str,
        before: BossView | None,
        after: BossView | None,
        now: int,
    ) -> None:
        def values(view: BossView | None) -> dict[str, object] | None:
            if view is None:
                return None
            return {
                "name": view.name,
                "respawn_seconds": view.respawn_seconds,
                "delay_override_seconds": view.delay_override_seconds,
                "expected_at": view.expected_at,
                "probable": view.probable,
                "state": view.state.value,
                "last_defeat_at": view.last_defeat_at,
                "initial_delay_seconds": view.initial_delay_seconds,
                "maintenance_included": view.maintenance_included,
                "maintenance_anchor": view.maintenance_anchor,
                "appearance_probability_percent": view.appearance_probability_percent,
            }

        subject = after or before
        repo.audit(
            operation,
            now,
            actor_id=actor.user_id,
            interaction_id=actor.interaction_id,
            boss_id=subject.id if subject else None,
            cycle_id=subject.cycle_id if subject else None,
            before=values(before),
            after=values(after),
        )

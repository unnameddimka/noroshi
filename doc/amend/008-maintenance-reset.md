# Amendment 008 — Reinitialize tracking after game maintenance

**Date:** 2026-12-18
**Scope:** Product intent and downstream contracts.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-002.1](../obs/002-acceptance-maintenance-and-search.md), [OBS-003.1](../obs/003-acceptance-boss-data-list-and-purple.md).

## Context and rationale

Game maintenance can end later than its scheduled end; the group's timers need to reflect the actual end of maintenance. Irina asks for a reset action instead of correcting bosses individually. Reported first-appearance delays differ from ordinary respawn intervals, and the available catalog data is incomplete or conflicting. The exact game mechanics and values are not independently established for every boss on サイハ2.

## Accepted change

- Players need a way to reinitialize the tracking of the applicable bosses together using the actual maintenance-end date and time (JST).
- Calculate each first expected appearance using its own initial post-maintenance delay. After a reported defeat, continue using that boss's ordinary respawn interval.
- Represent a known zero delay separately from an unknown delay. Missing initial-delay data must not silently become zero or another guessed value. Leave tracking explicitly unresolved where the first estimate cannot be established; allow the missing timing information to be supplied or tracking to be recovered manually.
- Preserve the existing provisional and explicit non-appearance tracking principles, useful notifications and recovery of individual bosses. A maintenance reset is a new initialization event, not an actual reported defeat.

The exact permission to execute the reset and edit delays, confirmation and recovery behavior, handling immediately due bosses, stale actions and notifications, repeat submissions, timestamp interpretation and UI are specification decisions. No claim is made that every boss actually restarts its cycle after maintenance. The applicability of the reset and catalog values must be distinguished from the scheduling model.

## Impact and propagation

- Intent: incorporate the newly identified user need and distinction between first appearance and subsequent respawns.
- Specification: define the reset operation, data representation, permissions, safe state transitions and acceptance criteria.
- Plan, implementation, verification, deployment and acceptance: reconcile the affected portions in order, preserving unaffected behavior and evidence.

Separate research into boss timing data may provide better evidence but is not a dependency for defining a safe reset capability that represents uncertainty honestly. No specific catalog corrections or production changes are authorized by this decision.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

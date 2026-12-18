# Amendment 009 — Compact chronological boss overview

**Date:** 2026-12-18
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-003.2](../obs/003-acceptance-boss-data-list-and-purple.md).

## Context and rationale

Irina finds a list of bosses much more convenient than navigating individual views. A compact chronological overview lets the group plan multiple upcoming fights at a glance. Displaying the tracked bosses and estimated appearance times is already part of the intent; this amendment changes the prominence and presentation of that information.

## Accepted change

- Make a compact chronological list of tracked bosses the main overview, ordered by next estimated appearance.
- Show names, estimated times and relevant tracking status; keep probable estimates and unresolved/suspended timers distinguishable. Do not treat unknown or suspended estimates as reliable upcoming appearances.
- Preserve the individual boss view for defeat registration, time correction and non-appearance reports, accessible through the existing selector and the direct search accepted in Amendment 010. Keep personal interactions isolated and the shared panel clean.
- Retain applicable Japanese/JST presentation, permissions and timing semantics.

Exact layout, navigation, pagination and placement of unresolved entries are specification decisions. A copyable game-chat summary is not an accepted requirement.

## Impact and propagation

Intent already requires viewing the boss list and estimated times. The earliest affected stage is Specification. Reconcile the plan, interface implementation, verification, deployment and acceptance as needed; reuse unaffected domain logic and evidence.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

# Amendment 013 — Display game-defined boss appearance probability

**Date:** 2026-12-18
**Scope:** Product intent and downstream contracts.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-006.3](../obs/006-mobile-overview-probability-and-quick-actions.md); relevant evidence [OBS-004](../obs/004-official-reserve-boss-timing-data.md).
**Related decision:** [Amendment 011](011-boss-catalog-reconciliation.md), source-aware catalog policy.

## Context and rationale

Irina clarified that the percentage in her example (100%) is the game's respawn/appearance probability, not Noroshi's confidence in its estimated time. Knowing the published game parameter alongside expected times may help players prioritize appearances. The existing intent acknowledges that appearance is not guaranteed but does not require maintaining or presenting a game-defined probability.

## Accepted change

- Allow players to see the known game-defined appearance probability when planning boss fights, alongside the estimated appearance time. Maintain it as optional boss catalog information, editable under the existing administrator role split.
- Display known sourced values, including 100% where actually established. Omit the probability from the compact list when unknown; never substitute 100% or infer a value from a missing field.
- Distinguish the game's probability of appearance from Noroshi's probable/unconfirmed timer state. A known 100% game probability does not prove a defeat was reported, that a timer is reliable, or that a boss actually appeared.
- The probability is informational only: do not use it to calculate appearance times, change warning eligibility, modify provisional progression or alter explicit non-appearance handling. Numerical probability calculation/prediction and automatic game-data acquisition remain out of scope.

The exact representation, validation, editing and display, and whether initial post-maintenance appearance and ordinary respawn require distinct probability values, are specification decisions informed by the meaning of the source data. Do not assume one applies to the other without evidence. Use credible target-server information and the historical official table identified by OBS-004; its probability column was intentionally excluded from the earlier timing transcription. Review relevant source values/applicability as a bounded planning/data task, not a new Research cycle or an authorized catalog write. Preserve unknowns and conflicting evidence; actual catalog application needs separate approval as under 011.

## Impact and propagation

Intent: explicitly include the new user need to see known game probabilities without computing them. Specification: define catalog contract, validation and distinct presentation. Reconcile plan, implementation, verification, deployment and acceptance. No particular source values or live data changes are authorized by this decision.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

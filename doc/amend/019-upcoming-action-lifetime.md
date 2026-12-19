# Amendment 019 — Long-lived upcoming-boss action entry points

**Date:** 2026-12-19
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-009.2](../obs/009-maintenance-zero-and-next-action-lifetime.md).
**Related decisions:** [003](003-pending-actions-and-time-input.md), [014](014-inline-boss-actions.md), [016](016-schedule-and-reference-views.md).

## Context and rationale

Irina clarified that the desired long-lived controls are the defeat (`討伐`) and non-appearance (`未出現`) actions in the upcoming-boss schedule (`/next`, `/次のボス`). A player should be able to open the schedule in advance and use its actions as events occur, without unnecessarily reopening the schedule just before every report. The current specification allows private schedule snapshots to expire. This is a workflow refinement, not a reported malfunction of the deployed candidate.

## Accepted change

- Make retained upcoming-list row actions durable, requester-scoped entry points to a fresh individual action flow rather than expiring them merely because the list has been open for a long time. Preserve the existing fixed two-hour membership and ordering of a displayed snapshot; do not imply that an old display is current.
- Identify the boss and relevant occurrence explicitly and obtain current authoritative state. Never silently apply a report intended for an earlier occurrence to a later one. When the intended occurrence is obsolete, superseded or ambiguous, provide clear feedback and an explicit recovery or reconfirmation path, as appropriate.
- Preserve existing authorization, requester isolation, stable boss identity, occurrence/revision checks, idempotency, mandatory confirmations and their bounded lifetime. A durable entry point is not indefinite authorization to commit an old mutation.
- During specification, establish the feasible Discord message/interaction lifetime and select the least-friction safe design. If the retained private control cannot remain usable for the desired lifetime, specify a practical refresh/reopen or alternative entry point that fulfills the workflow as closely as possible. Do not promise unlimited platform availability without evidence; test actual iPhone behavior during commissioning.

## Impact and propagation

Earliest affected stage: Specification (including §§3.2, 3.4 and A58–A59 as applicable). Reconcile the private schedule versus durable panel distinction and the expiration/recovery behavior of 014/016; update acceptance criteria for long-open views, stale or changed occurrences, requester isolation, restart and bounded confirmation. Then reconcile the Plan, implementation/tests, independent verification, deployment and actual mobile commissioning. Preserve the intent, existing unrelated panel/reference-list behavior and applicable prior evidence. No new Research lifecycle or production change is authorized by this amendment.

OBS-009.1 is a separate operational data correction under the existing maintenance model, not part of this product amendment. Its concrete field-level catalog delta and separate operational authorization remain necessary.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

# Amendment 015 — Compact numeric time input

**Date:** 2026-12-19
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-007.3](../obs/007-mobile-commissioning-feedback.md).
**Related decision:** [Amendment 003](003-pending-actions-and-time-input.md).

## Context and rationale

Irina finds colon entry inconvenient on the phone and requests entering `0816` instead of `08:16`. Rejecting unsupported input is consistent with the old specification, not independently established as a defect. The desired improvement is to make the existing manual timing operations easier.

## Accepted change

- Accept an unambiguous four-digit `HHMM` short form alongside `HH:MM` for applicable manual time inputs. Retain existing accepted forms and strict validation of valid hours and minutes; do not silently reinterpret malformed values.
- Apply the existing JST date/midnight interpretation, distinct past defeat and future appearance handling, interpreted-date feedback and confirmation, revision and mutation safeguards identically to equivalent inputs.
- Preserve the requirement for an explicit full calendar date and time for maintenance reset. Whether to additionally accept a colonless time within a full-date form is a bounded specification detail; do not accept bare `HHMM` as a maintenance anchor.

Update the relevant input help, validation and acceptance coverage in the subsequent stages.

## Impact and propagation

Earliest affected stage: Specification (time input and affected commands/modals, confirmation and help contracts). Reconcile parser, UI, tests, documentation, deployment and acceptance; no change to product intent or scheduling semantics.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

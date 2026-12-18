# Amendment 011 — Source-aware boss catalog reconciliation

**Date:** 2026-12-18
**Scope:** Plan and operational execution/verification; intent and specification unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-004](../obs/004-official-reserve-boss-timing-data.md), building on OBS-002.5 and OBS-003.1.

## Context and rationale

Research found the official Japanese Reserve-world patch table of 2025-05-28, applicable historically to Eden and Saiha. It records ordinary intervals for 42 bosses, explicit first-appearance delays for 24, and source dashes for the remaining 18. Dashes are unknown, not zero. The same-date Korean publisher data corroborates the table but neither source establishes every current value for Saiha 2 in December 2026. More recent credible local reports may supersede it. The table is not necessarily the group's roster.

The updated intent and specification already support distinct ordinary intervals, nullable initial delays and maintenance reset. The knowledge gap concerns operational catalog values rather than a new product capability. Source-aware reconciliation reduces player effort while avoiding replacement of reliable local timings with stale or inapplicable data.

## Accepted change

- Add a bounded, one-off operational work item to the delivery plan. Compare the actual tracked SQLite catalog with the historical Japanese official data and credible target-server evidence, by exact boss identity and game context. Prepare a reviewable per-boss/per-field proposed delta, including source/date, disagreement, missing data and uncertainty.
- Prefer more recent credible local confirmation where values conflict; do not infer zero from missing data or copy the ordinary interval into the initial-delay field. Flag unresolved conflicts and any potential new roster entries for separate review. Do not silently add or remove bosses or replace the whole catalog.
- Prepare the agreed changes before application. Apply only the separately approved catalog delta, after the new version is deployed and the required schema migration has completed, with a protected backup and validation of persistent timer and history preservation. Retain the existing verification and deployment authorization gates; document and verify changed values and recovery/rollback as appropriate.
- This is a one-off operational reconciliation, not a requirement for a universal import interface, automatic game data acquisition or new scheduling behavior.

## Impact and propagation

Earliest affected stage: Plan. Integrate the work item alongside propagation of 008–010 and schedule preparation and authorized execution/verification in the relevant work packages. Intent and specification require no changes from OBS-004. The research branch is completed; the observation remains historical evidence and uncertainty, not a live verified catalog. No concrete database write, schema execution, import or deployment is authorized by this decision alone.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

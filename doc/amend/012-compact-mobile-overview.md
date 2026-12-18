# Amendment 012 — Compact mobile schedule overview

**Date:** 2026-12-18
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-006.1–2](../obs/006-mobile-overview-probability-and-quick-actions.md).
**Related decision:** [Amendment 009](009-chronological-overview.md), refined by this amendment.

## Context and rationale

Irina reviewed the deployed overview on iPhone and found the repeated full dates, status, countdowns and timing parameters too verbose. She explicitly preferred the developer's illustrative compact name/time list. She also wants to see several upcoming bosses to plan gaps for activities such as a meal break. The intent already calls for viewing the tracked bosses and estimated appearance times. The existing specification, however, requires full dates and countdowns per future row, as well as a long literal probable label.

## Accepted change

- Make the shared chronological overview and personal paginated list compact and suitable for scanning on a phone: one concise row per boss where feasible, with name and scheduled time as the primary information.
- State JST once for the list and group or clearly label calendar-day boundaries. Do not make a time on another date look like one on the current date.
- Move ordinary respawn interval, maintenance parameters and other detailed timing information to the individual boss view. Do not require a separate countdown on every overview row.
- Replace repetitive long probable labels in these compact lists with an unambiguous compact marker and visible explanatory legend; retain the explicit uncertainty distinction and existing full labels in individual views, notifications and other non-compact contexts. Keep elapsed, suspended and unresolved states distinguishable and accessible; never fabricate times or silently omit them. Retain deterministic chronological order and pagination.
- Keep the single-nearest-boss behavior of /next and /次のボス and use the compact list for planning multiple upcoming appearances. No separate two-hour view, configurable horizon or new command is accepted now.

The exact layout, status markers, pagination, heading and date grouping belong to Specification; coordinate with Amendments 013 and 014. Verify the actual rendered mobile presentation during commissioning and seek real user feedback rather than assuming a text mockup proves usability.

## Impact and propagation

Earliest affected stage: Specification (including the existing D19, A51, display and uncertainty requirements). Reconcile the affected plan, implementation, verification, deployment and acceptance. Preserve scheduling, notification behavior, stable boss identities, permissions and personal interaction isolation. No live changes authorized by this decision.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

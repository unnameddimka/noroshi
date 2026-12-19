# Amendment 016 — Separate upcoming schedule and alphabetical boss reference

**Date:** 2026-12-19
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-007.4–5](../obs/007-mobile-commissioning-feedback.md).
**Related decisions:** [009](009-chronological-overview.md), [010](010-direct-boss-search.md), [012](012-compact-mobile-overview.md), [014](014-inline-boss-actions.md). Partially supersedes 012.

## Context and rationale

Irina wants to plan upcoming fights and breaks using the schedule but find a specific boss and its ordinary respawn interval through a reference list. These are different tasks. The current slash autocomplete offers at most 25 suggestions; requiring all 50 tracked bosses in one native autocomplete response is not a viable requirement. Existing name refinement and picker/search paths are useful.

## Accepted change

- Retain the shared pinned panel as a compact chronological overview with boss-bound actions under 012 and 014.
- Change `/next` / `/次のボス` to show the expected upcoming appearances within the next two hours, rather than only the nearest boss. Retain clear nearest-boss identification, JST and date boundaries, uncertainty and meaningful empty-window feedback. A configurable horizon and an additional command are not requested.
- Change `/list` / `/一覧` to a complete browsable alphabetical/name-ordered reference list, with boss names and ordinary respawn intervals easy to scan, retaining access to estimate/status and individual details/actions. Decide appropriate ordering of Japanese names, compact row content and pagination in Specification. Keep all tracked bosses reachable, including unresolved/suspended entries.
- Preserve name-refined autocomplete, the existing picker and direct text search/individual view; the planned row actions also reduce the need for repeated selection. Explain the 25-suggestion limit and verify phone navigation. No separate `/boss` command approved now.

**Partial supersession:** This decision replaces 012's nearest-only `/next`, chronological `/list`, exclusion of a two-hour view, and the restriction on displaying ordinary interval details insofar as the new alphabetical reference list needs that interval. All unaffected compactness, calendar-date clarity, status/uncertainty, access and action-safety requirements of 012 and 014 remain applicable. The original historical record is unchanged; reconcile both decisions directly in the still-pending Specification rather than implement an intermediate version.

## Impact and propagation

Earliest affected stage: Specification. Reconcile command and view contracts, help, tests, plan, implementation, verification, deployment and acceptance. Product intent already requires viewing schedules and looking up bosses, including the nearest boss; preserve this capability. No change to timing calculations, notifications or permissions.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

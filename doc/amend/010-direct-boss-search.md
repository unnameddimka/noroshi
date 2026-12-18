# Amendment 010 — Direct boss search in the panel channel

**Date:** 2026-12-18
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-002.2](../obs/002-acceptance-maintenance-and-search.md), [OBS-003.2](../obs/003-acceptance-boss-data-list-and-purple.md).

## Context and rationale

Irina wants to find a boss by typing its name or part of it in the designated panel channel, without navigating a selector or invoking a slash command. Name search, including partial matches, is already part of the intent. The group also values a clean shared panel and independent personal interactions.

## Accepted change

- Support boss search through an ordinary message containing a full or partial boss name in the designated panel channel; server-wide chat search is not needed.
- An unambiguous match leads to the same personal boss action view as selector-based selection. Ambiguous matches require an explicit choice; do not guess the boss.
- Keep the panel clean, including temporary search queries and responses, without deleting unrelated conversation, notifications or the primary panel. Preserve personal interaction isolation.
- Reuse the existing timer operations and permission boundaries across access paths; retain slash commands and selector-based access.

The specification must decide how search is distinguished from unrelated conversation, no-match handling, feedback visibility and lifetime, and the safe mechanism and permissions for removing qualifying search queries and responses. Ordinary user-message deletion and Message Content access are not authorized capabilities under the current specification; assess the necessary Discord configuration, least privilege and privacy before implementing the accepted interaction. No live permission changes are authorized here.

## Impact and propagation

Intent already requires search by full/partial boss name. The earliest affected stage is Specification, including Discord interface, permissions and feedback contracts. Reconcile the affected plan, implementation and verification, then deployment and acceptance; preserve existing timer semantics and valid evidence.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

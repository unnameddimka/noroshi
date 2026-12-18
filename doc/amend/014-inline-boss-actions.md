# Amendment 014 — Boss reporting actions directly from the schedule

**Date:** 2026-12-18
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-006.4](../obs/006-mobile-overview-probability-and-quick-actions.md).
**Related decisions:** [Amendment 009](009-chronological-overview.md), [Amendment 012](012-compact-mobile-overview.md).

## Context and rationale

Irina wants to report defeat and non-appearance directly from the visible list, without separately finding and selecting a boss. Both operations already exist in the intent and individual action view. The goal is to reduce interaction friction on a phone, not invent new tracking operations or replace the existing individual view.

## Accepted change

- Provide a control associated with each actionable displayed boss row in the chronological overview/list, leading directly to defeat and non-appearance reporting for that specific boss. No second boss search or selection should be necessary.
- A per-boss menu offering those actions is preferred if supported and sufficiently compact; a per-row button opening the existing personal boss action view is acceptable. Preserve the existing individual view, selector, direct text search and slash commands.
- Bind operations to stable boss/occurrence identity and retain existing user/guild authorization, expiry, stale-action and revision protection, confirmation requirements, private interaction isolation, durable mutations and feedback. Do not let another player's use replace the shared list or change another player's personal state.
- Respect component count, text size, paging and mobile layout constraints. Maintain access to all bosses and distinguish unavailable/inactive actions appropriately. Preserve the compact schedule requirements of Amendment 012.

Discord Components V2 documents a Section with a button or Overflow Menu accessory; the pinned discord.py 2.7.1 library supports Section and Button via LayoutView, but Overflow Menu support and actual iPhone rendering have not been established. See [Discord component reference](https://docs.discord.com/developers/components/reference#section). Choose the supported exact control and message/refresh/pagination strategy in Specification, including fallbacks and the effect of replacing legacy embed panels with Components V2 if selected. Verify real rendering and interactions during the applicable gates; separate research is not required now.

## Impact and propagation

Earliest affected stage: Specification, including D19/A51, interface and action binding. Reconcile affected plan, implementation, verification, deployment and acceptance. Preserve existing timer semantics and valid evidence. No account, guild, runtime or deployment changes authorized by this decision.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

# Amendment 018 — Panel replacement when Discord refuses the pin

**Date:** 2026-12-19
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-008](../obs/008-dashboard-replacement-pin-denial.md).
**Related decisions:** [002](002-containerized-deployment.md), [007](007-single-instance-commissioning.md), [009](009-chronological-overview.md), [014](014-inline-boss-actions.md), [016](016-schedule-and-reference-views.md).

## Context and rationale

A change of message format requires a new panel message. Specification §3.2 asks for it to be created and pinned before the obsolete one is retired, and also for degraded operation if the pin permission is missing. Plan R12 requires the pin before the canonical switch without exception. Taken literally, one missing permission would keep an old-format panel in charge that the new release can no longer update. A current panel without a pin is more useful to players than an outdated pinned one. The developer chose to switch and warn on 2026-12-19, before R11–R14 started; this amendment makes that choice part of the contracts and defines its limits.

## Accepted change

1. **Exception.** The normal order stays: create the replacement, pin it, durably switch the canonical message and generation, retire the obsolete message. If Discord explicitly refuses the pin of a successfully created replacement, switch nevertheless: mark and log the panel as degraded, notify administrators where possible, keep retrying the pin at later refreshes, and continue timers and slash commands.
2. **Explicit refusal, narrowly defined.** Only two answers count: the bot lacks the permission, or the channel's pin list is full. After any other failure, including temporary or ambiguous errors and a replacement that no longer exists, the existing canonical panel stays active and the replacement is attempted again within the existing bounds. This protection applies while the existing panel still works; if it was itself deleted, there is nothing to preserve.
3. **`/パネル` (`/panel`) is unchanged.** The explicit administrator command activates the new panel even if pinning fails temporarily. The administrator is told immediately that it is not pinned, and later refreshes retry the pin.
4. **Commissioning.** An unpinned, degraded panel is a usable state but not a completed one. P08 passes only with evidence that the one canonical active panel is actually pinned.

An obsolete message whose pin cannot be removed is not a second active panel: its controls are rejected by their generation. The amendment grants no permission, deletes no unrelated message and changes no timer, setting, history or delivery rule.

## Alternatives considered

- Keep the plan's strict rule and reverse the developer's earlier choice. Rejected: it leaves an outdated pinned panel because of one missing permission.
- Treat every permanent error as a refusal. Rejected: the replacement may no longer exist, and switching to it would leave the channel without a panel until the next refresh.
- Apply the stricter rule to `/パネル` as well. Not adopted: the administrator sees the result at once and the pin is retried.

## Impact and propagation

Earliest affected stage: Specification (§3.2 and acceptance criteria A21, A22 and A62 as applicable). Then Plan (R12, P07, P08 and traceability), followed by a small implementation delta with tests and any affected operator guidance, and a new candidate image for P07.

Known discrepancy at the time of the decision: candidate `233353694d9f2a3b71370e6b603438438881f43d` treats every permanent error as a refusal. A test against the simulated Discord confirmed that a replacement deleted between posting and pinning becomes canonical and the old panel is removed; the next refresh, about a minute later, posts a panel again. Timers are unaffected. The permission, full pin list and temporary error cases already behave as accepted.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

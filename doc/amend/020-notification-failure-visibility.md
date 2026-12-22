# Amendment 020 — Visible notification failures

**Date:** 2026-12-22
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-012](../obs/012-notification-nonce-overflow.md), the monitoring gap described there.
**Related decisions:** [012](012-compact-mobile-overview.md), [017](017-compact-mobile-notifications.md), [018](018-panel-replacement-without-pin.md).

## Context and rationale

After the R16 upgrade Discord permanently rejected every warning for an occurrence with a long number. This went on for about two days: by the snapshot of 2026-12-22, 294 occurrences were affected. The container stayed healthy throughout, and the failures were visible only as warnings in its log. The developer noticed the silence in the channel; no part of the system reported it.

Specification §7 requires the health status to contain the oldest pending warning that is still inside its window. That value disappears as soon as the window closes, so repeated complete failures leave no trace in it. Specification §3.2 lets the panel show and announce its own degradation, but nothing comparable exists for notifications. The controlled upgrade was recorded as technically successful without a single warning having been observed on the new release.

The defect that caused the failure is not part of this amendment. It is an implementation error against the existing contracts and is corrected separately and first.

## Accepted change

- Treat sustained failure to deliver due warnings as a degraded state of a core function, distinct from process liveness. Keep it recorded when no warning is currently due, and clear it when a warning is delivered again.
- Report the state as unhealthy in the local health status and in the container healthcheck. As before, this is a diagnosis: it does not restart the process, and a permanent rejection must not cause a restart loop.
- Show a short Japanese warning on the shared panel while the state lasts, so that players know that they cannot rely on notifications and should watch the panel. Mention nobody.
- Log enough detail to find the cause of a permanent rejection, such as the rejected field, without secrets, message content or personal data.
- After every update, require one actual warning from the new release to be observed in the notification channel before the upgrade counts as technically successful. Wait for an ordinary warning; send no test pings and do not replay expired ones.

## To be settled in the specification

- When failures count as sustained: how many occurrences or how much time, and how a single rejected warning, a missing channel or permission and an ordinary Discord outage are treated. A short outage must not raise the alarm.
- Exact panel wording and its place within the Components V2 limits, and how it combines with the existing degraded states.
- Whether the state must survive a restart, and how this is achieved. Prefer a solution without a schema change, which would complicate rollback.

## Alternatives considered

- Relying on the log or on the daily infrastructure audit alone: rejected. The log contained the failures and nobody saw them.
- Making this a prerequisite of the notification correction: rejected. It would prolong the loss of a core function.
- Announcing the failure in the notification channel: not chosen as the main path, because that channel is what fails.

## Impact and propagation

Earliest affected stage: Specification (§§3.2, 4 and 7, acceptance criteria A16, A19, A25 and the panel criteria as applicable, and a new criterion). Then the Plan, including the P08 procedure for every later upgrade, implementation and tests, operations guide, independent verification and deployment. The intent already requires notifications to arrive and stays unchanged. Warning eligibility, window, retry, deduplication and expiry rules are not changed.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

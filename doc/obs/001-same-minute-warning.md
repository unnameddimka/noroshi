# OBS-001 — Same-minute correction and warning identity

**Date:** 2026-12-17. **Origin:** Verification of candidate `8c531dc`.  
**Status:** Observed; no triage initiated; no accepted amendment.

## Observation

`src/noroshi/application/tracker.py:577–579` copies an already sent delivery to a new correction cycle if its displayed JST minute is unchanged and the boss is not suspended. `tests/integration/test_outbox.py:160–172` explicitly tests this behavior.

Section 4 says a correction inside the warning window is eligible immediately and a materially revised cycle has its own notification. Section 2.1 distinguishes exact same-value no-ops from actual corrections. A10 requires an independent notification cycle on manual recovery. The contract does not explicitly define materiality by displayed minute. A same-minute correction can change stored seconds, or change a probable estimate into an ordinary estimate without changing the displayed minute.

## Possible dispositions

Retain the optimization and explicitly define when warning reuse is acceptable (including treatment of changes in probability), or enforce independent notification eligibility for corrections that create a new cycle. Consider avoiding unnecessary role pings while keeping useful notifications and the existing seconds-precision scheduling contract. Reviewer preference: consider the optimization in triage rather than assume it is inherently wrong.

The current implementation is not authorized to change the specification. This observation is separate from the five review findings; no amendment has been accepted and no triage has been requested. The human decides whether and when to investigate the contract. Pending observation alone is not a request to stop the local correction cycle. Any actual contract discrepancy that blocks readiness must still be reported before verification sign-off.

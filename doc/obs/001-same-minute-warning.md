# OBS-001 — Same-minute correction and warning identity

**Date:** 2026-12-17. **Origin:** Verification of candidate `8c531dc`.  
**Status:** Triage concluded; accepted as [Amendment 006](../amend/006-warning-materiality.md); integrated in the specification, plan and implementation; independent verification pending.

## Observation

`src/noroshi/application/tracker.py:577–579` copies an already sent delivery to a new correction cycle if its displayed JST minute is unchanged and the boss is not suspended. `tests/integration/test_outbox.py:160–172` explicitly tests this behavior.

Section 4 says a correction inside the warning window is eligible immediately and a materially revised cycle has its own notification. Section 2.1 distinguishes exact same-value no-ops from actual corrections. A10 requires an independent notification cycle on manual recovery. The contract does not explicitly define materiality by displayed minute. A same-minute correction can change stored seconds, or change a probable estimate into an ordinary estimate without changing the displayed minute.

## Possible dispositions before triage

Retain the optimization and explicitly define when warning reuse is acceptable (including treatment of changes in probability), or enforce independent notification eligibility for corrections that create a new cycle. Consider avoiding unnecessary role pings while keeping useful notifications and the existing seconds-precision scheduling contract. Reviewer preference: consider the optimization in triage rather than assume it is inherently wrong.

At discovery, no amendment was accepted. This observation was separate from the five review findings and did not stop the local correction cycle.

## Triage decision — 2026-12-17

The human developer initiated and concluded triage after Review 001's five fixes were independently rechecked. Accepted [Amendment 006](../amend/006-warning-materiality.md): reuse an already successful warning on manual correction only when displayed JST date/minute, probable attribute and active/suspended status are unchanged. Material changes retain independent warning eligibility within the existing window. Intent unaffected; earliest affected stage Specification. The human authorized publication and return to Intent → Specification; integration remains pending.

## Integration — 2026-12-17

The accepted change has since been integrated in the specification (§4.1, A46), the plan (R04–R05) and the implementation (`0d85e34`). See [Amendment 006](../amend/006-warning-materiality.md). Independent verification is pending.

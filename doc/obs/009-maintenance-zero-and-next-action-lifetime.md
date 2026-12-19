# OBS-009 — Confirmed maintenance timing and lifetime of upcoming-boss actions

**Date:** 2026-12-19. **Origin:** Irina's reply to the developer's questions following [OBS-007](007-mobile-commissioning-feedback.md).  
**Status:** Collected during P07 verification; awaiting Development Triage and any separately required operational authorization. This observation records the two previously open clarifications. It does not change the product contracts or authorize deployment or a data mutation.

## OBS-009.1 — Initial post-maintenance delays reported as zero

**Clarification of OBS-007.6.** Irina confirmed that the bosses for which the first appearance time is not specified appear immediately when maintenance ends. This is affirmative user-reported game knowledge, not an inference from missing values.

**Implication.** The P08 catalog reconciliation recorded 25 unknown initial delays. If the definitions still correspond to the set Irina confirmed, the appropriate value for each is a known zero rather than unknown. The existing maintenance model already represents this distinction: the first estimate is the actual maintenance-end instant plus the known delay (zero here), with the ordinary boss-specific respawn interval used after a reported defeat. An unresolved timer with a recorded maintenance anchor can be recovered by setting its known delay through the existing validated operation.

**Candidate disposition.** Reconcile the current affected boss identities and values against the confirmed set and prepare a per-boss delta for explicit approval. Preserve any already known credible values, normal intervals, unrelated definitions, and valid timers according to the current contract; use the authorized validated edit path with appropriate backup, audit and verification. Do not indiscriminately turn future unknown values into zeros, assume the old count is still current, or run another global maintenance reset merely to update these settings. This is provisionally an operational catalog correction under the existing contract, not a change to maintenance logic. The actual target catalog and an approved concrete delta have not been inspected or changed for this observation.

**Affected baseline:** Intent §§3, 4.4; [Specification](../spec.md) §§2.1–2.3; Amendments 008 and 011.

## OBS-009.2 — Upcoming-boss result actions should remain usable over time

**Clarification of OBS-007.1.** Irina explained that by buttons without a time limit she specifically meant the planned popup/inline actions in the upcoming-boss list: register a defeat (`討伐`) or report that a boss did not appear (`未出現`). She is not asking about the pinned panel's lifetime or explicitly asking to abolish the expiry of an already initiated confirmation. No malfunction of the new actions has been reported; the clarified desire concerns the planned workflow.

**User value / workflow inference.** A player can open the upcoming schedule in advance and then use its boss actions as events happen, rather than reopening the list shortly before every report. This is particularly useful on the phone. The exact desired interaction (for example, direct row action versus a control opening a fresh individual action view) and the acceptable recovery path if the old display has become stale remain to be settled.

**Contract gap.** Amendments 014 and 016 provide per-row access to individual actions and the private two-hour `/next` / `/次のボス` schedule. The current Specification §3.2 keeps shared pinned-panel row entry points available across ordinary refresh/restart, but allows personal paginated snapshots to expire and requires reopening an entry point when that happens. A59 verifies this existing distinction. The two-hour schedule is a fixed snapshot for membership and ordering; retaining an old display is not the same as retaining the validity of its bound occurrence or an already initiated mutation. Therefore, the clarification goes beyond the currently guaranteed lifetime of private upcoming-list controls.

**Candidate disposition for triage.** Consider letting a retained upcoming-list entry act as a durable, owner-scoped entry point to a fresh action flow, with current state and the relevant occurrence made explicit. Alternatively, assess a refreshed/reopened schedule or another low-friction access path that meets the real workflow if the private-message platform cannot support the desired lifetime. Do not silently rebind a report intended for an older occurrence to a later one; if the intended occurrence is obsolete, ambiguous or superseded, provide current-state feedback and explicit recovery or reconfirmation as appropriate. Preserve authorization, requester isolation, stable boss identity, occurrence/revision checks, idempotency, mandatory confirmations and their bounded lifetime. Indefinite availability of an entry point is not indefinite authorization to commit an old mutation.

The feasible Discord interaction/message lifetime and actual iPhone behavior require confirmation before promising an unlimited private control. No new platform capability, long-lived UI design or change to confirmation safety has been verified or selected. A contract change, if accepted, should explicitly reconcile 014/016 and the existing Specification, test coverage and commissioning criteria.

**Affected baseline:** Intent §§4.2, 4.5; Specification §§3.2, 3.4, A58–A59; Amendments 003, 014 and 016.

## Scope and follow-up

Both user clarifications are now recorded; they replace the open questions about the intended controls and the user-reported zero-delay condition in OBS-007.1/6. Actual per-boss reconciliation and the appropriate interaction design remain separate tasks. The current candidate is being verified against its existing accepted contracts. Neither clarification establishes a defect in that candidate or a reason by itself to halt the current verification/controlled deployment; retain all existing gates and obtain any further approvals through ordinary Development Triage and P08 operational authorization. No source, state marker, catalog, timer or running service was modified.

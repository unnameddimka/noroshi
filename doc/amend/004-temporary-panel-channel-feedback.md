# Amendment 004 — Temporary feedback in the panel channel

**Date:** 2026-12-17  
**Scope:** Technical specification and plan; no change to product intent.  
**Historical record only:** The current design is in [specification](../spec.md) and [plan](../plan.md). When this record was created, the change below had been chosen by the developer and implemented, but not yet incorporated into either document.

## Context and rationale

The specification requires that successful timer changes are visible to the group through the dashboard and through concise Japanese feedback in the interaction channel. It does not say how long that feedback stays.

Players are expected to use the buttons of the pinned panel, so most feedback appears in the panel's own channel. The panel is a normal message: every further message pushes it up until players have to open the pinned messages to find it. After a busy evening the channel would contain mostly outdated reports.

## Proposed technical change

- The bot deletes its own public success messages in the channel of the current panel after five minutes. The panel already shows the result, and the audit log keeps the record.
- Messages in any other channel stay. The same applies to alerts and administrator notices, wherever they are sent.
- The pending deletion is stored in the database, so that a restart does not leave messages behind. If Discord is unavailable, deletion is tried again later.
- The bot deletes only messages that it recorded as its own feedback. The rule that it never deletes unrelated messages or pins is unchanged.
- The duration is a deployment setting with a default of 300 seconds. No additional Discord permission is needed.

## Alternatives considered

- Keeping all feedback permanently: simplest, but the panel gets lost in its own channel.
- Showing feedback only to the player who acted: keeps the channel clean, but others no longer notice who reported what.
- Posting feedback in the notification channel instead: mixes routine reports with alerts that should attract attention.

## Authorization and propagation history

| Stage | Historical outcome |
|---|---|
| Intent | Not affected. |
| Specification | The developer chose this behavior from the presented alternatives before implementation started. Propagation pending; the specification is read-only during implementation. |
| Plan | Not changed. Propagation pending, after the specification. |
| Implementation | Included in P03–P05 with automated tests, because the specification leaves the lifetime of feedback open and the behavior does not contradict it. If the proposal is rejected, a small code change restores permanent feedback; the setting alone allows at most one day. |

Propagation is expected to affect specification sections 3.2, 3.4 and 6, acceptance case A21, and plan stages P04 and P05.

The historical reasoning may inform future discussions. It does not override the active documents.

## Triage decision — 2026-12-17

Accepted. The developer confirmed that separate panel and notification channels are the preferred organization. Their configuration remains independent; selecting the same channel is not prohibited. Feedback is posted in the interaction channel, and only qualifying bot-owned public success feedback in the current panel channel is registered for cleanup. Preserve the audit record, alerts, administrator notices and the pinned panel. Previously recorded deletions still run after relocation; an already deleted message is a completed cleanup. Keep the existing deployment setting, default 300 seconds, range 10–86400 seconds, without a disable setting for v1.

The expanded impact includes specification §§3.2, 3.4, 5 and 6, acceptance coverage including A21–A22, plan P01 and P03–P07, and acceptance traceability. The developer authorized the return to Specification after triage of this amendment and Amendment 005. Intent remains unchanged. The existing implementation is retained; reconcile it and its tests against the updated contracts during the appropriate downstream stages. Specification and plan integration remain pending; no independent verification is claimed.

## Specification integration — 2026-12-17

The developer authorized integration of the accepted triage decisions into both living specifications and transition to Planning. The specification now defines independent panel/notification channel settings, temporary recorded bot-owned player success feedback only, the 300-second default and 10–86400-second deployment setting, durable cleanup and retry across restart/relocation, already absent message handling, preservation of other messages and audit, and least-privilege deletion. D14, revised A21–A22 and A41–A43 document the decision and acceptance contract.

English specification blob: `a7c3e2f45fd107f71ad1f156942239b965b18872`; Japanese specification blob: `172951035e4dd4da84842869ecb07a60984c608e`. Both are included in the same commit as this entry. Plan propagation and implementation reconciliation remain pending. The existing implementation and tests are retained, but do not constitute independent verification of the clarified contract.

## Plan integration — 2026-12-17

The developer authorized a remaining-work plan rather than repeating completed work packages, publication and transition to Implementation. R01 reconciles the already implemented cleanup behavior against the current specification, including configuration, persistence, retry and deletion safety. R03 updates operations guidance and reruns the candidate checks; P07 retains independent verification, including live evidence. All 45 acceptance criteria remain mapped, including A21–A22 and A41–A43. Prior evidence is preserved in STATE.md. No implementation delta or verification was performed in this planning step.

English plan blob: `2ea1ce7dd049f03f1b63cc0ed3b07ae1de99f6a9`; Japanese plan blob: `01e6769ce2614cd912fb5a1387e1a9eb97ac3597`. The plans and state transition are included in the same commit as this history entry.

## Implementation — 2026-12-17

Implemented in R01, candidate commit `8c531dc`. The developer confirmed that "player action" covers defeat, time correction and non-appearance, whoever reports them; the results of registering, editing and deleting a boss stay visible. Evidence and corrected discrepancies are recorded in STATE.md. No independent verification is claimed.

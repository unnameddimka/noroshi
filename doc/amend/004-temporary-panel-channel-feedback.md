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

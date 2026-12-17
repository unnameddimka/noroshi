# Amendment 004 — Temporary feedback in the panel channel

**Date:** 2026-12-17  
**Scope:** Technical specification and plan; no change to product intent.  
**Historical record only:** The current design is in [specification](../spec.md) and [plan](../plan.md).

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

## Triage decision — 2026-12-17

Accepted. The developer confirmed that separate panel and notification channels are the preferred organization. Their configuration remains independent; selecting the same channel is not prohibited. Feedback is posted in the interaction channel, and only qualifying bot-owned public success feedback in the current panel channel is registered for cleanup. Preserve the audit record, alerts, administrator notices and the pinned panel. Previously recorded deletions still run after relocation; an already deleted message is a completed cleanup. Keep the existing deployment setting, default 300 seconds, range 10–86400 seconds, without a disable setting for v1.

The developer subsequently confirmed that a player action means defeat, time correction or non-appearance, regardless of the reporter's role; registering, editing and deleting a boss are administrative actions whose feedback remains visible. The accepted impact covers specification §§3.2, 3.4, 5 and 6, D14, A21–A22 and A41–A43, and downstream planning, implementation and verification. Intent remains unchanged.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen; subsequent integration and verification progress belongs in the register.

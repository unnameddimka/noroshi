# Amendment 001 — Continue tracking without defeat confirmation

**Date:** 2026-12-17  
**Scope:** Product intent and specification.  
**Historical record only:** The current requirements and design are in [intent](../intent.md) and [specification](../spec.md).

## Context and rationale

Irina's additional feedback was that if no confirmation of a boss defeat arrives in chat, the next respawn should be marked as probable, and the bot should assume that the boss was defeated 30 seconds after its expected appearance. The developer had independently considered this behavior and agreed to proceed.

Previously, a missed confirmation left the boss unresolved indefinitely. Players may not report every defeat in Discord. Requiring a report for every cycle would stop useful reminders precisely when players miss an event. A clearly labeled provisional estimate is more useful than no estimate, provided it can be corrected and is not presented as an observed fact.

## Agreed product change

- Continue the cycle on the assumed defeat time rather than waiting indefinitely. Explicitly label the resulting estimates and notifications as probable; retain the label across consecutive unconfirmed cycles.
- An actual defeat report or manual correction replaces provisional timing. An explicit non-appearance report suspends automatic progression until manual recovery, including reports received after provisional advancement.
- Maintain independence between bosses. Do not calculate numerical appearance probabilities or observe game events automatically.
- The intent update also recorded Lineage2M and the working name Noroshi, pending feedback on the name.

## Specification decisions

- Default assumed-defeat delay: 30 seconds, with an administrator-configurable per-boss override. A cycle snapshots its delay; changes affect new cycles. This preserves a stable deadline.
- Continue from the mathematically reconciled cycle after downtime, preserving uncertainty without replaying expired alerts. Use bounded arithmetic and compact history rather than a record for every missed occurrence.
- Retain the existing defeat entry behavior: default to the current time, with an optional actual JST time. A normal late report replaces the provisional estimate without an early-defeat warning solely caused by the provisional schedule.
- Keep uncertainty independent of the tracking state; label probable estimates everywhere with 推定（討伐未確認）. Distinguish assumed and reported defeat events in persistence.
- A late non-appearance report targets the most recent applicable elapsed occurrence, not an unrelated newer schedule. Use revision-checked atomic changes to avoid lost reports or duplicate advancements.
- Acceptance cases A27–A34 were added and existing affected cases updated. Decisions D8–D10 record the current design.

## Authorization and propagation history

| Stage | Historical outcome |
|---|---|
| Intent | Authorized by the developer after user feedback; incorporated into English and Japanese intent in [8adbaef](https://github.com/unnameddimka/noroshi/commit/8adbaefc22b38e2d19b18c1a086cdd3bb50dcec8). The specification was deliberately not amended in that commit. |
| Specification | Separately discussed and authorized; incorporated into both languages in [b603f5a](https://github.com/unnameddimka/noroshi/commit/b603f5ace3aa4b72844167748a8a2b82c32655e1). |
| Later stages | At the time this archive was established, the plan and implementation had not yet been authorized. |

The historical reasoning may inform future discussions. It does not override the active documents.

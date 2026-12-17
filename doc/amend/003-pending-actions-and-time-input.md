# Amendment 003 — Pending actions during automatic advancement and short time input

**Date:** 2026-12-17  
**Scope:** Technical specification and plan; no change to product intent.  
**Historical record only:** The current design is in [specification](../spec.md) and [plan](../plan.md).

## Context and rationale

The documentation was reviewed before implementation. Two specification rules were found to make ordinary use awkward, and one left an edge case open.

- **Pending actions.** Every mutation is bound to an expected record revision, and a stale operation is rejected. Automatic advancement also changes the record, by default 30 seconds after the expected appearance. A player who opens the panel before or during a fight and reports the defeat after that deadline would therefore be asked to retry, although no other player changed anything.
- **Time input.** Manual times are accepted only as YYYY-MM-DD HH:MM. This is a lot to type on a phone for each late defeat report.
- **Minute precision.** Estimates retain seconds, but displayed and entered times have minute precision. If a boss is expected at 20:00:45, it is displayed as 20:00; a defeat entered as 20:00 would be treated as earlier than the appearance and trigger an unnecessary early-defeat confirmation.

## Agreed technical change

### Pending actions

- Automatic advancement alone does not invalidate a player's pending selection, time input or confirmation, as long as it still concerns the same occurrence: the occurrence is either the current cycle or the most recent one that was automatically advanced.
- Changes made by other players or administrators still invalidate the pending action. So does further advancement beyond that occurrence. The stale operation is rejected and the latest state is shown, as before.
- An accepted action is applied atomically to the current state. Authorization and confirmation conditions are checked again at that point; a condition the player has not yet confirmed requires a new confirmation.
- User, guild, boss and payload binding, the 120-second expiry, single use and interaction idempotency are unchanged.

### Short time input

- Accept HH:MM (24-hour, JST) in addition to YYYY-MM-DD HH:MM.
- For a defeat, HH:MM means the most recent such time that is not in the future. For an expected appearance, it means the next upcoming such time. Earlier dates, including past expected appearances, require the full form.
- Resolve the date when the input is received, not when it is later confirmed. Show the resulting full JST date and time to the player.

### Minute precision

- When checking whether a manually entered defeat time requires confirmation, compare it with the expected appearance and the last known defeat at minute precision. A defeat entered for the same minute as the expected appearance is not early. A defeat entered for the same minute as the last known defeat is not later than it, so confirmation is still required.
- Stored instants and timer calculations keep second precision. Defeats reported as now are still compared at second precision.

## Alternatives considered

- Keeping strict rejection after automatic advancement: no specification change, but an extra step in the most common flow.
- Keeping the full date as the only input form: no ambiguity around midnight, but more typing.

## Decision and approved refinements

The developer approved pending actions and short input, and explicitly approved the minute-precision rule in specification discussion. Preserve atomic revision checks, a durable human-mutation marker or equivalent evidence and stable occurrence binding. The automatic-only exception applies only while the original occurrence remains eligible. Any intervening human mutation, including by the same player, invalidates the action. Short-form appearance time is strictly future even at exact minute equality; defeat input is nonfuture. Resolved timestamps are frozen at receipt. Manual minute comparisons apply also to late-report exceptions; now-reports and scheduling retain second precision.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen; subsequent integration and verification progress belongs in the register.

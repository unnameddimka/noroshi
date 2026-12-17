# Amendment 003 — Pending actions during automatic advancement and short time input

**Date:** 2026-12-17  
**Scope:** Technical specification and plan; no change to product intent.  
**Historical record only:** The current design is in [specification](../spec.md) and [plan](../plan.md). When this record was created, the change below had been agreed but not yet incorporated into either document.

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

## Authorization and propagation history

| Stage | Historical outcome |
|---|---|
| Intent | Not affected. |
| Specification | The developer chose the pending-action and short-input changes; the minute-precision rule was proposed alongside them as an engineering detail. The developer authorized this record only and asked that the specification not be changed yet. Propagation pending. |
| Plan | Not changed, at the developer's request. Propagation pending, after the specification. |
| Implementation | Not authorized. It must not start against the affected rules until the specification and plan have been reconciled. |

Propagation is expected to affect specification sections 2, 2.2, 3.1, 3.2, 3.4 and 6, the acceptance cases in section 8, and the corresponding plan stages and traceability table.

The historical reasoning may inform future discussions. It does not override the active documents.

## Specification integration — 2026-12-17

The developer explicitly approved the minute-precision refinement as well as the previously selected pending-action and short-input changes, authorized their integration into both specifications and directed the transition to Planning. All three changes are integrated in the active specifications. The original intent remains unchanged.

The integrated design retains atomic revision checks, uses a durable human-mutation marker or equivalent evidence and stable occurrence binding, and permits the automatic-only exception only while the original occurrence remains eligible. The short-form appearance time is strictly future, including at exact minute equality; defeat input is nonfuture. Resolved timestamps are frozen at receipt. Manual minute comparisons apply also to the late-report exception, while now-reports and scheduling retain second precision. The updated acceptance cases A14–A15 and new A37–A40 cover these contracts.

The specification integration is included in the same commit as this history entry and the state transition. English specification blob: `52f593e0509b3d35dc6f65e767266e51752c0003`; Japanese specification blob: `e2a4befaf9ea39c4cf968fbdb5b04b8dbb14cc89`. The original amendment publication is commit `ce2b82f49af8e550b8b329fc07c501eca4d767d3`.

Planning is now the active stage; the existing plan is not changed by this integration. Plan propagation remains pending, and implementation remains blocked until the plan is reconciled and implementation is authorized. Independent review remains pending. The current process status is maintained in the root STATE.md, not inferred from this historical record.

## Plan integration — 2026-12-17

The developer authorized integration of the specification changes into both plans, publication, and transition to Implementation. Both living plans now cover the three approved changes through P02–P05, P07 and the affected user guidance in P09. The acceptance traceability matrix matches all 40 specification acceptance cases, including revised A14–A15 and new A37–A40. Architecture, nine work packages, dependency ordering, CI/CD and manual deployment strategy are unchanged.

Specification integration was committed as `0fa79bd8802f277c06d78d56abec7dec25bf3dc2`. Plan integration is included in the same commit as this history entry and state transition. English plan blob: `feb9ca2ff5c8728edf6f7bf1bc216ccf3c01a51b`; Japanese plan blob: `5970a669393fde564b58292c949909c2a4c0a341`.

Document propagation is complete; no amendment-related inconsistency remains known. Implementation may now proceed within its authorized scope. Implementation and verification of the changed behavior have not yet been performed. Independent review, live testing, deployment and user acceptance remain subject to their own gates and actual evidence. Current status and permissions are in STATE.md, not this historical record.

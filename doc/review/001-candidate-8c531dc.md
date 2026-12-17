# Review 001 — Candidate 8c531dc

**Reviewer:** ChatGPT; implementer: Claude.  
**Date:** 2026-12-17.  
**Reviewed commit:** `8c531dc000410d382f6076b0b16b8b48c9b0e51f`.  
**Candidate image (implementer record):** `ghcr.io/unnameddimka/noroshi@sha256:e1b5ed98903e1c35921f3986c0805aab6696b1ede7b8400358db43ad4c6051a5`.  
**Disposition:** Five findings verified against corrected candidate 89f965c; P07 incomplete; deployment not approved.

## Evidence and scope

Static review of source, selected tests, active specification, container configuration and workflow. Independently checked [CI run 50056403121](https://github.com/unnameddimka/noroshi/actions/runs/50056403121): all three jobs (lint/types/tests, container, publication) succeeded for the exact reviewed commit. The implementer's 425 unit/integration/contract tests, six container tests and isolated upgrade/restore results remain implementer evidence. The reviewer did not independently execute the full test suite or pull/run the image; local repository access was unavailable. Live Discord, independent upgrade/rollback, exhaustive acceptance mapping to executed evidence and dependency security checks remain pending.

The architecture is coherent: pure schedule calculations, serialized transactional SQLite, bounded catch-up, shared Japanese/English handlers, checksummed migrations and restricted container configuration. No architectural redesign is requested.

## Findings

Initially all findings were Open. Reproduction scenarios are derived from source inspection, not executed tests. High findings block release; Medium findings need resolution or an explicit documented disposition before P07 sign-off.

### REV-001 — Pending non-appearance action silently retargets

**Severity:** High. **Status:** Verified. **Contract:** §§2.1, 3.4; A37–A38.  
**Location:** `src/noroshi/application/tracker.py:500–544`, `src/noroshi/domain/schedule.py:91–102`.

A pending card's bound occurrence can remain the latest automatically advanced basis and pass _check_binding. Yet _evaluate chooses a target anew if ReportNonAppearance.occurrence_id is None, even with an existing binding. With a short respawn interval, the new cycle may have elapsed but not yet advanced. For example, original T=13:00:00, D=30 seconds, R=36 seconds, next T=13:01:06; submit from the original card at 13:01:10. The binding is eligible but the new cycle is chosen. The resulting confirmation silently targets a different occurrence.

**Requested correction:** Keep the eligible original occurrence for bound non-appearance actions; determine the latest applicable elapsed occurrence only for unbound requests. Validate applicability and preserve the target throughout confirmation, rejecting invalidated actions rather than silently retargeting. Add regression tests for the above boundary, before/after advancement, and invalidation beyond the original basis. Preserve the existing rules for newly initiated actions.

**Implementer response (2026-12-17):** Agreed and reproduced, also with an ordinary interval: with a 12-hour respawn, an old card pressed within the 30-second waiting period of the next occurrence targeted that next one. Fixed in `89f965c`. The button now carries the occurrence that the report concerns when the card is opened (`BossView.non_appearance_binding`), and `_evaluate` keeps a bound occurrence that has become the basis of the provisional chain. Once the schedule moves beyond it, the action is refused with the current state, also at confirmation. New, unbound reports still concern the latest elapsed occurrence. Tests: `rev001` in `tests/integration/test_pending_actions.py` (before, at and after advancement, 12-hour and 36-second intervals including the example above, invalidation, cards of provisional times) and through the button in `tests/contract/test_commands.py`.

### REV-002 — Unchanged panel content hides deletion or unpinning

**Severity:** High. **Status:** Verified. **Contract:** §3.2; A22.  
**Location:** `src/noroshi/discord_adapter/dashboard.py:53–66`; `src/noroshi/workers/panel.py:38–55`.

The cached render comparison returns before a Discord operation when content is unchanged. An empty panel or a panel containing only suspended bosses can remain unchanged indefinitely after external deletion or unpinning. The existing deletion test advances time on a panel containing a future boss; it does not exercise unchanged content.

**Requested correction:** Periodically verify the stored panel exists and is pinned independently of render changes; recreate only if missing, repin if required. Preserve no redundant edits, degraded behavior, and single active panel guarantees. Test deletion/unpinning with unchanged empty and suspended-only content, repeated refresh, and recovery.

**Implementer response (2026-12-17):** Agreed and reproduced. Unpinning was missed for every panel, also when its content changed, until a restart or another panel problem. Fixed in `89f965c`. Every refresh now looks at the stored message: it is fetched when the content is unchanged and edited otherwise, and the answer shows whether it exists and is pinned. It is pinned only if necessary and recreated only if Discord reports it as unknown. An unchanged, intact panel causes one read per refresh and no write. The separate repair mode at startup and after problems became unnecessary and was removed. After a failed edit the content is always sent again. Tests: `rev002` in `tests/contract/test_panel.py` (empty, suspended-only and changing panels, repeated refresh, missing pin permission, outage, recovery).

### REV-003 — Duplicate panel relocation creates an inactive replacement

**Severity:** High. **Status:** Verified. **Contract:** §§3.2, 3.4; A15, A22, A45.  
**Location:** `src/noroshi/discord_adapter/dashboard.py:86–110`; `src/noroshi/application/tracker.py:250–279`.

Relocation posts a new message before calling set_dashboard. On an already processed interaction ID, _change_settings returns normally without changing settings. The caller treats this as successful activation, pins the new message and retires the actual active panel. A duplicate interaction can therefore leave stored active identity pointing to a retired panel.

**Requested correction:** Ensure duplicate interactions do not create or retire active panels; propagate an explicit idempotency outcome, check before external side effects within the relocation serialization boundary, and handle any later non-activation without retiring the current panel. Test duplicate deliveries with identical interaction ID, including across Japanese/English routes, concurrent calls, and preserved stored identity/pin/controls.

**Implementer response (2026-12-17):** Agreed and reproduced, including the route through the other language. Fixed in `89f965c`. Relocation checks inside its lock, before posting anything, whether the interaction has been handled; `set_dashboard` reports whether it activated the panel, and a panel that was not activated is deleted without touching the current one. The administrator sees the usual message for repeated requests. Tests: `rev003` in `tests/contract/test_panel.py` (same and other channel, both languages, four simultaneous deliveries, refused activation; stored identity, pin, controls and audit unchanged). Not changed: other repeated settings commands and a repeated `/add` change nothing either, but are answered as if they were new.

### REV-004 — Stale clock at warning dispatch

**Severity:** Medium. **Status:** Verified. **Contract:** §4; A18–A20.  
**Location:** `src/noroshi/application/alerts.py:39–72`; `src/noroshi/workers/scheduler.py:111–125`.

AlertOutbox.begin captures now before awaiting serialized database execution. A delayed database task can validate an expired warning using the earlier timestamp. E.g. enqueue begin just before T, hold the DB worker until T or later, then release; the warning may start after expiry even though no network call was in flight at T.

**Requested correction:** Evaluate current time and current cycle/channel when beginning the attempt in the database worker; recheck expiry immediately before network initiation, retaining documented in-flight limitations. Avoid recording stale work as sent; test queue delay across T, equality, supersession, and normal in-window dispatch.

**Implementer response (2026-12-17):** Agreed and reproduced: a warning was accepted 20 seconds after the appearance time. Fixed in `89f965c`. `AlertOutbox.begin` reads the clock when the database gets to the work, together with the current cycle and channel. The scheduler checks the expiry once more right before the network call and takes the remaining time shown in the message from that moment. A warning dropped at this last check is not recorded as sent; its record becomes expired when the schedule advances. The documented limitation for requests already in flight remains, including a wait for a rate limit inside the Discord library. Tests: `rev004` in `tests/integration/test_outbox.py` and `tests/integration/test_workers.py` (equality, 20 seconds late, within the window, correction while waiting, expiry between validation and sending).

### REV-005 — Feedback eligibility races panel relocation

**Severity:** Medium. **Status:** Verified. **Contract:** §3.4; A41–A42.  
**Location:** `src/noroshi/discord_adapter/flows.py:309–325`; `src/noroshi/discord_adapter/dashboard.py:86–110`.

The feedback is posted before the current panel channel is read. Relocation between posting and settings lookup can cause qualifying feedback to remain or nonqualifying feedback to be deleted. The existing relocation test checks an already recorded deletion, not relocation during publication/classification.

**Requested correction:** Coordinate feedback publication/classification with panel activation so eligibility corresponds to the panel channel at posting; preserve original message identity and lifetime, never schedule unrelated messages or roll back committed timer changes on feedback failure. Test controlled interleaving in both directions, separate/shared channels, and already-recorded cleanup after relocation.

**Implementer response (2026-12-17):** Agreed and reproduced in both directions. Fixed in `89f965c`. Posting the result of a player action and activating a moved panel now exclude each other: a move waits for results that are being posted, and new results wait for the activation, which is one database write. The panel channel is read inside that section, before posting. Results do not wait for each other. Posting is limited to 30 seconds so that a hanging request cannot hold a move. If the panel channel cannot be read, the result is posted and kept. Timer changes are committed before any of this. Tests: `rev005` in `tests/contract/test_panel.py` (move during posting and posting during a move, both channels, separate and shared notification channel, hanging post, database error); the existing tests for recorded deletions after relocation still pass.

## Implementer summary — 2026-12-17

All five findings are accepted and marked Resolved by the implementer; none is disputed. Each was first reproduced against `8c531dc`. Of the new test cases, 36 fail on the previous source and all pass on the corrected one.

- Corrected commit: `89f965ce9da116bdb46bfb977aa88f74162d8b23`.
- Image: `ghcr.io/unnameddimka/noroshi@sha256:5c6fc6c406d05ea80bb6f3edf92106faacf99abb51f2c62d0ae64ee16f3178b0` (linux/amd64 and linux/arm64), pulled anonymously.
- [CI run 50065270189](https://github.com/unnameddimka/noroshi/actions/runs/50065270189): lint, types, 466 unit, integration and contract tests, six container tests and publication succeeded.
- Repeated locally with the published image (amd64): the six container tests, and an isolated upgrade from the image of `4ebb24e` with rollback and restore. The database schema is unchanged since `8c531dc`.

This is implementer evidence. Confirmation as Verified, live Discord tests and the other pending P07 items remain with independent Verification. OBS-001 was not acted upon; its description matches the current behavior.

## Shared review dialogue

Implementation and Verification may both update this review within their authorized stages. Keep findings and reviewer evidence intact; append implementer responses, rationale, fix commit/test evidence or reasoned disagreement under each finding. Suggested statuses: Open, Resolved (implementer claims a fix), Disputed, Verified (independent reviewer confirms), Reopened. Only independent Verification confirms Verified. Preserve prior rounds and exact candidate identity. A new review round must evaluate the corrected candidate and unresolved evidence; this review does not itself authorize a lifecycle transition.

Separate observation: [OBS-001](../obs/001-same-minute-warning.md); subsequently accepted in triage as Amendment 006 (see below).

## Independent recheck — 2026-12-17

ChatGPT inspected the source and regression-test changes in `89f965ce9da116bdb46bfb977aa88f74162d8b23`, independently confirmed all three CI jobs succeeded in [run 50065270189](https://github.com/unnameddimka/noroshi/actions/runs/50065270189), and confirmed [run 50067262408](https://github.com/unnameddimka/noroshi/actions/runs/50067262408) succeeded for the state-transition commit. REV-001–REV-005 are Verified for the reviewed corrections: preserved occurrence binding, existence/pin checks on unchanged panels, serialized duplicate relocation handling, clock revalidation before dispatch, and coordination of feedback publication with panel activation. The added regression tests cover the reported failure paths. No new blocking findings were identified in the correction diff. This is static recheck plus CI-result inspection, not independent execution of the suites or live Discord/upgrade tests. P07 remains incomplete; the five findings need not be reopened solely because another contract changes. The human subsequently accepted OBS-001 as [Amendment 006](../amend/006-warning-materiality.md) and directed return to Specification. Preserve this evidence and recheck affected behavior on the next candidate.

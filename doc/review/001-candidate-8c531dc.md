# Review 001 — Candidate 8c531dc

**Reviewer:** ChatGPT; implementer: Claude.  
**Date:** 2026-12-17.  
**Reviewed commit:** `8c531dc000410d382f6076b0b16b8b48c9b0e51f`.  
**Candidate image (implementer record):** `ghcr.io/unnameddimka/noroshi@sha256:e1b5ed98903e1c35921f3986c0805aab6696b1ede7b8400358db43ad4c6051a5`.  
**Disposition:** Changes requested; P07 incomplete; deployment not approved.

## Evidence and scope

Static review of source, selected tests, active specification, container configuration and workflow. Independently checked [CI run 50056403121](https://github.com/unnameddimka/noroshi/actions/runs/50056403121): all three jobs (lint/types/tests, container, publication) succeeded for the exact reviewed commit. The implementer's 425 unit/integration/contract tests, six container tests and isolated upgrade/restore results remain implementer evidence. The reviewer did not independently execute the full test suite or pull/run the image; local repository access was unavailable. Live Discord, independent upgrade/rollback, exhaustive acceptance mapping to executed evidence and dependency security checks remain pending.

The architecture is coherent: pure schedule calculations, serialized transactional SQLite, bounded catch-up, shared Japanese/English handlers, checksummed migrations and restricted container configuration. No architectural redesign is requested.

## Findings

All findings are Open. Reproduction scenarios are derived from source inspection, not executed tests. High findings block release; Medium findings need resolution or an explicit documented disposition before P07 sign-off.

### REV-001 — Pending non-appearance action silently retargets

**Severity:** High. **Status:** Open. **Contract:** §§2.1, 3.4; A37–A38.  
**Location:** `src/noroshi/application/tracker.py:500–544`, `src/noroshi/domain/schedule.py:91–102`.

A pending card's bound occurrence can remain the latest automatically advanced basis and pass _check_binding. Yet _evaluate chooses a target anew if ReportNonAppearance.occurrence_id is None, even with an existing binding. With a short respawn interval, the new cycle may have elapsed but not yet advanced. For example, original T=13:00:00, D=30 seconds, R=36 seconds, next T=13:01:06; submit from the original card at 13:01:10. The binding is eligible but the new cycle is chosen. The resulting confirmation silently targets a different occurrence.

**Requested correction:** Keep the eligible original occurrence for bound non-appearance actions; determine the latest applicable elapsed occurrence only for unbound requests. Validate applicability and preserve the target throughout confirmation, rejecting invalidated actions rather than silently retargeting. Add regression tests for the above boundary, before/after advancement, and invalidation beyond the original basis. Preserve the existing rules for newly initiated actions.

**Implementer response:** Pending.

### REV-002 — Unchanged panel content hides deletion or unpinning

**Severity:** High. **Status:** Open. **Contract:** §3.2; A22.  
**Location:** `src/noroshi/discord_adapter/dashboard.py:53–66`; `src/noroshi/workers/panel.py:38–55`.

The cached render comparison returns before a Discord operation when content is unchanged. An empty panel or a panel containing only suspended bosses can remain unchanged indefinitely after external deletion or unpinning. The existing deletion test advances time on a panel containing a future boss; it does not exercise unchanged content.

**Requested correction:** Periodically verify the stored panel exists and is pinned independently of render changes; recreate only if missing, repin if required. Preserve no redundant edits, degraded behavior, and single active panel guarantees. Test deletion/unpinning with unchanged empty and suspended-only content, repeated refresh, and recovery.

**Implementer response:** Pending.

### REV-003 — Duplicate panel relocation creates an inactive replacement

**Severity:** High. **Status:** Open. **Contract:** §§3.2, 3.4; A15, A22, A45.  
**Location:** `src/noroshi/discord_adapter/dashboard.py:86–110`; `src/noroshi/application/tracker.py:250–279`.

Relocation posts a new message before calling set_dashboard. On an already processed interaction ID, _change_settings returns normally without changing settings. The caller treats this as successful activation, pins the new message and retires the actual active panel. A duplicate interaction can therefore leave stored active identity pointing to a retired panel.

**Requested correction:** Ensure duplicate interactions do not create or retire active panels; propagate an explicit idempotency outcome, check before external side effects within the relocation serialization boundary, and handle any later non-activation without retiring the current panel. Test duplicate deliveries with identical interaction ID, including across Japanese/English routes, concurrent calls, and preserved stored identity/pin/controls.

**Implementer response:** Pending.

### REV-004 — Stale clock at warning dispatch

**Severity:** Medium. **Status:** Open. **Contract:** §4; A18–A20.  
**Location:** `src/noroshi/application/alerts.py:39–72`; `src/noroshi/workers/scheduler.py:111–125`.

AlertOutbox.begin captures now before awaiting serialized database execution. A delayed database task can validate an expired warning using the earlier timestamp. E.g. enqueue begin just before T, hold the DB worker until T or later, then release; the warning may start after expiry even though no network call was in flight at T.

**Requested correction:** Evaluate current time and current cycle/channel when beginning the attempt in the database worker; recheck expiry immediately before network initiation, retaining documented in-flight limitations. Avoid recording stale work as sent; test queue delay across T, equality, supersession, and normal in-window dispatch.

**Implementer response:** Pending.

### REV-005 — Feedback eligibility races panel relocation

**Severity:** Medium. **Status:** Open. **Contract:** §3.4; A41–A42.  
**Location:** `src/noroshi/discord_adapter/flows.py:309–325`; `src/noroshi/discord_adapter/dashboard.py:86–110`.

The feedback is posted before the current panel channel is read. Relocation between posting and settings lookup can cause qualifying feedback to remain or nonqualifying feedback to be deleted. The existing relocation test checks an already recorded deletion, not relocation during publication/classification.

**Requested correction:** Coordinate feedback publication/classification with panel activation so eligibility corresponds to the panel channel at posting; preserve original message identity and lifetime, never schedule unrelated messages or roll back committed timer changes on feedback failure. Test controlled interleaving in both directions, separate/shared channels, and already-recorded cleanup after relocation.

**Implementer response:** Pending.

## Shared review dialogue

Implementation and Verification may both update this review within their authorized stages. Keep findings and reviewer evidence intact; append implementer responses, rationale, fix commit/test evidence or reasoned disagreement under each finding. Suggested statuses: Open, Resolved (implementer claims a fix), Disputed, Verified (independent reviewer confirms), Reopened. Only independent Verification confirms Verified. Preserve prior rounds and exact candidate identity. A new review round must evaluate the corrected candidate and unresolved evidence; this review does not itself authorize a lifecycle transition.

Separate observation: [OBS-001](../obs/001-same-minute-warning.md). It is not an accepted amendment or an instruction to alter a contract. Triage is a human decision.

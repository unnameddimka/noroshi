# Review 002 — Candidate 1c6ff93

**Reviewer:** ChatGPT; implementer: Claude.  
**Date:** 2026-12-18.  
**Reviewed commit:** `1c6ff9300acdcc072aab1ede26ba6ab91da4ddc0`.  
**Candidate image:** `ghcr.io/unnameddimka/noroshi@sha256:7a7f3740cba3378ac87e8ae129930d59567bdba44d758fc49a847663b0b31a9c`.  
**Disposition:** P07 not passed; four High (P1) and one Medium (P2) findings Open. Return to Implementation on the developer's explicit authorization. No new amendment or deployment authorization.

## Evidence and scope

Reviewed the implementation delta since plan commit `ca2bff0` against the current intent, specification and plan, focusing on R07–R10, affected existing contracts and A47–A55. Inspected the candidate source, selected tests, configuration and both language operations/user guides. The core architecture, forward migrations, shared command handlers and intended amended scope are retained. Earlier review findings REV-001–005 and A46 evidence are preserved; this is not a complete re-verification of them.

- Independently inspected logs and results of [CI 50280297111](https://github.com/unnameddimka/noroshi/actions/runs/50280297111) for this candidate: lint/format and mypy succeeded, 632 non-container tests passed (6 deselected), and 6 container tests passed (632 deselected). Publication succeeded with the exact above digest and both linux/amd64 and linux/arm64 builds. These CI results are not independent local execution or runtime verification of both image platforms.
- Independently executed the six migration test scenarios from `tests/integration/test_reset_migration.py` against the fetched candidate storage code on temporary synthetic SQLite databases (SQLite 3.55.0). Invoked the test functions directly using a minimal pytest fixture/raises shim, not a full pytest run. Upgrade preserved existing rows/IDs, links, timers, audit, warnings, cleanup and sequence; new defaults and FK/integrity checks passed; old schema reader refused the newer schema; separate backup restoration reproduced schema 2; both injected rebuild failures rolled back and restored FK enforcement. No migration finding in these scenarios. This does not substitute for the independent image/Compose A36 drill.
- Independently reproduced REV-006 and REV-007 by executing the fetched candidate DirectSearch code with minimal Discord and tracker doubles and deterministic asyncio barriers; reproduced REV-008 and REV-009 on the actual candidate Tracker and temporary SQLite with its fake clock/rig. REV-010 is a static finding. No live Discord/host/database or credentials were accessed.
- No local Docker run, fresh anonymous pull, full locked regression, full 55-criterion evidence reconciliation, independent base-image/dependency security assessment or target-guild checks were completed in this review round. The existing CI and implementer evidence remain valid historical evidence. Direct Git access failed in the review environment; files for focused execution were retrieved from the exact candidate through the GitHub connector. Independent bilingual semantic review of every changed passage is not claimed.

## Findings

High findings block release; Medium requires correction or explicit documented disposition before P07 sign-off. All findings are implementation defects under the accepted contracts, not new requirements.

### REV-006 — Concurrent queries from one requester create multiple active replies

**Severity:** High (P1). **Status:** Open. **Contract:** §3.5; A52–A53; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:167–238` (`_answer`, `_supersede`).

The old session is superseded before the awaited Discord send, whereas the new session and requester mapping are installed only after the send completes. Two distinct matching messages from the same member may both pass supersession with no previous session. Both then become active, with only one tracked by `_by_requester`.

**Independent reproduction:** call the candidate `_answer` concurrently with two different synthetic source message IDs from the same author in the current panel; hold both channel.send calls on an asyncio barrier, then release them. The result was two sessions with reply IDs 102 and 101 (one requester). Both tokens remained valid before expiry.

**Requested correction:** serialize or otherwise atomically reserve/publish session ownership per requester, including in-flight sends, without blocking unrelated requesters. Superseded or obsolete replies must not remain actionable; durably clean bot replies as specified, retain abandoned user queries, and handle send failure/restart/relocation without resurrecting an obsolete session. Add a deterministic same-requester concurrent-send test and retain different-requester isolation, expiry, failure and supersession coverage.

### REV-007 — Concurrent selection can consume the same reply twice

**Severity:** High (P1). **Status:** Open. **Contract:** §3.5; A52–A53; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:242–270` (`on_control`).

Both control handlers can read the same session and pass requester/expiry checks before awaiting settings. They retain local references after the await; `_forget` does not enforce that the session is still the active one or that the caller won its consumption. Thus two concurrent controls can open the same boss and register cleanup twice. Similarly, a session superseded while a control awaits settings could still be used (derived from the same source path; not separately executed).

**Independent reproduction:** start two controls with the same token/actor, block both at the settings await, then release them. Observed two successful private opens and two query-cleanup registrations. The existing sequential second-click test does not cover this interleaving.

**Requested correction:** validate and claim the live active requester/session exactly once at the final decision point, rechecking expiry, supersession, current panel generation, requester and offered choice. Ensure failed private-response recovery cannot resurrect a superseded/expired session or overwrite a newer requester mapping. Register deletion only after a successful private response from the single winning claim; preserve abandoned queries and exact-identity cleanup. Test parallel clicks, supersession while a click is pending, expiry/relocation, response failure with a newer request, and the unchanged sequential behavior.

### REV-008 — Recovering UNRESOLVED while editing D initializes the new cycle with the old delay

**Severity:** High (P1). **Status:** Open. **Contract:** §§2.1, 2.3; A48, A50; Amendment 008.  
**Location:** `src/noroshi/application/tracker.py:245–280` (`edit`).

When setting a known initial delay for an unresolved boss, edit inserts a new cycle using `self._delay(boss)` before applying the edited definition. If the same /edit changes or clears the reporting delay override D, the newly created cycle snapshots the old D. Later edits must not change existing cycles' frozen deadlines, but this is a newly created cycle and must use the effective new value.

**Independent reproduction:** using the candidate Rig and synthetic SQLite, add an unknown-initial-delay boss with D=30 seconds, reset it to UNRESOLVED, then call edit with initial_delay=7200 seconds and delay=120 seconds in one operation. Observed state EXPECTED, effective_delay_seconds=120, cycle_delay_seconds=30. The current countdown/first estimate can be correct while its automatic-advancement deadline is wrong by 90 seconds.

**Requested correction:** create the recovery cycle with the effective post-edit delay, atomically with the definition and history updates, and use that value consistently in catch-up. Do not retroactively alter an already valid existing cycle. Test simultaneous set and clear of D (including default value), known initial delay recovery before and after the first deadline, and both command aliases. Retain all other unresolved, normal edit and migration semantics.

### REV-009 — Maintenance confirmation accepts a changed cycle preview

**Severity:** High (P1). **Status:** Open. **Contract:** §2.3; A47, A49; Amendment 008.  
**Location:** `src/noroshi/application/tracker.py:310–335,797–828`, `src/noroshi/application/model.py` (MaintenanceReset fingerprint); `tests/integration/test_maintenance_reset.py` (`test_a49_automatic_advancement_alone_does_not_invalidate_the_preview`).

The reset fingerprint binds only last reset anchor, active boss IDs and human revisions. An automatic advancement changes a boss's cycle revision and displayed old estimate without changing human_revision. The confirmation still matches and resets without showing the new old value or requesting renewed confirmation. The specification expressly requires relevant boss/cycle revisions and renewed confirmation when the preview changes. The exception for pending player actions in §3.4 is not an exception for an administrative bulk reset. The existing named test intentionally asserts the opposite behavior.

**Independent reproduction:** candidate Rig, add a boss with initial delay 1 hour, current expected time 2026-12-17 12:00 JST, D=30 seconds; preview maintenance end 11:00 JST. Advance the clock by 60 seconds and reconcile. Observed revision 1 → 2, expected timestamp 1797476400 → 1797480030 (12:00:00 → 13:00:30 JST), then confirming the original token returned ResetApplied rather than a refreshed preview.

**Requested correction:** bind and revalidate the relevant cycle identities/revisions and preview values as well as existing catalog/human-revision/anchor checks. If the confirmed preview has changed, return a refreshed preview and require a new explicit confirmation; no reset applied before then. Unchanged/repeated successful anchors and unchanged skipped timers must retain their existing contract, including deduplication. Replace the contradictory test expectation with a changed-preview regression and cover changed versus unchanged state, elapsed automatic advancement, concurrency and the independent pending-player exception. Do not relax §2.3 or alter the specification.

### REV-010 — Off-panel content is inspected before the scope check

**Severity:** Medium (P2). **Status:** Open. **Contract:** §3.5; A54; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:62–84,142–183` (`query_of`, `on_message`, `_answer`).

`on_message` calls query_of first. For a human's ordinary message in any text channel of the configured guild, query_of reads, trims, length-checks and pattern-matches message.content before _answer checks the current panel channel and required permissions. The specification requires that off-panel contents delivered by Message Content be discarded before processing. No persistence, logging or matching against the boss catalog outside that channel was observed; the finding is the ordering of content inspection and scope/permission gating.

**Requested correction:** check enabled status, guild/channel identity, current panel/generation and relevant access before reading or processing message content; retain all existing eligibility checks in the allowed path. Keep off-panel/error handling free of raw content and handle channel/permission changes safely. Add a test whose off-panel message content accessor fails if read, plus missing-permission and normal exact/partial search regression.

## Correction and next verification gate

Claude is to correct REV-006–010 within the existing implementation scope, add targeted deterministic regressions, update any affected bilingual guidance in the same commit, and rerun required full CI/container checks for the combined corrected candidate. Record per-finding implementer responses and precise commit/test/image identities here and in the Japanese counterpart. Implementer responses may mark a finding Fixed or Disputed with evidence, but only the independent reviewer may mark Verified. Do not reopen accepted decisions or edit the intent/specification/plan; no amendment is proposed.

After the developer authorizes return to Verification, independently recheck all five findings against the corrected candidate and the relevant regression tests. Complete the remaining P07 evidence mapping for all 55 criteria, dependency/base-image/workflow/image/Compose/security and operational-guide checks; explicitly separate P08 live and independent upgrade/restore obligations and P09 acceptance. OBS-005 remains a separate transferred research observation awaiting Development Triage; it is not an implementation correction or a blocker to this round. Amendment 011 remains operational execution under separately authorized P08. No live changes, credentials, catalog execution, deployment or stage transition to P08 are authorized.

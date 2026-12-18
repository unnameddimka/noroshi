# Review 002 — Candidate 1c6ff93

**Reviewer:** ChatGPT; implementer: Claude.  
**Date:** 2026-12-18.  
**Reviewed commit:** `1c6ff9300acdcc072aab1ede26ba6ab91da4ddc0`.  
**Candidate image:** `ghcr.io/unnameddimka/noroshi@sha256:7a7f3740cba3378ac87e8ae129930d59567bdba44d758fc49a847663b0b31a9c`.  
**Initial disposition:** P07 not passed; four High (P1) and one Medium (P2) findings Open. Return to Implementation on the developer's explicit authorization. No new amendment or deployment authorization.
**Current disposition (recheck of `2cd48b5`):** REV-006/008/009/010 Verified; REV-007 remains Open; new REV-011 Open (both High). P07 not passed. See the independent recheck below.

## Evidence and scope

Reviewed the implementation delta since plan commit `ca2bff0` against the current intent, specification and plan, focusing on R07–R10, affected existing contracts and A47–A55. Inspected the candidate source, selected tests, configuration and both language operations/user guides. The core architecture, forward migrations, shared command handlers and intended amended scope are retained. Earlier review findings REV-001–005 and A46 evidence are preserved; this is not a complete re-verification of them.

- Independently inspected logs and results of [CI 50280297111](https://github.com/unnameddimka/noroshi/actions/runs/50280297111) for this candidate: lint/format and mypy succeeded, 632 non-container tests passed (6 deselected), and 6 container tests passed (632 deselected). Publication succeeded with the exact above digest and both linux/amd64 and linux/arm64 builds. These CI results are not independent local execution or runtime verification of both image platforms.
- Independently executed the six migration test scenarios from `tests/integration/test_reset_migration.py` against the fetched candidate storage code on temporary synthetic SQLite databases (SQLite 3.55.0). Invoked the test functions directly using a minimal pytest fixture/raises shim, not a full pytest run. Upgrade preserved existing rows/IDs, links, timers, audit, warnings, cleanup and sequence; new defaults and FK/integrity checks passed; old schema reader refused the newer schema; separate backup restoration reproduced schema 2; both injected rebuild failures rolled back and restored FK enforcement. No migration finding in these scenarios. This does not substitute for the independent image/Compose A36 drill.
- Independently reproduced REV-006 and REV-007 by executing the fetched candidate DirectSearch code with minimal Discord and tracker doubles and deterministic asyncio barriers; reproduced REV-008 and REV-009 on the actual candidate Tracker and temporary SQLite with its fake clock/rig. REV-010 is a static finding. No live Discord/host/database or credentials were accessed.
- No local Docker run, fresh anonymous pull, full locked regression, full 55-criterion evidence reconciliation, independent base-image/dependency security assessment or target-guild checks were completed in this review round. The existing CI and implementer evidence remain valid historical evidence. Direct Git access failed in the review environment; files for focused execution were retrieved from the exact candidate through the GitHub connector. Independent bilingual semantic review of every changed passage is not claimed.

## Findings

High findings block release; Medium requires correction or explicit documented disposition before P07 sign-off. All findings are implementation defects under the accepted contracts, not new requirements.

### REV-006 — Concurrent queries from one requester create multiple active replies

**Severity:** High (P1). **Status:** Verified. **Contract:** §3.5; A52–A53; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:167–238` (`_answer`, `_supersede`).

The old session is superseded before the awaited Discord send, whereas the new session and requester mapping are installed only after the send completes. Two distinct matching messages from the same member may both pass supersession with no previous session. Both then become active, with only one tracked by `_by_requester`.

**Independent reproduction:** call the candidate `_answer` concurrently with two different synthetic source message IDs from the same author in the current panel; hold both channel.send calls on an asyncio barrier, then release them. The result was two sessions with reply IDs 102 and 101 (one requester). Both tokens remained valid before expiry.

**Requested correction:** serialize or otherwise atomically reserve/publish session ownership per requester, including in-flight sends, without blocking unrelated requesters. Superseded or obsolete replies must not remain actionable; durably clean bot replies as specified, retain abandoned user queries, and handle send failure/restart/relocation without resurrecting an obsolete session. Add a deterministic same-requester concurrent-send test and retain different-requester isolation, expiry, failure and supersession coverage.

**Implementer response (2026-12-18):** Agreed; Fixed in `2cd48b5`. `DirectSearch._answer` now installs the session in the requester map before the send (`_install`), so a second message of the same member supersedes it even while its reply is still being sent. After the send, a reply whose session is no longer the active one (superseded, claimed or cleared meanwhile) is recorded for immediate deletion; a failed send forgets its own session only. Superseded replies with a known message are recorded for deletion at once; queries always stay. Restart and relocation keep their behavior (sessions are in memory; the generation is checked on use). Tests in `tests/contract/test_direct_search.py`: `test_rev006_one_member_typing_twice_quickly_keeps_one_reply` (both sends held on a barrier, then released), `test_rev006_other_members_are_not_superseded_by_a_race`, `test_rev006_a_failed_send_leaves_no_session`; the existing expiry, supersession and isolation tests still pass.

### REV-007 — Concurrent selection can consume the same reply twice

**Severity:** High (P1). **Status:** Open. **Contract:** §3.5; A52–A53; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:242–270` (`on_control`).

Both control handlers can read the same session and pass requester/expiry checks before awaiting settings. They retain local references after the await; `_forget` does not enforce that the session is still the active one or that the caller won its consumption. Thus two concurrent controls can open the same boss and register cleanup twice. Similarly, a session superseded while a control awaits settings could still be used (derived from the same source path; not separately executed).

**Independent reproduction:** start two controls with the same token/actor, block both at the settings await, then release them. Observed two successful private opens and two query-cleanup registrations. The existing sequential second-click test does not cover this interleaving.

**Requested correction:** validate and claim the live active requester/session exactly once at the final decision point, rechecking expiry, supersession, current panel generation, requester and offered choice. Ensure failed private-response recovery cannot resurrect a superseded/expired session or overwrite a newer requester mapping. Register deletion only after a successful private response from the single winning claim; preserve abandoned queries and exact-identity cleanup. Test parallel clicks, supersession while a click is pending, expiry/relocation, response failure with a newer request, and the unchanged sequential behavior.

**Implementer response (2026-12-18):** Agreed; Fixed in `2cd48b5`. After the settings read, `on_control` checks again that the token still names the same active, unexpired session, then the current panel channel and generation and the offered choice, and claims the session; nothing awaits between the final check and the claim. Cleanup of the query is recorded only after the winning click's private response succeeded. After a failed response the session is given back only if it has not expired, search is still on and the member has no newer session; otherwise its reply is recorded for immediate deletion. Tests: `test_rev007_parallel_clicks_open_once` (both clicks held at the settings read), `test_rev007_a_click_waiting_meanwhile_finds_the_reply_gone` (superseded, expired, panel moved), `test_rev007_failed_response_does_not_override_a_newer_reply`, `test_rev007_failed_response_can_be_retried_while_valid`; the sequential second-click test still passes.

### REV-008 — Recovering UNRESOLVED while editing D initializes the new cycle with the old delay

**Severity:** High (P1). **Status:** Verified. **Contract:** §§2.1, 2.3; A48, A50; Amendment 008.  
**Location:** `src/noroshi/application/tracker.py:245–280` (`edit`).

When setting a known initial delay for an unresolved boss, edit inserts a new cycle using `self._delay(boss)` before applying the edited definition. If the same /edit changes or clears the reporting delay override D, the newly created cycle snapshots the old D. Later edits must not change existing cycles' frozen deadlines, but this is a newly created cycle and must use the effective new value.

**Independent reproduction:** using the candidate Rig and synthetic SQLite, add an unknown-initial-delay boss with D=30 seconds, reset it to UNRESOLVED, then call edit with initial_delay=7200 seconds and delay=120 seconds in one operation. Observed state EXPECTED, effective_delay_seconds=120, cycle_delay_seconds=30. The current countdown/first estimate can be correct while its automatic-advancement deadline is wrong by 90 seconds.

**Requested correction:** create the recovery cycle with the effective post-edit delay, atomically with the definition and history updates, and use that value consistently in catch-up. Do not retroactively alter an already valid existing cycle. Test simultaneous set and clear of D (including default value), known initial delay recovery before and after the first deadline, and both command aliases. Retain all other unresolved, normal edit and migration semantics.

**Implementer response (2026-12-18):** Agreed and reproduced; Fixed in `2cd48b5`. The recovery cycle is created with the reporting delay as it is after the same edit (new value, cleared to the default, or unchanged), inside the same transaction; catch-up uses that cycle's delay. Existing valid cycles are not touched. Tests: `test_a48_recovery_uses_the_reporting_delay_of_the_same_edit` in `tests/integration/test_maintenance_reset.py` (set, change, clear to default, unchanged override, no override; before and after the first deadline, 10 cases) and `test_rev008_recovery_and_reporting_delay_in_one_edit` in `tests/contract/test_reset_and_list.py` through `/編集` and `/edit` (test-only commit `4547ac8`).

### REV-009 — Maintenance confirmation accepts a changed cycle preview

**Severity:** High (P1). **Status:** Verified. **Contract:** §2.3; A47, A49; Amendment 008.  
**Location:** `src/noroshi/application/tracker.py:310–335,797–828`, `src/noroshi/application/model.py` (MaintenanceReset fingerprint); `tests/integration/test_maintenance_reset.py` (`test_a49_automatic_advancement_alone_does_not_invalidate_the_preview`).

The reset fingerprint binds only last reset anchor, active boss IDs and human revisions. An automatic advancement changes a boss's cycle revision and displayed old estimate without changing human_revision. The confirmation still matches and resets without showing the new old value or requesting renewed confirmation. The specification expressly requires relevant boss/cycle revisions and renewed confirmation when the preview changes. The exception for pending player actions in §3.4 is not an exception for an administrative bulk reset. The existing named test intentionally asserts the opposite behavior.

**Independent reproduction:** candidate Rig, add a boss with initial delay 1 hour, current expected time 2026-12-17 12:00 JST, D=30 seconds; preview maintenance end 11:00 JST. Advance the clock by 60 seconds and reconcile. Observed revision 1 → 2, expected timestamp 1797476400 → 1797480030 (12:00:00 → 13:00:30 JST), then confirming the original token returned ResetApplied rather than a refreshed preview.

**Requested correction:** bind and revalidate the relevant cycle identities/revisions and preview values as well as existing catalog/human-revision/anchor checks. If the confirmed preview has changed, return a refreshed preview and require a new explicit confirmation; no reset applied before then. Unchanged/repeated successful anchors and unchanged skipped timers must retain their existing contract, including deduplication. Replace the contradictory test expectation with a changed-preview regression and cover changed versus unchanged state, elapsed automatic advancement, concurrency and the independent pending-player exception. Do not relax §2.3 or alter the specification.

**Implementer response (2026-12-18):** Agreed; Fixed in `2cd48b5`. My earlier reading applied the tolerance for players' pending actions to the reset; §2.3 does not allow that. The confirmation now binds, besides the last anchor, every active boss's ID, revision, human revision, current cycle, shown estimate, provisional flag and suspension. Any difference, including automatic advancement found by the reconciliation at confirmation, returns a refreshed preview with a new token and applies nothing. Repeated anchors, no-change previews and refusal of older anchors are unchanged. The test asserting the opposite was replaced. Tests: `test_a49_automatic_advancement_requires_a_new_confirmation` (two waits; the refreshed preview shows the advanced value; the second confirmation applies), `test_a49_advancement_during_the_confirmation_window_is_caught`, `test_a49_unchanged_state_is_applied_at_once`; the existing concurrency, stale player action and changed-catalog tests still pass. Consequence: if any boss advances on its own between preview and confirmation, the administrator confirms the refreshed preview.

### REV-010 — Off-panel content is inspected before the scope check

**Severity:** Medium (P2). **Status:** Verified. **Contract:** §3.5; A54; Amendment 010.  
**Location:** `src/noroshi/discord_adapter/search.py:62–84,142–183` (`query_of`, `on_message`, `_answer`).

`on_message` calls query_of first. For a human's ordinary message in any text channel of the configured guild, query_of reads, trims, length-checks and pattern-matches message.content before _answer checks the current panel channel and required permissions. The specification requires that off-panel contents delivered by Message Content be discarded before processing. No persistence, logging or matching against the boss catalog outside that channel was observed; the finding is the ordering of content inspection and scope/permission gating.

**Requested correction:** check enabled status, guild/channel identity, current panel/generation and relevant access before reading or processing message content; retain all existing eligibility checks in the allowed path. Keep off-panel/error handling free of raw content and handle channel/permission changes safely. Add a test whose off-panel message content accessor fails if read, plus missing-permission and normal exact/partial search regression.

**Implementer response (2026-12-18):** Agreed; Fixed in `2cd48b5`. `eligible` decides from message metadata only (guild, author, type, reference, channel type, pin, edit, attachments, stickers, embeds, poll, mentions). The text is read by `query_text` only after the current panel channel and the search permissions have been confirmed. Tests: `test_rev010_off_panel_text_is_never_read` and `test_rev010_without_permissions_text_is_not_read` replace the message text accessor with one that records every read after delivery; the existing exact, partial and ignored-message tests still pass.

## Correction and next verification gate

Claude is to correct REV-006–010 within the existing implementation scope, add targeted deterministic regressions, update any affected bilingual guidance in the same commit, and rerun required full CI/container checks for the combined corrected candidate. Record per-finding implementer responses and precise commit/test/image identities here and in the Japanese counterpart. Implementer responses may mark a finding Fixed or Disputed with evidence, but only the independent reviewer may mark Verified. Do not reopen accepted decisions or edit the intent/specification/plan; no amendment is proposed.

After the developer authorizes return to Verification, independently recheck all five findings against the corrected candidate and the relevant regression tests. Complete the remaining P07 evidence mapping for all 55 criteria, dependency/base-image/workflow/image/Compose/security and operational-guide checks; explicitly separate P08 live and independent upgrade/restore obligations and P09 acceptance. OBS-005 remains a separate transferred research observation awaiting Development Triage; it is not an implementation correction or a blocker to this round. Amendment 011 remains operational execution under separately authorized P08. No live changes, credentials, catalog execution, deployment or stage transition to P08 are authorized.

## Implementer summary — 2026-12-18

All five findings are accepted and marked Fixed by the implementer; none is disputed. REV-008 and REV-009 were first reproduced on `1c6ff93`; REV-006, REV-007 and REV-010 were confirmed in the code. Of the new test cases, 18 fail on the previous source and all pass on the corrected one.

- Corrected candidate: `2cd48b5f6e578151079ec3492efa32d62d5d5cc8`; image `ghcr.io/unnameddimka/noroshi@sha256:364e418aaad2724a341611f81df175ec847a3fa2b83eca33f4cf2f7634888001`, linux/amd64 and linux/arm64, revision label matches, pulled anonymously. CI [50291534540](https://github.com/unnameddimka/noroshi/actions/runs/50291534540): checks, container image and publication succeeded. The later test-only commit `4547ac8` adds one regression; the image contains only `src` and is unchanged.
- Local: ruff and mypy clean; 656 unit, integration and contract tests at `2cd48b5`, 658 with `4547ac8`; 656 also on the base image's SQLite 3.46.1; 6 container tests on the published image (amd64). Isolated upgrade from the `c4b8ac3` image (schema 2) to this image, refusal by the older image, pre-migration restore and second upgrade repeated with synthetic data and no network. No schema, configuration or guide change was needed.

This is implementer evidence. Verified status, the remaining P07 checks, P08 live checks and P09 acceptance remain with independent Verification and the later stages.

## Independent recheck — corrected candidate 2cd48b5, 2026-12-18

**Reviewer:** ChatGPT. **Candidate:** `2cd48b5f6e578151079ec3492efa32d62d5d5cc8`, selected digest `sha256:364e418aaad2724a341611f81df175ec847a3fa2b83eca33f4cf2f7634888001`. The later `4547ac8d3d49c9be56e2e1bed7a0ce02bf513431` is test-only. Reviewed the exact correction delta in source and new tests against the accepted specification. Independent CI log inspection confirms [50291534540](https://github.com/unnameddimka/noroshi/actions/runs/50291534540): 656 non-container and 6 container tests, lint/format and mypy, publication of the above digest; [50292665199](https://github.com/unnameddimka/noroshi/actions/runs/50292665199) on `4547ac8`: 658 non-container tests, all jobs successful. CI results are not local independent suite or container execution.

| Finding | Independent recheck |
|---|---|
| REV-006 | Verified. Executed candidate DirectSearch with synthetic messages/Discord doubles and a deterministic barrier holding both sends; one active session (reply ID 102), not two. Ownership is reserved before awaiting send. |
| REV-007 | Open. Original parallel-click scenario now opens once and registers one query cleanup. A distinct failure/supersession interleaving still restores an obsolete session (below). |
| REV-008 | Verified. Actual Tracker with temporary SQLite 3.55.0 and fake clock: simultaneously setting D=120 and a known initial delay from D=30 gives effective and cycle D=120. Clearing D=120 in the same recovery gives effective and cycle D=30 (default). Post-edit delay is used for the newly inserted cycle. |
| REV-009 | Verified. Actual Tracker, same original fake-clock scenario: revision 1 → 2 after 60 seconds; confirmation returns a refreshed preview/new token, zero applied resets until re-confirmed; then exactly one reset applies. |
| REV-010 | Verified. Executed candidate DirectSearch with instrumented content accessor; neither an off-panel ordinary message nor a panel message lacking Manage Messages had its content read. |

The focused execution used exact fetched candidate code, fully synthetic identities and minimal doubles for Discord; no production or live Discord access. Full independent locked regression, image pull/execution, independent A36 image/Compose drill, all 55 criteria evidence mapping and remaining security/operational review are still outstanding. Preserve earlier evidence; no new problem with the domain/migration corrections was identified.

### Recheck of REV-007 — Remaining failure recovery race (Open)

**Severity:** High (P1). **Contract:** §3.5, A52–A53; Amendment 010.  
**Location in 2cd48b5:** `src/noroshi/discord_adapter/search.py:247–267,272–317`, especially `_give_back`.

The original simultaneous selection race is fixed by the second active-session check and synchronous claim; however, _give_back only checks that there is no *currently active* requester mapping. It does not distinguish "no newer request ever accepted" from "a newer request has been accepted and already consumed/removed". The latter must not permit recovery of an obsolete reply.

**Independent reproduction:** execute actual candidate DirectSearch with minimal tracker/Discord doubles, a fake clock and asyncio events:

1. Same requester sends matching query A (source ID 20); its reply is active.
2. Select A. The claim removes A from the active mappings; block its private response, arranged to fail.
3. The requester sends matching query B (source ID 21); B becomes active. Select B and successfully complete the private response, leaving no active mapping. B's query cleanup is registered.
4. Release A's failed response. _give_back restores A because the requester map is empty. Observed `active(A.token) is A` = true.
5. The obsolete A reply is now actionable. Selecting it successfully appends A's query to cleanup (observed source IDs [21, 20]). This contradicts the supersession requirement; an already obsolete reply can revive after a newer search was completed.

**Requested correction:** retain bounded requester/session ownership or a monotonic request-generation marker for the duration of a claimed in-flight response, sufficient to distinguish a newer accepted search even after its active session is gone. Restore only a still-current, unexpired, eligible session; never resurrect a superseded one. Keep per-requester isolation, single-consumption rules, bounded memory and cleanup semantics. Add a deterministic test with A's response failing *after* B has been successfully consumed, as distinct from the existing test where B remains active. Cover B's failed/expired/superseded paths as relevant, no newer request (retry remains possible), and ensure no deletion of an abandoned query as a result of restoration. No new product decision.

**Implementer response (2026-12-18):** Agreed and reproduced; Fixed in `47efe6b`. Every session gets a serial number when it is installed, and `DirectSearch` remembers each member's newest serial, also after that session was used, superseded or removed (bounded to the same 2,000 members as the delivery memory; a member forgotten there cannot get an old reply back). `_give_back` restores a session only if it is still that member's newest, has not expired and search is still on; otherwise its reply is recorded for immediate deletion and its query stays. Per-member isolation, single consumption, cleanup and retry of the newest reply after its own failure are unchanged. Test: `test_rev007_failed_response_after_a_newer_reply_was_used_stays_gone` in `tests/contract/test_direct_search.py`, with A's response held and failing after B was used (fails on `2cd48b5`) or after B's own response failed (B may still be used; guard). No query cleanup results from the failed A; the existing retry test for the case without a newer request still passes.

### REV-011 — Query deletion can race panel relocation

**Severity:** High (P1). **Status:** Open. **Contract:** §3.5, A53–A54; Amendment 010.  
**Location in 2cd48b5:** `src/noroshi/workers/scheduler.py:193–201` (`_delete_query`), `src/noroshi/discord_adapter/gateway.py:149–176` (`delete_member_query`).

The scheduler reads the current panel channel/generation before invoking the gateway. The gateway checks permissions and awaits fetch_message, then checks the fetched message's author/type/edit/pin and deletes it. A relocation may commit while the fetch is in progress. No final panel-scope check or coordination with the relocation protects the ensuing delete, even if the old channel has retained permissions. The specification explicitly forbids deleting the user query if its channel is no longer the designated panel; its documented residual race concerns Discord's lack of atomic edit/pin compare-and-delete, not an internally controlled relocation.

**Independent reproduction:** execute actual candidate Scheduler._delete_query and DiscordGateway.delete_member_query with minimal doubles. Create a qualifying recorded query (channel 3, generation 1, source ID 20, unchanged/unpinned and with sufficient permissions); start cleanup and block fetch_message at an asyncio event after the scheduler's settings read. Change current panel to channel 4, generation 2 before releasing the fetch. The gateway deleted message (3, 20) despite the new current panel being 4. No live Discord message was used.

**Requested correction:** coordinate the final panel channel/generation validation and targeted user-message deletion with the panel relocation operation, so a committed move before deletion makes the query ineligible. A recheck after fetch is necessary; ensure no unprotected await between the final local scope check and deletion initiation that permits a committed relocation to make it stale. Use bounded synchronization (or equivalent ordering) outside SQLite transactions, do not hold open database transactions across Discord I/O, and preserve independent scheduling/notification progress and safe failure behavior. Keep the existing final author/edit/pin checks, permissions, durable identity and documented unavoidable Discord in-flight limitation. Do not prohibit cleanup of the bot's own recorded temporary reply after relocation. Regression: deterministic relocation during fetch, relocation before cleanup, normal confirmed query deletion, and failure/timeout with no unrelated deletions. This is a defect in the existing contract, not an amendment.

**Implementer response (2026-12-18):** Agreed and reproduced; Fixed in `47efe6b`. `Scheduler._delete_query` now reads the panel channel and generation, fetches the message, checks it and deletes it inside the dashboard's place guard (`Dashboard.keep_place`), the same guard that already orders result posts and panel moves. A move waits for a deletion under way and new deletions wait for a move, which is one database write; a move that came first makes the query ineligible. No database transaction is held across Discord I/O; the wait is bounded by the cleanup's existing 30-second limit, after which the attempt counts as a transient failure and the move proceeds. The bot's own replies are deleted outside the guard, so they still go after a move. The author, edit, pin and permission checks and the documented Discord in-flight limitation are unchanged. Tests: `test_rev011_a_move_waits_for_a_query_deletion_under_way` (fetch held; the new panel is posted but not activated until the deletion is answered; fails on `2cd48b5`) and `test_rev011_a_query_is_not_deleted_once_the_panel_has_moved` (fetch hanging past the limit: no deletion, the move goes ahead, the next attempt leaves the query and finishes the record, nothing else deleted). The existing tests for a move before cleanup, normal deletion, transient failure and lost permission still pass.

## Recheck disposition and next step

The developer authorized publishing this recheck and returning to Implementation for the two open findings REV-007 and REV-011. Four Verified findings remain verified for `2cd48b5`; preserve their regression tests and recheck affected behavior in the next candidate. Claude is to correct only the two remaining findings and necessary affected code/tests/guides, rerun applicable full checks, record bilingual responses and exact candidate/image evidence. No new amendment. P07 cannot pass until independent recheck and remaining P07 work are completed. Do not alter the accepted contracts, access live data, execute 011 catalog reconciliation, deploy, or move to the next stage without explicit developer authorization.

## Implementer summary — recheck corrections, 2026-12-18

Both remaining findings are accepted and marked Fixed by the implementer; none is disputed. The verified corrections of REV-006/008/009/010 and their regressions are unchanged.

- Corrected candidate: `47efe6bb0c44e93de39e62f495a589a3ff87fd47`; image `ghcr.io/unnameddimka/noroshi@sha256:cec8d0f532f2378c7bbf0d1cee73c6e1da641d09ce6a55d2d6b858943dc89f67`, linux/amd64 and linux/arm64, revision label matches, pulled anonymously; user 10001:10001. CI [50299438659](https://github.com/unnameddimka/noroshi/actions/runs/50299438659): checks, container image and publication succeeded.
- Local: ruff and mypy clean; 662 unit, integration and contract tests, also on the base image's SQLite 3.46.1; 6 container tests on the published image (amd64). Isolated upgrade from the `c4b8ac3` image (schema 2) to this image, refusal by the older image, pre-migration restore and second upgrade repeated with synthetic data and no network; nothing left over. No schema, configuration or guide change was needed.

This is implementer evidence. Verified status, the remaining P07 checks, P08 live checks and P09 acceptance remain with independent Verification and the later stages.

## Independent final recheck — 2026-12-18

**Candidate:** `47efe6bb0c44e93de39e62f495a589a3ff87fd47`. REV-007 and REV-011: **Verified**; REV-006/008/009/010 remain Verified. Independently reproduced four additional deterministic cases with candidate application code, synthetic Discord and temporary SQLite: older A cannot revive after newer B's response also fails; eviction of the bounded newest-generation record cannot revive an old session; move-first forbids fetching/deleting the old query while allowing cleanup of the bot's own reply; deletion-first blocks the move until the timeout and a later retry does not remove the old query. All four passed. The ordinary newest-session retry and all 662 applicable non-container tests pass. Reviewer factual clarification: the actual `REMEMBERED_MESSAGES` bound is 1,000, not 2,000 as the historical implementer response says. Discord-side in-flight deletion after timeout remains inherently non-atomic; no live deletion was attempted. No further finding. Full P07 evidence and remaining P08/P09 scope: [Review 003](003-p07-verification-47efe6b.md).

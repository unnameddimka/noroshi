# STATE.md — Current development state

**Mode:** Development
**Active transition:** Implementation → Verification
**Active stage:** Verification (P07 recheck of REV-007 and REV-011 in the corrected candidate and remaining P07 work)
**Transition authority:** Human developer, 2026-12-18: after the correction report for REV-007 and REV-011, explicitly instructed "Push those changes and move STATE".
**Work status:** Candidate `2cd48b5f6e578151079ec3492efa32d62d5d5cc8` did not pass P07; REV-006/008/009/010 were independently Verified on it. Claude corrected REV-007 and REV-011 (Fixed, none disputed); corrected candidate `47efe6bb0c44e93de39e62f495a589a3ff87fd47` is published and the subject of the recheck (see Correction outcome — REV-007 and REV-011). Independent recheck has not started. OBS-005 awaits the human's Development Triage; it does not block verification.
**Next transition:** On human authorization: Verification → Deployment (P08) after the P07 gate, or Verification → Implementation if corrections are needed. Triage first if amendment proposals or transferred observations require it. No live guild access, credential handling, catalog execution, deployment or host change is authorized.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose, 008 integrated |
| doc/spec.md, doc/ja/spec.md | Current contract with 008–010 integrated; 55 acceptance criteria |
| doc/plan.md, doc/ja/plan.md | Remaining work; existing R07–R10/P07 scope |
| Numbered amendment decision records (doc/amend/, doc/ja/amend/) | Frozen decisions, read-only |
| OBS-002–OBS-005 in doc/obs/ and doc/ja/obs/ | User feedback and transferred research evidence; OBS-005 awaits Development Triage |
| Corrected candidate `47efe6b` with its source, tests, migrations, configuration, packaging, image and the R10 guides | Subject of verification; exact identity in Correction outcome — REV-007 and REV-011 |
| Candidates `2cd48b5` (with test-only `4547ac8`) and `1c6ff93`, prior review, implementation and operational evidence | Historical baseline; four findings Verified on `2cd48b5`; outstanding checks retained below |
| METHODOLOGY.md, AGENTS.md | Lifecycle and collaboration rules |

## Outgoing artifacts — READ-WRITE within authorized Verification work

| Artifact | Role |
|---|---|
| doc/review/, doc/ja/review/ | Recheck of REV-007 and REV-011 in Review 002 and any new review round; preserve findings, implementer responses and earlier rounds |
| Verification evidence and STATE.md factual progress | Evidence mapping for the 55 acceptance criteria with command and commit/image identity; checks assigned to commissioning; blockers; transitions on human authorization |
| doc/amend/STATE.md, doc/ja/amend/STATE.md | Factual propagation status |
| doc/obs/, doc/ja/obs/ | Additional observations if discovered; not changes to active contracts |
| doc/amend/, doc/ja/amend/ | New amendment proposals if a contract itself proves wrong; finalized numbered records remain read-only |

P07 follows the plan. The independent reviewer is ChatGPT; Claude wrote the implementation, the corrections and the guides and does not mark its own work or findings Verified. Further corrections require a return to Implementation directed by the human. Do not modify intent, specification, plan, methodology or project rules in this stage. No live guild access, Discord application setting, credential handling, catalog execution, production deployment or infrastructure change is authorized. Do not create a second staging instance. The human decides whether to initiate triage of observations; published unresolved amendment proposals follow the current methodology. Do not advance to Deployment without human direction.

## Correction outcome — REV-007 and REV-011, 2026-12-18

Claude corrected the two findings left open by the recheck within the existing scope and appended per-finding responses (Fixed, none disputed) and a summary to [Review 002](doc/review/002-candidate-1c6ff93.md) and its [Japanese counterpart](doc/ja/review/002-candidate-1c6ff93.md). Self-reported implementer evidence; only the independent reviewer marks findings Verified.

- **Corrected candidate:** `47efe6bb0c44e93de39e62f495a589a3ff87fd47`. Image `ghcr.io/unnameddimka/noroshi@sha256:cec8d0f532f2378c7bbf0d1cee73c6e1da641d09ce6a55d2d6b858943dc89f67`, tag `sha-47efe6bb0c44e93de39e62f495a589a3ff87fd47`, linux/amd64 and linux/arm64, revision and source labels match, pulled anonymously; user 10001:10001. CI [50299438659](https://github.com/unnameddimka/noroshi/actions/runs/50299438659) succeeded (checks, container image, publication). Later documentation and state commits also publish images that are not the selected candidate.
- **Changes:** `src/noroshi/discord_adapter/search.py` (REV-007: a failed reply returns only while it is the member's newest session), `src/noroshi/workers/scheduler.py`, `src/noroshi/discord_adapter/dashboard.py` and `src/noroshi/runtime/app.py` (REV-011: query deletion inside the panel place guard, so a move waits for it, bounded by the 30-second cleanup limit). No migration, schema, configuration, command, text or guide change. The verified corrections of REV-006/008/009/010 and their tests are unchanged.
- **Checks:** ruff format/check and mypy strict clean; 662 unit, integration and contract tests, also on the base image's SQLite 3.46.1; 6 container tests on the published image (amd64). The new REV-007 and REV-011 regressions each include a case that fails on `2cd48b5`. The isolated upgrade from the `c4b8ac3` image (schema 2), refusal by the older image, pre-migration restore and second upgrade were repeated with this image: data preserved, healthy, nothing left over. Same limits as before: implementer evidence, amd64 only, no live Discord, not the independent A36 drill.
- **Behavioral consequence (REV-011):** a panel move can wait up to 30 seconds while a member's query is being deleted, as it already waits for result posts.
- **Blockers:** none known for the recheck.

## Independent recheck outcome — Review 002, 2026-12-18

P07 recheck was authorized after the first correction round (`cb0f01d` state marker). ChatGPT checked candidate `2cd48b5` against the governing contracts and reproduced scenarios using actual Tracker with temporary SQLite 3.55.0, or exact candidate DirectSearch, Scheduler and DiscordGateway code with synthetic doubles and deterministic asyncio barriers. No live access. CI logs: [50291534540](https://github.com/unnameddimka/noroshi/actions/runs/50291534540) confirmed 656 non-container and 6 container tests, lint/types and correct image digest; test-only `4547ac8` CI [50292665199](https://github.com/unnameddimka/noroshi/actions/runs/50292665199) confirmed 658 tests and successful jobs.

| Finding | Status | Result / required correction |
|---|---|---|
| REV-006 | Verified | Same-requester concurrent sends now leave one active session. |
| REV-007 | Open (High) | Parallel click now opens once, but A's failed response can restore its obsolete session after newer B was successfully consumed. Retain ownership/generation across in-flight claims and prevent obsolete restoration. |
| REV-008 | Verified | Recovery cycle uses post-edit D, including clearing to default. |
| REV-009 | Verified | Changed cycle preview now refreshes; a new confirmation is required. |
| REV-010 | Verified | Off-panel and permission-denied messages are not read. |
| REV-011 | Open (High) | A panel relocation committed while fetch_message awaits can lead to deletion in the old channel. Coordinate relocation and final scoped deletion, retaining bounded work outside DB transactions. |

The two open defects are in the existing accepted product contract, with no new amendment or product decision. The developer approved publication of this recheck and return to Implementation for these two findings. Full independent locked regression, image pull/execution, independent A36 image/Compose drill, all 55 criteria evidence mapping and remaining P07 security/operational review are not complete. Preserve prior evidence and separate P08 and P09 obligations; OBS-005 remains pending Development Triage. Amendment 011 remains a separately authorized P08 operator work item, not an implementation correction. No live data, credentials, permissions, infrastructure or deployment changes performed.

## Correction outcome — REV-006–010, 2026-12-18

Claude corrected the five findings of Review 002 within the existing scope and recorded per-finding responses (Fixed, none disputed) in [Review 002](doc/review/002-candidate-1c6ff93.md) and its [Japanese counterpart](doc/ja/review/002-candidate-1c6ff93.md). Self-reported implementer evidence; only the independent reviewer marks findings Verified.

- **Corrected candidate:** `2cd48b5f6e578151079ec3492efa32d62d5d5cc8`. Image `ghcr.io/unnameddimka/noroshi@sha256:364e418aaad2724a341611f81df175ec847a3fa2b83eca33f4cf2f7634888001`, tag `sha-2cd48b5f6e578151079ec3492efa32d62d5d5cc8`, linux/amd64 and linux/arm64, revision and source labels match, pulled anonymously; user 10001:10001. CI [50291534540](https://github.com/unnameddimka/noroshi/actions/runs/50291534540) succeeded (checks, container image, publication). The later commit `4547ac8` only adds a test (the image contains only `src`); later documentation and state commits also publish images that are not the selected candidate.
- **Changes:** `src/noroshi/discord_adapter/search.py` (REV-006, REV-007, REV-010), `src/noroshi/application/tracker.py` and `model.py` (REV-008, REV-009). No migration, schema, configuration, command, text or guide change.
- **Checks:** ruff format/check and mypy strict clean; 656 unit, integration and contract tests at `2cd48b5` and 658 at `4547ac8`; 656 on the base image's SQLite 3.46.1; 6 container tests on the published image (amd64). 18 of the new test cases fail on `1c6ff93` and pass on the correction. The isolated upgrade from the `c4b8ac3` image (schema 2), refusal by the older image, pre-migration restore and second upgrade were repeated with this image: data preserved, healthy, nothing left over. Same limits as before: implementer evidence, amd64 only, no live Discord, not the independent A36 drill.
- **Behavioral consequence (REV-009):** if any boss advances automatically between the reset preview and the confirmation, the administrator receives a refreshed preview and confirms again, as §2.3 requires.
- **Blockers:** none known for the recheck.

## Verification outcome — Review 002, 2026-12-18

P07 was authorized after R07–R10 by the human developer (`b1f3cf8` state marker). ChatGPT reviewed the exact candidate `1c6ff93` against the governing contracts. The developer approved publication of [Review 002](doc/review/002-candidate-1c6ff93.md) and this return to Implementation. No product decision or new amendment is required.

| Finding | Severity | Required correction |
|---|---|---|
| REV-006 | High | Concurrent requests by the same member cannot create multiple active direct-search replies (A52–A53). |
| REV-007 | High | Consume a search session only once; prevent parallel selection/supersession races and unsafe source cleanup (A52–A53). |
| REV-008 | High | Recover an unresolved boss using the effective post-edit reporting delay when both settings change (A48/A50). |
| REV-009 | High | Invalidate/refresh a bulk reset preview when relevant cycle revisions or displayed values change; require renewed confirmation (A47/A49). |
| REV-010 | Medium | Check current panel scope and permission before inspecting text content; discard off-panel content (A54). |

All five are Open. REV-006–009 were independently reproduced (search with minimal doubles and deterministic barriers, reset with actual Tracker and temporary SQLite); REV-010 is static. Independently inspected CI logs: 632 non-container and 6 container tests passed; candidate digest and publication succeeded. Six isolated migration test scenarios executed directly on SQLite 3.55.0 passed, including upgrade/data preservation, old-schema refusal, restoration and transaction rollback. Full independent regression, image pull/execution, A36 independent image/Compose drill, full acceptance mapping and remaining P07 security/operational review are not complete. Preserve prior verification evidence; do not claim readiness based on this partial evidence.

OBS-005 remains pending Development Triage, not a change to the accepted scope. Amendment 011 remains a separately authorized P08 operator work item, not an implementation correction. No live guild/data/host changes or deployment performed.

## Implementation outcome — R07–R10, 2026-12-18

Claude completed R07–R10 sequentially within the authorized stage. No production data, live guild, Discord application setting, credential, catalog, deployment or host was touched. Self-reported implementer evidence; independent verification is not claimed.

| Package | Commit | CI |
|---|---|---|
| R07 Migration, domain and reset transaction | `ee70905f7cd29d385275541ee7861b9c1d071816` | [50274726179](https://github.com/unnameddimka/noroshi/actions/runs/50274726179) success |
| R08 Reset UI, boss settings, chronological overview | `01eb35b143b04109b8f394e900226a3204687343` | [50276719773](https://github.com/unnameddimka/noroshi/actions/runs/50276719773) success |
| R09 Direct panel search and query cleanup | `fc0d5dc6c6afb1326642c5907329f33f0e301f08` | [50279158664](https://github.com/unnameddimka/noroshi/actions/runs/50279158664) success |
| R10 Help, configuration and guides (EN/JA); candidate | `1c6ff9300acdcc072aab1ede26ba6ab91da4ddc0` | [50280297111](https://github.com/unnameddimka/noroshi/actions/runs/50280297111) success (checks, container image, publish) |

- **Candidate image:** `ghcr.io/unnameddimka/noroshi@sha256:7a7f3740cba3378ac87e8ae129930d59567bdba44d758fc49a847663b0b31a9c`, tag `sha-1c6ff9300acdcc072aab1ede26ba6ab91da4ddc0`, linux/amd64 and linux/arm64, OCI revision and source labels match on both platforms, pulled anonymously; user 10001:10001. CI also publishes images for later documentation commits; they are not the selected candidate.
- **Delta since the plan (`ca2bff0`):** 43 files in `src` and `tests`; migrations `0003_maintenance_reset.sql` (rebuilds `cycles` with foreign keys suspended for the rebuild and checked before commit; adds `maintenance_resets` and boss settings) and `0004_search_cleanup.sql` (cleanup record kind and query identity). Applied migrations are unchanged. 13 logical commands / 26 registered names; new `/リセット` `/reset` and options for initial delay and reset inclusion. New setting `NOROSHI_DIRECT_SEARCH`, default false; the Message Content and guild-message intents are requested only when it is true, and a refused intent turns search off instead of ending or looping.
- **Checks at `1c6ff93`:** ruff format/check and mypy strict clean; 632 unit, integration and contract tests; the same 632 on the base image's system SQLite 3.46.1; 6 container tests on a local build and again on the published image (amd64).
- **Isolated upgrade/rollback (amd64, synthetic data, no network, synthetic token):** published image of `c4b8ac3` (`sha256:95d5e022b033b62558c0d1bc97cb5427de558d3c461589b2d3d7521672fcb4a3`, schema 2) with bosses, current cycles, a role setting and a cleanup record → candidate image: migrations [3, 4], healthy, identical bosses, cycles, settings and cleanup, new defaults (included, initial delay unknown), integrity and foreign-key checks clean, pre-migration backup created. Older image refused schema 4; the pre-migration backup was restored (schema 2) and the older image ran healthy with the same data; a second upgrade succeeded. No drill containers or volumes remained. This used an isolated `docker run` script, not the operations-guide commands, and is not the independent A36 evidence of P07/P08.
- **Acceptance mapping (automated, non-live):** A47–A50, A55: `tests/integration/test_maintenance_reset.py` (30), `tests/integration/test_reset_migration.py` (6), `tests/contract/test_reset_and_list.py` (26, both command languages), unit tests for maintenance-end and initial-delay input. A51: chronological ordering unit tests and `test_reset_and_list.py`. A52–A54: `tests/contract/test_direct_search.py` (41), `tests/contract/test_app.py` (refused intent), `tests/unit/test_config.py` (switch). Existing regressions retained. 140 tests carry A47–A55 identifiers.
- **Guidance:** `doc/operations.md` §§2–5, 7, 9 and `doc/user-guide.md` §§2, 4, 6–7 with Japanese counterparts: search setup and removal, panel-only Manage Messages, the reset, a bounded catalog-reconciliation procedure through admin commands (no importer; 011 execution remains P08 and separately authorized), migrations and rollback, limits.
- **Known limitations:** a reset cannot recall an alert already in flight for a changed boss; there is no reset undo. Search controls are in memory and expire on restart or relocation. Discord has no conditional delete, so an edit or pin between the final check and deletion of a selected query cannot be excluded; query deletion gives up after 10 failed attempts and leaves the message. Images before this candidate refuse the migrated database; rollback past it requires the pre-migration backup.
- **Not covered:** A26, every live aspect (registration in the target guild, Message Content and Manage Messages commissioning, live search and reset smoke), arm64 execution, independent review and the 011 catalog delta.
- **Observations:** [OBS-005](doc/obs/005-purple-reporting-feasibility.md) was transferred to main at `db128f4` during this stage (PURPLE reporting research; negative feasibility finding). It states that it does not block current implementation or verification and awaits Development Triage by the human; it did not affect R07–R10. No new observation or amendment arose from the implementation.
- **Blockers:** none known for P07.

## Intent integration outcome — 2026-12-18

Amendment 008 is integrated in the English and Japanese intent, preserving existing sections and requirements: the need for group-wide reset after actual maintenance end (JST), distinct initial delays and ordinary respawn intervals, explicit known zero versus unknown timing, recovery and success criteria. The initial project context now reflects reported use without claiming formal acceptance. Author self-review checked both language versions against the accepted decision and checked semantic equivalence of the changes; no new amendment identified. Independent document review is not claimed. Irina's feedback on the revision can be collected asynchronously; it is not a prerequisite for a developer-authorized transition to Specification.

## Specification integration outcome — 2026-12-18

Developer approved the discussed choices: confirmed maintenance reset restricted to administrators, all active bosses included by default with individually configurable exclusion, and preserving timers already based on an actual reported defeat at or after maintenance end; atomic changes and invalidation of obsolete operations/notifications for changed bosses. The compact chronological overview is the primary dashboard and retains the individual actions. Text name search is limited to the designated panel channel; a temporary requester-bound public response opens the existing private action view after selection. Direct search requires privileged Message Content access and panel-scoped Manage Messages; no live permission change is authorized.

Integrated 008–010 as D18–D20, §§2–4, 6–7 and A47–A55, with the necessary existing contracts reconciled (including 13 logical commands / 26 registered names, migration and warning eligibility). Both languages were self-reviewed against intent and accepted decisions, and section/command/acceptance identifier sets checked for parity. Independent review, implementation, commissioning and user acceptance are not claimed. No new product amendment was identified within this specification work. The exact mechanical details (search expiry, explicit requester action before deletion, repeated-anchor protection and maintenance-date validation) are engineering decisions within the agreed scope. No earlier gate is waived.

## Development Triage after Specification — 2026-12-18

[OBS-004](doc/obs/004-official-reserve-boss-timing-data.md) arrived in main at `a337c85` during Specification. The developer evaluated the transferred historical official Japanese timing data after Specification completed. Decision: accept [011 — Source-aware boss catalog reconciliation](doc/amend/011-boss-catalog-reconciliation.md) at Plan level. The research supports the existing distinct delay/interval model; no intent or specification change is justified. The data are dated historical evidence, not a verified current roster. Add a one-off plan work item to compare actual tracked SQLite data with source-aware candidate values, prepare and review a per-field delta before applying it after authorized deployment and schema migration, preserve credible local values and existing timers/history, and back up and verify. No wholesale import or new import feature authorized. The developer authorized the Specification → Plan transition; 008–011 are now integrated in the published plan following normal authorization.

The completed boss-data research is not a dependency for any further product change. PURPLE research remains independent; if further transferred observations arrive, evaluate them at Development Triage rather than silently updating protected contracts.

## Earlier Development Triage outcome — 2026-12-18

- [008 — Maintenance reset](doc/amend/008-maintenance-reset.md), accepted: group-wide reinitialization of applicable bosses after actual maintenance end, distinct per-boss first-appearance delay and ordinary respawn interval, explicit unknown timing. Earliest affected stage Intent.
- [009 — Chronological overview](doc/amend/009-chronological-overview.md), accepted: compact chronological list as the main overview; retain individual views and status distinctions. Earliest affected stage Specification.
- [010 — Direct boss search](doc/amend/010-direct-boss-search.md), accepted: ordinary full/partial boss-name messages in the panel channel, unambiguous or explicit selection into personal actions, safe clean-up. Earliest affected stage Specification.
- OBS-002.3–4 confirm existing non-appearance handling, provisional estimates, administrative role split, five-minute warning and personal-panel/notification principles. No change required. No numerical spawn-probability calculations, fixed calendar bosses or automatic game-event acquisition accepted.
- OBS-002.5 and OBS-003.1: individual catalog corrections are operational data, not a product amendment; conflicting or unknown timing values require source-aware confirmation. No bulk import authorized; the later 011 decision authorizes planning a source-aware reviewed operational delta, not its execution.
- OBS-003.2: a copyable game-chat summary is not accepted as a requirement.
- Two independent Research cycles initiated, as authorized by the developer: PURPLE integration and boss timing data. Branch-local Research Intent and markers; neither is a product amendment or a prerequisite for the accepted changes. Research artifacts are English only for these current cycles; any transferred development observation must follow the bilingual project rule. Research agents may be explicitly instructed to proceed autonomously through the forward research stages to Research Triage per METHODOLOGY §11.2. Do not start a live account experiment without applicable authorization. Branch list is the research index.
- User feedback on the revised Japanese intent can be obtained asynchronously by the developer. Development may continue on the developer-authorized intent; new feedback produces observations at the active stage and follows ordinary triage. No inference of user acceptance from silence.

See the [amendment register](doc/amend/STATE.md) for individual propagation status and existing evidence. The earliest affected stage across these decisions was Intent; 008 is integrated there, and 008–010 are integrated in Specification. Plan integration for 008–011 is complete; later execution remains separately gated.

## Plan integration outcome — 2026-12-18

The developer authorized publication of the discussed plan. Both language versions integrate 008–011: R07 (domain, migration, reset), R08 (admin interactions and chronological overview), R09 (panel text search and safe cleanup), R10 (combined release candidate), followed by P07 independent verification, P08 controlled deployment and commissioning including the separately authorized 011 source-aware catalog delta, and P09 user acceptance. R06 is completed historical evidence, not repeated work. One implementation stage and one release candidate; internal packages are sequential and do not require individual approvals unless a blocker or amendment requires human direction. All 55 acceptance IDs and the 13 logical command / 26 registered-name contract are accounted for. Plan blobs: `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA).

Author self-review checked the accepted scope, bilingual package/acceptance identifier parity and preservation of earlier verification and operational gates; independent review is not claimed. No code, intent, specification, actual catalog, permissions or infrastructure change has been performed. The next transition requires explicit human authorization; transferred research observations, if any, remain subject to Development Triage.

## Actual operational state and outstanding verification

OBS-002 and OBS-003 report that Irina has used the bot on the intended server and provided initial feedback. This contradicts the old process marker's pre-deployment status. The human has authorized returning to Intent on that feedback, not retroactively declaring the prior gates satisfied. The currently running image/source identity, actual completed commissioning checks and user acceptance verdict are not established by this triage. Treat the live bot as reported operational, not independently verified or formally accepted.

The last recorded pre-triage marker is available at [61bac95](https://github.com/unnameddimka/noroshi/blob/61bac95508afa922b94cfecde0c57e58deb8eed8/STATE.md). Preserve its evidence, including prior independent review of REV-001–005 and the A46 delta, the automated checks, exact prior candidate/image references, and the R06 guide and c4b8ac3 security/isolation corrections. Those historical results are not fresh verification of the deployed candidate or future changes.

Outstanding before a later release/handover, reconcile rather than silently waive:

- P07: exact candidate source and published image identity; CI for the selected candidate, independent inspection of the base-image security refresh and remaining residual findings, rehearsal isolation guide delta, complete non-live mapping of applicable acceptance criteria and other outstanding dependency/image/security checks.
- P08: actual deployment evidence and image identity; target-guild live smoke and applicable permissions/UI/timer/notification checks; target-host operational verification, safe independent backup/restore and A36 upgrade/rollback evidence, with live data protected. Preserve the existing single-instance commissioning approach unless amended.
- P09: Irina's actual acceptance, not inferred from initial use or feedback.

These unresolved checks do not block the completed intent, specification and plan integration. Reassess the outstanding baseline evidence and carry applicable checks into the new downstream plan and verification before future release. No current service change or new deployment authorized by this record.

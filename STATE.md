# STATE.md — Current development state

**Mode:** Development

**Active transition:** Verification → Deployment (P08)

**Active stage:** Deployment — controlled upgrade of the existing Noroshi instance to independently verified R17–R20 candidate `deef9d303ae8751f72e7e6bd47f64fcccd2ea1d1`, image `ghcr.io/unnameddimka/noroshi@sha256:8570a9c5a7e7e8c3fd6398bcdf6ae176c267c14f1a19a927e9775b83ed17e5a0`; upgrade and read-only live checks completed; coordinated commissioning pending. Superseded `429c163` must not be deployed.

**Transition authority:** Human developer, 2026-12-22: explicit instruction to move the marker and deploy after the passed independent recheck. Scope: protected backup, controlled upgrade to the exact verified digest, compatible rollback if necessary, and ordinary read-only live technical/delivery checks. No coordinated test messages, settings/catalog changes, restore, or acceptance transition.

**Work status:** The existing single Noroshi instance runs independently verified `deef9d3` (R17–R20). Controlled upgrade from `512a2f3` completed; same schema-5 database and volume, 50 boss definitions, guild settings and history preserved. Two ordinary warning deliveries confirmed, announcement accepted, healthy with zero restarts. Compatible rollback image retained but would reintroduce the notification defect. OBS-009.1 remains completed. Coordinated live and iPhone commissioning and P09 user acceptance remain outstanding. See deployment outcome below and [amendment register](doc/amend/STATE.md).

**OBS-012 — notification incident resolved technically:** Corrected release deployed, two actual ordinary warnings accepted by Discord and recorded with message IDs; degradation cleared. Previous release's nonce exceeded Discord's 25-character limit. Rollback would reintroduce that defect. Visual receipt by a guild member/iPhone and coordinated commissioning remain pending.

**Implementation and independent verification (completed):** R17–R20, P07 passed on `deef9d3`; see Review 006 recheck.

**Findings:** [Review 006](doc/review/006-p07-verification-429c163.md): REV-016, REV-017 and REV-018 independently Verified on `deef9d3`; no new blocking findings. REV-014/015 remain independently Verified on `512a2f3`; prior accepted residual limitations remain as recorded in Review 005.

**Plan change (completed):** AMEND-019 / D25, §§3.2, 3.4 and A63 are reconciled in the plan as package R16, see the outcome below. No new amendment was identified. Actual iPhone behavior remains unverified.

**Separate operational task — OBS-009.1 (completed):** Catalog reconciliation under the existing maintenance model, not an amendment. Irina confirmed that bosses with no specified first appearance delay appear immediately at maintenance end. On 2026-12-19, read-only inspection via the existing authorized Docker Compose access (no sudo) confirmed 50 active bosses and exactly the same 25 unknown initial delays as the prior reconciliation; all 25 had maintenance anchors. The human developer explicitly approved the concrete unknown → zero delta. Stopped the existing service, took and verified a protected schema-5 backup, used the exact deployed image in a network-isolated exclusive operator process invoking the validated `Tracker.edit` operation for each approved field, and restarted the same service. Verified 25 audited edits, 18 previously unresolved timers initialized from their stored anchors and caught up normally, seven previously valid timers preserved by the edit, 54 new cycles through recovery/ordinary advancement, history and unrelated definitions/settings preserved, no global reset and no probability edit. Post-restart independent read-only check: same image healthy, restart count zero, 50 active bosses, no unknown initial delays, 25 known zero delays, all 50 probabilities still unknown and no unresolved estimates; 25 audit entries and SQLite integrity/foreign keys clean. The operator wrapper reported exit code 1 after printing all successful checks; the independent subsequent check completed with exit code 0. Protected backup, detailed delta and evidence remain on the host; no private catalog contents committed. Full P08 commissioning and P09 acceptance remain pending.

**Next transition:** Remain in Deployment pending coordinated Discord/iPhone commissioning and visual confirmation of ordinary alerts and announcement. Deployment → Acceptance only on explicit human instruction after P08 checks. P09 acceptance remains outstanding. No catalog change, reset, permission, role or channel change, direct search enablement or restore authorized.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md, doc/spec.md, doc/plan.md | Governing contracts |
| Exact verified candidate, CI and Review 006 | Deployment input and verification evidence |
| doc/operations.md | Operational procedure |
| Existing deployment and baseline evidence | Upgrade and compatible rollback baseline |
| METHODOLOGY.md, AGENTS.md | Process rules |

## Outgoing artifacts — READ-WRITE within authorized P08 upgrade

| Artifact | Role |
|---|---|
| Existing Noroshi deployment | Exact digest upgrade, protected backup and compatible rollback if necessary |
| STATE.md, doc/amend/STATE.md | Deployment evidence, remaining checks and blockers |
| doc/obs/, doc/ja/obs/, doc/amend/ | New observations or proposals if discovered |

The sections below preserve historical evidence and stage status at the time recorded; current status is governed by the marker above.

## Controlled P08 upgrade, 2026-12-22

- Baseline `512a2f3` → exact independently verified `deef9d3` (`sha256:8570a9c5a7e7e8c3fd6398bcdf6ae176c267c14f1a19a927e9775b83ed17e5a0`), existing service and volume, no migration. Previous image retained. Manual verified schema-5 backup `noroshi-manual-20261222T182733Z.sqlite3`; protected prior configuration and logs retained on host. The stale SOURCE_REVISION marker was reconciled to the deployed OCI revision after startup.
- Upgrade started 18:28:38 UTC; 50 timers restored, 26 commands registered, connected to Discord; update announced at 18:28:42 UTC and durable announcement state completed. Two ordinary warnings accepted at 18:28:44 and 18:28:49 UTC, both with persisted message IDs. Degradation logged initially for historical refusals and recovered at 18:28:49 UTC. Subsequent healthcheck healthy, notifications_failing false, dashboard_problem null, backup_problem null, restart count 0.
- Read-only database checks: schema 5, integrity OK, no foreign-key violations; same 50 boss IDs and definitions and guild settings as pre-upgrade backup. Only one boss's ordinary current-cycle pointer, revision and update timestamp advanced; cycle/audit counts increased normally. No test alerts, catalog or settings changes, no restore, no unrelated service changes.
- Scope limitation: confirmed Discord API acceptance and durable records, not visual inspection in the channel or on iPhone. Coordinated P08 checks and P09 acceptance remain pending.

## Correction of Review 006, 2026-12-22

**Candidate:** commit `deef9d303ae8751f72e7e6bd47f64fcccd2ea1d1`, image `ghcr.io/unnameddimka/noroshi@sha256:8570a9c5a7e7e8c3fd6398bcdf6ae176c267c14f1a19a927e9775b83ed17e5a0`, linux/amd64 and linux/arm64, revision label matches the commit, anonymous pull works. [CI run](https://github.com/unnameddimka/noroshi/actions/runs/51132776667) successful. Schema 5, no dependency, configuration or permission change. All three findings were reproduced before the correction, REV-016 with the real request loop of discord.py.

- **REV-016.** `discord_adapter/attempts.py` observes every HTTP request behind one library call through aiohttp's tracing, which discord.py supports by its `http_trace` option. The announcement is tried again only if every one of these requests was definitely not accepted. Otherwise the failure is `unconfirmed_…` and counts as announced. Definite refusals are still repeated for up to an hour. `tests/contract/test_announcement_http.py` runs the real library against a local server: an unclear answer or a connection reset before a refusal, with later opportunities to repeat, and clear refusals.
- **REV-017.** Starting an attempt clears the stored result of the previous one. An attempt without a recorded result is therefore unknown and does not count.
- **REV-018.** Retention keeps the records that decide the state: the latest counted failures up to the last delivered warning, at most three. The state can end only by a delivery. Other history is pruned as before. This replaces the limitation disclosed in the implementation outcome below.
- **Errors of the application itself** count as failures as before; the specification now says so.

| Check | Result |
|---|---|
| Format, lint, types, non-container tests | 1055 passed |
| The same tests with SQLite 3.46.1 on Linux | 1054 passed; the one added afterwards passed there with its file |
| 7 deliberate defects in the corrections | All detected, one only after a test was added |
| Container tests on the published image | 6 passed |
| Deployed image → candidate → deployed image → candidate on one volume, synthetic data, no network | Healthy each time, no migration, identical content; the announcement stayed waiting without an attempt |
| Three refused warnings older than the retention period | Candidate keeps them, is unhealthy with the right reason, no restart |

**Residual points for the recheck**

- If the library repeats a request after an unclear answer, only Discord's nonce prevents a second message within these seconds. The worker's later attempts no longer add to that.
- If the time runs out between recording an attempt and sending it, a fraction of a second, that attempt also has no result and the warning does not count.
- After a rollback the deployed release prunes without regard to the state, as before.

**Not verified:** any behavior of the real Discord. No live access, credentials or deployment were used.

## Clarification of specification §4.2, 2026-12-22

Review 006 asked for the intended meaning of errors that are neither refusals by Discord nor lost connections. The human developer decided that they count as failed warnings. Added to §4.2: "An error of the application itself that makes the last attempt fail counts like a refusal." `doc/spec.md` is now blob `41a2ce3c24299771d2c75fd8fbac9732a2c856e9`. This states the purpose of amendment 020, failures must not stay unnoticed, more precisely; it changes no other rule and needs no plan change.

## Implementation outcome — R17–R20, 2026-12-22

**Candidate:** commit `429c16317db0ca833322f5d4a71334d8a6707ba4`, image `ghcr.io/unnameddimka/noroshi@sha256:c109ee38b3779ce3a76325f56e45241002a923987f33713c44e6a82def7f092a`, linux/amd64 and linux/arm64, revision label matches the commit, anonymous pull works. [CI run](https://github.com/unnameddimka/noroshi/actions/runs/51126292123) successful. Schema 5, no dependency, configuration or permission change. R17 alone is commit `71834d6`.

- **R17.** The nonce of a warning is the occurrence number without a prefix. The simulated Discord (`tests/contract/discord_limits.py`) refuses invalid requests with 400/50035 for messages, embeds, layouts, dialogs, suggestions and command registration, with limits read from the Discord documentation on 2026-12-22. Every contract test fails if any request broke a limit. The new tests fail with the deployed code. No other violation was found.
- **R18.** State derived by a query from existing records (`Repository.warnings_failing`); meaning of all error categories in `domain/delivery.py`, shared with the retry logic. Shown in health, healthcheck and one panel line.
- **R19.** `release.py` holds the identifier `2026-12-22`; the record is `/data/announcement.json`.
- **R20.** Both user guides, help, operations guide and release notes `2026-12-22` in both languages; the notes are reachable under the announced link.

**Checks by the implementer**

| Check | Result |
|---|---|
| Format, lint, types, non-container tests | 1020 passed |
| The same tests with SQLite 3.46.1, the version of the image | 1019 of 1020 passed; the remaining one had a defect of its own at that time, was corrected and then passed there |
| 25 deliberate defects in the new rules | All detected |
| Container tests on the published image | 6 passed |
| Deployed image → candidate → deployed image → candidate on one volume, synthetic data, no network | Healthy each time, no migration, identical content; the announcement stayed waiting without an attempt |
| Three refused warnings in the database | Candidate unhealthy with the right reason, one log entry, no restart |
| Failure query with 90 days of history (12,000 synthetic deliveries) | About 15 ms on the development computer |

**For the reviewer**

- An error that is neither a refusal nor a lost connection (`unexpected_…`, a defect of the application) counts as a failed warning. §4.2 speaks of refusals only; not counting it would hide exactly the kind of failure 020 is about. Please assess this reading.
- The state is based on retained history. If no warning is attempted for as long as `NOROSHI_HISTORY_DAYS`, it ends without a delivery.
- discord.py itself repeats a request after some faults of Discord. The announcement therefore also has a nonce, so that Discord drops such a repetition within a few minutes; this is not a guarantee.
- The announcement suppresses the link preview.

**Not verified:** any behavior of the real Discord, including acceptance of the nonce, the panel line and the link on an iPhone. No live access, credentials or deployment were used.

## Plan integration outcome — 020, 021 and OBS-012, 2026-12-22

Integrated in `doc/plan.md`, blob `40c4ebac0d6527820212176f266970e269c5aa6c`. The implementer proposed two releases, the correction first; the human developer decided "Single release instead".

- **R17** corrects the nonce and makes the simulated Discord enforce documented request limits. **R18** implements 020, **R19** implements 021, **R20** covers guidance, release notes, regression and one candidate.
- **Consequence accepted with the decision:** warnings stay broken on the live instance until the combined release has passed P07 and is deployed. R17 comes first and stays separable.
- **Engineering choices within the specification:** failure state derived by a query from existing records; release identifier as a source constant checked against the notes; announcement record as a JSON file next to the database. No schema, dependency or permission change is expected.
- **Rollback:** possible without a restore, but `512a2f3` and `dca4829` cannot deliver warnings for the current long numbers, so a corrected newer release is preferred.
- **Baseline brought up to date:** deployed release `512a2f3`, R16 completed; P07–P09, traceability (A16, A19, A21, A25, A36, A60, A62, new A64 and A65) and risks reconciled.

Author self-review against the amendments, D26, D27, §§3.2, 4.2, 4.3, 6, 7, 7.1, A64 and A65; not independent review. No blocker or new amendment identified.

## Specification integration outcome — 020 and 021, 2026-12-22

Integrated in `doc/spec.md`, blob `42f3d80e100798624fdae78a1e591972c0ae13db`, after the human developer accepted the proposed answers to the open points and instructed "Integrate and push".

- **020 (D26, §§3.2, 4.2, 7, 7.1, A64).** Degraded after three warnings in a row that Discord refused to the end of their windows, ended by the next delivered one, derived from the existing delivery records. Warnings that failed for lack of a connection do not count. Shown in health, in the healthcheck and as one line on the panel. After every update an actual warning has to be observed. A64 also requires the simulated Discord to enforce documented request limits.
- **021 (D27, §§4.3, 6, A65).** One announcement per release-notes identifier carried by the image, remembered in a file outside the database. No schema change.
- Details added while writing: the degraded state ends when the notification channel setting is removed; an unreadable announcement record leads to no message; a second release on one day gets a suffix; the observation of an actual warning also applies to a rollback.
- D25 and A63 were moved into their tables without a change of wording.

Author self-review checked the intent (§§4.3, 4.5, 5 and 6), the unchanged warning eligibility, window, retry and deduplication rules, and that the existing delivery records contain what §4.2 needs. No contradiction with the intent was found. No independent review or implementation is claimed; delivery and opening the link on an iPhone are unverified.

## Development Triage outcome — OBS-010, OBS-011, OBS-012, 2026-12-22

| Observation | Decision | Return stage |
|---|---|---|
| OBS-012, rejected notifications | Defect; correct first, in a release of its own | Implementation, no amendment |
| OBS-012, healthy status despite the failure | Accepted as 020 | Specification |
| OBS-010, update announcement | Accepted as 021, intent unchanged | Specification |
| OBS-011, forecast drift | Research before any product decision | Separate branch `research/forecast-drift`; no amendment |

**Scope of the correction.** A nonce that carries the whole occurrence number within 25 characters, the same for every attempt of one warning and different between warnings, for example the number without the prefix. Regression tests with old, new and largest numbers. The simulated Discord must reject what the real one rejects here, because it accepted the overlong nonce and all tests passed. Occurrence numbers, database, delivery records, warning window and eligibility stay as they are; expired warnings are not sent later. The P08 step of this release includes observing one actual warning, although 020 is not integrated yet.

**Evidence of the implementer, 2026-12-22.** With the limit of the [Discord documentation](https://github.com/discord/discord-api-docs/blob/main/developers/resources/message.mdx#create-message) added to the simulated Discord in a scratch copy, the live release fails with the reported category `http_400_50035`, `dca4829` fails in the same way on a database that already contains a long number, and a nonce without the prefix is delivered. The rejected field in an actual Discord response has not been observed. Nothing was changed in the repository or on the server.

**Operational follow-up.** The stale revision marker on the host (OBS-012) is to be checked with the next authorized operation; it does not show that a wrong image runs.

**OBS-011.** Reported as a limit of the model, not as a defect. Reading live data for the research needs its own approval.

## P08 R16 controlled deployment outcome — 2026-12-20

- Updated the existing service from `dca4829b5709891e0a83cff1c60086ef4014a558` to the reviewed `512a2f3aa1d58c89a58914a4c9375449212a750b`, immutable image digest `sha256:970650073f26511a33e6cb97a731dd79ff02d3680b3f941dadee2df65463b509`. Preflight confirmed host architecture, time sync, available memory/disk, Docker and Compose, healthy baseline and unchanged restricted settings; verified both images' revision labels. Old image, protected configuration, exact source/guide blob identities and operator evidence retained on host.
- Verified online schema-5 backups before the attempts. First preflight stopped safely on a container-ID formatting mismatch; no changes made. On first update attempt SQLite could not open the stopped database with a read-only Docker volume (WAL support needs writable shared-memory access); recovery restarted the old healthy image without changing its digest or restoring data. Second attempt used a network-isolated read-only SQL connection with query-only mode while the old service was stopped, verified the stopped state and changed only the configured image. Successful run completed with exit code 0; no schema migration or restore.
- Exact new image running, healthy, restart count zero; non-root user 10001, read-only root, memory 256 MiB, pids 64, no ports; same Compose configuration except digest, existing token, data and backup mounts. Compared stopped-state and post-upgrade data in protected records: schema-5 integrity and foreign keys clean, 50 bosses, 457 cycles before and after; definitions, guild settings, canonical panel identity, historical cycles and audit retained. No reset, catalog edit or unrelated workload changes.
- Read-only live Discord API check, exit code 0: canonical bot-owned Components V2 message pinned, exactly one bot-owned pin, both upcoming/reference command aliases registered (26 guild commands total). Health confirms gateway, commands, panel and notifications ready, no dashboard/backup problem, direct search disabled. No live test defeat, reset, role/channel/permission change or messages sent by the operator.
- Player-facing release notes published in [English](doc/release-notes/2026-12-20.md) and [Japanese](doc/ja/release-notes/2026-12-20.md). Coordinated member/admin interactions and actual iPhone retention/readability/notification previews remain pending, as do separate approvals for direct search and any catalog delta. Full P08 commissioning and P09 user acceptance are not claimed.

## Independent P07 gate — Review 005 recheck, 2026-12-20

P07 applicable non-live gate PASSED on `512a2f3aa1d58c89a58914a4c9375449212a750b`. REV-014/015 independently Verified; 930 independent non-container tests plus two independent reproductions passed, lint/format/types passed, CI 50609206502 confirms 930 + 6 and exact digest. Independently completed guarded same-schema exact-image upgrade → rollback → re-upgrade on Hetzner with synthetic data, isolated networking/volumes, healthy at all four stages and preserved logical data, integrity, foreign keys and compatibility of new high occurrence IDs. Removed drill resources; production independently confirmed unchanged and healthy, no restarts. Residual randomized-ID collision and exceptional old-image-plus-restore case disclosed and accepted as nonblocking for normal upgrade/compatible rollback; separate authorization and retained-control safety required for exceptional restores. Human approved closing P07; P08 deployment authorization remains pending. See [Review 005 recheck](doc/review/005-p07-verification-1e3aaa8.md#independent-recheck-and-p07-gate--2026-12-20).

## Independent review outcome — Review 005, 2026-12-20

Candidate `1e3aaa897d27c7f7b7998d6ad238ba8ec2097051`: 910 independent non-container tests passed, 6 deselected; lint/format/mypy (47 source files) passed. Independently inspected CI 50531622899 confirms 910 + 6 and exact published digest. Two additional contract reproductions failed (REV-014/015, Open), demonstrating mutations after restoration despite original occurrence constraints. P07 NOT PASSED. Docker/Podman unavailable locally: independent deployed image → candidate → deployed image → candidate rehearsal on the same schema-5 database is outstanding. No production touched. See [Review 005](doc/review/005-p07-verification-1e3aaa8.md).

## Implementation outcome — corrections of Review 005, 2026-12-20

**Candidate:** `512a2f3aa1d58c89a58914a4c9375449212a750b`, image `ghcr.io/unnameddimka/noroshi@sha256:970650073f26511a33e6cb97a731dd79ff02d3680b3f941dadee2df65463b509` (linux/amd64 and linux/arm64, public), [CI run 50609206502](https://github.com/unnameddimka/noroshi/actions/runs/50609206502) passed. It replaces `1e3aaa8` for R16. Schema 5, dependencies, configuration and Discord permissions are unchanged. No contract conflict was found and no amendment is proposed. Author evidence only.

**Cause.** Both findings were reproduced on `1e3aaa8`. Occurrence IDs counted on from the highest one in the database, so a restored database issued the same IDs again.

**Correction, instead of the suggested database generation**

- Every new occurrence gets an ID with a 30-bit random part on top of the time, always above the highest ID so far (`new_occurrence_id` in `storage/repository.py`). An occurrence created after a restore therefore has an ID that no earlier button carries. This holds for any way of restoring, including a plain file copy, needs no marker that a backup could rewind, and covers every place that already compares the occurrence: rows, cards from the list and from the panel, dialogs and the check in the transaction.
- Cards and dialogs opened from the list also carry the appearance instant of their occurrence. The transaction compares it, so equal numbers with different instants are refused there as well, not only at the row.
- An occurrence that the backup already contains is the same occurrence and stays usable after the restore.
- Alerts due for the same instant are now ordered by boss instead of occurrence ID. The operations guide says what a restore means for open private messages.

**Evidence**

- 930 non-container tests pass locally, in CI and on the base image's SQLite 3.46.1 (459 contract, 471 unit and integration); lint, format and strict types clean. 20 tests are new. They follow both reproductions of Review 005 to the attempted report and compare the whole database before and after: REV-014 for the row and for all four actions of cards from the list and from the panel, REV-015 for all four actions and for dialogs that were already open, with unique numbers and with numbers forced to be equal.
- Tests that compared or expected counted IDs were adapted: the alias comparison numbers both runs alike, and the migration test expects a new high ID. No other expectation was relaxed. The previous test of a reused number became part of the REV-015 cases.
- Five deliberate faults (counted IDs, IDs that do not grow, no instant in the transaction, none at the row, none on the card) were each caught.
- Six container tests pass on the published digest; labels name the exact commit on both platforms; anonymous pull works.
- Real code of both releases on one database: `dca4829` refuses the new buttons without a change, goes on tracking and reporting on a database with the new IDs, and the candidate continues after it.
- Isolated container rehearsal, deployed digest → candidate → deployed digest → candidate on the same database without a restore: healthy each time, no migration, identical content, integrity and foreign keys clean, nothing left over.

**Known limit.** The deployed release still counts. If it is brought back together with a restored backup, runs on, and is updated again, it can issue a number again that a still open private message carries. An equal instant, boss ID and revisions would then be needed as well. The candidate alone cannot create this case.

**Outstanding:** the P07 recheck, authorized on 2026-12-20 (see above), with the independent exact-image rehearsal, for which the reviewer needs an environment with Docker; P08 and P09 as before.

## Implementation outcome — R16, 2026-12-19

**Candidate:** `1e3aaa897d27c7f7b7998d6ad238ba8ec2097051`, image `ghcr.io/unnameddimka/noroshi@sha256:ae19611c9bb0732db17017d04ced295f307ad375f1dda5f9628941b463094591` (linux/amd64 and linux/arm64, public), [CI run 50531622899](https://github.com/unnameddimka/noroshi/actions/runs/50531622899) passed. Schema 5, dependencies, configuration and Discord permissions are unchanged. Author evidence only; not independently verified.

**What changed**

- Every row of the private `/次のボス` / `/next` list, the separately shown later boss included, has a button of its own format (`n1:next:`, 94 characters at the largest values). It carries requester, boss, occurrence, its appearance instant and both revisions, with a 128-bit MAC that also covers purpose, format version and guild. The key is derived one-way from the bot token in memory; nothing is stored, configured or logged for it.
- A press first checks integrity, requester and access, then the current state: the shown occurrence, at the same instant, must be the current one or the basis of the current provisional one, and the boss not suspended. Catalog edits do not end a row. Reports, corrections, non-appearance, applied resets and a second advancement do; the row then shows the current state without buttons and says how to continue. A boss that a reset excludes or preserves keeps its row.
- The card opens as a new private message. All its actions, also after a typing error in a dialog, stay with the occurrence of the row (button format `n1:one:`); if the estimate has advanced, the card names the date and time it is about. Transaction checks, 120-second confirmations and idempotency are unchanged.
- A non-appearance report from a row whose estimate is still ahead is refused as too early. It is not redirected to the preceding occurrence, as it is on the panel, because the row was never about that one.
- Page buttons keep their 15 minutes. When one has expired, a separate private message says so and the list with its usable rows stays. Other lists, panel, picker and direct search are unchanged.
- A boss record with lower revisions than the row, possible only after restoring an older database, ends the row as well.
- User guides (both languages), built-in help and the operations guide describe the lifetime, removal of private messages by Discord, and the effect of a changed token.

**Evidence**

- 910 non-container tests pass locally and in CI, 94 of them new for A63; lint, format and strict types clean. The same 910 pass on the production base image's SQLite 3.46.1. Ten deliberate faults, one per rule above (instant, suspension, restored record, basis, early non-appearance, binding of card and dialog, requester, MAC, guild), were each caught by the new tests.
- Six container tests pass on the published digest; labels name the exact commit on both platforms; anonymous pull works.
- Real code of both releases on one database: the deployed release `dca4829` answers the new row and card buttons with its "panel not in use" message and changes nothing; after the next update the same buttons work again, also five hours later. Rows opened by the deployed release ask to reopen after the update, as after any restart.
- Isolated container rehearsal, deployed digest → candidate → deployed digest → candidate on the same database without a restore: healthy each time, no migration, identical database content, integrity and foreign keys clean. Synthetic data, no network, nothing left over.

**Not verified:** how long Discord keeps a private message on a real iPhone, and delivery of the buttons there. This needs the live check of P08/P09.

## Plan integration outcome — 019, 2026-12-19

Integrated in `doc/plan.md`, blob `0c880dec654382692ca9b42174282c033ff37ea9`, by the implementer after the developer's explicit instruction.

- **New package R16:** self-contained, integrity-protected row controls for `/次のボス` and `/next`; eligibility decided by the original occurrence and its appearance instant; all four actions of the fresh card bound to that occurrence; mutation rules, confirmations and all other lists unchanged; tests, guidance in both languages and one new candidate.
- **Engineering choices within the specification:** the key is derived from the existing bot token, so no new secret, setting or record is needed; the appearance instant is added to the control because a restored database can issue an occurrence number again. Six 64-bit numbers and a 128-bit MAC take at most 94 of 100 characters (calculated, not yet tested in Discord). No schema change is expected.
- **From reading the code, to be proven by tests:** reports, corrections and resets that change a boss replace its cycle; non-appearance keeps it and sets the suspended state; catalog edits keep it and raise the human revision. Eligibility therefore needs no additional history.
- **Baseline brought up to date:** deployed release `dca4829`, R11–R15 and P07 for it completed, the zero initial delays of OBS-009.1 applied; P07–P09, traceability (A14, A15, A36–A38, A58, A59, new A63) and risks reconciled.
- **Platform limit:** Discord's own FAQ says that private messages disappear after some time or when Discord restarts. The plan recommends an early observation on an iPhone with the deployed release; it changes nothing there and is not a gate.

Author self-review against amendment 019, D25, §§3.2, 3.4 and A63; not independent review. No blocker or new amendment identified.

## Specification integration outcome — 019, 2026-12-19

Integrated D25, §§3.2, 3.4, 9 and A63 after five discussion passes with the developer. Author self-review checked snapshot semantics, original occurrence eligibility, catalog-only edits, restart, requester isolation and unchanged mutation safeguards. Platform delivery, encoding capacity and actual iPhone behavior remain unverified; no independent review or implementation claimed. Developer authorized transition to Plan.

## P08 controlled deployment outcome — 2026-12-19

- Updated the existing single instance to reviewed source `dca4829b5709891e0a83cff1c60086ef4014a558`, immutable digest `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d`. Verified OCI identity, host capacity/time synchronization, existing protected configuration, same persistent data and backup mounts. Protected copies of previous configuration and source revision kept, previous image retained. English operator guide updated to candidate blob `4831fbbfd72c192602205bec82ea55fa75e0a8cf`, verified by blob hash; prior guide preserved; Japanese technical snapshot untouched.
- Took validated online and stopped-state schema-4 backups before upgrade; stopped old service before replacement, no concurrent live database access. Validated automatic pre-migration backup (schema 4) equal to stopped-state backup for guild settings, bosses, cycles, deliveries, audits, processed interactions, maintenance resets and cleanup records. Schema 5 integrity and foreign keys clean. Preserved 50 bosses, 236 cycles, 87 delivery records, 59 processed interactions and one maintenance reset, unchanged definition fields and stable guild settings; zero current cycle changes. All 50 ordinary appearance probabilities initially NULL. One additional audit record and one temporary cleanup record observed during canonical panel format replacement; cleanup subsequently completed. No catalog edit, reset, probability inference or data restore performed.
- Running container exact digest confirmed a second time via independent read-only health check; healthy, gateway/worker current, database, commands, notifications and dashboard configured; no dashboard/backup problem, restart count zero. User 10001:10001, read-only root, not privileged, no published ports, memory 256 MiB, pids 64, logs 10 MiB × 5, same reviewed CPU and capability/security constraints. The deployment script printed every successful check but the remote wrapper reported exit code 1 at completion; independently rechecked image, state, readiness, actual Discord panel, registered commands and cleanup through a subsequent command with exit code 0. No failed migration or recovery action indicated; deployment successful.
- Read-only live Discord API through the existing bot: current canonical generation incremented, bot-owned Components V2 message pinned with ten boss sections and per-row buttons; prior exact message returned Unknown Message (404/10008), pin list returned exactly one bot-owned pin (canonical, no further page); 26 registered guild command names including both language schedule/reference aliases. Pending cleanup count zero. No user data, credentials, channel IDs, messages or protected backup contents committed.
- **Outstanding P08:** coordinated member/admin flows and actual iPhone display/notification-preview tests (including row action controls, /next and /list pagination, maintenance/reset/registration and safe synthetic data); direct search remains disabled and enablement requires separately authorized Message Content and panel-only permission, no role or privilege change. OBS-009 zero-delay and action lifetime clarifications awaiting separate triage; separate concrete source-aware catalog delta (ordinary probability and confirmed initial delay) approval, no bulk write/reset. No other host workloads changed and paused audit automation not re-enabled. P08 commissioning not passed, P09 requires Irina's actual acceptance.

## P07 gate — 2026-12-19

See [Review 004](doc/review/004-p07-verification-ced493b.md#independent-p07-gate-and-a36a62-rehearsal--2026-12-19). Code recheck and CI succeeded, REV-012/013 independently Verified. Exact image independently pulled/executed on amd64; previous security/lock/build evidence retained and pinned patched runtime versions confirmed. Guarded isolated Compose rehearsal succeeded: schema 4 → 5, integrity/foreign keys and synthetic role retained, schema-4 backup verified and separately restored, old image refused newer schema, isolated restore → old healthy → new healthy → restart healthy, project volumes removed. Both format directions verified using simulated Discord and actual old/new code. Non-live gate passed. OBS-009 is a newly recorded nonblocking clarification awaiting separate triage, not a new accepted contract or catalog authorization. Developer authorized P08. 

## Independent recheck outcome — Review 004, 2026-12-19

REV-012 and REV-013 independently Verified on `dca4829`; see [Review 004](doc/review/004-p07-verification-ced493b.md#independent-recheck--2026-12-19). Exact candidate delta, 816 local non-container tests, three independent adapted reproductions and lint/types passed. CI logs confirm 816 + 6 and the immutable digest. No open code finding. The human developer authorized recording this result, isolated Hetzner verification and subsequent controlled deployment conditional on P07 passing. Host preflight succeeded; image pull requires operator tool confirmation. Independent image execution, A36 and cross-format rehearsal, and remaining candidate-specific checks/evidence mapping still pending. P07 is not yet passed; no production modification. 

## Implementation outcome — corrections of Review 004, 2026-12-19

**Candidate:** `dca4829b5709891e0a83cff1c60086ef4014a558`, image `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d` (linux/amd64 and linux/arm64, revision label equal to the commit, anonymous pull checked). CI [50478234972](https://github.com/unnameddimka/noroshi/actions/runs/50478234972) succeeded. It replaces `ced493b` for R11–R15. Later documentation-only commits also publish images; they are not the candidate. This is the implementer's own evidence, not independent verification.

| Finding | Implementer status | Correction |
|---|---|---|
| REV-012 | Fixed in `dca4829` | A panel copy recorded for deletion never becomes the panel again: it is not taken over, the database refuses to activate it, and the active panel is never recorded. Copies of failed commands follow the same rule |
| REV-013 | Fixed in `dca4829` | `/パネル` and `/panel` change nothing if Discord reports the new panel or its channel as missing, and tell the administrator to try again; an existing unpinned panel is still activated with a warning |

Evidence per finding is in the implementer response of [Review 004](doc/review/004-p07-verification-ced493b.md). 42 new cases in `tests/contract/test_panel_copies.py`; 816 tests locally, in CI and on SQLite 3.46.1; formatting, lint and types clean; six container tests on the published digest; isolated upgrade, refusal, restore and second upgrade with the published images; panel rehearsal in both directions with the code of `47efe6b`. No schema, dependency or configuration change; migration 5 and R11–R14 are untouched. `pyproject.toml` now keeps Ruff from formatting Markdown, which had made CI fail on the published review.

**Outstanding:** the P07 recheck, authorized on 2026-12-19 (see above), including the independent exact-image and A36 rehearsal, for which the reviewer needs an environment with Docker; P08 and P09 as before. No blocker or new amendment identified.

## Verification outcome — Review 004, 2026-12-19

P07 was authorized for `ced493b` by the human developer. ChatGPT independently reviewed the exact candidate against the governing contracts and reported [Review 004](doc/review/004-p07-verification-ced493b.md). The developer explicitly approved publication and return to Implementation. Both defects are correctable under the current contracts, with no new amendment required.

| Finding | Severity | Required correction |
|---|---|---|
| REV-012 | High | Do not reactivate or allow cleanup to delete the canonical panel; coordinate reuse/retirement with pending and in-flight cleanup, retries and restart (A21/A22/A42/A62). |
| REV-013 | Medium | In explicit /panel relocation, reject a definitely missing replacement instead of retiring the working old panel; retain activation with warning for existing unpinned replacements under 018 point 3 (A21/A22/A62). |

Both are Open and independently reproduced on actual candidate code with simulated Discord and temporary SQLite. REV-012 includes execution of the real cleanup worker; REV-013 is the inherited behavior already noted by the implementer under R15, now independently confirmed. Neither finding changes the accepted pin-refusal policy or the existing permission model.

Candidate blob identities checked, 774 non-container tests passed locally, four previous additional regression scenarios passed, Ruff format/check and mypy clean. CI [50467652261](https://github.com/unnameddimka/noroshi/actions/runs/50467652261) logs independently confirmed 774 non-container and six container tests plus publication of the selected digest. Both new independent reproductions failed. Docker/Compose unavailable locally: exact-image execution and independent A36 upgrade/refusal/restore/re-upgrade and bidirectional format-switch rehearsal, full candidate-specific image/security/operational checks and remaining acceptance mapping are outstanding at P07. No live changes made. P07 is not passed; P08/P09 remain gated.

## Implementation outcome — R15, 2026-12-19

**Candidate:** `ced493ba7a1f5a6abe53abc25d480d733b7ea052`, image `ghcr.io/unnameddimka/noroshi@sha256:e30c5eeb26e91150d10b68be298100860a9da32333cbcc5cb9b1223ab40da5fe` (linux/amd64 and linux/arm64, revision label equal to the commit, anonymous pull checked). CI [50467652261](https://github.com/unnameddimka/noroshi/actions/runs/50467652261) succeeded. It replaces candidate `2333536` for R11–R15 and is itself superseded by `dca4829` (above). Later documentation-only commits also publish images; they are not the candidate. This is the implementer's own evidence, not independent verification.

- **Change `2a0920e`:** `discord_adapter/dashboard.py` recognizes a refused pin only by Discord's error codes 50013 (permission) and 30003 (pin list full, 250), as in the current Discord documentation, which gives no HTTP status for them. 50001 (no access to the channel) is not counted as a refusal. After every other failure a working old panel stays canonical and is not scheduled for deletion. A replacement that no longer exists never becomes canonical during an automatic replacement or recreation. The classification used for deliveries and `/パネル` are unchanged. `doc/operations.md` describes each case. No schema, configuration or dependency change.
- **Test-only change `ced493b`:** one existing scheduler test allowed a fixed 0.1 s and failed once when two test containers ran in parallel; it now waits for the state it checks.
- **New cases in `tests/contract/test_panel_format.py`** (A22, A62): both refusals; outage, rate limit, lost answer, missing access, unknown permanent answer, a 403 without a known code; replacement deleted before the pin; recreated panel refused, failed or deleted; the replacement cases also across a restart; number of notices and later success. Nine of them, including the deleted replacement, failed on the code of `2333536`.
- **Repeated checks:** 774 tests locally, in CI and on SQLite 3.46.1; formatting, lint and types clean; six container tests on the published digest; isolated drill deployed image → candidate → refusal by the deployed image → restored pre-migration backup → candidate, data and integrity unchanged; panel rehearsal in both directions with the code of `47efe6b`. Nothing was left over.

**Known and unchanged in `ced493b`:** with `/パネル`, a new panel that somebody deletes before it is pinned is still recorded as active; the administrator is told that it is not pinned and the next refresh posts the panel again (018, point 3). Corrected as REV-013, see above.

**Outstanding:** P07 on this candidate; all live, mobile and target-host evidence (P08), including that the canonical panel is actually pinned; acceptance (P09).

## Plan integration outcome — 018, 2026-12-19

Integrated in `doc/plan.md`, blob `8f2d49ecbf4c4231b46197c335ba08c485824f61`. New package R15: tell an explicit pin refusal from every other failure, keep the working old panel after the others, test each case, update the operations guide, and publish one corrected candidate for R11–R15. R12 names the exception; P07 depends on R15 and reviews each pin failure; P08 keeps a degraded panel in use but passes only with the canonical panel pinned; A21, A22 and A62 traced accordingly. R11–R14 stay as the contract for the independent review and are not scheduled again. Author self-review against specification D24, §§3.2 and 7.1; not independent review. No blocker or new amendment identified.

## Specification integration outcome — 018, 2026-12-19

Integrated in `doc/spec.md`, blob `adbff4a18cb005e23ce19d89a3b556816b30c2af`: decision D24; §3.2 order of replacement and the outcome of each kind of pin failure; §7.1 commissioning needs a pinned canonical panel; expected results of A21, A22 and A62. No decision or criterion was removed; there are now 24 decisions and still 62 criteria. Author self-review compared all four points of 018 with every passage on panel, pin, degradation and commissioning; this is not independent review. `/パネル` keeps its behavior. No blocker or new amendment identified.

## Development Triage of OBS-008 after Implementation — 2026-12-19

- [018 — Panel replacement when Discord refuses the pin](doc/amend/018-panel-replacement-without-pin.md), accepted (OBS-008): if Discord explicitly refuses the pin of a replacement panel (permission missing or pin list full), the new panel becomes canonical unpinned and degraded; after any other pin failure a working old panel stays canonical; `/パネル` unchanged; P08 passes only with the canonical panel pinned. Earliest affected stage Specification; intent unchanged.
- Discrepancy found in candidate `2333536` during triage: every permanent pin error counts as a refusal. If the new panel is deleted between posting and pinning, the bot switches to the missing message and removes the old panel; the next refresh, about a minute later, posts a panel again. Timers are unaffected. Corrected in R15.

No Research authorized. R11–R14 and their evidence are retained; only the checks affected by the delta and the candidate-specific image evidence must be repeated.

## Implementation decisions — 2026-12-19

Answered by the human developer before the start of R11–R14; details the specification and plan leave open:

- **Pinned panel rows:** a button on every row and the limit of 40 components leave about ten rows. Up to two go to bosses awaiting a report, the others to the nearest upcoming ones; suspended and unresolved bosses get rows only if space is left, otherwise they are counted.
- **Private schedule and reference pages** work for 15 minutes after they were opened, then ask the player to reopen them. Pending confirmations keep 120 seconds; the pinned panel's own controls do not expire.
- **Refused pin permission:** the replacement panel is pinned before the switch as planned; if Discord refuses the pin, the new panel is activated nevertheless and marked degraded, with the existing notice to administrators. This narrows the plan's "pinned before the canonical generation switch" for that one failure and follows specification §3.2 (degraded dashboard, continue).

Implementer's reading, stated before the start without objection: input typed with a Japanese IME is folded to ASCII before the strict HHMM / HH:MM check, as existing input already is.

OBS-008 recorded the pin decision as a discrepancy with the contracts; it was triaged on 2026-12-19, see above.

## Implementation outcome — R11–R14, 2026-12-19

**Candidate, superseded by `ced493b` (R15 above):** `233353694d9f2a3b71370e6b603438438881f43d`, image `ghcr.io/unnameddimka/noroshi@sha256:d7523897ecd4d3ac32a3ee86c70606641dd4286caab439d97e9fe1b12f7a199d` (linux/amd64 and linux/arm64, revision label equal to the commit, anonymous pull checked). CI [50461675409](https://github.com/unnameddimka/noroshi/actions/runs/50461675409) succeeded. Later documentation-only commits also publish images; they are not the candidate. The following is the implementer's own evidence, not independent verification.

| Package | Result |
|---|---|
| R11 `6892616` | Migration `0005_appearance_probability.sql` (one nullable checked column, existing bosses unknown); `domain/probability.py` decides where the value applies (reported or assumed defeat only); `/登録`, `/編集` set and clear, audit, card |
| R12 `72b2816` | Panel, `/next` and `/list` as Components V2 layouts with an 操作 button per boss; full private schedule from the panel; `pages.py` keeps the state a private view was opened with for 15 minutes; format replacement in `dashboard.py` |
| R13 `ca7e0d8` | `HHMM` next to `HH:MM`, with and without a date; boss-first warning, legend and details below, role mention last |
| R14 `2333536` | User guide (both languages), `doc/operations.md`, Japanese help |

**Checks**

- 754 tests passed locally and in CI, and on the image's SQLite 3.46.1; formatting, lint and types clean. The fake Discord enforces 40 nested components, 4000 characters, the irreversible V2 flag and unique identifiers.
- Six container tests passed on the published digest.
- Isolated drill with both published images, synthetic data and no network: deployed release (schema 4) → candidate applied migration 5 and kept bosses, cycles, role, initial delays and cleanup records; integrity and foreign keys clean; the deployed release refused schema 5; its pre-migration backup restored schema 4 with the same data; the second update succeeded. Nothing was left over.
- Panel format in both directions with the actual code of `47efe6b` and of the candidate on one database and one fake Discord: update leaves one pinned layout; after the restore the deployed release posts and pins its own panel and refuses the layout's controls; the next update takes the layout over and leaves one panel. This is not a live check.

**Criteria**

| Criteria | Evidence |
|---|---|
| A56–A57 | `tests/integration/test_probability.py`, `test_reset_migration.py`, probability cases in `tests/contract/test_reset_and_list.py`, `test_views.py` |
| A05, A32, A51, A58–A59 | `tests/contract/test_views.py`, `test_commands.py` |
| A16, A60 | `tests/contract/test_gateway.py`, `tests/integration/test_outbox.py`, `test_warning_reuse.py`. Lock-screen preview on an iPhone is outstanding (P08) |
| A39, A61 | `tests/unit/test_timeinput.py`, `tests/contract/test_aliases.py`, `test_panel.py` |
| A21–A22, A62 | `tests/contract/test_panel.py`, `test_panel_format.py` (interruption at every step, restart, refused posting and pinning, leftovers, race with feedback and relocation), both drills. Live part outstanding (P08) |
| A01–A04, A06–A15, A17–A20, A23–A25, A27–A31, A33–A35, A37–A38, A40–A50, A52–A55 | Existing tests named after their criterion; all pass on the candidate |
| A36 | Drill above; the independent drill is part of P07 |
| A26 | Irina's acceptance (P09) |

**For the reviewer**

- Refused pinning follows the developer's decision of 2026-12-19, except that this superseded candidate counts any permanent HTTP error as a refusal, which is wider than Amendment 018 allows (corrected in R15). Such an answer activates the new panel unpinned and degraded; an ambiguous or passing failure leaves the old panel in charge and the next refresh continues with the message already posted. The same order, pin before switch, now also applies to `/パネル`. 
- The replaced message of the other format is deleted, not edited: its removal is recorded in the same transaction as the switch, so that an interruption cannot leave it behind, and the deployed release posts its own panel again after a rollback. A panel moved with `/パネル` still points to the new one, as before.
- 最終更新 on the panel is when its content last changed. Rows no longer contain a countdown, so an unchanged panel is not edited every minute.
- The panel has room for ten rows. Private pages do not survive a restart.
- Rolling back to the deployed release requires the pre-migration backup and loses what was recorded since the update.

**Outstanding at that time, besides R15:** P07; all live, mobile and target-host evidence (P08); acceptance (P09). Entering probability values is a separate, separately authorized catalog task.

## Documentation language policy — 2026-12-19 (effective immediately)

The human developer explicitly limited maintained Japanese translations to Intent, Observation and user-facing documentation to reduce token/maintenance cost. Adopted in AGENTS.md, with language-policy-only reconciliation of the English specification, plan and current process/register markers. User-facing Japanese behavior and English command aliases are unchanged. Technical operator guides, specification, plan, amendments, review, verification and process documents are English-only. Research Intent and Observation are included in the translation requirement; other Research documentation is English-only.

Existing now out-of-scope Japanese files are frozen historical copies as of the preceding plan commit `46cb0038975bb6eb1f09cddd0c71360633509c3f`. No routine loading or synchronization of those copies, no deletion/rewrite of frozen history; only English files govern current technical work. Historical evidence references below retain the previous revisions, as they were produced under the previous policy. This is an explicitly authorized process-rule change, **not** a product amendment or a lifecycle transition. Plan remains complete; Implementation still requires explicit authorization. No implementation or live action performed.

## Plan integration outcome — 2026-12-19

The human developer explicitly instructed writing the discussed plan after confirming no further Plan questions. Reconciled both living plans (`667b77e564eb623370b90a036acadfc47344fe37` EN, `765412d9dc54c520df7f03483c107689f5447665` JA) directly against the governing specification and current implementation baseline; old R06–R10 work is retained as historical completed evidence, not scheduled again. No frozen amendment record changed. See the [amendment register](doc/amend/STATE.md).

- R11: nullable checked ordinary game probability migration/admin set-clear, source applicability projection and preservation of schema-4 timers, delivery/audit/settings; no production data.
- R12: three mobile views/row controls and private pagination; retain direct search and action safety; V2 layout budget and recoverable legacy/V2 canonical panel replacement in both directions.
- R13: HHMM and HH:MM full/short parsing including full maintenance date; boss-first actual remaining-time warning, source-aware probability/uncertainty and unchanged eligibility/dedup/roles.
- R14: user guides (EN/JA) and technical operations guide (EN only under the subsequent language-policy decision), integrated regression, migration/rollback and panel-format rehearsal, one combined reviewed-ready candidate via existing CI/GHCR.
- P07: fresh independent delta/acceptance mapping A01–A62, exact candidate and applicable image/schema/format verification, retain unaffected evidence. P08: separately authorized upgrade and remaining live/target commissioning, actual iPhone preview/mobile row checks, safe synthetic reset, direct search opt-in/least privilege; P09 actual Irina acceptance. Separate source-aware probability delta proposal and approval, OBS-007.6 per-boss zero confirmation and OBS-007.1 clarification are retained; do not reapply 011 or guess values.
- Author self-review: inspected current module/test layout and relevant migration/projection/parser/outbox/dashboard seams; checked all accepted requirement scopes, package dependencies, same bilingual structure and all 62 acceptance IDs/phase mappings, old operational obligations and current authorization. No independent document review, implementation, tests, live verification or deployment performed during Plan. No new observation/amendment or known blocker requiring triage. The engineering decomposition and proposed checks are bounded planning choices, not changes to product intent/specification.

## Specification integration outcome — 2026-12-19

The developer instructed writing and pushing the discussed specification after confirming no further product questions. Integrated 012–017 directly in the English and Japanese governing specifications (specification blobs `66d693007d9b3544e93a06f45c42d19c5e8ade71` (EN), `2ddac6c0b94c046eaddac26cf53b03396c002003` (JA)). 016's two-hour /next and name-ordered /list replace the superseded parts of 012; the original amendment records remain frozen. See the [amendment register](doc/amend/STATE.md) for section/criterion traceability.

- Three compact views; dated JST schedule, nearest highlight, full name-ordered reference, direct per-row personal action entry points using supported Components V2 Section/Button; retain all-boss access, 25-suggestion explanation, existing search and safety. Account for V2 resource limits and format-incompatible dashboard upgrade/rollback.
- Optional integer ordinary appearance probability (including 0), NULL unknown, admin set/clear; display only applicable known probability on appearance rows/warnings. Initial/manual/first post-maintenance estimates do not establish ordinary applicability. Keep known catalog value distinctly labeled in reference/card; separate source-aware catalog proposal and approval. No probability effect on timer or warning logic.
- Strict HHMM and HH:MM in short/full input; maintenance still requires explicit full date; unchanged timestamp and confirmation rules.
- Boss-first mobile warning with actual remaining time, known applicable probability and compact uncertainty marker with legend, full JST/server and optional role in details; actual iPhone rendering/interaction and notification preview evidence required. A01–A55 retained with reconciled expected results where affected; A56–A62 added.
- Author self-review: checked all six accepted amendment scopes, superseded clauses, bilingual section/decision/acceptance identifiers (23 decisions, 62 criteria, 13 logical slash commands), input/permission and notification boundaries. No independent review, implementation tests or live verification performed for this specification; no new blocker or amendment identified. Carry forward OBS-007.1 and OBS-007.6 clarifications, source-aware probability catalog review, prior P08/P09 obligations, and applicable fresh verification for the eventual candidate. No live data/configuration/deployment change performed.

## Development Triage of OBS-007 during Specification — 2026-12-19

The developer accepted three new Specification-level amendments. Intent is unchanged. At triage, directed reconciliation of all pending 012–017 in the same Specification pass (now complete); no intermediate implementation of the superseded provisions.

- [015 — Compact numeric time input](doc/amend/015-compact-time-input.md), accepted (007.3): accept four-digit HHMM in addition to HH:MM for applicable manual times, retain strict validation, JST interpretation, existing mutation/confirmation semantics and explicit full maintenance date. Earliest affected stage Specification.
- [016 — Schedule and reference views](doc/amend/016-schedule-and-reference-views.md), accepted (007.4–5): pinned panel stays chronological with row actions; /next shows the next two hours; /list becomes a full alphabetical/name-ordered reference with ordinary respawn intervals and access to estimates/status/actions. Partially supersedes 012's nearest-only /next, chronological /list, exclusion of a two-hour view and interval-display restriction for the new reference list; the frozen 012 remains unchanged and its unaffected requirements apply. No configurable horizon or additional /boss command. Preserve name refinement and all-boss access under the native 25-option autocomplete constraint. Earliest affected stage Specification.
- [017 — Compact mobile warnings](doc/amend/017-compact-mobile-notifications.md), accepted (007.7): boss name, actual remaining time, applicable known game probability and clear compact uncertainty when relevant in the first line; remove generic introduction. Preserve precise JST information, existing delivery and scheduling semantics, optional authorized role mention and verify actual mobile preview readability. Refines 012's notification label provision. Earliest affected stage Specification.
- OBS-007.1: keep persistent current entry points under 014; do not remove expiry, authorization, occurrence or revision safeguards for pending mutations. Clarify which buttons Irina meant or reproduce a concrete malfunction if reported. No separate amendment now.
- OBS-007.2: explanation of administrator-only boss registration; no change.
- OBS-007.4: native 25-suggestion limit is consistent with the existing contract; improve full-list access and name refinement under 016/014, not a defect or promise of 50 native suggestions.
- OBS-007.6: possible catalog correction under the existing zero-versus-unknown model. Ask Irina to confirm that each of the 25 currently unknown initial delays is really zero (identify exceptions). The count alone is not evidence; no assumed zero, global reset, algorithm change or live/catalog write is authorized. If confirmed, prepare an explicit authorized targeted data correction using existing validated operations and preserve ordinary intervals and valid timers. Carry this clarification forward independently of specification reconciliation.

No new Research authorized. The earlier 013 intent integration stands. The subsequent explicitly authorized specification integration is recorded above; the deployed baseline and uncompleted P08/P09 evidence obligations remain unchanged.

## Development Triage during P08 — 2026-12-18

- [OBS-005](doc/obs/005-purple-reporting-feasibility.md): concluded without an amendment. No safe, practical, permitted PURPLE integration has been demonstrated, and Irina does not accept account risk. Retain the Discord workflow, defer unofficial integration and any separate reporting platform. Negative feasibility evidence is a valid research result, not proof of impossibility. No new Research authorized.
- [012 — Compact mobile overview](doc/amend/012-compact-mobile-overview.md), accepted (OBS-006.1–2): compact rows with name and time primary, JST and calendar-date grouping, concise unambiguous probable marker/legend, detailed parameters in individual view, retain status distinctions and pagination. At that triage: keep nearest-only /next and use /list for planning; no separate horizon command (these portions were later superseded by 016; see the 2026-12-19 decision above). Refines 009. Earliest affected stage Specification.
- [013 — Game respawn probability](doc/amend/013-game-respawn-probability.md), accepted (OBS-006.3): allow players to see known game-defined appearance probability as optional catalog information, distinct from timer uncertainty; unknowns omitted from compact display, no guessed values. Informational only: no statistical calculation or effect on timer/notification/non-appearance logic. Source-aware data review and separately approved catalog application later; use the previously identified official source where applicable. Earliest affected stage Intent.
- [014 — Inline boss actions](doc/amend/014-inline-boss-actions.md), accepted (OBS-006.4): direct boss-bound action access from a list row for defeat and non-appearance; per-row menu preferred if supported, row button opening the existing personal view acceptable. Preserve safety, permissions and personal/shared isolation; assess platform constraints, pagination and mobile rendering in Specification. Earliest affected stage Specification.

No further Research cycles accepted. The highest affected level was Intent because of 013; that return stage is now complete. See the [amendment register](doc/amend/STATE.md). Preserve prior completed work and evidence rather than repeating unaffected stages.

## Intent integration outcome — 2026-12-18

The developer explicitly authorized the discussed 013 integration and transition to Specification. Integrated the new player planning need directly in §§1, 3, 4.1, 6 and 7 of both intent versions: sourced optional game-defined appearance probability, distinct from timer uncertainty; unknown values omitted from the compact overview and never guessed; administrator maintenance; informational only, with no change to scheduling, warnings, provisional progression or non-appearance handling. Automatic acquisition and numerical probability calculation/prediction remain out of scope. The representation and applicability of ordinary versus initial post-maintenance probabilities, compact presentation, and row actions were deferred to Specification and are now resolved as recorded above. Author self-review checked all accepted points and bilingual semantic/section parity; independent document review is not claimed. No new amendment or blocker at Intent. At that Intent integration the specification, running service and catalog had not changed.

## Current operational and commissioning boundary

The P08 upgrade and 011 catalog application are complete and independently evidenced for the deployed baseline, not a formal P08 gate pass. Direct search remains disabled: Message Content Intent and panel-only Manage Messages are not enabled. Coordinated target-guild player flows including live search/cleanup, safe synthetic reset and other required smoke checks are pending. A26 requires Irina's actual confirmation. The existing daily audit automation remains paused. These outstanding items must remain discoverable and be reconciled in the subsequent plan and verification/commissioning; no destructive test of genuine timers or extra staging instance. The triage does not authorize any additional live operation or invalidate already completed non-live checks for the unchanged deployed release. Future candidate changes require applicable fresh verification.

The evidence below records earlier authorized work in chronological-reverse sections. It does not expand the active Specification write scope.

## Final independent recheck and P07 gate — 2026-12-18

See [Review 002](doc/review/002-candidate-1c6ff93.md) and [Review 003](doc/review/003-p07-verification-47efe6b.md). Independently executed 662 non-container tests plus four new deterministic scenarios; lint/types passed. CI logs confirm 662 + 6, published digest. Actual amd64 candidate pulled and executed without network; confirmed fixed package versions and current Debian tracker comparison (no outstanding available fixes; open findings retained). Independent isolated upgrade/restore/refusal/re-upgrade with exact old and new images and Compose guide completed, isolated resources removed. All 55 criteria mapped with live/target scope and A26 pending. The developer authorized P08; the separately approved concrete catalog delta and controlled commissioning are still required.

## P08 deployment and catalog outcome — 2026-12-18

- Human developer explicitly approved the concrete 011 delta before the deployment window: use the official historical table as baseline, with the more recent locally confirmed initial-delay evidence, no roster replacement, no reset, leave missing values unknown, revise from subsequent local reports. Protected detailed field-level comparison, authorization and operator evidence retained on the host; no production catalog values, IDs or secrets in Git.
- Existing one instance upgraded on Hetzner, source `47efe6bb0c44e93de39e62f495a589a3ff87fd47`, immutable image `ghcr.io/unnameddimka/noroshi@sha256:cec8d0f532f2378c7bbf0d1cee73c6e1da641d09ce6a55d2d6b858943dc89f67`; exact prior image recorded in Review 003. Prior configuration preserved; new Compose and bilingual operations guides installed. Existing volume, guild, resource/log limits and secret paths retained. Validated manual schema-2 backup and application-generated pre-migration backup, migration 3/4 successful, database integrity and foreign-key checks passed, 50 timers restored with zero automatic advancements.
- 011 applied after migration using a separate verified schema-4 backup, stopped bot, network-isolated one-off operator process with application database lock, and the same validated `Tracker.edit` used for admin edits (no direct SQL writes; non-Discord audit actor sentinel 0 and negative unique operator interaction IDs). 15 ordinary intervals and 25 initial delays on 31 definitions updated; other definitions and fields, cycle IDs/history, delivery records, maintenance reset records, feedback cleanup, guild settings and existing audit/processed records unchanged. All intended field values and 25 unknown initial delays verified, 31 audit entries and idempotency records verified, integrity and foreign keys clean. Service restarted and healthy, no reset or restoration of real data.
- Checked actual guild read-only: 26 registered guild commands, bot-owned pinned dashboard present, panel view/send/history and notification view/send available; role optional and unconfigured. Health report: gateway/worker current, database OK, notifications/dashboard configured, command registration true, no backup/dashboard problem; restart count zero. UID/GID 10001, read-only root, no public ports, no privileged mode, 256 MiB/0.5 CPU/64 PIDs, 10 MiB x 5 logs, token 0400 owned by runtime user and backup directory 0700. Other running services unaffected. Updated daily read-only infrastructure audit prompt to include Noroshi health, resources/logs and backup age/integrity; existing automation is paused and was not re-enabled.
- **Outstanding commissioning:** direct search disabled because Discord application Message Content Intent is off and the bot lacks Manage Messages in the panel. It has neither guild-wide Manage Messages nor Administrator; preserve that least privilege. Owner must enable intent and panel-only override, then enable switch and conduct coordinated live search/cleanup smoke. Other plan §5 live scenarios (including safe synthetic reset, both command paths and player flows) still require coordination; do not use genuine timers for destructive test reset. A26 and formal handover pending Irina's actual confirmation. Do not mark P08 gate passed; no new observation/amendment required for this setup prerequisite. OBS-005 was pending human triage at that time; see the subsequent Development Triage decision above.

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

The two open defects are in the existing accepted product contract, with no new amendment or product decision. The developer approved publication of this recheck and return to Implementation for these two findings. Full independent locked regression, image pull/execution, independent A36 image/Compose drill, all 55 criteria evidence mapping and remaining P07 security/operational review are not complete. Preserve prior evidence and separate P08 and P09 obligations; OBS-005 was pending Development Triage at that time; see the subsequent decision above. Amendment 011 remains a separately authorized P08 operator work item, not an implementation correction. No live data, credentials, permissions, infrastructure or deployment changes performed.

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

OBS-005 was pending Development Triage at that time, not a change to the accepted scope; see the subsequent decision above. Amendment 011 remains a separately authorized P08 operator work item, not an implementation correction. No live guild/data/host changes or deployment performed.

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
- **Observations:** [OBS-005](doc/obs/005-purple-reporting-feasibility.md) was transferred to main at `db128f4` during this stage (PURPLE reporting research; negative feasibility finding). It states that it does not block current implementation or verification and awaited Development Triage by the human at that time; it did not affect R07–R10. See the subsequent triage decision above. No new observation or amendment arose from the implementation.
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

## Earlier baseline reconciliation before the P08 upgrade (historical)

The following records the status before the completed P07 recheck and controlled P08 upgrade described above; it is not the current gate status.

OBS-002 and OBS-003 report that Irina has used the bot on the intended server and provided initial feedback. This contradicts the old process marker's pre-deployment status. The human has authorized returning to Intent on that feedback, not retroactively declaring the prior gates satisfied. The currently running image/source identity, actual completed commissioning checks and user acceptance verdict are not established by this triage. Treat the live bot as reported operational, not independently verified or formally accepted.

The last recorded pre-triage marker is available at [61bac95](https://github.com/unnameddimka/noroshi/blob/61bac95508afa922b94cfecde0c57e58deb8eed8/STATE.md). Preserve its evidence, including prior independent review of REV-001–005 and the A46 delta, the automated checks, exact prior candidate/image references, and the R06 guide and c4b8ac3 security/isolation corrections. Those historical results are not fresh verification of the deployed candidate or future changes.

Outstanding before a later release/handover, reconcile rather than silently waive:

- P07: exact candidate source and published image identity; CI for the selected candidate, independent inspection of the base-image security refresh and remaining residual findings, rehearsal isolation guide delta, complete non-live mapping of applicable acceptance criteria and other outstanding dependency/image/security checks.
- P08: actual deployment evidence and image identity; target-guild live smoke and applicable permissions/UI/timer/notification checks; target-host operational verification, safe independent backup/restore and A36 upgrade/rollback evidence, with live data protected. Preserve the existing single-instance commissioning approach unless amended.
- P09: Irina's actual acceptance, not inferred from initial use or feedback.

These unresolved checks do not block the completed intent, specification and plan integration. Reassess the outstanding baseline evidence and carry applicable checks into the new downstream plan and verification before future release. No current service change or new deployment authorized by this record.

# Noroshi (ノロシ) — Implementation and delivery plan

**Status:** Current implementation and delivery plan. Implementation scope and lifecycle gates are governed by STATE.md; production deployment requires separate authorization.

**Authority:** [Product intent](intent.md), [product and technical specification](spec.md), and repository-wide `AGENTS.md`. This plan describes how to deliver the current design, not new product requirements. It is self-contained with the active documentation and does not depend on historical amendment records.

## 1. Goal and delivery strategy

Deliver a working Japanese-language Discord bot for Irina's Lineage2M group that runs continuously on Hetzner, reduces manual timer maintenance, continues useful tracking when defeats go unreported, and allows players to recover timers without developer intervention.

Implement a new Python application rather than porting the reference bot. Use a single SQLite database and one long-running application container. Keep game/server data, credentials and persistent state outside the image. Develop and verify independently of the production Discord guild and existing Hetzner workloads.

The implementation follows stages P01–P09. Each stage has a defined result, verification and exit gate. Use small reviewable commits and keep tests with the behavior they verify. A stage is complete only when its required evidence is available, not when files merely exist. Once implementation is authorized, routine engineering choices within this plan may be made autonomously; do not solicit approval for each low-level task. Escalate conflicting requirements, substantial scope changes, unsafe operations and decisions that require human access or consent. Do not silently change intent or specification to accommodate code.

## 2. Proposed repository and implementation conventions

The following layout is an engineering choice for implementation; module names may be refined without changing the architecture or interfaces in the specification.

```text
AGENTS.md
doc/
  intent.md
  spec.md
  plan.md
  operations.md              # created during P06
  ja/                        # mirrored Japanese documentation
src/noroshi/
  domain/
  application/
  storage/
  discord_adapter/
  workers/
  runtime/
  __main__.py
tests/
  unit/
  integration/
  contract/
  container/
migrations/
pyproject.toml
Dockerfile
compose.yaml
.dockerignore
.gitignore
.env.example
.github/workflows/
  ci.yml
```

Historical amendment directories may exist but are not needed by any build, test, deployment or runtime path. Every new or changed project document under doc/ must have its Japanese counterpart in the same commit.

- Use Python 3.12 or newer supported baseline and compatible discord.py 2.x; resolve and pin exact runtime and test dependency versions during P01. Use a standard Python packaging/locking approach and document repeatable install commands. Prefer pytest for tests, with async test support as required, and Ruff for lint/format checks. Select compatible versions and verify them rather than assuming current versions.
- Domain code is pure and free of Discord, SQLite, network and wall-clock dependencies. Application services own permissions, revision checks, idempotency and transaction boundaries. Use a dedicated serialized SQLite worker or async storage adapter to avoid blocking the event loop; do not await Discord network requests inside database transactions.
- Inject the clock and Discord delivery adapter. Use isolated temporary databases and synthetic guild, channel, role and boss identifiers for tests. Keep all Japanese player-facing text in a consistent presentation layer; preserve exact specification command names and the literal probable label.
- Use explicit types, checked time calculations, parameterized SQL, structured redacted logs and clear failure paths. Do not introduce a web service, AI runtime, game API, additional database server or a second continuously running container.
- Prefer a single production instance and one active process per database. Keep tests, build and deployment usable without the history archive. No actual token, host address, SSH material, guild data or production database content may enter the public repository, CI logs or images.

## 3. Stages and deliverables

### P01 — Foundation and local development

**Depends on:** approval to implement this plan.

- Initialize package, entry point, dependency lock/pins, development and test configuration, generic configuration loader, secret-file reader, logging and clock/adapter contracts.
- Set required configuration validation (guild ID, game-server label, DB path, token source); preserve defaults of 30-second assumed-defeat delay, five-minute notice, five-second scheduler tick and 60-second dashboard refresh. Keep actual deployment values outside Git.
- Establish reproducible local test and lint commands, a minimal fake Discord adapter and a temporary SQLite fixture. Start the basic GitHub Actions check workflow from section 4 without enabling publication until the image is ready.
- Add ignore rules for local settings, credentials, data, caches and build outputs. Verify startup error messages do not reveal secrets.

**Gate:** clean checkout can install pinned dependencies and run the test/check commands without Discord credentials; invalid configuration fails safely. No production resources are touched.

### P02 — Domain and time model

**Depends on:** P01.

- Implement stable boss/cycle identities, normalized unique names (NFKC and casefold), respawn interval parsing and validation, JST input/output and UTC integer-second storage contracts.
- Implement a pure parser for YYYY-MM-DD HH:MM and 24-hour HH:MM, taking an explicit input-received instant and operation type. Resolve short defeat input to the latest nonfuture matching JST minute; short appearance input to the earliest strictly future matching minute, including exact equality. Return the full resolved instant with zero seconds for manual input; retain full-form past appearances, reject future defeats and invalid values, and never resolve again at confirmation or retry.
- Implement confirmation-time comparisons per spec §3.4: manual defeat input compares JST calendar minutes, including the late-report exception and last actual defeat; now-reports use seconds. Preserve second precision in future-time validation, storage and all scheduling arithmetic.
- Implement all state transitions in spec §§2–2.2: reported defeat K + R; provisional advancement T + D + R; independent probable flag; per-boss delay override and snapshotted deadline; manual correction, explicit non-appearance suspension including late reports, deletion and edit semantics.
- Implement checked bounded catch-up with the first cycle's snapshotted D0 and current subsequent D and R. Return resulting cycle, last assumed occurrence reference and count without allocating a row per skipped occurrence. Keep assumptions and reported facts separate.
- Implement due-window calculation, countdown and nearest/list ordering contracts; handle exact deadlines and past manual inputs. Test the arithmetic against a simple repeated-transition oracle over bounded ranges, plus large-gap and overflow cases.

**Gate:** deterministic fake-clock unit tests pass for normal, overdue, suspended, backdated, equality-boundary and repeated reconciliation cases, both time formats, midnight/date rollover, exact-minute boundaries and manual-vs-now comparison precision. No dependency on Discord or real time.

### P03 — Persistence and application use cases

**Depends on:** P02.

- Implement versioned migrations and the specification's logical schema for guild settings, bosses, cycles, delivery, audit and processed interactions. Enable foreign keys, WAL, busy timeout and durable synchronization. Use stable IDs, lossless Discord ID storage, UTC epoch seconds, soft deletion and bounded history retention.
- Implement transactional repository and application use cases for list/read, registration, edits, defeat, manual correction, non-appearance, settings and automatic progression. Use revision compare-and-set, durable interaction idempotency, confirmation binding to user/guild/boss/original occurrence/expected revision/human-mutation evidence/resolved payload, single use and 120-second expiry. Recheck permissions at execution.
- Persist a human-mutation marker or equivalent durable evidence alongside the ordinary revision; automatic-only advancement must be distinguishable from any committed human mutation of the affected boss, including same-player/admin changes. Preserve ordinary administrative revision and dashboard-generation checks. Do not rely on replaying audit history.
- Implement the spec §3.4 exception as an atomic application operation: read current state, verify original occurrence is current or latest automatically advanced occurrence retained as the basis of the provisional chain and no intervening human mutation occurred, then compare-and-set using the current revision. Reject deletion, lost occurrence reference, or advancement beyond the bound occurrence. Preserve the target and frozen timestamp, recheck all confirmation conditions, request new confirmation if a condition is unconfirmed or meaning materially changed, and never silently extend existing confirmation expiry. If another mutation wins, re-evaluate or reject; do not blindly overwrite.
- Persist cycle advancement, supersession, cancellation of pending delivery, audit and interaction outcomes atomically. Keep the latest assumed occurrence, actual-defeat reference and bounded eligibility metadata available even after retention pruning; compact catch-up must not make older skipped occurrences eligible. Implement bounded automatic maintenance without deleting current state or current-cycle deduplication.
- Implement pending/sent/expired/superseded delivery state and test the database transition contract. Keep network I/O out of transactions. Verify that database failure rolls back the full mutation.

**Gate:** integration tests with real temporary SQLite databases prove clean migrations, restart persistence, rollback, idempotency, valid automatic-only same-occurrence revalidation and invalidated-action rejection, unchanged expiry, new confirmation when needed, competing user/worker writes, retention safety and independent per-boss state. No live Discord access needed.

### P04 — Discord interaction and Japanese presentation

**Depends on:** P03.

- Implement guild-only Gateway slash commands: /次のボス, /一覧, /討伐, /時刻修正, /未出現, /登録, /編集, /削除, /通知先, /通知ロール, /パネル, /ヘルプ. Use the exact parameters, permissions and semantics of spec §3.
- Use stable-ID autocomplete with exact/prefix/substring ranking, 25-choice bounds and explicit selection for ambiguity. Implement current-time default for defeat reports and both manual JST formats for defeat, correction and registration. Capture receipt time once, freeze the resolved full timestamp in the action payload, apply the specified minute/second comparisons and late-report exception without bypassing other confirmation rules.
- Implement Japanese presentation, help and validation errors, explicit 推定（討伐未確認） everywhere a probable time is shown, and clear suspended/waiting states. Explain both time formats and their date interpretation; show the resolved full JST date/time in confirmation when required and successful feedback. Use private ephemeral confirmation and selection, public concise success feedback after commit, safe Markdown escaping and restricted mentions.
- Implement persistent pinned dashboard, per-user selection/modal interactions, generation-based stale control rejection, bounded summaries and pagination/refined search. Carry original occurrence, revision and human-mutation evidence through the interaction flow; allow automatic-only advancement under the application contract without forcing reselection or silently retargeting. Refresh invalidated operations with clear retry guidance; present updated confirmation when required. Reconcile or recreate the stored primary message, relocate safely and retain slash-command fallback when dashboard permissions fail.
- Register commands on controlled initialization and persistent views on startup, not on every reconnect. Validate guild, channel, role, access and admin Manage Guild permissions server-side for every interaction path, including autocomplete and components. Never request Message Content Intent or Administrator just for convenience.

**Gate:** fake Discord adapter/contract tests verify every command and action, Japanese output, authorization, duplicate/expired/invalidated confirmations, same-occurrence automatic advancement during selection/modal/confirmation, date resolution and display across midnight, minute-vs-second confirmation behavior, large lists, message limits and dashboard repair. A live test guild is reserved for P07/P08 and requires authorization.

### P05 — Workers, scheduling and resilience

**Depends on:** P03 and P04 contracts.

- Implement a five-second scheduler using an injectable clock. Reconcile due provisional transitions before selecting alerts or publishing the authoritative dashboard. Use stable cycle IDs, compact catch-up audit records and per-boss isolation. Advance through the shared transactional application contract without changing the human-mutation marker for automatic-only transitions; retain the latest occurrence evidence and do not keep older skipped occurrences eligible.
- Implement notification window [T - 300 seconds, T), Japanese copy and actual remaining time for late alerts. Initiate eligible sends within 15 seconds of window opening in healthy conditions; network delivery is not guaranteed. Verify current cycle, channel, role and expiry immediately before sending.
- Persist pending delivery before sending and mark sent/message ID after success. Bound concurrency and backoff; honor rate limits; do not replay expired or superseded alerts. Document the rare duplicate risk when a crash occurs between network send and durable success record. Do not hold database transactions across network calls.
- Coalesce dashboard refreshes after mutations and state transitions, plus the 60-second periodic refresh. Avoid unchanged edits; isolate missing permissions and deleted messages. Implement startup reconciliation, reconnect-safe single worker lifecycle, health heartbeat and graceful shutdown.
- Wire runtime configuration, storage, adapters and workers into a single asyncio application. Fatal unrecoverable failures exit nonzero; transient Discord outages remain retryable. Add bounded retention and backup scheduling hooks for P06.

**Gate:** fake-clock and fault-injection tests cover restart windows, outages, delayed sends, concurrent bosses, notification cancellation, provisional catch-up, eligible pending operations racing automatic advancement, rejection after further advancement or human mutation, missing configuration, reconnect and shutdown. Healthy timing meets spec; no real messages sent by automated tests.

### P06 — Container, operations and release pipeline

**Depends on:** P05; CI checks may have been introduced in P01.

- Build a reproducible Docker image using a pinned compatible Python base and locked dependencies. Run under a dedicated non-root UID/GID; use an exec-form entry point, graceful SIGTERM handling, no-new-privileges, drop unnecessary capabilities, no privileged mode, no host network and no Docker socket. Prefer read-only root filesystem with explicit writable mounts/temp paths.
- Provide Compose for a single long-running container, isolated persistent SQLite/WAL/SHM and runtime-state storage, separate backup storage and a read-only host-provided token file. No published ports. Use restart policy unless-stopped, bounded stop grace period, CPU/memory and log limits; concrete values and host UID/GID/mount ownership must be validated against Hetzner before deployment. Do not install Noroshi-specific Python or systemd application service on the host.
- Implement local health status and container healthcheck without a listener. Distinguish unhealthy diagnostics from process exit/restart; test stale heartbeat and unrecoverable failures. Protect logs and do not expose secrets.
- Implement SQLite online backup, integrity checks, at least seven daily backups by default, safe retention and restore to a separate path. Schedule daily backup within the existing application/runtime or use an authorized operator maintenance invocation of the same image. Never raw-copy an active WAL database. Make upgrade/restore commands explicit; never delete persistent volumes.
- Create bilingual doc/operations.md with installation, configuration, commands for local tests, deployment and rollback, backup/restore, health/log inspection, Discord permission/setup guidance, common failures and daily audit integration instructions. Keep real paths and secret values out of the public documents.
- Complete CI image build and GHCR publication flow as specified in section 4. Exercise container and Compose configuration in a disposable local or CI environment before publishing deployable images.

**Gate:** tests and lint pass; image runs non-root; configuration and image inspection show no exposed ports, secrets, excessive privileges or unrelated mounts; container recreation preserves test data; restore test passes; an identifiable image can be published by the main workflow. Production host is unchanged.

### P07 — Verification and independent review

**Depends on:** P01–P06.

- Run all automated suites and the acceptance traceability matrix (section 5), covering all 40 specification acceptance cases with appropriate automated, live, operational or user evidence at their designated stages. Record pass/fail, command, commit/image identity and evidence; distinguish simulated results from live tests and pending acceptance.
- Conduct independent review using a reviewer that did not author the implementation. Review intent/spec/plan consistency, timing formula and state transitions, SQL transactions, authorization, Japanese UX and translations, Discord delivery/retry limitations, container hardening, secrets, upgrades and recovery. Specifically inspect same-occurrence binding and human-mutation evidence, transactional revalidation, expiry and confirmation safety, short-time resolution and minute/second comparison boundaries. Verify independence from the history archive.
- Review workflow security and build reproducibility; check dependency and base-image compatibility/security against current sources at implementation time. Inspect release image and Compose. Resolve blocking findings and rerun affected tests; document unresolved nonblocking findings for explicit release consideration.
- In an authorized separate test guild, perform live smoke tests against the candidate image using a test application/token and isolated test data. Verify actual slash registration, UI labels, permissions, pin/refresh, notification/role behavior and recovery, including both time formats and a pending player interaction spanning eligible automatic advancement. If access is not available, mark live cases pending; do not claim readiness for production acceptance.

**Gate:** no unresolved blocking findings, deterministic tests pass, independent review evidence exists, live smoke test passes or is explicitly recorded as a blocker to production deployment. Report remaining inputs and obtain separate production deployment authorization.

### P08 — Manual deployment to Hetzner

**Depends on:** P07 gate, live smoke test and explicit production authorization.

- First inspect the target host read-only: architecture, Docker/Compose availability, free disk/memory, current services, time sync, available UID/GID, isolated paths and existing audit/backup conventions. Select concrete resource limits and confirm no conflict with other workloads. If missing prerequisites require host changes, obtain authorization before making them.
- Obtain the authorized Discord application/token, guild ID, game-server label, channel/role choices and operator access through secure means. Prefer Irina owning the application as proposed in intent; do not assume ownership or actual permissions. Use bot and applications.commands scopes with only required permissions. Separate test and production tokens and data.
- Pull the exact reviewed GHCR image by digest. Record image digest, source Git commit, Compose/config revision and previous image if any. Create isolated persistent directories and protected read-only secret file with correct ownership. Validate Compose without printing secret contents.
- For an upgrade, take and validate a pre-migration backup, stop old instance, then start replacement with the same data. For initial deployment, create new isolated state. Run manual Compose deployment; check container health, logs, database and Discord connectivity. Do not start a parallel production instance against the same DB.
- Configure notification channel, optional role and pinned dashboard using admin commands; enter actual boss definitions only from authorized user input. Validate the worker with a coordinated live scenario, not fabricated production data. Integrate the existing daily infrastructure audit with read-only checks of Noroshi container health, disk/resources, logs and backup age; do not alter unrelated services.
- On failure, stop candidate safely, use previous compatible image/config and preserved data or explicitly authorized documented restore. Never silently rewind data. For first-install failure, leave isolated data intact and report the blocker.

**Gate:** authorized target deployment is healthy, all required integration/operational acceptance evidence is recorded, rollback/restore path is verified, no unintended public listener or unrelated host change. Hand over for user acceptance.

### P09 — User acceptance and handover

**Depends on:** P08.

- Provide Irina with Japanese onboarding and help in the active operations document or bot help: installation, common actions, probable times, non-appearance, manual recovery, both time input formats and their date interpretation, role options and per-boss delay settings.
- Let the group exercise real usage. Confirm actual feedback rather than interpreting successful technical smoke tests as user acceptance.
- Record A26 as passed only after Irina confirms the working product meets her needs. Record remaining defects and proposed changes separately; follow the repository's staged change process and keep the live documents consistent.
- Hand over operator procedures, image/version identity, backup/restore evidence and known limitations. Routine timer management stays with players and guild administrators.

**Gate:** Irina confirms acceptance; technical and operational evidence is available, outstanding issues are explicit and ownership is clear.

## 4. CI, image publication and manual deployment

The developer agreed to GitHub Actions for checks/build/publication and GHCR for image storage; production deployment remains operator-initiated. This is a delivery decision within the specification's delegated planning scope.

### 4.1 Workflow contract

- On pull requests and pushes, run lint/format checks and unit/integration/contract tests without production secrets. Use a GitHub-hosted runner and pinned compatible actions (prefer immutable commit SHAs); do not use pull_request_target to execute untrusted code with elevated credentials. Build the image and run non-network container checks after tests once P06 is implemented.
- Publish only on successful pushes to main after all required checks and image verification pass. Use the repository's GITHUB_TOKEN with contents: read and packages: write only in the publishing job; other jobs have read-only access. No Hetzner credentials or production Discord token in GitHub Actions.
- Publish under ghcr.io/unnameddimka/noroshi, subject to package permissions and visibility verification during implementation. Tag with the full Git commit SHA (for example sha-<full-commit-sha>), record the immutable image digest and OCI source/revision labels. Deploy by digest, not a mutable latest tag. Keep the previous deployed image available for rollback. Do not treat successful publication as production approval.
- Build the architecture supported by the actual Hetzner host; check architecture before finalizing the release target. Pin dependency/base-image versions and record resolved build inputs. If GHCR publication/access is restricted, report the blocker and resolve package permissions without weakening repository or host security. Do not assume registry visibility from repository visibility.
- Make the pipeline inspectable with clear test logs and image metadata; do not upload credentials, production data or unredacted logs. Protect main through available required-check settings if separately authorized; do not change repository protections as part of this plan-writing stage.

### 4.2 Operator release procedure

The operator selects a reviewed commit/image digest, verifies the test and independent-review evidence, backs up state if upgrading, and executes the documented Compose update on Hetzner. GitHub Actions has no host connection and does not run SSH or automatic deployment. Record the deployed digest and prior digest in protected operational records. Recheck health and Discord behavior; roll back according to P08 if needed.

## 5. Acceptance traceability

The specification defines the acceptance criteria. The table identifies the primary implementation stage(s) and required verification. P07 reviews every technical case; P08 verifies production-relevant checks on the authorized deployment and P09 owns user acceptance. Test IDs should appear in test names or a maintained mapping; not every assertion needs its own test file.

| Case | Implementation | Verification evidence |
|---|---|---|
| A01 | P01, P04, P06 | Configuration and Japanese help checks; live installation in test/target guild. |
| A02 | P02, P03, P04 | Fractional hours/JST conversion and durable add test. |
| A03 | P02, P03, P04 | Invalid values, duplicate names, Japanese rejection without mutation. |
| A04 | P02, P04 | Stable search and more-than-25 selection contract. |
| A05 | P02, P04 | Nearest/list sorting and no negative countdown. |
| A06 | P02, P03, P04 | Actual now report, K + R and durable feedback. |
| A07 | P02, P03, P04 | Manual past JST report calculation. |
| A08 | P02, P05 | Fake-clock waiting/deadline state, no invented actual event. |
| A09 | P02, P03, P04, P05 | Early/late non-appearance suspension, cancelled alerts, restart persistence. |
| A10 | P02, P03, P04 | Manual recovery and fresh delivery cycle. |
| A11 | P02, P05 | Repeated probable cycles and independent suspended bosses. |
| A12 | P02, P03, P04 | Edit preserves existing estimate and correct future behavior. |
| A13 | P03, P04 | Player/admin permission tests across command/component paths. |
| A14 | P03, P04 | Cancel, expiry, invalidated revision and recovery message; A37 covers the automatic-only exception. |
| A15 | P03, P04 | Duplicate interaction, concurrent transactional writes, stale human mutation rejection and no double reset. |
| A16 | P04, P05 | Fake-clock alert timing and Japanese copy; live smoke. |
| A17 | P04, P05 | Role off/on/invalid and restricted mentions; live smoke. |
| A18 | P03, P05 | Restart at each window boundary, no stale replay. |
| A19 | P05 | Fault injection, backoff and isolated simultaneous bosses. |
| A20 | P03, P05 | Correction/removal races with delivery and in-flight caveat. |
| A21 | P04, P05 | Pinned dashboard, refresh, large lists and per-user controls. |
| A22 | P03, P04, P05 | Dashboard deletion/restart/relocation and stale controls. |
| A23 | P03, P04 | DM/foreign guild, malicious names/mentions and SQL binding. |
| A24 | P03, P06, P08 | Restart/recreation, migrations, backup integrity and restore drill. |
| A25 | P05, P06, P08 | Crash/reconnect/restart policy, worker uniqueness and health. |
| A26 | P09 | Actual confirmation from Irina; not automated. |
| A27 | P02, P05 | Default T + 30 deadline and delayed worker, assumed time separate. |
| A28 | P02, P03, P04 | Override/set/clear, validation, stable existing deadline and access. |
| A29 | P02, P03, P05 | Catch-up oracle, boundary cases, initial D0, suspended state. |
| A30 | P02, P03, P04 | Late actual report now/past, confirmation exception and replacement. |
| A31 | P02, P03, P04 | Equal probable correction, clearing flags, past-time catch-up. |
| A32 | P04, P05 | Japanese probable label on every applicable output and help. |
| A33 | P03, P05 | Competing worker/report/correction and repeated reconciliation. |
| A34 | P02, P03, P05 | Large-gap bounded arithmetic/history and latest occurrence reference. |
| A35 | P06, P08 | Image/Compose/host inspection, privilege, secret, port and health checks. |
| A36 | P06, P08 | Identifiable image upgrade/rollback and backup/restore evidence. |
| A37 | P03, P04, P05 | Pending selection/modal/confirmation across eligible automatic advancement; current-revision atomicity, preserved target/time/expiry, new confirmation if needed, permissions and idempotency; defeat/correction/non-appearance with applicable preconditions. |
| A38 | P03, P04, P05 | Reject intervening same-player/admin changes, deletion, further advancement and compact catch-up beyond the target; concurrent race tests, fresh state and no silent retarget or lost/duplicate mutation. |
| A39 | P02, P03, P04 | Fake-clock full/short JST parsing, midnight and exact equality, invalid/future defeat rejection, full-form past appearance, frozen resolution through confirmation/retry, displayed full timestamp and calculation. |
| A40 | P02, P03, P04 | Manual calendar-minute confirmation comparisons for appearance/latest assumed occurrence and last actual defeat; now-report second boundaries; stored seconds and scheduling unchanged. |

## 6. Inputs, risks and authorization boundaries

| Input or risk | Handling |
|---|---|
| Actual Discord application ownership, token, guild and channels | Obtain securely before live testing/deployment; use a separate authorized test guild first. No credentials in Git/CI. |
| Hetzner architecture, free resources and existing service configuration | Read-only inspection before concrete release/deployment choices; no assumptions about current capacity. |
| Initial boss list, intervals and delay overrides | Enter through supported admin commands using user-provided data; no hardcoded production values. |
| Registry permissions, package visibility and image pull access | Verify before publishing or deploying; use least-privilege access if needed. |
| Discord library/platform compatibility and Japanese labels | Verify at implementation with pinned versions, contract tests and live smoke; do not silently change the spec. |
| Assumed respawns may drift from game reality | Preserve explicit probable label, actual/manual correction and non-appearance suspension. |
| Discord send and database commit are not atomic | Bounded retry and durable deduplication; retain the documented rare duplicate risk. |
| SQLite migration may prevent simple image rollback | Pre-upgrade backup and compatibility check; explicit restore only when necessary and authorized. |
| Shared host disk/memory and logs | Bounded usage, backups, audit and isolation; avoid unrelated changes. |

No known product requirement prevents implementation under the reconciled plan. Live testing, deployment and final acceptance remain gated by the real inputs and explicit authorization. This document does not itself grant permission to modify infrastructure, access a guild, create credentials, deploy or start implementation; consult STATE.md and the human's authorization. No tests, images or service are claimed to exist merely because this plan has been written.

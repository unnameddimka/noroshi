# Noroshi (ノロシ) — Remaining implementation and delivery plan

**Authority:** [Product intent](intent.md), [product and technical specification](spec.md), and repository-wide AGENTS.md. Current authorization, completed work and evidence are recorded in STATE.md. This plan specifies remaining work, not a reconstruction of past implementation. The active specification defines the complete product.

## 1. Goal and delivery strategy

Deliver the existing Noroshi bot in conformity with the current specification, including controlled commissioning of the single target instance. Preserve its Python/discord.py/SQLite architecture, single Docker Compose application container, current repository layout, persistent data and established build/test process.

Reconcile the existing candidate against the current contracts instead of rebuilding it. Address only the required changes, defects discovered while reconciling, and remaining verification and delivery work. Retain unaffected code, tests and evidence; run necessary additional checks on the selected candidate, including regression if executable inputs change. Earlier evidence does not establish unperformed commissioning checks.

R06 is complete (see STATE.md for historical evidence). Claude performs R07–R10 sequentially as internal packages of one authorized Implementation stage, producing one combined release candidate. No intermediate release or separate package approval is required unless a blocker or amendment requires human direction. ChatGPT completes independent pre-deployment verification (P07) and separately authorized manual deployment/commissioning (P08). Irina decides user acceptance (P09). Stage transitions and triage follow STATE.md and METHODOLOGY.md; internal implementation tasks may proceed autonomously within the approved scope.

## 2. Implementation constraints

- Retain the established domain/application/storage/Discord/worker boundaries, pinned compatible dependencies, injected clock and test adapters. Keep SQL parameterized, transactions short and network I/O outside transactions. No additional runtime service, database server or application container.
- Preserve all existing timer, permission, interaction, notification and persistence contracts. Reuse shared logical handlers rather than duplicate domain behavior. Keep Japanese UI and the exact probable label.
- Keep production tokens, guild data, host addresses and database contents out of Git, CI and images; use synthetic identifiers and temporary databases in automated tests. Keep all changed product documentation bilingual in the same commit.
- Preserve least privilege, bounded background work, durable external data, backup/restore and reproducible builds. Existing functionality is not scheduled for reimplementation merely because its tests must be rerun.
- Record new observations with evidence and potential impact; stop only dependent work that cannot proceed safely or consistently. The human decides whether to initiate triage of observations. Published unresolved amendment proposals follow the current methodology and state authorization.

## 3. Remaining work and gates

### R07 — Maintenance reset, domain and durable migration

**Owner:** Claude. **Depends on:** existing candidate and D18 / Amendment 008.

- Inspect the existing migration runner and schema constraints before changing storage: cycles.expected_at is NOT NULL and the source has a CHECK constraint. Add an ordered forward migration, rebuilding affected tables where required; never edit applied migration files/checksums. Preserve IDs, foreign keys, current cycles, deadlines, audit/history and successful warning records. Verify schema integrity, transactional failure behavior, defaults (included=true, initial delay unknown), and old-image rejection of newer schema; rehearse compatible rollback or pre-migration backup restore on isolated data.
- Extend the domain, repository and application models to represent the nullable initial delay (zero is valid), inclusion flag, durable maintenance anchor and UNRESOLVED without inventing timestamps. Keep unresolved timers out of scheduler arithmetic/alerts. Retain the distinct ordinary interval R and reporting delay D; migration must not run a reset or recalculate valid timers.
- Implement a shared admin-only preview/confirm transaction for a fully resolved past maintenance end M in JST; classify included known/unknown, excluded and post-end actual-defeat cases. Evaluate against current revisions including catalog membership, recheck authorization, reject stale/expired/cancelled or older anchors, make the same applied anchor idempotent across restart, and do not advance the anchor on a no-change operation. Apply all affected changes atomically, retaining untouched bosses and history; invalidate obsolete pending actions and notifications of changed bosses. Reject pre-reset defeats; do not fabricate an actual defeat.
- Known first estimate is M + I, with ordinary bounded catch-up and probable/notification semantics; unknown remains unresolved without alerts until a valid delay entry using stored M, actual defeat or explicit correction. Protect existing estimates from unrelated edits. Test new/current warning windows, skips, deduplication and the in-flight delivery limitation.
- Add migration, repository, fake-clock and concurrency/failure tests covering A47–A50/A55 and affected existing regressions, including backup/restore and restart.

**Gate:** domain and storage contracts satisfied by isolated tests, including no loss of valid existing data; maintenance transaction, recovery and scheduling are usable through shared application handlers.

### R08 — Maintenance interactions and chronological overview

**Owner:** Claude. **Depends on:** R07; D18–D19 / Amendments 008–009.

- Add administrator-only maintenance reset entry point with full JST end input, preview categories and explicit confirmation/cancel; reuse R07 handlers and revision/authorization rules. Update both Japanese/English add/edit routes for include/exclude and set/clear initial delay; retain shared handlers, validation, Japanese output, existing player workflows and exact probable label.
- Make the compact chronological overview primary on the pinned dashboard and /list: upcoming earliest first, elapsed separately, then suspended/unresolved without fabricated time; deterministic ties, full JST, valid countdowns, bounded display with omitted count and complete paginated personal access. Retain nearest/individual actions, pin/recovery, per-user isolation and stale-control protections.
- Check command registration of 13 logical commands / 26 names, administrator/player permissions, reset confirmation races, zero and unknown presentation, large lists and two-user interactions. Cover A47–A51 and affected A02–A45 cases; test both command paths with fake Discord adapters.

**Gate:** existing player actions, new admin flow and bounded chronological list work through the unified application contract; affected UI/interaction regression passes.

### R09 — Direct panel-channel name search and targeted cleanup

**Owner:** Claude. **Depends on:** R08; D20 / Amendment 010.

- Add opt-in Message Content handling while retaining existing slash/selector paths when disabled or access is unavailable. Before processing text require the configured guild and current panel channel, qualifying ordinary user message (no bots, DMs, other channels/threads, commands, mentions, attachments or links). Normalize the entire text; exact match first, otherwise qualifying prefix/substring with at least two normalized non-space characters. No-match and over-25 follow §3.5; never treat unrelated chat as commands or mutate timers.
- Reuse the private boss-action view. Provide a temporary requester-bound reply with explicit open/selection, 120-second expiry, at most one active response per requester, bounded duplicate-event handling and user isolation. Expire invalidated controls on restart or relocation. Do not retain or log raw message contents.
- Extend the durable bounded cleanup mechanism without weakening existing bot-feedback deletion. Only after a successful private response initiated by the original requester may the exact recorded qualifying source message become eligible for deletion; check identity, author, unchanged edit metadata, unpinned state and current panel location before targeted deletion, fail safely when unverifiable, and retain the documented residual race. Unselected/expired/superseded queries remain. Handle missing permission, absence, restart, relocation and transient failures; no purge or deletion of unrelated messages/alerts/panel.
- Add config/intent and permission checks: privileged Message Content only when enabled, Manage Messages limited to the panel channel, no Administrator or wider grants. Cover A52–A54 and affected A04/A13–A15/A21–A23/A41–A45 regression; use synthetic messages and fake adapters only.

**Gate:** requester isolation, safe cleanup, degraded mode and no tracking mutation or out-of-scope content processing are demonstrated by tests.

### R10 — Integrate and publish one release candidate

**Owner:** Claude. **Depends on:** R07–R09.

- Reconcile implementation/config/help, both language user and operations guides, migration/backup/restore and explicit permission setup instructions. Retain R06 commissioning/isolation and existing security constraints; document the limits of reset and search cleanup. Support one-off catalog reconciliation via normal admin operations or a reviewable bounded operator procedure, not a general import feature; do not access production data or apply catalog changes.
- Run the full applicable lint/format, unit/integration/contract and container regression for the combined revision, including all new acceptance cases and isolated old-to-new upgrade/restore. Record test evidence and acceptance mapping, known limitations, observations and blockers; identify exact commit, multi-platform immutable image digest, OCI labels, successful CI and anonymous pull. Publish through §4, with one combined release candidate rather than intermediate deployments.

**Gate:** R07–R10 complete within the authorized Implementation stage, reviewed-ready candidate and evidence available. Implementation does not authorize P07 transition, live guild access, credentials, catalog execution, deployment or host changes. Record observations per the existing methodology.

### P07 — Remaining independent pre-deployment verification

**Owner:** ChatGPT. **Depends on:** R10 completion report and explicit transition authorization.

- Independently review R07–R10 and their actual delta, migration, reset, chronological UI, search, configuration and catalog-operation procedure; retain the R06 assessment and prior review of REV-001–REV-005 and A46 on 0d85e34. Reopen findings only on evidence of regression. Check candidate identity, applicable automated results and unresolved review work, including intent/specification/plan consistency and bilingual guidance. Independently execute applicable non-live checks where feasible; report limitations and distinguish existing CI/implementer evidence from independently executed checks.
- Complete outstanding dependency, base-image, workflow security, reproducibility, image and Compose checks; verify the exact selected image and its source/configuration relationship. Record actual evidence, any blockers and remaining risks. Correct blocking defects through the appropriate authorized cycle.
- Complete the evidence mapping for all 55 acceptance criteria. Separate existing automated and review evidence, additional non-live evidence, mandatory live/target operational evidence assigned to P08, and Irina's A26 acceptance in P09. Do not claim that pending commissioning checks have passed. Retain all acceptance requirements.

**Gate:** applicable non-live prerequisites satisfied with reviewable evidence, no unresolved pre-deployment blocker, exact candidate/image selected, outstanding commissioning checks explicitly identified, and human authorization for P08. Live checks in the actual target guild and target-host operational checks are not prerequisites to starting the controlled deployment; they are prerequisites to unrestricted routine use and handover.

### P08 — Manual deployment and controlled commissioning on Hetzner

**Owner:** ChatGPT. **Depends on:** P07 pre-deployment gate and explicit deployment authorization.

- Inspect the target host read-only first: architecture, Docker/Compose availability, free disk/memory, current services, time sync, available UID/GID, isolated paths and existing audit/backup conventions. Select concrete resource limits and confirm no conflict with other workloads. Obtain authorization before any additional host changes outside the approved deployment scope.
- Obtain the actual authorized Discord application/token, target guild ID, game-server label, channel/role choices and operator access securely. Prefer Irina owning the application as proposed in intent; do not assume ownership or permissions. Use bot and applications.commands scopes with only required permissions. No separate staging application, token, guild or continuously running test instance is required.
- Pull the exact reviewed GHCR image by digest. Record image digest, source Git commit, Compose/config and operational guidance revisions and previous image if any. Create isolated persistent directories and protected read-only secret file with correct ownership. Validate Compose without printing secret contents.
- Before unrestricted use, complete outstanding independent operational checks including A36 and backup restoration to a separate path. Use identifiable images and temporary isolated data, bounded sequential maintenance/test procedures and no Discord credentials for isolated drills where not needed. Never share an active DB or perform destructive drills on actual player data. Demonstrate upgrade and compatible rollback or documented pre-migration backup restore; first installation alone does not demonstrate upgrade. Preserve evidence and remove temporary resources safely. No second continuously running staging service.
- Before the deployment window, and only with separate operational authorization, perform the 011 source-aware catalog comparison described below and obtain approval of the concrete delta.
- Deploy the single target instance. For an upgrade, take and validate a pre-migration backup, stop the old instance, then start the replacement with the same data. For initial installation, create isolated persistent state. Check health, logs, database, Discord connectivity, restart/recreation, secret and mount permissions, resource/log limits, no public listener, and protection of unrelated services.
- **011 — One-off catalog reconciliation (operator: ChatGPT).** Use [OBS-004](obs/004-official-reserve-boss-timing-data.md) and [Amendment 011](amend/011-boss-catalog-reconciliation.md). Before deployment inspect the authorized current catalog read-only in a protected operational context, compare per boss and per field (ordinary interval, initial delay, inclusion where applicable) against the dated 2025-05-28 Saiha/Eden official timing evidence and credible local/user evidence. Historical data contain 42 intervals, 24 known initial delays and 18 unknown initial delays; a dash is unknown, never zero. Check server/roster identity, name mapping and provenance/date; retain better confirmed local values, leave uncertain/conflicting fields unchanged pending confirmation, and do not assume the historical table is the current roster. Prepare a reviewable delta with current/proposed values, source and reason, including explicit no-change/unknown decisions and impact on live timers; keep sensitive operational data out of Git/CI and away from the implementer. Obtain explicit approval of the specific delta, not merely this plan. After authorized deployment and schema migration, before unrestricted use, verify baseline has not changed, take and validate a pre-application backup, apply only approved changes through supported admin operations or the reviewed bounded operator procedure (no universal importer). Preserve valid active timers and history; no reset merely because fields change. Verify values, unknown versus zero, integrity, timer/history preservation and audit; record protected operational evidence and reconcile the result with 011. If conflicts or unexpected changes arise, stop affected work and seek direction; do not overwrite or silently restore live data.
- Configure notification channel, optional role and pinned dashboard using authorized admin commands. In the actual target guild, conduct coordinated live smoke covering both Japanese/English command paths and locale-independent registration, parameter names/descriptions, Japanese help and output, permissions, pin/refresh/recovery, notification and role behavior, both time formats, pending player interaction spanning eligible automatic advancement, and panel feedback cleanup with separate/shared channel settings, restart and preserved alerts/admin messages. Verify applicable probable/correction and recovery behavior. Use clearly identified temporary data as necessary, coordinate alerts and configuration changes, restore intended configuration and remove temporary test data through supported procedures while preserving genuine data and audit history. Perform the new reset, chronological list and direct-search/permission smoke (A47–A55 as applicable) with safely isolated/synthetic scenarios; never trigger a test group reset against genuine timers. Enable Message Content only when authorized and needed and scope Manage Messages to the panel channel; verify degraded slash/selector operation.
- Integrate the existing daily infrastructure audit with read-only checks of Noroshi container health, disk/resources, logs and backup age; do not alter unrelated services. Record the commissioning results against section 5 and any remaining blockers.
- On a readiness-blocking defect, stop or restrict affected operation, preserve data/evidence and return to the applicable correction/amendment cycle with human direction. For upgrade failure use a compatible previous image/config and preserved data or explicitly authorized documented restore. Never silently rewind data. For first-install failure leave isolated data intact and report the blocker.

**Gate:** target deployment healthy; mandatory live and operational evidence recorded, rollback/restore path verified, no unresolved readiness blocker or unintended public listener/unrelated host change. The same instance, application, guild and persistent state remain production after commissioning; no redeployment merely to rename it. Hand over to Irina for P09 only after successful commissioning.

### P09 — User acceptance and handover

**Depends on:** successful P08 commissioning.

- Provide Irina with Japanese onboarding and help in the active operations document or bot help: installation, both command names, common actions, panel feedback lifetime and channel setup, probable times, non-appearance, manual recovery, both time input formats and their date interpretation, role options, distinct per-boss reporting/initial delays and inclusion, administrator maintenance preview/confirmation and unresolved recovery, chronological list, direct search and cleanup/permission limitations.
- Let the group exercise real usage. Confirm actual feedback rather than interpreting successful technical smoke tests as user acceptance.
- Record A26 as passed only after Irina confirms the working product meets her needs. Record remaining defects and proposed changes separately; follow the repository's staged change process and keep the live documents consistent.
- Hand over operator procedures, image/version identity, backup/restore evidence and known limitations. Routine timer management stays with players and guild administrators.

**Gate:** Irina confirms acceptance; technical and operational evidence is available, outstanding issues are explicit and ownership is clear.

## 4. CI, image publication and manual deployment

The developer agreed to GitHub Actions for checks/build/publication and GHCR for image storage; production deployment remains operator-initiated. This is a delivery decision within the specification's delegated planning scope.

### 4.1 Workflow contract

- On pull requests and pushes, run lint/format checks and unit/integration/contract tests without production secrets. Use a GitHub-hosted runner and pinned compatible actions (prefer immutable commit SHAs); do not use pull_request_target to execute untrusted code with elevated credentials. Build the image and run non-network container checks after tests using the established pipeline.
- Publish only on successful pushes to main after all required checks and image verification pass. Use the repository's GITHUB_TOKEN with contents: read and packages: write only in the publishing job; other jobs have read-only access. No Hetzner credentials or production Discord token in GitHub Actions.
- Publish under ghcr.io/unnameddimka/noroshi, as a public package with verified anonymous pull access. Tag with the full Git commit SHA (for example sha-<full-commit-sha>), record the immutable image digest and OCI source/revision labels. Deploy by digest, not a mutable latest tag. Keep the previous deployed image available for rollback. Do not treat successful publication as production approval.
- Build linux/amd64 and linux/arm64 using the established multi-platform workflow; validate actual Hetzner architecture before deployment. Retain pinned build inputs. If public GHCR publication or anonymous pull fails, report the blocker; do not silently change the intended visibility.
- Make the pipeline inspectable with clear test logs and image metadata; do not upload credentials, production data or unredacted logs. Protect main through available required-check settings if separately authorized; do not change repository protections as part of this plan-writing stage.

### 4.2 Operator release procedure

The operator selects the reviewed commit/image digest, verifies pre-deployment test and independent-review evidence, backs up state if upgrading, and executes the documented Compose deployment on Hetzner followed by controlled commissioning under P08. GitHub Actions has no host connection and does not run SSH or automatic deployment. Record the deployed digest and prior digest in protected operational records. Recheck health and Discord behavior; roll back according to P08 if needed.

## 5. Acceptance traceability

The specification defines the acceptance criteria. The table identifies remaining evidence review and checks, not completed implementation packages. R06 is completed historical evidence. R07–R10 implement and test the actual affected behavior, including the revised existing contracts; the table maps remaining verification. Amendment 011 is a separate P08 operational evidence item, not an additional product acceptance criterion. P07 reviews every technical case using retained and new non-live evidence; P08 completes the outstanding live and target-host operational checks on the authorized deployment, and P09 owns user acceptance. Test IDs should appear in test names or a maintained mapping; not every assertion needs its own test file.

| Case | Remaining work | Verification evidence |
|---|---|---|
| A01 | P07, P08 | Configuration and Japanese help checks; live installation in target guild. |
| A02 | P07, P08 | Fractional hours/JST conversion and durable add test. |
| A03 | P07 | Invalid values, duplicate names, Japanese rejection without mutation. |
| A04 | P07 | Stable search and more-than-25 selection contract. |
| A05 | P07 | Nearest/list sorting and no negative countdown. |
| A06 | P07, P08 | Actual now report, K + R and durable feedback. |
| A07 | P07, P08 | Manual past JST report calculation. |
| A08 | P07 | Fake-clock waiting/deadline state, no invented actual event. |
| A09 | P07, P08 | Early/late non-appearance suspension, cancelled alerts, restart persistence. |
| A10 | P07, P08 | Manual recovery and fresh delivery cycle. |
| A11 | P07 | Repeated probable cycles and independent suspended bosses. |
| A12 | P07 | Edit preserves existing estimate and correct future behavior. |
| A13 | P07, P08 | Player/admin permission tests across command/component paths. |
| A14 | P07 | Cancel, expiry, invalidated revision and recovery message; A37 covers the automatic-only exception. |
| A15 | P07 | Duplicate interaction, concurrent transactional writes, stale human mutation rejection and no double reset. |
| A16 | P07, P08 | Fake-clock alert timing and Japanese copy; live smoke. |
| A17 | P07, P08 | Role off/on/invalid and restricted mentions; live smoke. |
| A18 | P07, P08 | Restart at each window boundary, no stale replay. |
| A19 | P07 | Fault injection, backoff and isolated simultaneous bosses. |
| A20 | P07 | Correction/removal races with delivery and in-flight caveat. |
| A21 | P07, P08 | Pinned dashboard, refresh, large lists and per-user controls. |
| A22 | P07, P08 | Dashboard deletion/restart/relocation and stale controls. |
| A23 | P07, P08 | DM/foreign guild, malicious names/mentions and SQL binding. |
| A24 | P07, P08 | Restart/recreation, migrations, backup integrity and restore drill. |
| A25 | P07, P08 | Crash/reconnect/restart policy, worker uniqueness and health. |
| A26 | P09 | Actual confirmation from Irina; not automated. |
| A27 | P07 | Default T + 30 deadline and delayed worker, assumed time separate. |
| A28 | P07 | Override/set/clear, validation, stable existing deadline and access. |
| A29 | P07 | Catch-up oracle, boundary cases, initial D0, suspended state. |
| A30 | P07, P08 | Late actual report now/past, confirmation exception and replacement. |
| A31 | P07, P08 | Equal probable correction, clearing flags, past-time catch-up. |
| A32 | P07, P08 | Japanese probable label on every applicable output and help. |
| A33 | P07 | Competing worker/report/correction and repeated reconciliation. |
| A34 | P07 | Large-gap bounded arithmetic/history and latest occurrence reference. |
| A35 | P07, P08 | Image/Compose/host inspection, privilege, secret, port and health checks. |
| A36 | P07, P08 | Review existing evidence; independent sequential upgrade/rollback between identifiable images and backup restoration to a separate path. |
| A37 | P07, P08 | Pending selection/modal/confirmation across eligible automatic advancement; current-revision atomicity, preserved target/time/expiry, new confirmation if needed, permissions and idempotency; defeat/correction/non-appearance with applicable preconditions. |
| A38 | P07 | Reject intervening same-player/admin changes, deletion, further advancement and compact catch-up beyond the target; concurrent race tests, fresh state and no silent retarget or lost/duplicate mutation. |
| A39 | P07, P08 | Fake-clock full/short JST parsing, midnight and exact equality, invalid/future defeat rejection, full-form past appearance, frozen resolution through confirmation/retry, displayed full timestamp and calculation. |
| A40 | P07 | Manual calendar-minute confirmation comparisons for appearance/latest assumed occurrence and last actual defeat; now-report second boundaries; stored seconds and scheduling unchanged. |
| A41 | P07, P08 | Feedback classification and configured due time, separate/shared channels; retain other messages, audit and state. |
| A42 | P07, P08 | Durable original identity, restart/relocation, bounded retry, already absent completion, no disruption. |
| A43 | P07, P08 | Setting boundaries, invalid startup config, least privilege and no purge. |
| A44 | P07, P08 | 26 simultaneous names, parameter/description contracts and Japanese help/output, live locale check. |
| A45 | P07, P08 | All 13 pairs: equivalent authorization, validation, autocomplete, confirmation, idempotency and mutations; existing paths unchanged. |
| A46 | P07, P08 | Same displayed JST date/minute and ordinary hidden-second adjustment with successful prior warning; date/minute, certainty or suspension changes; no recorded success, window boundaries and restart/deduplication; exact-second scheduling and separate cycle history. |
| A47 | R07, R08, P07, P08 | Full past JST preview/confirmation, known 0/fractional and unknown delays, excluded/post-end actual preserved, permissions and no fabricated event. |
| A48 | R07, R08, P07 | Overdue catch-up, restart, ordinary R/D progression, unresolved recovery via delay using M or actual/correction, no stale alerts. |
| A49 | R07, R08, P07 | Atomic failure/concurrent catalog or timer mutation, cancel/expiry/restart, duplicate/older anchor, stale actions and alerts; preserve skipped/history. |
| A50 | R07, R08, P07, P08 | Existing database migration, integrity, preserved IDs/timers/history, default inclusion and null initial delay, both admin paths, backup/restore. |
| A51 | R08, P07, P08 | Future/elapsed and suspended/unresolved grouping, JST/probable labels, tie order, bounded pagination and user isolation. |
| A52 | R09, P07, P08 | Qualifying exact/partial/ambiguous, no match/over 25, duplicate events, requester isolation, no unrelated processing or timer mutation. |
| A53 | R09, P07, P08 | Requester opens/selects then private success; exact unchanged unpinned source only, expiry, supersession, edit/pin, relocation/restart, absent/permission/transient failures and bounded cleanup. |
| A54 | R09, P07, P08 | Opt-in Message Content, panel-only Manage Messages, degraded slash/selector access, off-panel discard/no content logs, live permissions. |
| A55 | R07, P07, P08 | Reset warning window, due/zero, catch-up, previous success, unresolved, skipped/repeated anchor deduplication and in-flight limitation. |

## 6. Inputs, risks and authorization boundaries

| Input or risk | Handling |
|---|---|
| Actual Discord application ownership, token, guild and channels | Obtain securely for authorized commissioning in the actual target guild. No separate test guild required; no credentials in Git/CI. |
| Hetzner architecture, free resources and existing service configuration | Read-only inspection before concrete release/deployment choices; no assumptions about current capacity. |
| Boss catalog, intervals and initial/reporting delays | Follow 011 under P08, with confirmed local data prioritized and approved field-level delta only; no hardcoded production values. |
| Registry permissions, package visibility and image pull access | Verify before publishing or deploying; use least-privilege access if needed. |
| Discord library/platform compatibility and Japanese labels | Verify at implementation with pinned versions, contract tests and live smoke; do not silently change the spec. |
| Assumed respawns may drift from game reality | Preserve explicit probable label, actual/manual correction and non-appearance suspension. |
| Discord send and database commit are not atomic | Bounded retry and durable deduplication; retain the documented rare duplicate risk. |
| SQLite migration may prevent simple image rollback | Ordered forward migration and isolated drills; preserve IDs, timers and history; pre-upgrade backup and compatibility check, old image rejects newer schema, explicit restore only when necessary and authorized. |
| Privileged search access and user message deletion | Explicit enablement and panel-only permission, requester-bound private success, targeted unchanged/unpinned check, durable bounded retry and safe degraded mode; residual race documented. |
| Shared host disk/memory and logs | Bounded usage, backups, audit and isolation; avoid unrelated changes. |

No known product requirement prevents the planned delta. Live testing, deployment and final acceptance remain gated by actual inputs and explicit authorization. STATE.md records completed work and evidence; this plan does not itself authorize external actions or claim that future checks have passed.

# Noroshi (ノロシ) — Remaining implementation and delivery plan

**Authority:** [Product intent](intent.md), [product and technical specification](spec.md), and repository-wide AGENTS.md. Current authorization, completed work and evidence are recorded in STATE.md. This plan specifies remaining work, not a reconstruction of past implementation. The active specification defines the complete product.

## 1. Goal and delivery strategy

Deliver the existing Noroshi bot in conformity with the current specification, including controlled commissioning of the single target instance. Preserve its Python/discord.py/SQLite architecture, single Docker Compose application container, current repository layout, persistent data and established build/test process.

Reconcile the existing candidate against the current contracts instead of rebuilding it. Address only the required changes, defects discovered while reconciling, and remaining verification and delivery work. Retain unaffected code, tests and evidence; run necessary additional checks on the selected candidate, including regression if executable inputs change. Earlier evidence does not establish unperformed commissioning checks.

Claude performs the bounded implementation/operations reconciliation (R06) autonomously within the approved scope; an empty delta is valid. ChatGPT completes independent pre-deployment verification (P07) and separately authorized manual deployment/commissioning (P08). Irina decides user acceptance (P09). Stage transitions and triage follow STATE.md and METHODOLOGY.md; internal implementation tasks may proceed autonomously within the approved scope.

## 2. Implementation constraints

- Retain the established domain/application/storage/Discord/worker boundaries, pinned compatible dependencies, injected clock and test adapters. Keep SQL parameterized, transactions short and network I/O outside transactions. No additional runtime service, database server or application container.
- Preserve all existing timer, permission, interaction, notification and persistence contracts. Reuse shared logical handlers rather than duplicate domain behavior. Keep Japanese UI and the exact probable label.
- Keep production tokens, guild data, host addresses and database contents out of Git, CI and images; use synthetic identifiers and temporary databases in automated tests. Keep all changed product documentation bilingual in the same commit.
- Preserve least privilege, bounded background work, durable external data, backup/restore and reproducible builds. Existing functionality is not scheduled for reimplementation merely because its tests must be rerun.
- Record new observations with evidence and potential impact; stop only dependent work that cannot proceed safely or consistently. The human decides whether to initiate triage of observations. Published unresolved amendment proposals follow the current methodology and state authorization.

## 3. Remaining work and gates

### R06 — Reconcile implementation and operational guidance for commissioning

**Owner:** Claude. **Depends on:** existing candidate 0d85e34 and current specification, especially §§7.1, 8 and 9.

- Inspect the existing application, configuration, Compose, maintenance commands, tests and bilingual operations guidance against the single-target-instance commissioning contract. Check for any assumptions that require a separate test guild, token, staging service or simultaneous instance; examine whether the approved sequential backup/restore and upgrade/rollback checks are feasible without risking real data.
- Retain the reviewed application and image if they satisfy the contract. Make only necessary, evidenced changes within the authorized implementation scope. Correct inaccurate operational instructions in both languages; no application-code or schema change is expected. Do not invent a change merely to produce a diff.
- Record observations, including possible improvements or upstream issues, with evidence and impact. Report any implementation blocker, document-only delta or explicitly empty delta. The human decides whether observations warrant triage; existing amendment and authorization rules apply.
- If executable inputs or packaging change, run the applicable full regression and existing release pipeline, record the new commit/image digest and verify anonymous pull. If the delta is empty or documentation-only and does not change the image's executable or packaged inputs, retain the previously reviewed immutable image with exact evidence and identify the applicable documentation revision. Do not rebuild or repeat completed implementation solely because of the change in delivery procedure.

**Gate:** a documented compatibility assessment, necessary corrections (if any), observations and blockers, exact candidate/image and guidance identity, and sufficient evidence to proceed to independent verification. An empty implementation delta is valid. No live guild access, credential handling, deployment or host changes during R06.

### P07 — Remaining independent pre-deployment verification

**Owner:** ChatGPT. **Depends on:** R06 completion report and explicit transition authorization.

- Independently review the R06 assessment and any actual delta; retain prior review of REV-001–REV-005 and A46 on 0d85e34. Reopen findings only on evidence of regression. Check candidate identity, applicable automated results and unresolved review work, including intent/specification/plan consistency and bilingual guidance. Independently execute applicable non-live checks where feasible; report limitations and distinguish existing CI/implementer evidence from independently executed checks.
- Complete outstanding dependency, base-image, workflow security, reproducibility, image and Compose checks; verify the exact selected image and its source/configuration relationship. Record actual evidence, any blockers and remaining risks. Correct blocking defects through the appropriate authorized cycle.
- Complete the evidence mapping for all 46 acceptance criteria. Separate existing automated and review evidence, additional non-live evidence, mandatory live/target operational evidence assigned to P08, and Irina's A26 acceptance in P09. Do not claim that pending commissioning checks have passed. Retain all acceptance requirements.

**Gate:** applicable non-live prerequisites satisfied with reviewable evidence, no unresolved pre-deployment blocker, exact candidate/image selected, outstanding commissioning checks explicitly identified, and human authorization for P08. Live checks in the actual target guild and target-host operational checks are not prerequisites to starting the controlled deployment; they are prerequisites to unrestricted routine use and handover.

### P08 — Manual deployment and controlled commissioning on Hetzner

**Owner:** ChatGPT. **Depends on:** P07 pre-deployment gate and explicit deployment authorization.

- Inspect the target host read-only first: architecture, Docker/Compose availability, free disk/memory, current services, time sync, available UID/GID, isolated paths and existing audit/backup conventions. Select concrete resource limits and confirm no conflict with other workloads. Obtain authorization before any additional host changes outside the approved deployment scope.
- Obtain the actual authorized Discord application/token, target guild ID, game-server label, channel/role choices and operator access securely. Prefer Irina owning the application as proposed in intent; do not assume ownership or permissions. Use bot and applications.commands scopes with only required permissions. No separate staging application, token, guild or continuously running test instance is required.
- Pull the exact reviewed GHCR image by digest. Record image digest, source Git commit, Compose/config and operational guidance revisions and previous image if any. Create isolated persistent directories and protected read-only secret file with correct ownership. Validate Compose without printing secret contents.
- Before unrestricted use, complete outstanding independent operational checks including A36 and backup restoration to a separate path. Use identifiable images and temporary isolated data, bounded sequential maintenance/test procedures and no Discord credentials for isolated drills where not needed. Never share an active DB or perform destructive drills on actual player data. Demonstrate upgrade and compatible rollback or documented pre-migration backup restore; first installation alone does not demonstrate upgrade. Preserve evidence and remove temporary resources safely. No second continuously running staging service.
- Deploy the single target instance. For an upgrade, take and validate a pre-migration backup, stop the old instance, then start the replacement with the same data. For initial installation, create isolated persistent state. Check health, logs, database, Discord connectivity, restart/recreation, secret and mount permissions, resource/log limits, no public listener, and protection of unrelated services.
- Configure notification channel, optional role and pinned dashboard using authorized admin commands. In the actual target guild, conduct coordinated live smoke covering both Japanese/English command paths and locale-independent registration, parameter names/descriptions, Japanese help and output, permissions, pin/refresh/recovery, notification and role behavior, both time formats, pending player interaction spanning eligible automatic advancement, and panel feedback cleanup with separate/shared channel settings, restart and preserved alerts/admin messages. Verify applicable probable/correction and recovery behavior. Use clearly identified temporary data as necessary, coordinate alerts and configuration changes, restore intended configuration and remove temporary test data through supported procedures while preserving genuine data and audit history. Enter actual boss definitions only from authorized user input.
- Integrate the existing daily infrastructure audit with read-only checks of Noroshi container health, disk/resources, logs and backup age; do not alter unrelated services. Record the commissioning results against section 5 and any remaining blockers.
- On a readiness-blocking defect, stop or restrict affected operation, preserve data/evidence and return to the applicable correction/amendment cycle with human direction. For upgrade failure use a compatible previous image/config and preserved data or explicitly authorized documented restore. Never silently rewind data. For first-install failure leave isolated data intact and report the blocker.

**Gate:** target deployment healthy; mandatory live and operational evidence recorded, rollback/restore path verified, no unresolved readiness blocker or unintended public listener/unrelated host change. The same instance, application, guild and persistent state remain production after commissioning; no redeployment merely to rename it. Hand over to Irina for P09 only after successful commissioning.

### P09 — User acceptance and handover

**Depends on:** successful P08 commissioning.

- Provide Irina with Japanese onboarding and help in the active operations document or bot help: installation, both command names, common actions, panel feedback lifetime and channel setup, probable times, non-appearance, manual recovery, both time input formats and their date interpretation, role options and per-boss delay settings.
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

The specification defines the acceptance criteria. The table identifies remaining evidence review and checks, not completed implementation packages. R06 reconciles implementation and operational guidance against the commissioning contract; only actual affected behavior needs new implementation tests. P07 reviews every technical case using retained and new non-live evidence; P08 completes the outstanding live and target-host operational checks on the authorized deployment, and P09 owns user acceptance. Test IDs should appear in test names or a maintained mapping; not every assertion needs its own test file.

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
| A44 | P07, P08 | 24 simultaneous names, parameter/description contracts and Japanese help/output, live locale check. |
| A45 | P07, P08 | All 12 pairs: equivalent authorization, validation, autocomplete, confirmation, idempotency and mutations; existing paths unchanged. |
| A46 | P07, P08 | Same displayed JST date/minute and ordinary hidden-second adjustment with successful prior warning; date/minute, certainty or suspension changes; no recorded success, window boundaries and restart/deduplication; exact-second scheduling and separate cycle history. |

## 6. Inputs, risks and authorization boundaries

| Input or risk | Handling |
|---|---|
| Actual Discord application ownership, token, guild and channels | Obtain securely for authorized commissioning in the actual target guild. No separate test guild required; no credentials in Git/CI. |
| Hetzner architecture, free resources and existing service configuration | Read-only inspection before concrete release/deployment choices; no assumptions about current capacity. |
| Initial boss list, intervals and delay overrides | Enter through supported admin commands using user-provided data; no hardcoded production values. |
| Registry permissions, package visibility and image pull access | Verify before publishing or deploying; use least-privilege access if needed. |
| Discord library/platform compatibility and Japanese labels | Verify at implementation with pinned versions, contract tests and live smoke; do not silently change the spec. |
| Assumed respawns may drift from game reality | Preserve explicit probable label, actual/manual correction and non-appearance suspension. |
| Discord send and database commit are not atomic | Bounded retry and durable deduplication; retain the documented rare duplicate risk. |
| SQLite migration may prevent simple image rollback | Pre-upgrade backup and compatibility check; explicit restore only when necessary and authorized. |
| Shared host disk/memory and logs | Bounded usage, backups, audit and isolation; avoid unrelated changes. |

No known product requirement prevents the planned delta. Live testing, deployment and final acceptance remain gated by actual inputs and explicit authorization. STATE.md records completed work and evidence; this plan does not itself authorize external actions or claim that future checks have passed.

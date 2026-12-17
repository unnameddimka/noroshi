# Noroshi (ノロシ) — Remaining implementation and delivery plan

**Authority:** [Product intent](intent.md), [product and technical specification](spec.md), and repository-wide AGENTS.md. Current authorization, completed work and evidence are recorded in STATE.md. This plan specifies remaining work, not a reconstruction of past implementation. The active specification defines the complete product.

## 1. Goal and delivery strategy

Deliver the existing Noroshi bot in conformity with the current specification, including temporary panel-channel feedback and simultaneous Japanese/English command names. Preserve its Python/discord.py/SQLite architecture, single Docker Compose application container, current repository layout, persistent data and established build/test process.

Reconcile the existing candidate against the current contracts instead of rebuilding it. Address only the required changes, defects discovered while reconciling, and remaining verification and delivery work. Retain unaffected code, tests and evidence; rerun regression checks on the final candidate. Earlier evidence is not proof of the new requirements.

Claude performs the implementation delta (R01–R03). ChatGPT performs independent review (P07) and separately authorized manual deployment (P08). Irina decides user acceptance (P09). Stage transitions and triage follow STATE.md and METHODOLOGY.md; internal implementation tasks may proceed autonomously within the approved scope.

## 2. Implementation constraints

- Retain the established domain/application/storage/Discord/worker boundaries, pinned compatible dependencies, injected clock and test adapters. Keep SQL parameterized, transactions short and network I/O outside transactions. No additional runtime service, database server or application container.
- Preserve all existing timer, permission, interaction, notification and persistence contracts. Reuse shared logical handlers rather than duplicate domain behavior. Keep Japanese UI and the exact probable label.
- Keep production tokens, guild data, host addresses and database contents out of Git, CI and images; use synthetic identifiers and temporary databases in automated tests. Keep all changed product documentation bilingual in the same commit.
- Preserve least privilege, bounded background work, durable external data, backup/restore and reproducible builds. Existing functionality is not scheduled for reimplementation merely because its tests must be rerun.
- Publish any new upstream issue as an amendment, with its evidence and proposed impact; stop only dependent work that cannot proceed safely or consistently. At completion, unresolved published amendments require Triage before ordinary verification.

## 3. Remaining work and gates

### R01 — Reconcile temporary panel-channel feedback

**Depends on:** existing candidate and current specification.

- Inspect existing configuration, migrations/storage, feedback classification, deletion scheduling and worker implementation against spec §§3.2, 3.4, 5 and 6. The behavior already exists; change code only where evidence shows a discrepancy.
- Verify the deployment setting accepts whole seconds 10–86400 inclusive, default 300, no disable setting. Only recorded bot-owned public success feedback for player actions posted in the current panel channel qualifies. Separate and shared notification/panel channels both work; never delete alerts, administrator notices, primary panel, pins or unrelated messages.
- Verify original message identity and due instant survive restart and relocation. Already absent messages complete cleanup; transient failure retries with bounded work/backoff. Outstanding records survive retention; failed cleanup does not interrupt timers/alerts/dashboard or alter audit and committed mutations. No extra broad deletion permission or purge.
- Inspect and extend existing configuration, persistence, contract and fake-clock worker tests as necessary; cover A21–A22 and A41–A43. If any schema change is necessary, preserve existing data and test migration from the prior schema.

**Gate:** precise current cleanup contract satisfied by evidence and targeted checks; any discrepancy corrected or reported as a blocker. No unnecessary rewrite of already compliant code.

### R02 — Implement English aliases

**Depends on:** existing candidate; use R01 feedback contract.

- Register all 12 English names specified in §3.1 alongside the existing Japanese names, for 24 guild slash commands simultaneously and independently of client locale. Use the exact English parameter names, equivalent types, units, defaults, required/optional status, autocomplete and validation; English descriptions for English routes, Japanese descriptions for Japanese routes.
- Route both names through the same logical operation, including server-side guild/member/admin checks, confirmation binding and expiry, idempotency, transaction boundaries, pending same-occurrence rules, late-report handling, time precision, feedback and side effects. Preserve Japanese routes, dashboard components and all Japanese output.
- Update Japanese help to show both names. Add parametrized contract tests for all 12 command pairs, registration metadata and locale independence; valid/invalid inputs, applicable player/admin/DM/foreign guild contexts, autocomplete, confirmation, equivalent committed state and feedback. Keep existing regression tests. Cover A44–A45 and related cases in section 5.
- Use the existing Discord adapter and application use cases. Do not introduce a second authorization or timer implementation.

**Gate:** 24 names correctly registered in automated contract tests, equivalent logical effects and permissions, Japanese output unchanged; live Discord confirmation remains P07.

### R03 — Candidate regression, operations and release

**Depends on:** R01 and R02.

- Update both active operations guides and configuration examples where affected: feedback lifetime, independent channel setup, cleanup/retry semantics and limits, both command names and parameters, Japanese help, public image pull and manual update. Keep prior operational safeguards intact.
- Run formatting, lint, strict type checks, all existing and added unit/integration/contract tests, and container tests (including backup/restore, recreation, graceful stop, single-instance protection and hardening). Record commands, counts, failures and exact candidate commit; do not infer pass from older results. Cover all applicable automated cases in section 5; identify live, upgrade and acceptance evidence still pending.
- Use the existing CI workflow and release contract in section 4. Build and publish the candidate for linux/amd64 and linux/arm64 after checks; verify public anonymous pull and record immutable image digest and full commit tag. No production host action.
- Report new amendment proposals and unresolved issues with candidate identity, affected-test results and remaining evidence. Keep prior evidence distinguishable in STATE.md.

**Gate:** R01–R02 satisfied, automated checks and candidate image verification pass, bilingual operations instructions current, release identity recorded, no unresolved implementation blocker. If unresolved amendments exist, Triage is the next stage; otherwise seek authorization for P07. Publication alone does not establish verification or deployment approval.

### P07 — Verification and independent review

**Depends on:** R01–R03 gate and explicit transition authorization.

- Run all automated suites and the acceptance traceability matrix (section 5), covering all 45 specification acceptance cases with appropriate automated, live, operational or user evidence at their designated stages. Record pass/fail, command, commit/image identity and evidence; distinguish simulated results from live tests and pending acceptance.
- Conduct independent review using a reviewer that did not author the implementation. Review intent/spec/plan consistency, timing formula and state transitions, SQL transactions, authorization, Japanese UX and translations, Discord delivery/retry limitations, container hardening, secrets, upgrades and recovery. Specifically inspect same-occurrence binding and human-mutation evidence, transactional revalidation, expiry and confirmation safety, short-time resolution and minute/second comparison boundaries. Verify independence from the history archive.
- Review workflow security and build reproducibility; check dependency and base-image compatibility/security against current sources at implementation time. Inspect release image and Compose. Resolve blocking findings and rerun affected tests; document unresolved nonblocking findings for explicit release consideration.
- In an authorized separate test guild, perform live smoke tests against the candidate image using a test application/token and isolated test data. Verify actual slash registration, UI labels, permissions, pin/refresh, notification/role behavior and recovery, including both time formats and a pending player interaction spanning eligible automatic advancement. If access is not available, mark live cases pending; do not claim readiness for production acceptance.

- Review the entire reconciled candidate, not just the delta: trace all 45 criteria to evidence. Specifically inspect feedback classification, recorded identity, due times, retry, relocation and permission boundaries; both alias registration metadata and shared handlers, validation, authorization, confirmation, idempotency and Japanese responses.
- In the authorized live test guild exercise both Japanese and English command paths, locale independence, actual parameter names/descriptions, Japanese help, panel cleanup with separate/shared channel settings, restart and preserved alerts/admin messages. Verify candidate image upgrade and rollback between identifiable images in an isolated environment (A36); do not claim a first-install rollback drill proves a production upgrade.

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

The operator selects a reviewed commit/image digest, verifies the test and independent-review evidence, backs up state if upgrading, and executes the documented Compose update on Hetzner. GitHub Actions has no host connection and does not run SSH or automatic deployment. Record the deployed digest and prior digest in protected operational records. Recheck health and Discord behavior; roll back according to P08 if needed.

## 5. Acceptance traceability

The specification defines the acceptance criteria. The table identifies remaining reconciliation, regression and verification work, not the original implementation packages. R03 reruns applicable automated evidence; P07 evaluates the full candidate. P07 reviews every technical case; P08 verifies production-relevant checks on the authorized deployment and P09 owns user acceptance. Test IDs should appear in test names or a maintained mapping; not every assertion needs its own test file.

| Case | Remaining work | Verification evidence |
|---|---|---|
| A01 | R02, R03, P07, P08 | Configuration and Japanese help checks; live installation in test/target guild. |
| A02 | R02, R03, P07 | Fractional hours/JST conversion and durable add test. |
| A03 | R02, R03, P07 | Invalid values, duplicate names, Japanese rejection without mutation. |
| A04 | R02, R03, P07 | Stable search and more-than-25 selection contract. |
| A05 | R02, R03, P07 | Nearest/list sorting and no negative countdown. |
| A06 | R01, R02, R03, P07 | Actual now report, K + R and durable feedback. |
| A07 | R02, R03, P07 | Manual past JST report calculation. |
| A08 | R03, P07 | Fake-clock waiting/deadline state, no invented actual event. |
| A09 | R01, R02, R03, P07 | Early/late non-appearance suspension, cancelled alerts, restart persistence. |
| A10 | R01, R02, R03, P07 | Manual recovery and fresh delivery cycle. |
| A11 | R03, P07 | Repeated probable cycles and independent suspended bosses. |
| A12 | R02, R03, P07 | Edit preserves existing estimate and correct future behavior. |
| A13 | R02, R03, P07 | Player/admin permission tests across command/component paths. |
| A14 | R02, R03, P07 | Cancel, expiry, invalidated revision and recovery message; A37 covers the automatic-only exception. |
| A15 | R01, R02, R03, P07 | Duplicate interaction, concurrent transactional writes, stale human mutation rejection and no double reset. |
| A16 | R03, P07, P08 | Fake-clock alert timing and Japanese copy; live smoke. |
| A17 | R02, R03, P07, P08 | Role off/on/invalid and restricted mentions; live smoke. |
| A18 | R03, P07 | Restart at each window boundary, no stale replay. |
| A19 | R01, R03, P07 | Fault injection, backoff and isolated simultaneous bosses. |
| A20 | R03, P07 | Correction/removal races with delivery and in-flight caveat. |
| A21 | R01, R02, R03, P07 | Pinned dashboard, refresh, large lists and per-user controls. |
| A22 | R01, R02, R03, P07 | Dashboard deletion/restart/relocation and stale controls. |
| A23 | R01, R02, R03, P07 | DM/foreign guild, malicious names/mentions and SQL binding. |
| A24 | R01, R03, P07, P08 | Restart/recreation, migrations, backup integrity and restore drill. |
| A25 | R01, R03, P07, P08 | Crash/reconnect/restart policy, worker uniqueness and health. |
| A26 | P09 | Actual confirmation from Irina; not automated. |
| A27 | R03, P07 | Default T + 30 deadline and delayed worker, assumed time separate. |
| A28 | R02, R03, P07 | Override/set/clear, validation, stable existing deadline and access. |
| A29 | R03, P07 | Catch-up oracle, boundary cases, initial D0, suspended state. |
| A30 | R02, R03, P07 | Late actual report now/past, confirmation exception and replacement. |
| A31 | R02, R03, P07 | Equal probable correction, clearing flags, past-time catch-up. |
| A32 | R02, R03, P07 | Japanese probable label on every applicable output and help. |
| A33 | R03, P07 | Competing worker/report/correction and repeated reconciliation. |
| A34 | R03, P07 | Large-gap bounded arithmetic/history and latest occurrence reference. |
| A35 | R01, R03, P07, P08 | Image/Compose/host inspection, privilege, secret, port and health checks. |
| A36 | P07, P08 | Identifiable image upgrade/rollback and backup/restore evidence. |
| A37 | R02, R03, P07 | Pending selection/modal/confirmation across eligible automatic advancement; current-revision atomicity, preserved target/time/expiry, new confirmation if needed, permissions and idempotency; defeat/correction/non-appearance with applicable preconditions. |
| A38 | R02, R03, P07 | Reject intervening same-player/admin changes, deletion, further advancement and compact catch-up beyond the target; concurrent race tests, fresh state and no silent retarget or lost/duplicate mutation. |
| A39 | R02, R03, P07 | Fake-clock full/short JST parsing, midnight and exact equality, invalid/future defeat rejection, full-form past appearance, frozen resolution through confirmation/retry, displayed full timestamp and calculation. |
| A40 | R02, R03, P07 | Manual calendar-minute confirmation comparisons for appearance/latest assumed occurrence and last actual defeat; now-report second boundaries; stored seconds and scheduling unchanged. |
| A41 | R01, R03, P07 | Feedback classification and configured due time, separate/shared channels; retain other messages, audit and state. |
| A42 | R01, R03, P07 | Durable original identity, restart/relocation, bounded retry, already absent completion, no disruption. |
| A43 | R01, R03, P07 | Setting boundaries, invalid startup config, least privilege and no purge. |
| A44 | R02, R03, P07 | 24 simultaneous names, parameter/description contracts and Japanese help/output, live locale check. |
| A45 | R02, R03, P07 | All 12 pairs: equivalent authorization, validation, autocomplete, confirmation, idempotency and mutations; existing paths unchanged. |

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

No known product requirement prevents the planned delta. Live testing, deployment and final acceptance remain gated by actual inputs and explicit authorization. STATE.md records completed work and evidence; this plan does not itself authorize external actions or claim that future checks have passed.

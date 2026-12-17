# STATE.md — Current development state

**Active transition:** Implementation → Verification  
**Active stage:** Verification (P07, remaining independent pre-deployment checks)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17 to record the move to Verification after the R06 completion report.  
**Work status:** Intent unchanged; both specifications and plans reflect single-instance commissioning. All 46 acceptance criteria mapped. Claude completed R06: documentation-only delta in both operations guides, no change of code, configuration or packaging. Reviewed candidate 0d85e34 and its image retained. No implementation blocker, new observation or unresolved amendment proposal, so no triage was required. The independent review of R06 and the remaining P07 checks have not started. Prior implementation and static verification evidence retained. See [amendment register](doc/amend/STATE.md) for per-amendment status.  
**Next required transition:** On human authorization: Verification → Deployment (P08) after the P07 gate, or Verification → Implementation if corrections are needed. Triage first if amendment proposals have been published.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose |
| doc/spec.md, doc/ja/spec.md | Integrated commissioning contract; 46 acceptance criteria |
| doc/plan.md, doc/ja/plan.md | Remaining work; P07 defines this stage |
| Numbered amendment decision records | Frozen historical decisions, read-only |
| Candidate 0d85e34 with its source, tests, configuration, packaging and image; prior review and evidence | Subject of verification; exact identity below |
| doc/operations.md, doc/ja/operations.md | Operational guidance as corrected by R06 in c8beb30 |
| METHODOLOGY.md, AGENTS.md | Current collaboration and lifecycle rules |

## Outgoing artifacts — READ-WRITE within authorized Verification work

| Artifact | Role |
|---|---|
| doc/review/, doc/ja/review/ | Independent review of R06 and the outstanding P07 work; new findings, preserved earlier rounds |
| Verification evidence and STATE.md factual progress | Evidence mapping for the 46 acceptance criteria with command, commit/image identity; checks pending commissioning; blockers; transitions on human authorization |
| doc/obs/, doc/ja/obs/ | Additional observations if discovered; not changes to active contracts |
| doc/amend/, doc/ja/amend/ | New amendment proposals if a contract itself proves wrong; register STATE.md for factual propagation status; finalized numbered records remain read-only |

P07 follows the plan. The independent reviewer is ChatGPT; Claude wrote the implementation and the guide corrections and does not mark findings Verified. Corrections of the implementation or the guides require a return to Implementation directed by the human. Do not modify intent, specification, plan, methodology or project rules in this stage. No live guild access, credential handling, production deployment or infrastructure changes are authorized. Do not create a second staging instance. The human decides whether to initiate triage of observations; published unresolved amendment proposals follow the current methodology. Do not advance to Deployment without human direction.

## Remaining work and blockers

R06 (done, see the assessment below): assess compatibility of application, Compose/configuration, maintenance commands, tests and both operations guides with the single-instance commissioning contract; correct only necessary discrepancies, report observations and actual evidence. An empty or documentation-only delta is valid. Retain the exact existing reviewed image if executable/packaged inputs do not change; if they change, run required checks and identify the new candidate. No repetition of completed implementation work.

P07: independent review of R06, outstanding non-live dependency/image/security and acceptance evidence. P08: authorized single-instance deployment, live target-guild checks and independent sequential upgrade/rollback and restore checks; no separate staging service, no destructive tests on live player data. After successful commissioning the same instance remains production. P09: Irina's acceptance. Actual authorized target inputs, pre-deployment evidence and separate deployment authorization remain necessary.

## Review evidence and outstanding verification

REV-001–REV-005 were accepted and corrected in 89f965c. ChatGPT independently inspected the source/test changes and confirmed successful CI runs 50065270189 and 50067262408. All five findings are Verified for the reviewed corrections; no new blocking findings identified in the correction diff. See Review 001 for the recheck and limitations. The reviewer did not independently run the suites or pull/run the image due to local repository/network limitations. No live Discord or independent upgrade/rollback performed. Prior review evidence is retained, not a blanket P07 sign-off. On candidate 0d85e34, ChatGPT independently inspected the warning-reuse code change, the 25 added test cases, and CI jobs in run 50080346367; the A46 delta is consistent with specification and no new finding was identified in that delta. CI for the subsequent evidence and state commits also succeeded. This was static review and CI-result inspection, not independent execution. Remaining work: complete acceptance traceability and outstanding dependency/image/security and other non-live checks before deployment; perform live Discord smoke in the authorized target guild and remaining target-host operational verification, including independent upgrade/rollback evidence, during controlled commissioning. The current plan allocates non-live prerequisites to P07 and live/target operational checks to P08 commissioning. Deployment remains blocked pending applicable pre-deployment prerequisites and human authorization; unrestricted use and handover require successful commissioning. No live or operational check is marked passed by the documentation changes.

## R06 compatibility assessment (single-instance commissioning)

Result: documentation-only delta. The deployable candidate remains commit 0d85e34 with the image digest recorded below. `git diff 0d85e34` is empty for `src`, `tests`, `Dockerfile`, `compose.yaml`, `pyproject.toml`, `uv.lock`, `.env.example`, `.dockerignore` and `.github`. CI also publishes images for later documentation commits; they are not the selected candidate. The applicable guidance is `doc/operations.md` and `doc/ja/operations.md` as of the commit that introduces this section.

- Already compatible: application, configuration, Compose definition, maintenance commands and tests assume no separate test guild, token, staging service or simultaneous instance. A second process on the same database is refused, and a restore never overwrites an existing database.
- Corrected in both guides: the instruction to use separate test and production applications (§2); a commissioning procedure with temporary data, clean-up and stopping on a defect (§3); exact commands for a practice restore to a separate path (§6); an update and rollback rehearsal isolated from live data (§7).
- Reason for the rehearsal procedure: `compose.yaml` fixes the project name, so a copy in another directory would use the live volume `noroshi_data`, and the live `.env` would use the live token. The documented rehearsal sets its own project name, uses a made-up token and no network, and verifies the isolation before it starts anything.
- Implementer evidence, local, amd64, synthetic data, no network: the commands were taken from the English guide and run with the published images of 4ebb24e (schema version 1) and 0d85e34. Update, pre-migration backup, refusal of the newer schema by the older image, restore, practice restore while running, stop and start, and clean-up succeeded. The commands in the Japanese guide are identical apart from comments. `sudo chown` was not run, because the check ran on Windows. This is not the independent A36 evidence required of P07/P08.
- No automated test was added, and the suites were not changed. No live guild, credential, host or deployment was touched.

## Implementation evidence (current candidate, R04–R05)

- Candidate commit: `0d85e34a257d75b883cb50d5d58fb1a8bb31aca2`. Changed since 89f965c in the bot itself: one condition in `src/noroshi/application/tracker.py`. No schema, command, text, configuration or operations guide change.
- Candidate image: `ghcr.io/unnameddimka/noroshi@sha256:6b3e50b1a155f5ac36dd25460aafa2898b699a76f47a06749221ddc47f6b7d7e`, tag `sha-<full commit SHA>`, linux/amd64 and linux/arm64, pulled anonymously.
- Checks, locally and in CI run 50080346367: formatting, lint, strict type check, 491 unit, integration and contract tests (including all Review 001 regression cases), 6 container tests; no failures. Commands: `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy`, `uv run pytest -m "not container"`, `uv run pytest -m container`.
- A46: 25 new cases in `tests/integration/test_warning_reuse.py`, also covering A10, A18, A20 and A31 where they touch it. The four cases about a corrected probable estimate fail on 89f965c; the others confirm behavior that was already correct. A40 is covered by the existing tests.
- Repeated locally with the published image (amd64): container tests, and the isolated upgrade from the image of 4ebb24e with rollback and restore (synthetic data, no network). Independent confirmation of A36 remains with P07.
- Not covered: A26, every live aspect of the remaining cases, and running the arm64 image. No Discord server, token or production host was used.

## Implementation evidence (candidate 89f965c, Review 001 corrections; preserved)

- Candidate commit: `89f965ce9da116bdb46bfb977aa88f74162d8b23`.
- Candidate image: `ghcr.io/unnameddimka/noroshi@sha256:5c6fc6c406d05ea80bb6f3edf92106faacf99abb51f2c62d0ae64ee16f3178b0`, linux/amd64 and linux/arm64, pulled anonymously.
- Checks, locally and in CI run 50065270189: formatting, lint, strict type check, 466 unit, integration and contract tests, 6 container tests. All findings were reproduced before they were corrected; 36 of the new test cases fail on the previous source.
- Repeated locally with the published image (amd64): container tests, and the isolated upgrade from the image of 4ebb24e with rollback and restore. No database change since 8c531dc.
- Not covered: A26, every live aspect of the remaining cases, and running the arm64 image. No Discord server, token or production host was used.

## Implementation evidence (candidate 8c531dc, reviewed; preserved)

| Package | Commit | Result |
|---|---|---|
| R01 Panel feedback cleanup | 974607a | CI failed (see below); corrected in 8c531dc |
| R02 English command names | 5d4b614 | CI failed for the same reason; corrected in 8c531dc |
| R03 Operations guide, regression, release | 8c531dc | CI passed, image published |

- Candidate image: `ghcr.io/unnameddimka/noroshi@sha256:e1b5ed98903e1c35921f3986c0805aab6696b1ede7b8400358db43ad4c6051a5`, tag `sha-<full commit SHA>`, linux/amd64 and linux/arm64, pulled anonymously.
- Checks at 8c531dc, locally and in CI: formatting, lint, strict type check, 425 unit, integration and contract tests, 6 container tests. The container tests were repeated locally (amd64) with the published image.
- R01 discrepancies found and corrected: results of registering, editing and deleting a boss were also deleted from the panel channel; failed deletions had no backoff, could block newer ones, and were dropped after a permission error; a database error while recording a deletion could be reported to the player as a failed change. Migration 2 (`feedback_cleanup`) adds the retry metadata and keeps deletions recorded by schema version 1.
- The CI failures came from migration 2: the SQLite 3.46 in the image rejected a query that newer versions accept. CI published no image from 974607a or 5d4b614, so the migration was corrected before its first publication.
- A44–A45: both names run the same function. The command tests run with both names, and a side-by-side test compares all messages and stored rows.
- Isolated upgrade and rollback (A36, technical part, synthetic data, no network): the image of 4ebb24e was upgraded to the candidate image with a pending deletion preserved; the older image refused the new schema; the documented restore of the pre-migration backup brought it back to work. Independent confirmation remains with P07.
- Not covered: A26, every live aspect of the remaining cases, and running the arm64 image. No Discord server, token or production host was used.

## Implementation evidence (prior candidate; preserved)

| Package | Commit | Result |
|---|---|---|
| P01 Foundation | 2b61547 | CI passed |
| P02 Domain rules | ccfc52f | CI passed |
| P03 Persistence and use cases | 24baf8a | CI passed |
| P04 Discord interface | 76549d4 | CI passed |
| P05 Workers and runtime | 03b9bf2 | CI passed |
| P06 Container, release pipeline, operations guide | cd9f536 | CI passed, image published |

- Checks at cd9f536, locally and in CI: formatting, lint, strict type check, 369 unit, integration and contract tests, and 6 container tests (image inspection, restrictions, backup, restore, container replacement, graceful stop, single instance).
- Published image for cd9f536: `ghcr.io/unnameddimka/noroshi@sha256:b7bbebd44a3395215fd62f594a81f2fe073996d738489fa3c27cc6677776c621`. Later commits publish their own images, tagged `sha-<full commit SHA>`.
- The tests use a fake clock and simulate Discord below the real discord.py library. No Discord server, token or production host was used.
- Not covered by automated evidence: A26 (user acceptance), A36 (upgrade and rollback between published images), and every live aspect of the remaining cases, which the plan assigns to P07–P09.
- These are the previously recorded implementation results, not fresh or independent verification and not evidence for the current candidate.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current, unaffected |
| Triage | Concluded; see amendment register |
| Specification | Current; 46 criteria unchanged |
| Plan | Current; remaining work and commissioning gates reconciled |
| Implementation | R06 completed by Claude, documentation-only delta |
| Verification | Active; ChatGPT P07; prior static review preserved; R06 review and remaining non-live evidence pending |
| Deployment | Pending; authorized single target instance and controlled commissioning, ChatGPT P08 |
| Acceptance | Pending; actual confirmation by Irina after successful commissioning |

At P07 completion report candidate/image and guidance identity, the status of each finding, executed checks and their limits, the acceptance evidence mapping, checks pending commissioning, observations and blockers, then seek human authorization for P08.

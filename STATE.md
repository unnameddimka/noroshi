# STATE.md — Current development state

**Active transition:** Intent → Specification  
**Active stage:** Specification (single-instance commissioning)  
**Transition authority:** Human project developer on 2026-12-17 accepted the decision to combine live verification with target deployment, authorized Amendment 007, publication and return to Specification.  
**Work status:** Intent unchanged. Reconcile the specification's mandatory separate pre-production test guild with the accepted single-instance commissioning approach, then reconcile the plan. Prior implementation and static verification evidence remain valid for the reviewed candidate; outstanding P07 checks remain unperformed. See [amendment register](doc/amend/STATE.md) for per-amendment status.  
**Next required transition:** Specification → Plan, on human authorization after both specifications are reconciled.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose; unchanged |
| doc/amend/007-single-instance-commissioning.md, Japanese counterpart | Accepted decision and impact |
| Existing plan, candidate 0d85e34, tests and operations | Context and retained evidence |
| doc/review/, doc/ja/review/ | Prior independent review evidence |
| METHODOLOGY.md, AGENTS.md | Current collaboration and lifecycle rules |

## Outgoing artifacts — READ-WRITE within authorized Specification work

| Artifact | Role |
|---|---|
| doc/spec.md, doc/ja/spec.md | Reconcile live verification and commissioning contract; preserve existing product behavior and verification requirements |
| doc/amend/STATE.md, doc/ja/amend/STATE.md | Factual propagation status; finalized decision record remains read-only |
| STATE.md | Factual progress, blockers and next transition; transitions on human authorization |

Do not modify intent, plan, implementation, methodology or project rules in this stage. No live guild access, credential handling, production deployment or infrastructure changes are authorized.

## Actionable pending change and blocker

The existing specification and plan require a separate pre-production test guild. The accepted change permits live Discord and target-host operational verification during controlled commissioning of the actual single target instance, which remains production after successful checks. Complete non-live prerequisites before deployment, preserve the required checks including A36, and keep unrestricted routine use and handover gated by actual commissioning evidence. No separate continuously running staging instance is required. Specification and plan reconciliation remain necessary before proceeding. No application-code or schema change is anticipated; do not redo completed implementation merely because the delivery procedure changes.

## Review evidence and outstanding verification

REV-001–REV-005 were accepted and corrected in 89f965c. ChatGPT independently inspected the source/test changes and confirmed successful CI runs 50065270189 and 50067262408. All five findings are Verified for the reviewed corrections; no new blocking findings identified in the correction diff. See Review 001 for the recheck and limitations. The reviewer did not independently run the suites or pull/run the image due to local repository/network limitations. No live Discord or independent upgrade/rollback performed. Prior review evidence is retained, not a blanket P07 sign-off. On candidate 0d85e34, ChatGPT independently inspected the warning-reuse code change, the 25 added test cases, and CI jobs in run 50080346367; the A46 delta is consistent with specification and no new finding was identified in that delta. CI for the subsequent evidence and state commits also succeeded. This was static review and CI-result inspection, not independent execution. Remaining P07 work: live Discord smoke with authorized test application/guild, independent upgrade/rollback, complete acceptance traceability, outstanding dependency/image/security checks and other remaining evidence. Deployment remains blocked pending verification and human authorization.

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
| Specification | Active; commissioning contract reconciliation pending |
| Plan | Pending remaining-work and gate reconciliation |
| Implementation | R04–R05 and prior corrections completed; no new code change anticipated |
| Verification | Prior static review complete for reviewed changes; remaining evidence pending; commissioning allocation to be reconciled |
| Deployment | Pending; separate human authorization and applicable pre-deployment prerequisites |
| Acceptance | Pending; actual confirmation by Irina |

At specification completion, report changes and outstanding propagation, then seek human authorization for the next transition.

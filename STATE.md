# STATE.md — Current development state

**Active transition:** Plan → Implementation  
**Active stage:** Implementation (R04–R05, Amendment 006 delta)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17 approving the remaining-work plan, publication and transition to Implementation.  
**Work status:** Intent unchanged; Amendment 006 integrated in both living specifications and plans. All 46 acceptance criteria mapped. Claude completed R04–R05 in 0d85e34; no open implementation blocker, new observation or amendment proposal. P07 remains incomplete, including the independent recheck of this delta. Awaiting human direction for the next transition.  
**Next required transition:** Implementation → Verification, on explicit human authorization after reporting the new candidate and evidence, subject to any required triage under the current methodology.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose; unchanged |
| doc/spec.md, doc/ja/spec.md | Integrated specification, 46 acceptance criteria |
| doc/plan.md, doc/ja/plan.md | Remaining-work plan, R04–R05 and P07–P09 |
| doc/amend/006-warning-materiality.md, doc/ja/amend/006-warning-materiality.md | Accepted change and completed upstream integration records |
| doc/obs/001-same-minute-warning.md, doc/ja/obs/001-same-minute-warning.md | Observation and concluded triage |
| METHODOLOGY.md, AGENTS.md | Current collaboration and lifecycle rules |

## Outgoing artifacts — READ-WRITE within authorized Implementation work

| Artifact | Role |
|---|---|
| Existing implementation, tests, necessary supporting assets | R04 targeted correction and R05 regression/publication |
| Existing bilingual operations/help documentation | Only changes necessary to preserve accuracy |
| doc/review/, doc/ja/review/ | Shared review responses/evidence if affected; no independent self-sign-off |
| doc/amend/006-warning-materiality.md, doc/ja/amend/006-warning-materiality.md | Factual implementation integration record |
| doc/obs/, doc/ja/obs/ | Observations, evidence and potential impact |
| STATE.md | Factual progress, release identity, blockers; transitions on human authorization |

Do not modify intent, specification, plan, methodology or project rules in this stage. Claude may complete R04–R05 without intermediate approvals. No live guild access, production deployment, credential creation or unrelated infrastructure change is authorized. The human decides whether to initiate triage of observations; any published unresolved amendment proposals follow the current methodology. Do not advance to Verification without human direction.

## Completed implementation delta and rationale

For a manual correction creating a replacement cycle, changes in full displayed JST calendar date/minute, probable attribute, or recovery of a suspended timer require independent eligibility in the normal warning window. Otherwise reuse a durably recorded successful warning; absent recorded success, normal eligibility remains. Retain exact-second scheduling, ordinary no-op, actual-defeat, automatic advancement, confirmation and durable delivery rules. Avoid redundant role pings for hidden-second adjustments while making certainty changes meaningful. No schema or UI change anticipated.

R04 (done): tightened the existing manual-correction delivery reuse condition and added tests for A46 and affected contracts. R05 (done): full regression, exact new candidate, CI, immutable published image and anonymous pull, recorded below. Completed R01–R03 and prior review fixes are not scheduled anew. P07 must independently recheck the delta and remaining evidence; live Discord, independent upgrade/rollback, complete acceptance evidence and production prerequisites remain pending.

## Review evidence and outstanding verification

REV-001–REV-005 were accepted and corrected in 89f965c. ChatGPT independently inspected the source/test changes and confirmed successful CI runs 50065270189 and 50067262408. All five findings are Verified for the reviewed corrections; no new blocking findings identified in the correction diff. See Review 001 for the recheck and limitations. The reviewer did not independently run the suites or pull/run the image due to local repository/network limitations. No live Discord or independent upgrade/rollback performed. Prior review evidence is retained, not a blanket P07 sign-off. Recheck affected behavior and regressions after Amendment 006. Deployment remains blocked pending verification and human authorization.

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
| Triage | Concluded; OBS-001 accepted as Amendment 006 |
| Specification | Current; bilingual integration complete; 46 acceptance criteria |
| Plan | Current; remaining-work delta, all 46 criteria mapped |
| Implementation | R04–R05 and prior corrections completed by Claude; awaiting human decision |
| Verification | Five findings Verified on 89f965c; P07 incomplete; independent recheck of delta and remaining evidence |
| Deployment | Pending; separately authorized manual Hetzner deployment |
| Acceptance | Pending; actual confirmation by Irina |

At implementation completion, report candidate identity, tests/results, observations and blockers, then seek human authorization for the next transition.

# STATE.md — Current development state

**Active transition:** Intent → Specification  
**Active stage:** Specification (Amendment 006 integration)  
**Transition authority:** Human project developer on 2026-12-17 concluded triage of OBS-001, accepted Amendment 006 and explicitly authorized publication and return to Specification.  
**Work status:** Intent unchanged. Amendment 006 accepted; both active specifications await integration. Plan and implementation propagation pending. Prior local review cycle completed for its five findings; P07 as a whole remains incomplete.  
**Next required transition:** Specification → Plan, on explicit human authorization after both living specifications are reconciled.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose; unchanged |
| doc/amend/006-warning-materiality.md, doc/ja/amend/006-warning-materiality.md | Accepted change and impact assessment |
| doc/obs/001-same-minute-warning.md, doc/ja/obs/001-same-minute-warning.md | Observation and concluded triage |
| doc/review/001-candidate-8c531dc.md, doc/ja/review/001-candidate-8c531dc.md | Completed static recheck of the five local findings |
| Existing plan, candidate 89f965c, tests and operations | Read-only context for reconciliation |
| METHODOLOGY.md, AGENTS.md | Current collaboration and lifecycle rules |

## Outgoing artifacts — READ-WRITE within authorized Specification work

| Artifact | Role |
|---|---|
| doc/spec.md, doc/ja/spec.md | Integrate the accepted contract and acceptance coverage |
| doc/amend/006-warning-materiality.md, doc/ja/amend/006-warning-materiality.md | Factual integration record |
| STATE.md | Factual progress and remaining propagation; transitions on human authorization |

Do not modify intent, plan, implementation, methodology or project rules in this stage. No live guild access, production deployment, credential creation or unrelated infrastructure change is authorized.

## Pending propagation and rationale

Amendment 006 is accepted, not yet integrated. For a manual correction creating a replacement cycle, materiality for notifications is a change in the full displayed JST calendar date/minute, probable attribute, or recovery of a suspended timer. Material changes have independent eligibility in the normal warning window. Otherwise a recorded successful warning may satisfy the replacement cycle; absent successful delivery, normal eligibility remains. Retain all exact-second scheduling, ordinary no-op, actual-defeat, automatic advancement, confirmation and durable delivery rules. Avoid redundant role pings for hidden-second adjustments while making certainty changes meaningful. No schema or UI change anticipated.

Specification: clarify §4 and correction relationship, add acceptance coverage. Plan: remaining delta only. Implementation: tighten existing manual-correction delivery reuse condition, extend tests, run regression and publish corrected candidate. Verification: check affected behavior and prior evidence; live Discord, independent upgrade/rollback, complete acceptance evidence and production prerequisites remain pending. The 45 existing acceptance criteria remain binding until specification integration adds coverage.

## Review evidence and outstanding verification

REV-001–REV-005 were accepted and corrected in 89f965c. ChatGPT independently inspected the source/test changes and confirmed successful CI runs 50065270189 and 50067262408. All five findings are Verified for the reviewed corrections; no new blocking findings identified in the correction diff. See Review 001 for the recheck and limitations. The reviewer did not independently run the suites or pull/run the image due to local repository/network limitations. No live Discord or independent upgrade/rollback performed. Prior review evidence is retained, not a blanket P07 sign-off. Recheck affected behavior and regressions after Amendment 006. Deployment remains blocked pending verification and human authorization.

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
| Specification | Active; bilingual integration pending |
| Plan | Pending remaining-work delta |
| Implementation | Prior corrections complete; Amendment 006 delta pending |
| Verification | Five findings Verified on 89f965c; P07 incomplete, recheck affected behavior on next candidate |
| Deployment | Pending; separately authorized manual Hetzner deployment |
| Acceptance | Pending; actual confirmation by Irina |

At specification completion, report changes and remaining propagation; the human authorizes the next stage.

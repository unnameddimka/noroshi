# STATE.md — Current development state

**Active transition:** Implementation → Verification  
**Active stage:** Verification (P07, recheck after Review 001)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17 to record the move back to Verification after the Review 001 correction report.  
**Work status:** Claude accepted and corrected all five findings of Review 001 in 89f965c and answered them in the review. The independent recheck has not started. P07 incomplete.  
**Next required transition:** On human authorization: Verification → Implementation if corrections are needed, or Verification → Deployment after the P07 gate. Triage only if separately directed by the human or if amendments have been published.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose and requirements |
| doc/spec.md, doc/ja/spec.md | Integrated technical specification, 45 acceptance criteria |
| doc/plan.md, doc/ja/plan.md | Existing delivery plan and P07 correction gate |
| Candidate implementation | Commit 89f965c with its source, tests, migrations, packaging, CI and operations guides; image identity below |
| METHODOLOGY.md, AGENTS.md | Current project collaboration and lifecycle rules |
| doc/obs/001-same-minute-warning.md, doc/ja/obs/001-same-minute-warning.md | Separate observation, not an accepted amendment |

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| doc/review/, doc/ja/review/ | Shared review: recheck of REV-001–REV-005 against 89f965c, new findings, preserved earlier rounds |
| Verification evidence and STATE.md factual progress | Results for the acceptance cases with command, commit/image identity; pending live and operational cases |
| doc/obs/, doc/ja/obs/ | Additional observations if discovered; not changes to active contracts |
| doc/amend/, doc/ja/amend/ | Amendment proposals, if a contract itself proves wrong |

P07 follows the plan. The independent reviewer is ChatGPT; Claude wrote the implementation and the corrections and does not mark findings Verified. Corrections of the implementation require a return to Implementation directed by the human. No Triage has been initiated for OBS-001. Do not modify intent, specification, plan, methodology or project rules in this stage. No live guild access, production deployment, credential creation or unrelated infrastructure change is authorized.

## Review and outstanding verification

- Review 001: REV-001 pending non-appearance retargeting (High); REV-002 unchanged deleted/unpinned panel (High); REV-003 duplicate relocation (High); REV-004 stale alert dispatch clock (Medium); REV-005 feedback/relocation race (Medium). All marked Resolved by the implementer, none disputed, none Verified yet.
- OBS-001: same-minute warning reuse; not acted upon; human decision on triage remains pending. It is not an accepted amendment or an instruction to change the contract. No automatic triage.
- Reviewer independently confirmed successful CI run 50056403121 for 8c531dc, but did not independently execute the full suite, pull/run the image, conduct live Discord tests or complete independent upgrade/rollback and acceptance evidence. The findings are static-analysis scenarios, not executed reproductions.
- Responses are in the review; the new candidate is recorded below. P07 then rechecks findings and the corrected candidate. Live testing requires separately authorized test guild/application/token; independent upgrade/rollback, remaining acceptance evidence and production deployment prerequisites are pending. Deployment remains blocked.

## Implementation evidence (current candidate, Review 001 corrections)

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
| Intent, Specification, Plan | Current; unchanged |
| Triage | Not initiated for OBS-001 |
| Implementation | Review 001 corrections completed by Claude |
| Verification | Active; P07 recheck of 89f965c not started; independent reviewer ChatGPT |
| Deployment | Pending; separately authorized manual Hetzner deployment |
| Acceptance | Pending; actual confirmation by Irina |

At verification completion, report the status of each finding, candidate identity, executed checks, pending live cases, observations and blockers. The human directs the next transition. The shared review records implementer responses and independent verification; a passing build does not authorize deployment.

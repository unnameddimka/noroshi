# STATE.md — Current development state

**Active transition:** Implementation → Verification  
**Active stage:** Verification (P07)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17 to record the move to Verification after the R01–R03 completion report.  
**Work status:** R01–R03 completed by Claude; candidate commit 8c531dc. No unresolved amendments, so Triage was not required. P07 has not started.  
**Next required transition:** Verification → Triage if unresolved amendments have been published; otherwise Verification → Deployment, on explicit human instruction after the P07 gate.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose and requirements |
| doc/spec.md, doc/ja/spec.md | Integrated technical specification, 45 acceptance criteria |
| doc/plan.md, doc/ja/plan.md | Remaining-work plan: R01–R03 and P07–P09 |
| Candidate implementation | Commit 8c531dc with its source, tests, migrations, packaging, CI and operations guides; image `ghcr.io/unnameddimka/noroshi@sha256:e1b5ed98903e1c35921f3986c0805aab6696b1ede7b8400358db43ad4c6051a5` |
| METHODOLOGY.md, AGENTS.md | Project collaboration and lifecycle rules |

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| Verification evidence and independent review findings | Results for the 45 acceptance cases with command, commit/image identity and severity of findings; factual summary in this file |
| doc/amend/, doc/ja/amend/ | Amendment proposals and factual propagation records |

P07 follows the plan. The independent review is performed by ChatGPT; Claude wrote the implementation and does not sign off its own work. Corrections of blocking findings, as foreseen by P07, are made on the developer's direction and produce a new candidate identity with rerun checks. Live tests require a separate authorized test guild, test application and token; until these are provided, live cases stay pending. No live Discord guild access, production deployment, credential creation or unrelated infrastructure change is authorized by this stage alone.

## Remaining verification scope (P07)

- Run all automated suites and record evidence for the acceptance cases at their designated stages, distinguishing simulated, live and pending results.
- Independent review of the entire candidate, including feedback cleanup, both command names, workflow security, image and Compose.
- Live smoke test in an authorized test guild, with Japanese and English commands.
- Independent confirmation of upgrade and rollback between identifiable images (A36).

## Pending changes and blockers

No known pending upstream amendment propagation. Amendments 004 and 005 are incorporated in both active specifications and plans, and implemented in the current candidate. The intent is unchanged. Current specification and plan suffice without historical amendment records.

All 45 specification acceptance cases are mapped to remaining work. Independent review, live Discord smoke, production deployment and actual user acceptance remain pending. Live testing requires authorized application/guild access and appropriate credentials; host architecture, resources and deployment inputs must still be verified. Preserve earlier evidence without treating it as proof of the amended behavior.

## Implementation evidence (current candidate)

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
| Intent | Current |
| Triage | Completed for 004 and 005 |
| Specification | Current; 45 acceptance criteria |
| Plan | Current; remaining-work plan, all 45 criteria mapped |
| Implementation | Completed by Claude; R01–R03 and prior P01–P06 |
| Verification | Active, not started; P07 independent review by ChatGPT and authorized live tests |
| Deployment | Pending; P08 separately authorized manual Hetzner deployment by ChatGPT |
| Acceptance | Pending; P09 actual confirmation by Irina |

At verification completion, report findings, candidate identity, executed checks/results, pending live cases, new amendments and blockers. The human directs Triage or Deployment as applicable. Existing evidence and publication do not establish independent verification, live testing, deployment or user acceptance.

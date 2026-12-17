# STATE.md — Current development state

**Active transition:** Plan → Implementation  
**Active stage:** Implementation  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17, following reconciliation of the specification and plan.  
**Work status:** P01–P06 implemented with automated tests by Claude on 2026-12-17; awaiting the human decision on the next transition. Nothing has been independently reviewed, tested live or deployed.  
**Next required transition:** Implementation → Verification, only upon explicit human instruction after the implementation gate is satisfied.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md | Current product purpose and requirements |
| doc/ja/intent.md | Japanese counterpart |
| doc/spec.md | Current technical specification and 40 acceptance criteria |
| doc/ja/spec.md | Japanese counterpart |
| doc/plan.md | Current reconciled implementation and delivery plan |
| doc/ja/plan.md | Japanese counterpart |
| METHODOLOGY.md, AGENTS.md | Governing process and project rules |

All upstream inputs are protected. A defect or proposed change to them requires an amendment and the appropriate human-directed return; do not silently edit them.

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| src/noroshi/, migrations/ | Application implementation and database migrations |
| tests/ | Unit, integration, contract and container tests |
| pyproject.toml and dependency lock/pins | Packaging, development and test dependencies |
| Dockerfile, compose.yaml, .dockerignore, .gitignore, .env.example | Container, local configuration and reproducible build assets |
| .github/workflows/ | Authorized CI and GHCR publication workflow |
| doc/operations.md, doc/ja/operations.md | Bilingual operations documentation |
| Implementation-supporting artifacts and test/build evidence | Necessary subordinate outputs within P01–P06 |
| doc/amend/, doc/ja/amend/ | Amendment proposals at any level and factual propagation records |

Paths follow the proposed plan layout; implementation-specific refinements are allowed within the authorized scope and the current contracts. New or modified product documentation must follow the bilingual rules in AGENTS.md.

Claude is the implementer. Execute P01–P06 autonomously, including their tests, local/CI checks, reproducible image build and authorized GHCR publication. Automated regression suites and their evidence may be produced during implementation; this does not authorize an independent verification-stage sign-off. Do not request approval for routine bounded engineering decisions. Escalate material uncertainties, conflicts, unsafe actions or decisions requiring human access or consent.

No production host changes, production deployment, credential creation, live Discord guild access, independent verification sign-off or lifecycle transition is authorized merely by this state. Factual progress, test results and blockers may be recorded here without expanding permissions. Changes to process rules or active stage require explicit human direction.

## Pending changes and blockers

**Pending amendment 004 — temporary feedback in the panel channel** (earliest affected stage: Specification; then Plan). The bot deletes its own public success messages in the panel's channel after a configurable time, by default five minutes; messages in other channels, alerts and administrator notices stay. The developer chose this behavior before implementation. It is implemented and tested, refines a point the specification leaves open and contradicts no current requirement, so it blocks no work. The bilingual specifications and plans still need to describe it.

**Outdated status remark:** line 3 of both specifications still says that implementation is not yet authorized. Implementation was authorized here; the remark needs correction when the specifications are next opened.

All three earlier agreed changes concerning pending actions, short JST time input and manual minute-precision confirmation comparisons are integrated into the active bilingual specifications and plans. The intent is unaffected. The current artifacts are sufficient without the amendment archive.

Independent review, live testing and deployment remain to be performed. Record any newly discovered requirement inconsistency or pending amendment here with its substantive summary and earliest affected stage; block dependent work until reconciled.

Live Discord testing and deployment require actual authorized application/guild access and deployment inputs. GHCR publication works and the image can be pulled without a login. Host architecture and resource limits must still be validated as prescribed by the plan; images are built for linux/amd64 and linux/arm64. These are not claims of currently verified infrastructure or credentials.

## Implementation evidence

| Package | Commit | Result |
|---|---|---|
| P01 Foundation | 2b61547 | CI passed |
| P02 Domain rules | ccfc52f | Local checks passed; covered again by every later CI run |
| P03 Persistence and use cases | 24baf8a | CI passed |
| P04 Discord interface | 76549d4 | Local checks passed; covered again by every later CI run |
| P05 Workers and runtime | 03b9bf2 | CI passed |
| P06 Container, release pipeline, operations guide | cd9f536 | CI passed, image published |

- Checks at cd9f536, locally and in CI: formatting, lint, strict type check, 369 unit, integration and contract tests, and 6 container tests (image inspection, restrictions, backup, restore, container replacement, graceful stop, single instance).
- Published image for cd9f536: `ghcr.io/unnameddimka/noroshi@sha256:b7bbebd44a3395215fd62f594a81f2fe073996d738489fa3c27cc6677776c621`. Later commits publish their own images, tagged `sha-<full commit SHA>`.
- The tests use a fake clock and simulate Discord below the real discord.py library. No Discord server, token or production host was used.
- Not covered by automated evidence: A26 (user acceptance), A36 (upgrade and rollback between published images), and every live aspect of the remaining cases, which the plan assigns to P07–P09.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current |
| Specification | Current; 40 acceptance criteria |
| Plan | Current; all 40 criteria mapped |
| Implementation | Active; Claude; P01–P06 completed with automated evidence below; gate assessment by the human developer pending |
| Verification | Pending; automated evidence from Claude, independent review by ChatGPT; live tests subject to authorized access |
| Deployment | Pending; manual Hetzner deployment by ChatGPT, separately authorized |
| Acceptance | Pending; actual confirmation by Irina |

On completion, the implementer must report the candidate commit/image identity, executed checks and results, unresolved issues and any blockers. The human developer alone directs the next lifecycle transition. Do not claim independent review, live smoke testing, deployment or user acceptance before the corresponding work and evidence exist.

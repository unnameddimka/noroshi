# STATE.md — Current development state

**Active transition:** Plan → Implementation  
**Active stage:** Implementation  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17, following reconciliation of the specification and plan.  
**Work status:** Authorized implementation; no implementation work or test execution claimed complete by this transition.  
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

No known pending upstream amendment propagation. All three agreed changes concerning pending actions, short JST time input and manual minute-precision confirmation comparisons are integrated into the active bilingual specifications and plans. The intent is unaffected. The current artifacts are sufficient without the amendment archive.

Implementation, test execution and independent review remain to be performed. Record any newly discovered requirement inconsistency or pending amendment here with its substantive summary and earliest affected stage; block dependent work until reconciled.

Live Discord testing and deployment require actual authorized application/guild access and deployment inputs. GHCR access, host architecture and resource limits must be validated as prescribed by the plan. These are not claims of currently verified infrastructure or credentials.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current |
| Specification | Current; 40 acceptance criteria |
| Plan | Current; all 40 criteria mapped |
| Implementation | Active; Claude; P01–P06 and associated automated tests/builds authorized |
| Verification | Pending; automated evidence from Claude, independent review by ChatGPT; live tests subject to authorized access |
| Deployment | Pending; manual Hetzner deployment by ChatGPT, separately authorized |
| Acceptance | Pending; actual confirmation by Irina |

On completion, the implementer must report the candidate commit/image identity, executed checks and results, unresolved issues and any blockers. The human developer alone directs the next lifecycle transition. Do not claim independent review, live smoke testing, deployment or user acceptance before the corresponding work and evidence exist.

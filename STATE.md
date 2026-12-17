# STATE.md — Current development state

**Active transition:** Specification → Plan  
**Active stage:** Planning (amendment reconciliation)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17 to integrate both accepted amendments, publish and advance the stage.  
**Work status:** Amendments 004 and 005 integrated into both specifications; plan reconciliation pending. Prior implementation and evidence preserved.  
**Next required transition:** Plan → Implementation, on explicit human instruction after plan reconciliation and gate assessment. If new unresolved amendments are published, Triage takes priority.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Current product purpose and requirements; unchanged |
| doc/spec.md, doc/ja/spec.md | Current integrated technical specification; 45 acceptance criteria |
| METHODOLOGY.md, AGENTS.md | Project collaboration and lifecycle rules |

Existing implementation, tests, release assets and operations documentation remain read-only reference artifacts during Planning. The current specifications are authoritative. The accepted changes are summarized below independently of historical records.

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| doc/plan.md, doc/ja/plan.md | Reconciled bilingual implementation and delivery plan |
| doc/amend/, doc/ja/amend/ | Amendment proposals and factual propagation records |

Reconcile the plan and acceptance traceability with the current specification, preserving the existing nine work packages and prior evidence where applicable. Distinguish the already implemented behavior that needs reconciliation from the new implementation delta. The user decides when to integrate the plan and advance to Implementation. No product intent, specification, code, tests, configuration or operations documentation changes are authorized by Planning. Subsequent implementation, verification, live testing and deployment retain their separate scopes. Record factual progress and any new amendments or blockers; lifecycle transitions remain human-directed within the available project permissions.

## Pending changes and blockers

### Amendment 004 — temporary feedback in the panel channel

Accepted at triage and integrated in both active specifications (D14, sections 3.2, 3.4, 5 and 6; revised A21–A22 and new A41–A43). Prefer separate panel and notification channels, independently configured; they may be the same channel. Only recorded bot-owned public success feedback for player actions posted in the current panel channel is deleted at or after the configured lifetime from posting. Default 300 seconds, valid whole seconds 10–86400 inclusive, no disable setting. Other feedback, alerts, administrator notices, primary panel, pins and unrelated messages remain; audit and timer state are preserved. Durable cleanup retains due time and original message identity through restart/relocation, retries transient failures with bounded work, treats already absent messages as complete and isolates failures. No additional broad deletion permission or channel purge.

Plan impact: P01, P03–P07 and acceptance traceability. Previously implemented and tested according to Claude; reconcile the precise contract, configuration, migration, worker behavior, operations guidance and evidence during downstream work. Preserve prior evidence without assuming it proves the clarified contract.

### Amendment 005 — English aliases for Japanese slash commands

Accepted at triage and integrated in both active specifications (D15, sections 3 and 5, A44–A45). Register 24 simultaneous names for 12 operations independently of Discord locale. English names are /next, /list, /defeat, /correct, /missed, /add, /edit, /remove, /channel, /role, /panel, /help; retain all Japanese names. English parameters and descriptions are English; exact parameter correspondence and common semantics are defined in specification section 3.1. Both routes share logical handlers, authorization, validation, autocomplete, confirmation, idempotency and side effects. Japanese responses, dashboards, errors, alerts and help remain; help lists both names.

Plan impact: P04, P06 operations documentation, P07 and relevant acceptance traceability. English aliases remain unimplemented in the prior candidate. Add the necessary Discord adapter, help, contract/regression tests and operations examples during authorized implementation.

### Remaining reconciliation

- Specifications are current; obsolete implementation-authorization status headings have been removed. Intent, plan and implementation were not changed at Specification.
- Reconcile all 45 acceptance criteria in both plans, preserving all prior cases and accounting for revised A21–A22 and new A41–A45. Review relevant Japanese-only command wording, feedback lifecycle, deployment configuration and verification evidence.
- Retain the prior P01–P06 work and reconcile the delta after Planning. Independent Verification must evaluate the reconciled candidate, not the previous candidate against superseded requirements.
- No known new unresolved amendment has been introduced at this stage. Independent review, live Discord testing and deployment remain pending. Actual authorized application/guild access and deployment inputs are required. GHCR anonymous pull and linux/amd64 and linux/arm64 builds were previously reported; host architecture and resource limits still need validation.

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
- These are the previously recorded implementation results, not fresh or independent verification and not evidence for the new English aliases.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current; unchanged |
| Triage | Completed for 004 and 005 |
| Specification | Reconciled; 45 acceptance criteria |
| Plan | Active; bilingual reconciliation pending |
| Implementation | Prior P01–P06 complete; Claude; reconcile and implement delta after Plan authorization |
| Verification | Pending; independent review by ChatGPT; live tests subject to authorized access |
| Deployment | Pending; manual Hetzner deployment by ChatGPT, separately authorized |
| Acceptance | Pending; actual confirmation by Irina |

At completion of Planning, report the reconciled plan, acceptance traceability, remaining implementation delta and any new amendments or blockers. Prior automated results are not fresh implementation or verification evidence. Do not claim independent review, live testing, deployment or acceptance before the corresponding work and evidence exist.

# Amendment 007 — Single-instance commissioning in the target Discord guild

**Date:** 2026-12-17  
**Scope:** Technical specification, delivery plan and remaining verification/deployment procedure; product intent unchanged.  
**Decision at triage:** Accepted by the human developer.  
**Related decisions:** Amendment 002 (containerized deployment) and the existing verification and delivery gates.

## Context and rationale

The existing specification requires a live smoke test in an authorized test guild before production, and the plan requires a separate test application/token and isolated test deployment. The candidate already has deterministic fake-clock and Discord adapter coverage, successful automated regression and container checks, and independent static review of the recent changes. Live Discord and independent operational evidence remain outstanding.

The developer considers a separate staging instance disproportionate for this small, single-guild bot and has chosen to combine live verification with deployment of the actual target instance. The objective is to avoid additional staging infrastructure, not to waive verification or weaken isolation, permissions, backup or rollback requirements.

## Accepted change

- Deploy one Noroshi application instance using the approved image and the actual authorized Discord application and target guild. A separate staging instance, test application/token or test guild is not required.
- Retain the pre-deployment review gate for checks that can be performed without a live installation: candidate identity, applicable automated evidence, independent code review, outstanding dependency/image/security review and acceptance traceability. Explicitly identify live and operational checks that will be completed during commissioning rather than reporting them as passed.
- Perform the outstanding live Discord checks and target-host operational verification as part of controlled commissioning of the target instance, before unrestricted routine use and handover. Use authorized test actions and clearly identified temporary data as necessary; coordinate actions that send alerts or modify guild configuration. Remove temporary data using supported procedures without deleting genuine user data or audit history.
- Preserve backup/restore, upgrade and rollback requirements, including A36. Where an isolated operational check is necessary, use temporary data and a bounded sequential maintenance/test procedure rather than a second continuously running staging service. Do not share an active database between instances, perform a destructive drill on live player data, or describe a first installation as proof of an upgrade.
- After successful commissioning, keep the same deployed instance, application, guild and persistent data as production. No second deployment is required merely to change its designation. Record the actual evidence and any remaining blockers; do not claim readiness or user acceptance before their applicable gates.
- If commissioning exposes a defect that prevents readiness, stop or restrict affected operation, preserve data and evidence, and return to the applicable correction or amendment cycle with human direction. User acceptance remains a separate decision by Irina.

Existing deterministic test coverage, independent review requirements, least privilege, secret handling, single-instance protection, image identity, backup retention, recovery and protection of unrelated Hetzner services remain unchanged. The amendment changes where and when live and operational checks are completed, not the required product behavior.

## Alternatives considered

- Maintain a separate staging deployment and test guild: rejected by the developer as unnecessary infrastructure and operational overhead for this product.
- Skip live and operational verification: not the accepted change. The checks remain necessary; their execution is moved into controlled commissioning of the target instance.

## Impact and propagation

| Artifact/stage | Accepted impact |
|---|---|
| Intent | None. |
| Specification | Earliest affected stage. Replace the mandatory separate pre-production test-guild requirement with controlled commissioning in the authorized target guild; retain all applicable verification, security, recovery and acceptance requirements. |
| Plan | Reconcile P07 and P08: complete non-live prerequisites before deployment and perform outstanding live/target operational checks during commissioning, before ordinary use and acceptance. Keep only remaining work. |
| Implementation | No application-code or schema change anticipated. Reuse the reviewed candidate unless reconciliation reveals a real discrepancy. |
| Verification | Retain prior evidence and complete remaining independent checks; distinguish pre-deployment evidence from live/operational evidence collected during commissioning. |
| Deployment | One target instance. Connect the actual authorized Discord application and guild, verify during commissioning, then retain it as production without a separate staging instance. |
| Acceptance | Unchanged; Irina confirms actual product suitability after commissioning. |

The developer accepted this change on 2026-12-17 and directed publication and return to Specification. This decision does not itself authorize accessing credentials, changing a live guild or deploying infrastructure before the applicable stage authorization.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen; subsequent integration and verification progress belongs in the register.

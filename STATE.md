# STATE.md — Current development state

**Active transition:** Intent → Specification  
**Active stage:** Specification  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17.  
**Work status:** Ready for authorized specification integration; downstream propagation pending.  
**Next required transition:** Specification → Plan, only upon explicit human instruction.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md | Current product purpose and requirements |
| doc/ja/intent.md | Japanese counterpart |
| doc/plan.md | Existing downstream plan, frozen until its own stage is authorized |
| doc/ja/plan.md | Japanese counterpart of frozen plan |
| METHODOLOGY.md, AGENTS.md | Governing process and project rules |

The plan is listed as a frozen reference, not as an upstream authority over the specification. All other product artifacts, implementation assets and external systems are outside the current write scope unless explicitly authorized.

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| doc/spec.md | Current technical specification, including updated acceptance criteria |
| doc/ja/spec.md | Synchronized Japanese specification |
| doc/amend/003-pending-actions-and-time-input.md | Historical amendment and propagation record |
| doc/ja/amend/003-pending-actions-and-time-input.md | Japanese historical counterpart |

New amendment proposals at any level may be published under the amendment directories, with matching Japanese records. Factual progress and blockers may be recorded here without changing the active transition or authorization. Changes to protected inputs, plan, code, CI configuration, infrastructure or process rules are not authorized by this state. Wait for an explicit instruction to integrate the pending change; setting the stage does not itself execute or approve artifact edits outside the requested work.

## Pending change and required reconciliation

**Amendment 003 — Pending actions and short time input.** Recorded in commit ce2b82f49af8e550b8b329fc07c501eca4d767d3. Earliest affected stage: Specification. Intent is unchanged.

The pending content is summarized here independently of the historical archive:

- Preserve pending selections, time input and confirmations across automatic advancement alone when they still refer to the current occurrence or the most recent automatically advanced occurrence. Human mutations or advancement beyond that occurrence invalidate stale actions. Apply accepted actions atomically to the current state, rechecking permissions, confirmation conditions, user/guild/boss/payload binding, 120-second expiry, single use and interaction idempotency. Require a new confirmation for any newly applicable unconfirmed condition.
- Accept 24-hour JST HH:MM in addition to YYYY-MM-DD HH:MM. For defeat input, resolve the most recent matching time not in the future; for next appearance, resolve the next upcoming matching time. Keep the full form for arbitrary dates including past appearance estimates. Resolve at input receipt and show the full interpreted JST date and time.
- Proposed engineering refinement: for manually entered defeat times compare at minute precision for early-defeat and last-known-defeat confirmation conditions; equal appearance minute is not early, equal last-defeat minute still needs confirmation. Keep second precision for storage, scheduling and now-reports. This refinement has been reviewed favorably, but the archive records it as proposed alongside the two explicitly selected options; confirm it as part of the specification integration rather than claiming prior explicit approval.

Specification sections 2, 2.2, 3.1, 3.2, 3.4, 6 and 8 are expected to require reconciliation. Verify all affected contracts, examples, acceptance cases and the Japanese counterpart. The plan must then be updated at its own authorized stage, including affected implementation tasks and test traceability. If the historical archive is unavailable, this summary and the active documents are sufficient to identify the work and blocker.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current; not affected |
| Specification | Active; Amendment 003 integration pending |
| Plan | Existing plan frozen; reconciliation pending after specification |
| Implementation | Blocked until affected specification and plan are reconciled and implementation is authorized |
| Verification | Pending; independent review required |
| Deployment | Pending; separately authorized manual Hetzner deployment |
| Acceptance | Pending; actual user confirmation required |

Implementation is assigned to Claude when authorized; independent review and subsequent deployment are assigned to ChatGPT, subject to access and separate authorization. Internal implementation steps may be executed autonomously within the approved plan. The human developer alone directs lifecycle transitions.

Do not clear the propagation blocker merely because an amendment has been published, or because the active stage was changed. Do not switch to Planning without explicit instruction.

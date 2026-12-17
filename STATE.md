# STATE.md — Current development state

**Active transition:** Specification → Plan  
**Active stage:** Planning  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17, following approval and specification integration of all three Amendment 003 changes.  
**Work status:** Specification reconciled; existing plan requires authorized integration.  
**Next required transition:** Plan → Implementation, only upon explicit human instruction after reconciliation.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md | Current product purpose and requirements |
| doc/ja/intent.md | Japanese counterpart |
| doc/spec.md | Current integrated technical specification and acceptance criteria |
| doc/ja/spec.md | Japanese counterpart |
| METHODOLOGY.md, AGENTS.md | Governing process and project rules |

All other product artifacts, implementation assets and external systems are outside the current write scope unless explicitly authorized.

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| doc/plan.md | Reconciled implementation and delivery plan |
| doc/ja/plan.md | Synchronized Japanese plan |
| doc/amend/003-pending-actions-and-time-input.md | Historical amendment and propagation record |
| doc/ja/amend/003-pending-actions-and-time-input.md | Japanese historical counterpart |

New amendment proposals at any level may be published under the amendment directories, with matching Japanese records. Factual progress and blockers may be recorded here without changing the active transition or authorization. Changes to protected inputs, code, CI configuration, infrastructure or process rules are not authorized by this state. Wait for explicit instruction to integrate the plan; switching the stage does not itself execute or approve unrequested artifact edits.

## Pending change and required reconciliation

**Amendment 003 — Pending actions and short time input.** All three changes approved and integrated into the active bilingual specifications. Intent is unchanged. The existing plan has not yet been updated. The active specification is authoritative; the following summary records the pending plan work independently of the historical archive.

- Preserve pending player selections, time input and confirmations across automatic advancement alone when they still refer to the current or latest automatically advanced occurrence. Bind to the original occurrence and durable human-mutation marker or equivalent evidence. Intervening human mutations (including same-player/admin), deletion or advancement beyond the bound occurrence invalidate the action. Validate against current state atomically using the current revision; recheck authorization and confirmation conditions, require confirmation for newly applicable conditions or materially changed meaning, preserve original resolved time and target, expiry and idempotency.
- Accept 24-hour JST HH:MM and YYYY-MM-DD HH:MM for defeat, correction and registration as applicable. Short defeat input is the latest matching nonfuture instant; short appearance input is the earliest strictly future matching instant, even at exact equality. Resolve at receipt and freeze across confirmation/retry, show full date/time and explain both forms.
- Compare manually entered defeat times at JST calendar-minute precision for confirmation decisions, including the late-report exception. Equal appearance minute is not early; equal last actual defeat minute still requires confirmation. Now-reports, storage, future-time validation and scheduling retain second precision.

Reconcile the plan's domain/time, persistence/application, Discord interaction, worker/concurrency and verification tasks as applicable (P02–P05, P07); update acceptance traceability for revised A14–A15 and new A37–A40, preserving all other acceptance coverage. Ensure no stale strict revision-only or full-format-only instructions contradict the current specification. The active specification now contains D12–D13 and 40 acceptance cases. Independent review of the document changes remains pending; do not claim tests or implementation have been completed.

## Gates and responsibilities

| Stage | Status |
|---|---|
| Intent | Current; not affected |
| Specification | Amendment 003 integrated in both languages |
| Plan | Active; reconciliation pending |
| Implementation | Blocked until plan is reconciled and implementation is authorized |
| Verification | Pending; independent review required |
| Deployment | Pending; separately authorized manual Hetzner deployment |
| Acceptance | Pending; actual user confirmation required |

Implementation is assigned to Claude when authorized; independent review and subsequent deployment are assigned to ChatGPT, subject to access and separate authorization. Internal implementation steps may be executed autonomously within the approved plan. The human developer alone directs lifecycle transitions.

Do not clear the propagation blocker merely because the specification has been updated or the active stage was changed. Do not switch to Implementation without explicit instruction.

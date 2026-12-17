# STATE.md — Current development state

**Active transition:** Triage → Specification  
**Active stage:** Specification (amendment reconciliation)  
**Transition authority:** Explicit instruction from the human project developer on 2026-12-17, after completion of implementation and triage of Amendments 004 and 005. The decision to return to Specification was made in dialogue.  
**Work status:** P01–P06 previously implemented with automated tests by Claude. Triage completed; Amendments 004 and 005 accepted for propagation. Specification reconciliation is now authorized and pending. No independent review, live testing or deployment has been completed.  
**Next required transition:** Specification → Plan, only upon explicit human instruction after the specification is reconciled and its gate is satisfied. If new unresolved amendments are published, Triage takes priority under METHODOLOGY.md.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| doc/intent.md | Current product purpose and requirements; unaffected by both amendments |
| doc/ja/intent.md | Japanese counterpart |
| METHODOLOGY.md, AGENTS.md | Governing process and project rules |

The existing plan, implementation, tests, release assets and operations documentation are read-only reference artifacts during Specification. They retain their existing evidence but are not yet reconciled with the amended requirements. The amendment archive is historical context, not an active contract; the substantive accepted changes are recorded below.

## Outgoing artifacts — READ-WRITE within authorized work

| Artifact | Role |
|---|---|
| doc/spec.md | Integrated technical specification, including accepted changes and acceptance criteria |
| doc/ja/spec.md | Complete, semantically equivalent Japanese counterpart |
| doc/amend/, doc/ja/amend/ | Amendment proposals and factual propagation records |

Reconcile the bilingual specifications with Amendments 004 and 005, remove the obsolete implementation-authorization status remark, preserve unrelated requirements and identifiers, and review consistency with intent and between languages. Keep accepted requirements in the active specification, not merely in references to amendment records. Report the resulting specification and its downstream impact for the human's decision on the next transition.

Do not edit intent, plan, code, tests, configuration or operational documentation during Specification. Do not independently authorize Plan, Implementation, Verification, live Discord access, deployment or acceptance. The human alone directs lifecycle transitions. Factual progress may be recorded without expanding permissions.

## Pending changes and blockers

### Amendment 004 — temporary feedback in the panel channel

**Triage:** Accepted, 2026-12-17. Earliest affected stage: Specification. Intent unaffected. Separate panel and notification channels are the recommended organization; their settings remain independent and may designate the same channel.

Public successful player-action feedback is posted in the interaction channel. When that channel is the current panel channel, the bot records and deletes its own qualifying messages after a configurable duration (default 300 seconds; implemented range 10–86400 seconds, no disable setting). Feedback in other channels stays. Alerts and administrator notices stay wherever sent. Preserve audit history and the primary panel. Store pending cleanup durably; resume and retry transient failures after restart. Previously recorded cleanup remains applicable after panel relocation; a message already deleted is a completed cleanup. No additional Discord permission is required; never delete unrelated messages or pins.

Specification impact: §§3.2, 3.4, 5, 6 and acceptance coverage for dashboard/feedback, persistence, retry, relocation and deletion safety (including A21–A22). Plan impact: P01, P03–P07 and acceptance traceability. The behavior was already implemented and tested before triage, according to the implementer; verify the clarified contract against the candidate at the appropriate downstream stages.

### Amendment 005 — English aliases for Japanese slash commands

**Triage:** Accepted, 2026-12-17. Earliest affected stage: Specification. Intent unaffected.

Every existing Japanese slash command must have a simultaneously available English alias independent of Discord client locale. English aliases have English parameter names and descriptions; Japanese aliases retain their Japanese names, parameters and descriptions. Both routes invoke the same logical operation with identical authorization, validation, semantics and side effects. Keep player-facing responses, dashboard, notifications and errors Japanese; Japanese help lists both command variants. The agreed working command mapping is:

| Japanese | English |
|---|---|
| `/次のボス` | `/next` |
| `/一覧` | `/list` |
| `/討伐` | `/defeat` |
| `/時刻修正` | `/correct` |
| `/未出現` | `/missed` |
| `/登録` | `/add` |
| `/編集` | `/edit` |
| `/削除` | `/remove` |
| `/通知先` | `/channel` |
| `/通知ロール` | `/role` |
| `/パネル` | `/panel` |
| `/ヘルプ` | `/help` |

Specification impact: §3 Japanese-language rule and §3.1 command contracts, help and equivalent command-path acceptance coverage. Plan impact: P04, P07, relevant acceptance traceability and P06 operations documentation. Implementation delta: Discord adapter, help, contract/regression tests and operations examples. English aliases are not implemented in the existing candidate.

### Propagation and remaining blockers

- Both bilingual specifications and plans require reconciliation. Specification is the earliest affected stage. Do not begin independent Verification against the unreconciled contracts; after Specification and Plan, return to Implementation to implement/reconcile the delta and collect new candidate evidence.
- Preserve the prior implementation and image evidence; it does not establish compliance with the new requirements. No need to redo unaffected work solely because the lifecycle returned to an earlier stage.
- The obsolete status remark in both specifications still says implementation is not authorized. Remove it as part of Specification reconciliation rather than embedding a new lifecycle status in the product contract.
- All three earlier agreed changes concerning pending actions, short JST time input and manual minute-precision confirmation comparisons are already integrated into the active bilingual specifications and plans. Preserve them.
- Independent review, live testing and deployment remain to be performed. Record any newly discovered requirement inconsistency or pending amendment here with its substantive summary and earliest affected stage; block dependent work until reconciled.
- Live Discord testing and deployment require actual authorized application/guild access and deployment inputs. GHCR publication works and the image can be pulled without a login, as previously reported. Host architecture and resource limits must still be validated as prescribed by the plan; images are built for linux/amd64 and linux/arm64. These are not claims of currently verified infrastructure or credentials.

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
| Triage | Completed for 004 and 005; return to Specification authorized |
| Specification | Active; integrate both accepted amendments and synchronize Japanese counterpart |
| Plan | Pending reconciliation after Specification; retain existing work-package structure where appropriate |
| Implementation | Prior P01–P06 complete; Claude; delta and reconciliation pending after Plan authorization |
| Verification | Pending; automated evidence from Claude, independent review by ChatGPT; live tests subject to authorized access |
| Deployment | Pending; manual Hetzner deployment by ChatGPT, separately authorized |
| Acceptance | Pending; actual confirmation by Irina |

On completion of Specification, report the integrated requirements, consistency checks, downstream impact and any new amendments or blockers. The human developer alone directs the next lifecycle transition. Do not claim independent review, live smoke testing, deployment or user acceptance before the corresponding work and evidence exist.

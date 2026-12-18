# STATE.md — Amendment register

**Last updated:** 2026-12-18.

This is the sole current lifecycle register for amendments. Each numbered record preserves the problem, rationale, decision, affected scope and alternatives; it is not a progress log. The register records decision, per-stage propagation, evidence and pending work. The root [STATE.md](../../STATE.md) governs the current project stage, authorization and blockers, not individual amendment histories. The active intent, specification and plan remain the authoritative product contracts.

## Current status

| Amendment | Decision | Intent | Specification | Plan | Implementation | Independent verification |
|---|---|---|---|---|---|---|
| [001 — Provisional respawns](001-provisional-respawns.md) | Accepted | Integrated | Integrated | Integrated | Implemented | Partial; P07 pending |
| [002 — Container deployment](002-containerized-deployment.md) | Accepted | N/A | Integrated | Integrated | Implemented | Partial; P07/A36 pending |
| [003 — Pending actions and time input](003-pending-actions-and-time-input.md) | Accepted | N/A | Integrated | Integrated | Implemented | Partial; REV-001 verified, P07 pending |
| [004 — Temporary panel feedback](004-temporary-panel-channel-feedback.md) | Accepted | N/A | Integrated | Integrated | Implemented | Partial; REV-002/003/005 verified, P07 pending |
| [005 — English aliases](005-english-command-aliases.md) | Accepted | N/A | Integrated | Integrated | Implemented | Partial; P07 remaining non-live and P08 live evidence pending |
| [006 — Warning materiality](006-warning-materiality.md) | Accepted | N/A | Integrated | Integrated | Implemented | A46 delta independently reviewed; P07 pending |
| [007 — Single-instance commissioning](007-single-instance-commissioning.md) | Accepted | N/A | Integrated | Integrated | Reconciled in R06; operations guide only, no code delta | Pending; P07 non-live / P08 commissioning |
| [008 — Maintenance reset](008-maintenance-reset.md) | Accepted | Integrated | Integrated | Integrated | Pending | Pending |
| [009 — Chronological overview](009-chronological-overview.md) | Accepted | N/A | Integrated | Integrated | Pending | Pending |
| [010 — Direct boss search](010-direct-boss-search.md) | Accepted | N/A | Integrated | Integrated | Pending | Pending |
| [011 — Boss catalog reconciliation](011-boss-catalog-reconciliation.md) | Accepted | N/A | N/A | Integrated | Pending (operational execution; no product import feature) | Pending |

008–010 were accepted at Development Triage on 2026-12-18. The authorized Intent integration of 008 and Specification integration of 008–010 are complete in both languages. Plan integration of 008–011 is complete in both languages; subsequent implementation, verification and operational execution remain pending. Irina's feedback on the revised intent is pending; no related implementation or independent verification is complete. Research into PURPLE integration and boss timing data was authorized separately. The completed boss-timing research transferred OBS-004; at the subsequent Development Triage the developer accepted 011 as a Plan-level operational amendment. No data load or product import feature is authorized; 011 is integrated into the plan as a separately authorized P08 operator work item, not an import feature.

007 is integrated in both specifications and plans. R06 is complete: the application, configuration, Compose definition and tests already satisfied the contract, and both operations guides were corrected; see the root STATE.md for the assessment. The earlier recorded pre-deployment prerequisites and commissioning evidence are not established as complete. Actual use of the target bot is reported in OBS-002/003; reconcile the deployed candidate and outstanding verification without retroactively marking gates passed. Changes 001–006 are present in candidate `0d85e34a257d75b883cb50d5d58fb1a8bb31aca2`. No amendment is marked fully verified, deployed or accepted by the user. Formal commissioning/acceptance evidence remains incomplete; the existing verification and authorization boundaries remain in force for future changes.

## Propagation references

Decisions 001–007 were authorized on 2026-12-17; decisions 008–011 on 2026-12-18. References below identify integration or candidate evidence, not stage authorization by themselves. Later living documents supersede those snapshots.

| Amendment | Document integration references | Implementation / relevant evidence |
|---|---|---|
| 001 | Intent `8adbaef`, specification `b603f5a`; D8–D10, A27–A34; incorporated into the plan before initial implementation | P01–P06 candidate `cd9f536`; regression in `0d85e34` |
| 002 | Specification `b9f4271`; D11, A24–A25, A35–A36; Docker/CI in initial plan | P06 `cd9f536`; implementer container and isolated upgrade/restore evidence; independent A36 pending |
| 003 | Specification `0fa79bd`, plan `e797910`; D12–D13, A14–A15, A37–A40 | `cd9f536`, correction `89f965c`; [Review 001](../review/001-candidate-8c531dc.md), REV-001 |
| 004 | Triage `57a172d`, specification `2628b0e`, plan `37d7c6f`; D14, A21–A22, A41–A43 | R01 `974607a`, reconciled candidate `8c531dc`, correction `89f965c`; Review 001 REV-002/003/005 |
| 005 | Triage `57a172d`, specification `2628b0e`, plan `37d7c6f`; D15, A44–A45 | R02 `5d4b614`, candidate `8c531dc`, regression `0d85e34`; both routes share handlers; live registration/locale evidence pending |
| 006 | Triage `aba555a`, specification `847323b`, plan `abfc232`; D16, A46 | R04–R05 candidate `0d85e34`; `tests/integration/test_warning_reuse.py` (25 cases); CI [50080346367](https://github.com/unnameddimka/noroshi/actions/runs/50080346367) |
| 007 | Human decision 2026-12-17; D17, §§7.1, 8, 9; specification blobs `8f811f31f088a532b08a50a76bf166648dd9afa6` (EN), `ee29972604a18679de3bb8b77c3c3bf49e54d836` (JA); plan blobs `bb694a456452aa2056a8d87a772492b24c5a0f7a` (EN), `4ebbe915d3283b1e7412c10ff71be0d4f52106b1` (JA) | R06: documentation-only delta in `doc/operations.md` §§2, 3, 6, 7 and its Japanese counterpart; candidate and image of `0d85e34` retained; implementer rehearsal of the documented steps; independent review pending; P07 non-live and P08 commissioning evidence pending |
| 008 | [OBS-002.1](../obs/002-acceptance-maintenance-and-search.md), [OBS-003.1](../obs/003-acceptance-boss-data-list-and-purple.md); triage decision 2026-12-18; Intent §§1, 3, 4.1, 4.4, 7, blobs `c9f05fa49e84f45cc8bcfe19e467490639e47ec8` (EN), `4f5a16ac226b16f9e12f825f6a22d40b7ded374c` (JA); specification D18, §§2–4, 6, A47–A50/A55, blobs `32bc1bc454dd67b011285be5e1f53e9012134b29` (EN), `c70bf0353f03f0c671476cef685db5ffa4d3b311` (JA); plan §§1–3, 5–6 (R07–R10, P07–P09 as applicable), blobs `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA) | Pending |
| 009 | [OBS-003.2](../obs/003-acceptance-boss-data-list-and-purple.md); triage decision 2026-12-18; specification D19, §3.2, A51, blobs `32bc1bc454dd67b011285be5e1f53e9012134b29` (EN), `c70bf0353f03f0c671476cef685db5ffa4d3b311` (JA); plan §§1–3, 5–6 (R07–R10, P07–P09 as applicable), blobs `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA) | Pending |
| 010 | [OBS-002.2](../obs/002-acceptance-maintenance-and-search.md), [OBS-003.2](../obs/003-acceptance-boss-data-list-and-purple.md); triage decision 2026-12-18; specification D20, §§3.1–3.5, 6–7, A52–A54, blobs `32bc1bc454dd67b011285be5e1f53e9012134b29` (EN), `c70bf0353f03f0c671476cef685db5ffa4d3b311` (JA); plan §§1–3, 5–6 (R07–R10, P07–P09 as applicable), blobs `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA) | Pending |
| 011 | [OBS-004](../obs/004-official-reserve-boss-timing-data.md), transferred in `a337c85`; human Development Triage decision 2026-12-18; plan §§1–3, 5–6 (R07–R10, P07–P09 as applicable), blobs `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA) | Pending; separately approved, reviewed catalog delta after deployment/migration; no import yet |

For 006, ChatGPT independently inspected the single production-code condition change, the repository's successful-delivery copy rule, timestamp comparison, 25 new test cases and successful CI jobs. The A46 delta is consistent with the accepted specification; no new finding was identified in that delta. This is static review and CI-result inspection, not independent test execution or live verification. Claude's full regression (491 unit/integration/contract tests and six container tests) and isolated upgrade/restore remain implementation evidence. See root STATE.md for exact candidate/image identity and test evidence.

For 001–005, preserve the prior independent review and implementation evidence; do not infer full P07 passage from a corrected finding or green CI. Remaining shared checks include complete acceptance traceability and other outstanding non-live P07 evidence, and live Discord smoke and independent upgrade/rollback during P08 commissioning. User acceptance remains pending.

## Register maintenance

Maintain one entry per stable amendment ID. Distinguish Proposed, Accepted, Rejected, Deferred, Merged and Superseded decisions from per-stage propagation (N/A, Pending, Integrated/Implemented, Partially verified, Verified, or Blocked as appropriate). Record evidence references and remaining affected stages; mark completion only when supported by evidence and authorized decisions. An accepted decision alone neither changes the current product contract nor permits a stage transition. Record any blocking pending change in the root process state with its substantive impact so it is discoverable without reconstructing the archive.

After triage, freeze the numbered amendment record. Update this register, not the amendment text, during specification, planning, implementation, verification and later stages. A substantive revision of an accepted decision requires a separately authorized amendment linked to the earlier one. Historical correction/clarification requires explicit authorization and must not silently change the decision.

## Migration note

The separation of amendment decisions from propagation status was explicitly authorized by the developer on 2026-12-17. Prior appended propagation narratives, original wording, blob identities and historical authorization details remain available in the [pre-migration archive](https://github.com/unnameddimka/noroshi/tree/55ca65b2c5fdccc8a8869a915d4126a336c23ff3/doc/amend) and its [Japanese mirror](https://github.com/unnameddimka/noroshi/tree/55ca65b2c5fdccc8a8869a915d4126a336c23ff3/doc/ja/amend). The current status above supersedes historical pending statements. Substantive decisions and approved refinements remain in the numbered records. No product contract, implementation, or lifecycle transition is changed by the migration.

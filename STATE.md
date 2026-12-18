# STATE.md — Current development state

**Mode:** Development
**Active transition:** Plan → Implementation
**Active stage:** Implementation — R07–R10 (maintenance reset, chronological overview, direct search, combined release candidate)
**Transition authority:** Human developer, 2026-12-18: explicit instruction "Start R07–R10" after review of the published plan.
**Next transition:** Implementation → Verification (P07), on explicit human authorization after the R10 completion report (or Development Triage if unresolved amendments or transferred observations require it). No live guild access, credential handling, catalog execution, deployment or host change is authorized.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| OBS-002 and OBS-003 in doc/obs/ and doc/ja/obs/ | User feedback and evidence |
| doc/intent.md and doc/ja/intent.md | Current approved developer-authorized intent; user feedback on revision pending |
| doc/spec.md and doc/ja/spec.md | Current approved developer-authorized specification with 008–010 integrated |
| OBS-004 in doc/obs/ and doc/ja/obs/ | Transferred research evidence evaluated in Development Triage; basis of 011 |
| doc/amend/008-*, 009-*, 010-*, 011-* and Japanese counterparts | Frozen accepted decisions |
| Existing implementation, tests and operational evidence | Baseline to preserve; changed only within the R07–R10 scope below |
| METHODOLOGY.md, AGENTS.md | Lifecycle and collaboration rules |
| Previous candidate, verification and deployment evidence | Historical baseline; outstanding checks retained below |

## Outgoing artifacts — READ-WRITE within authorized Implementation work

| Artifact | Role |
|---|---|
| Implementation, tests, migrations, configuration, packaging and CI support | R07–R10 per the plan; only necessary changes |
| doc/operations.md, doc/user-guide.md and Japanese counterparts | R10 reconciliation of operational and user guidance |
| STATE.md, doc/amend/STATE.md, doc/ja/amend/STATE.md | Factual implementation progress, candidate identity, evidence and blockers |
| doc/obs/, doc/ja/obs/ | New observations with evidence and impact |

Claude carries out R07–R10 sequentially within this stage without intermediate approvals, producing one combined release candidate. Intent, specification, plan, numbered amendment records, methodology and project rules are read-only. The 011 catalog reconciliation is not executed in Implementation; R10 only documents how it can be done through supported admin operations. No production data, live guild, Discord application settings, credentials, deployment or host is touched. Do not advance to Verification without human direction.

## Intent integration outcome — 2026-12-18

Amendment 008 is integrated in the English and Japanese intent, preserving existing sections and requirements: the need for group-wide reset after actual maintenance end (JST), distinct initial delays and ordinary respawn intervals, explicit known zero versus unknown timing, recovery and success criteria. The initial project context now reflects reported use without claiming formal acceptance. Author self-review checked both language versions against the accepted decision and checked semantic equivalence of the changes; no new amendment identified. Independent document review is not claimed. Irina's feedback on the revision can be collected asynchronously; it is not a prerequisite for a developer-authorized transition to Specification.

## Specification integration outcome — 2026-12-18

Developer approved the discussed choices: confirmed maintenance reset restricted to administrators, all active bosses included by default with individually configurable exclusion, and preserving timers already based on an actual reported defeat at or after maintenance end; atomic changes and invalidation of obsolete operations/notifications for changed bosses. The compact chronological overview is the primary dashboard and retains the individual actions. Text name search is limited to the designated panel channel; a temporary requester-bound public response opens the existing private action view after selection. Direct search requires privileged Message Content access and panel-scoped Manage Messages; no live permission change is authorized.

Integrated 008–010 as D18–D20, §§2–4, 6–7 and A47–A55, with the necessary existing contracts reconciled (including 13 logical commands / 26 registered names, migration and warning eligibility). Both languages were self-reviewed against intent and accepted decisions, and section/command/acceptance identifier sets checked for parity. Independent review, implementation, commissioning and user acceptance are not claimed. No new product amendment was identified within this specification work. The exact mechanical details (search expiry, explicit requester action before deletion, repeated-anchor protection and maintenance-date validation) are engineering decisions within the agreed scope. No earlier gate is waived.

## Development Triage after Specification — 2026-12-18

[OBS-004](doc/obs/004-official-reserve-boss-timing-data.md) arrived in main at `a337c85` during Specification. The developer evaluated the transferred historical official Japanese timing data after Specification completed. Decision: accept [011 — Source-aware boss catalog reconciliation](doc/amend/011-boss-catalog-reconciliation.md) at Plan level. The research supports the existing distinct delay/interval model; no intent or specification change is justified. The data are dated historical evidence, not a verified current roster. Add a one-off plan work item to compare actual tracked SQLite data with source-aware candidate values, prepare and review a per-field delta before applying it after authorized deployment and schema migration, preserve credible local values and existing timers/history, and back up and verify. No wholesale import or new import feature authorized. The developer authorized the Specification → Plan transition; 008–011 are now integrated in the published plan following normal authorization.

The completed boss-data research is not a dependency for any further product change. PURPLE research remains independent; if further transferred observations arrive, evaluate them at Development Triage rather than silently updating protected contracts.

## Earlier Development Triage outcome — 2026-12-18

- [008 — Maintenance reset](doc/amend/008-maintenance-reset.md), accepted: group-wide reinitialization of applicable bosses after actual maintenance end, distinct per-boss first-appearance delay and ordinary respawn interval, explicit unknown timing. Earliest affected stage Intent.
- [009 — Chronological overview](doc/amend/009-chronological-overview.md), accepted: compact chronological list as the main overview; retain individual views and status distinctions. Earliest affected stage Specification.
- [010 — Direct boss search](doc/amend/010-direct-boss-search.md), accepted: ordinary full/partial boss-name messages in the panel channel, unambiguous or explicit selection into personal actions, safe clean-up. Earliest affected stage Specification.
- OBS-002.3–4 confirm existing non-appearance handling, provisional estimates, administrative role split, five-minute warning and personal-panel/notification principles. No change required. No numerical spawn-probability calculations, fixed calendar bosses or automatic game-event acquisition accepted.
- OBS-002.5 and OBS-003.1: individual catalog corrections are operational data, not a product amendment; conflicting or unknown timing values require source-aware confirmation. No bulk import authorized; the later 011 decision authorizes planning a source-aware reviewed operational delta, not its execution.
- OBS-003.2: a copyable game-chat summary is not accepted as a requirement.
- Two independent Research cycles initiated, as authorized by the developer: PURPLE integration and boss timing data. Branch-local Research Intent and markers; neither is a product amendment or a prerequisite for the accepted changes. Research artifacts are English only for these current cycles; any transferred development observation must follow the bilingual project rule. Research agents may be explicitly instructed to proceed autonomously through the forward research stages to Research Triage per METHODOLOGY §11.2. Do not start a live account experiment without applicable authorization. Branch list is the research index.
- User feedback on the revised Japanese intent can be obtained asynchronously by the developer. Development may continue on the developer-authorized intent; new feedback produces observations at the active stage and follows ordinary triage. No inference of user acceptance from silence.

See the [amendment register](doc/amend/STATE.md) for individual propagation status and existing evidence. The earliest affected stage across these decisions was Intent; 008 is integrated there, and 008–010 are integrated in Specification. Plan integration for 008–011 is complete; later execution remains separately gated.

## Plan integration outcome — 2026-12-18

The developer authorized publication of the discussed plan. Both language versions integrate 008–011: R07 (domain, migration, reset), R08 (admin interactions and chronological overview), R09 (panel text search and safe cleanup), R10 (combined release candidate), followed by P07 independent verification, P08 controlled deployment and commissioning including the separately authorized 011 source-aware catalog delta, and P09 user acceptance. R06 is completed historical evidence, not repeated work. One implementation stage and one release candidate; internal packages are sequential and do not require individual approvals unless a blocker or amendment requires human direction. All 55 acceptance IDs and the 13 logical command / 26 registered-name contract are accounted for. Plan blobs: `e7f3551830ed1fa45a20c606f50a1d9c34eff673` (EN), `91482800d9b1e7873fa2e32bff4ba4525e73ac71` (JA).

Author self-review checked the accepted scope, bilingual package/acceptance identifier parity and preservation of earlier verification and operational gates; independent review is not claimed. No code, intent, specification, actual catalog, permissions or infrastructure change has been performed. The next transition requires explicit human authorization; transferred research observations, if any, remain subject to Development Triage.

## Actual operational state and outstanding verification

OBS-002 and OBS-003 report that Irina has used the bot on the intended server and provided initial feedback. This contradicts the old process marker's pre-deployment status. The human has authorized returning to Intent on that feedback, not retroactively declaring the prior gates satisfied. The currently running image/source identity, actual completed commissioning checks and user acceptance verdict are not established by this triage. Treat the live bot as reported operational, not independently verified or formally accepted.

The last recorded pre-triage marker is available at [61bac95](https://github.com/unnameddimka/noroshi/blob/61bac95508afa922b94cfecde0c57e58deb8eed8/STATE.md). Preserve its evidence, including prior independent review of REV-001–005 and the A46 delta, the automated checks, exact prior candidate/image references, and the R06 guide and c4b8ac3 security/isolation corrections. Those historical results are not fresh verification of the deployed candidate or future changes.

Outstanding before a later release/handover, reconcile rather than silently waive:

- P07: exact candidate source and published image identity; CI for the selected candidate, independent inspection of the base-image security refresh and remaining residual findings, rehearsal isolation guide delta, complete non-live mapping of applicable acceptance criteria and other outstanding dependency/image/security checks.
- P08: actual deployment evidence and image identity; target-guild live smoke and applicable permissions/UI/timer/notification checks; target-host operational verification, safe independent backup/restore and A36 upgrade/rollback evidence, with live data protected. Preserve the existing single-instance commissioning approach unless amended.
- P09: Irina's actual acceptance, not inferred from initial use or feedback.

These unresolved checks do not block the completed intent, specification and plan integration. Reassess the outstanding baseline evidence and carry applicable checks into the new downstream plan and verification before future release. No current service change or new deployment authorized by this record.

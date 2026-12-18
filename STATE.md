# STATE.md — Current development state

**Mode:** Development
**Active transition:** Intent → Specification
**Active stage:** Specification — accepted amendments 008–010 integrated; awaiting Development Triage of transferred research observation
**Transition authority:** Human developer, 2026-12-18. Development Triage accepted 008–010, the developer authorized Intent integration of 008, which was completed, then explicitly authorized Specification progression, approved the discussed design decisions and instructed publication.
**Next transition:** Development Triage (OBS-004 already transferred; include any subsequently transferred observations with human authorization). If no accepted change requires return and no blocker remains, proceed to Specification → Plan only on explicit human authorization. Plan and implementation remain unchanged.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| OBS-002 and OBS-003 in doc/obs/ and doc/ja/obs/ | User feedback and evidence |
| doc/intent.md and doc/ja/intent.md | Current approved developer-authorized intent; user feedback on revision pending |
| OBS-004 in doc/obs/ and doc/ja/obs/ | Transferred research evidence awaiting Development Triage; no new product change authorized |
| doc/amend/008-*, 009-*, 010-* and Japanese counterparts | Frozen accepted decisions |
| Existing doc/plan.md, its translation, implementation and tests | Existing downstream baseline to preserve, not current write scope |
| METHODOLOGY.md, AGENTS.md | Lifecycle and collaboration rules |
| Previous candidate, verification and deployment evidence | Historical baseline; outstanding checks retained below |

## Outgoing artifacts — Specification integration complete

| Artifact | Role |
|---|---|
| doc/spec.md, doc/ja/spec.md | Integrated 008–010 in both languages |
| STATE.md, doc/amend/STATE.md, doc/ja/amend/STATE.md | Recorded factual stage/propagation progress |
| doc/obs/, doc/ja/obs/ | New observations if discovered; publish only with authorization |

The current specification has been updated under explicit authorization. No plan, application code, database migration execution, catalog changes, live guild or infrastructure changes are authorized; reconcile affected downstream artifacts in their respective stages. Preserve all unaffected code, prior evidence and constraints.

## Intent integration outcome — 2026-12-18

Amendment 008 is integrated in the English and Japanese intent, preserving existing sections and requirements: the need for group-wide reset after actual maintenance end (JST), distinct initial delays and ordinary respawn intervals, explicit known zero versus unknown timing, recovery and success criteria. The initial project context now reflects reported use without claiming formal acceptance. Author self-review checked both language versions against the accepted decision and checked semantic equivalence of the changes; no new amendment identified. Independent document review is not claimed. Irina's feedback on the revision can be collected asynchronously; it is not a prerequisite for a developer-authorized transition to Specification.

## Specification integration outcome — 2026-12-18

Developer approved the discussed choices: confirmed maintenance reset restricted to administrators, all active bosses included by default with individually configurable exclusion, and preserving timers already based on an actual reported defeat at or after maintenance end; atomic changes and invalidation of obsolete operations/notifications for changed bosses. The compact chronological overview is the primary dashboard and retains the individual actions. Text name search is limited to the designated panel channel; a temporary requester-bound public response opens the existing private action view after selection. Direct search requires privileged Message Content access and panel-scoped Manage Messages; no live permission change is authorized.

Integrated 008–010 as D18–D20, §§2–4, 6–7 and A47–A55, with the necessary existing contracts reconciled (including 13 logical commands / 26 registered names, migration and warning eligibility). Both languages were self-reviewed against intent and accepted decisions, and section/command/acceptance identifier sets checked for parity. Independent review, implementation, commissioning and user acceptance are not claimed. No new product amendment was identified within this specification work. The exact mechanical details (search expiry, explicit requester action before deletion, repeated-anchor protection and maintenance-date validation) are engineering decisions within the agreed scope. No earlier gate is waived.

### Incoming research observation awaiting Development Triage

[OBS-004](doc/obs/004-official-reserve-boss-timing-data.md) arrived in main at `a337c85` during Specification. It identifies historical official Japanese timing data for Reserve-world bosses including Saiha, reinforces the distinction between initial and ordinary timing, and suggests source-aware catalog reconciliation. It proposes no new scheduling semantics on present evidence. It is not a dependency for the completed Specification integration; it must receive Development Triage before any resulting catalog work or product change. No bulk import, data edit or new amendment is authorized. Include any other transferred observations available at triage. The current intent and specification remain authoritative pending a human decision; Plan remains read-only.

## Development Triage outcome — 2026-12-18

- [008 — Maintenance reset](doc/amend/008-maintenance-reset.md), accepted: group-wide reinitialization of applicable bosses after actual maintenance end, distinct per-boss first-appearance delay and ordinary respawn interval, explicit unknown timing. Earliest affected stage Intent.
- [009 — Chronological overview](doc/amend/009-chronological-overview.md), accepted: compact chronological list as the main overview; retain individual views and status distinctions. Earliest affected stage Specification.
- [010 — Direct boss search](doc/amend/010-direct-boss-search.md), accepted: ordinary full/partial boss-name messages in the panel channel, unambiguous or explicit selection into personal actions, safe clean-up. Earliest affected stage Specification.
- OBS-002.3–4 confirm existing non-appearance handling, provisional estimates, administrative role split, five-minute warning and personal-panel/notification principles. No change required. No numerical spawn-probability calculations, fixed calendar bosses or automatic game-event acquisition accepted.
- OBS-002.5 and OBS-003.1: individual catalog corrections are operational data, not a product amendment; conflicting or unknown timing values require source-aware confirmation. No bulk import authorized.
- OBS-003.2: a copyable game-chat summary is not accepted as a requirement.
- Two independent Research cycles initiated, as authorized by the developer: PURPLE integration and boss timing data. Branch-local Research Intent and markers; neither is a product amendment or a prerequisite for the accepted changes. Research artifacts are English only for these current cycles; any transferred development observation must follow the bilingual project rule. Research agents may be explicitly instructed to proceed autonomously through the forward research stages to Research Triage per METHODOLOGY §11.2. Do not start a live account experiment without applicable authorization. Branch list is the research index.
- User feedback on the revised Japanese intent can be obtained asynchronously by the developer. Development may continue on the developer-authorized intent; new feedback produces observations at the active stage and follows ordinary triage. No inference of user acceptance from silence.

See the [amendment register](doc/amend/STATE.md) for individual propagation status and existing evidence. The earliest affected stage across these decisions was Intent; 008 is integrated there, and 008–010 are integrated in Specification. Plan and later propagation remain pending; do not modify those outputs before their authorized stages.

## Actual operational state and outstanding verification

OBS-002 and OBS-003 report that Irina has used the bot on the intended server and provided initial feedback. This contradicts the old process marker's pre-deployment status. The human has authorized returning to Intent on that feedback, not retroactively declaring the prior gates satisfied. The currently running image/source identity, actual completed commissioning checks and user acceptance verdict are not established by this triage. Treat the live bot as reported operational, not independently verified or formally accepted.

The last recorded pre-triage marker is available at [61bac95](https://github.com/unnameddimka/noroshi/blob/61bac95508afa922b94cfecde0c57e58deb8eed8/STATE.md). Preserve its evidence, including prior independent review of REV-001–005 and the A46 delta, the automated checks, exact prior candidate/image references, and the R06 guide and c4b8ac3 security/isolation corrections. Those historical results are not fresh verification of the deployed candidate or future changes.

Outstanding before a later release/handover, reconcile rather than silently waive:

- P07: exact candidate source and published image identity; CI for the selected candidate, independent inspection of the base-image security refresh and remaining residual findings, rehearsal isolation guide delta, complete non-live mapping of applicable acceptance criteria and other outstanding dependency/image/security checks.
- P08: actual deployment evidence and image identity; target-guild live smoke and applicable permissions/UI/timer/notification checks; target-host operational verification, safe independent backup/restore and A36 upgrade/rollback evidence, with live data protected. Preserve the existing single-instance commissioning approach unless amended.
- P09: Irina's actual acceptance, not inferred from initial use or feedback.

These unresolved checks do not block discussion or the completed intent and specification integration. Reassess the outstanding baseline evidence and carry applicable checks into the new downstream plan and verification before future release. No current service change or new deployment authorized by this record.

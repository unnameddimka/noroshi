# STATE.md — Current development state

**Mode:** Development
**Active transition:** Needs → Intent (return from Development Triage)
**Active stage:** Intent — accepted amendment integration complete; awaiting authorization for Specification
**Transition authority:** Human developer, Development Triage on 2026-12-18. The developer approved Amendments 008–010 and publishing the triage outcome, with the return to Intent, and subsequently explicitly instructed integration of Amendment 008 into the intent.
**Next transition:** Intent → Specification, pending explicit human authorization. No downstream contract or implementation changes yet.

## Incoming artifacts — READ-ONLY

| Artifact | Role |
|---|---|
| OBS-002 and OBS-003 in doc/obs/ and doc/ja/obs/ | User feedback and evidence |
| doc/amend/008-*, 009-*, 010-* and Japanese counterparts | Frozen accepted decisions |
| Existing doc/spec.md, doc/plan.md, their translations, implementation and tests | Existing downstream baseline to preserve, not current write scope |
| METHODOLOGY.md, AGENTS.md | Lifecycle and collaboration rules |
| Previous candidate, verification and deployment evidence | Historical baseline; outstanding checks retained below |

## Outgoing artifacts — Intent integration complete

| Artifact | Role |
|---|---|
| doc/intent.md, doc/ja/intent.md | Integrated the authorized maintenance-reset need in both languages |
| STATE.md, doc/amend/STATE.md, doc/ja/amend/STATE.md | Recorded factual stage/propagation progress |
| doc/obs/, doc/ja/obs/ | New observations if discovered; publish only with authorization |

No specification, plan, application code, schema, catalog, live guild or infrastructure changes are authorized by this triage or the intent integration instruction. The intent has been updated; downstream contracts remain unchanged and require reconciliation in their respective authorized stages. Preserve all unaffected code, prior evidence, permissions and constraints.

## Intent integration outcome — 2026-12-18

Amendment 008 is integrated in the English and Japanese intent, preserving existing sections and requirements: the need for group-wide reset after actual maintenance end (JST), distinct initial delays and ordinary respawn intervals, explicit known zero versus unknown timing, recovery and success criteria. The initial project context now reflects reported use without claiming formal acceptance. Author self-review checked both language versions against the accepted decision and checked semantic equivalence of the changes; no new amendment identified. Independent document review is not claimed. Irina's feedback on the revision can be collected asynchronously; it is not a prerequisite for a developer-authorized transition to Specification.

On authorization of Specification, integrate 008 into the downstream specification along with 009 and 010; reconcile applicable acceptance criteria and retain unaffected behavior. Research remains independent. No earlier verification or acceptance gate is waived.

## Development Triage outcome — 2026-12-18

- [008 — Maintenance reset](doc/amend/008-maintenance-reset.md), accepted: group-wide reinitialization of applicable bosses after actual maintenance end, distinct per-boss first-appearance delay and ordinary respawn interval, explicit unknown timing. Earliest affected stage Intent.
- [009 — Chronological overview](doc/amend/009-chronological-overview.md), accepted: compact chronological list as the main overview; retain individual views and status distinctions. Earliest affected stage Specification.
- [010 — Direct boss search](doc/amend/010-direct-boss-search.md), accepted: ordinary full/partial boss-name messages in the panel channel, unambiguous or explicit selection into personal actions, safe clean-up. Earliest affected stage Specification.
- OBS-002.3–4 confirm existing non-appearance handling, provisional estimates, administrative role split, five-minute warning and personal-panel/notification principles. No change required. No numerical spawn-probability calculations, fixed calendar bosses or automatic game-event acquisition accepted.
- OBS-002.5 and OBS-003.1: individual catalog corrections are operational data, not a product amendment; conflicting or unknown timing values require source-aware confirmation. No bulk import authorized.
- OBS-003.2: a copyable game-chat summary is not accepted as a requirement.
- Two independent Research cycles initiated, as authorized by the developer: PURPLE integration and boss timing data. Branch-local Research Intent and markers; neither is a product amendment or a prerequisite for the accepted changes. Research artifacts are English only for these current cycles; any transferred development observation must follow the bilingual project rule. Research agents may be explicitly instructed to proceed autonomously through the forward research stages to Research Triage per METHODOLOGY §11.2. Do not start a live account experiment without applicable authorization. Branch list is the research index.
- User feedback on the revised Japanese intent can be obtained asynchronously by the developer. Development may continue on the developer-authorized intent; new feedback produces observations at the active stage and follows ordinary triage. No inference of user acceptance from silence.

See the [amendment register](doc/amend/STATE.md) for individual propagation status and existing evidence. The earliest affected stage across the decisions was Intent; 008 is integrated there. All three are pending Specification; do not modify that protected output before its stage.

## Actual operational state and outstanding verification

OBS-002 and OBS-003 report that Irina has used the bot on the intended server and provided initial feedback. This contradicts the old process marker's pre-deployment status. The human has authorized returning to Intent on that feedback, not retroactively declaring the prior gates satisfied. The currently running image/source identity, actual completed commissioning checks and user acceptance verdict are not established by this triage. Treat the live bot as reported operational, not independently verified or formally accepted.

The last recorded pre-triage marker is available at [61bac95](https://github.com/unnameddimka/noroshi/blob/61bac95508afa922b94cfecde0c57e58deb8eed8/STATE.md). Preserve its evidence, including prior independent review of REV-001–005 and the A46 delta, the automated checks, exact prior candidate/image references, and the R06 guide and c4b8ac3 security/isolation corrections. Those historical results are not fresh verification of the deployed candidate or future changes.

Outstanding before a later release/handover, reconcile rather than silently waive:

- P07: exact candidate source and published image identity; CI for the selected candidate, independent inspection of the base-image security refresh and remaining residual findings, rehearsal isolation guide delta, complete non-live mapping of applicable acceptance criteria and other outstanding dependency/image/security checks.
- P08: actual deployment evidence and image identity; target-guild live smoke and applicable permissions/UI/timer/notification checks; target-host operational verification, safe independent backup/restore and A36 upgrade/rollback evidence, with live data protected. Preserve the existing single-instance commissioning approach unless amended.
- P09: Irina's actual acceptance, not inferred from initial use or feedback.

These unresolved checks do not block discussion or intent integration. Reassess the outstanding baseline evidence and carry applicable checks into the new downstream plan and verification before future release. No current service change or new deployment authorized by this record.

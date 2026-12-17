# Amendment 005 — English aliases for Japanese slash commands

**Date:** 2026-12-17  
**Scope:** Specification, plan and downstream implementation/verification; no change to product intent.  
**Status at triage:** Accepted by the human developer; integration pending.  
**Historical record only:** Current requirements belong in the active [specification](../spec.md) and [plan](../plan.md).

## Observation and rationale

The existing specification and implementation expose only Japanese slash command names, parameter names and descriptions. The developer wants to be able to administer the bot directly. Players may also find Latin-script input more convenient. The Japanese user experience remains the product's primary interface.

## Accepted change

Register both names for every existing logical slash command, simultaneously and independently of the Discord client's locale. The English aliases have English parameter names and descriptions; Japanese aliases retain their Japanese equivalents. The two aliases share the same logical handler, authorization, validation, idempotency, confirmation rules, semantics and side effects. Japanese remains the language of responses, errors, dashboards and notifications. Japanese help documents both aliases.

The following working names were proposed during triage and accepted as part of the amendment discussion; preserve the existing roles and logical operations.

| Japanese | English | Access |
|---|---|---|
| `/次のボス` | `/next` | Player |
| `/一覧` | `/list` | Player |
| `/討伐` | `/defeat` | Player |
| `/時刻修正` | `/correct` | Player |
| `/未出現` | `/missed` | Player |
| `/登録` | `/add` | Administrator |
| `/編集` | `/edit` | Administrator |
| `/削除` | `/remove` | Administrator |
| `/通知先` | `/channel` | Administrator |
| `/通知ロール` | `/role` | Administrator |
| `/パネル` | `/panel` | Administrator |
| `/ヘルプ` | `/help` | Player |

## Alternatives

- Retain Japanese-only commands: does not address the developer's needs or the possible convenience of Latin-script input.
- Localize command names according to client locale: does not guarantee both aliases are usable regardless of locale.
- Translate all player-facing output into English as well: broader than the accepted change and unnecessary for this version.

## Impact and propagation

| Stage | Triage outcome |
|---|---|
| Intent | Unaffected. |
| Specification | Earliest affected stage. Amend §3 language policy, §3.1 command and parameter contracts, help and acceptance coverage for alias equivalence. |
| Plan | Pending after Specification. Update P04, P07, relevant acceptance traceability and P06 operations documentation. |
| Implementation | Pending after Plan. Register 24 names for 12 operations; reuse the logical handlers. Update help, tests and bilingual operations examples. |
| Verification | Pending. Verify both command paths, equivalent access and effects, locale-independent registration and Japanese responses; live evidence requires authorized access. |

On 2026-12-17 the developer accepted English and Japanese aliases and explicitly authorized returning to Specification after triage of Amendments 004 and 005. The current candidate does not implement English aliases. The prior candidate and evidence are retained for downstream reconciliation. No review or deployment is implied by this record.

## Specification integration — 2026-12-17

The developer authorized integration into both living specifications and transition to Planning. D15 and section 3 define the accepted 12 pairs of simultaneously registered Japanese and English command names, corresponding English parameter names, equivalent parameter and operation contracts, common authorization and confirmation rules, and Japanese responses/help. A44–A45 cover registration, locale independence, parameter/description contracts and operation equivalence. The English parameter names were selected as a bounded engineering detail during integration.

English specification blob: `a7c3e2f45fd107f71ad1f156942239b965b18872`; Japanese specification blob: `172951035e4dd4da84842869ecb07a60984c608e`. Both are included in the same commit as this entry. Plan propagation and implementation of English aliases remain pending. No new implementation or independent verification is claimed.

## Plan integration — 2026-12-17

The developer authorized the remaining-work plan, publication and transition to Implementation. R02 implements the English aliases using the existing logical handlers and verifies all 12 command pairs; R03 updates bilingual operations guidance, reruns the candidate regression and publishes the public multi-platform image. P07 retains independent review and live verification. All 45 acceptance criteria remain mapped, including A44–A45. Implementation of the aliases remains pending at this transition.

English plan blob: `2ea1ce7dd049f03f1b63cc0ed3b07ae1de99f6a9`; Japanese plan blob: `01e6769ce2614cd912fb5a1387e1a9eb97ac3597`. The plans and state transition are included in the same commit as this history entry.

## Implementation — 2026-12-17

Implemented in R02, candidate commit `8c531dc`. The developer reviewed the possible misreading of `/missed` as "we missed the boss" and kept the name; its English description states that the boss did NOT appear and that its timer and alerts are paused. Evidence is recorded in STATE.md. No independent verification is claimed.

# Amendment 005 — English aliases for Japanese slash commands

**Date:** 2026-12-17  
**Scope:** Specification, plan and downstream implementation/verification; no change to product intent.  
**Decision at triage:** Accepted by the human developer.  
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

On 2026-12-17 the developer accepted English and Japanese aliases and explicitly authorized returning to Specification after triage of Amendments 004 and 005. The developer subsequently kept the `/missed` name after considering its ambiguity; its English description specifies that the boss did not appear and the timer and alerts are paused.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen; subsequent integration and verification progress belongs in the register.

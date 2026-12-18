# Research Specification — PURPLE integration for manual defeat reporting

**Date:** 2026-12-18  
**Input:** [Research Intent](intent.md), OBS-003.3, OBS-002.5, product context at the recorded base revision.  
**Status:** Research knowledge contract, not a feature specification.

## Required knowledge

| ID | Question | Useful evidence |
|---|---|---|
| Q1 | What communication facilities of PURPLE are actually available for Japanese Lineage2M players (especially the target group on サイハ2)? Can players intentionally submit a clan/group/other opt-in report from the game environment without opening Discord? | Official locale-specific product/support announcements; distinguish in-game, PURPLE Talk, PC/mobile and any official web facility. Do not equate feature availability with programmatic access. |
| Q2 | Is there a documented, officially supported or otherwise explicitly permitted developer interface for receiving intentional reports and acknowledging them? | Official public developer documentation, API registration, bot identity, supported events/polling, chat scope, authentication and permissions; absence of search results is not proof of nonexistence. Distinguish public endpoints, reverse-engineered/internal interfaces and ordinary human client functionality. |
| Q3 | What platform terms, privacy, security and account risks constrain possible approaches? | Applicable Japanese service agreements and published restrictions; classify permission as documented, prohibited, conditional or unknown. Do not infer consent from technical feasibility; distinguish public/legal evidence from legal advice and request written provider clarification where appropriate. |
| Q4 | What alternatives might meet all or part of the user need, including sanctioned chat forwarding or a minimal external opt-in input route that does not read PURPLE? | Evidence of actual capabilities and constraints, who operates it, what action is necessary, whether it really stays in the game environment, whether a non-Discord overlay/mobile input is merely an approximation. Compare manual effort, acknowledgement, permissions and dependency. |
| Q5 | For plausible routes, what information and trust guarantees would be needed for compatibility with Noroshi? | Stable source event identity, sender/group/server scoping and authorization; explicit syntax/confirmation, ambiguity and defeat time; duplicate/replay handling, durable acknowledgement, retry/reconnect, race and stale reports, privacy and abuse controls. Compare with current product semantics without changing them. |
| Q6 | Could a plausible route operate reliably under the current infrastructure model without a player's computer remaining powered on? | Supported runtime/account/session model, headless host compatibility or required user-side client, operating/maintenance risks, failure fallback, unresolved dependencies. No claim of live compatibility without applicable evidence. |

## Constraints

- Investigate intentional human reports only; not automatic game-event extraction, gameplay automation, broad chat scraping or intercepting credentials.
- No live accounts, private data, credentials, interception, reverse engineering of client traffic, production access, or platform experiments in this authorized sequence.
- Japanese game-server applicability, account safety, minimal permissions, user consent, privacy, and understandable feedback are core evaluation criteria. Treat an unsupported interface as a feasibility/risk finding, not permission to use it.
- Preserve existing Discord tracking and product constraints; any feature change requires later Development Triage. No selected architecture is implied by candidate approaches.
- Evidence may include public first-party sources and credible secondary reports, with source URLs, dates/locale where known, direct claims versus inference and uncertainty. Public searches should not disclose the group's private information or credentials.

## Sufficiency for Research Triage

Provide evidence for each Q1–Q6 or explicitly record why it remains unresolved. Separate documented capabilities, confirmed restrictions, candidate approaches, and untested assumptions. For each credible route state whether its feasibility and permission are established, what would still have to be established, and whether a further bounded investigation is proportionate. A negative or inconclusive result is acceptable; do not claim no possible interface purely because one was not found. The human decides whether evidence is sufficient, whether to continue and which knowledge to transfer.

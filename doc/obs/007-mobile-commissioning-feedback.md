# OBS-007 — Mobile commissioning feedback: navigation, input, maintenance data and notifications

**Date:** 2026-12-19. **Origin:** Irina's further feedback after reviewing [OBS-006](006-mobile-overview-probability-and-quick-actions.md) and testing the running bot on her phone.  
**Status:** Collected during Specification, awaiting Development Triage. The developer approved recording the feedback and the proposed response to the user. This is not a product-contract amendment, a commissioning verdict or permission to change service or catalog data.

## Context

The deployed candidate remains `47efe6bb0c44e93de39e62f495a589a3ff87fd47`. Amendments 012–014 have been accepted, and 013 is integrated into Intent, but all three still await Specification reconciliation and have not been deployed. The feedback concerns the existing release and further expectations for the planned changes. It does not imply that P08 commissioning or P09 acceptance is complete. This record paraphrases the user's reports; private correspondence and screenshots are not included.

Relevant existing guidance: [deployed user guide](https://github.com/unnameddimka/noroshi/blob/47efe6bb0c44e93de39e62f495a589a3ff87fd47/doc/user-guide.md), [Specification](../spec.md), [012](../amend/012-compact-mobile-overview.md), [013](../amend/013-game-respawn-probability.md), [014](../amend/014-inline-boss-actions.md).

## OBS-007.1 — Long-lived list controls

**Observation.** Irina would prefer the buttons to have no time limit. This follows the preceding discussion about quick actions alongside boss names. The exact controls she means are not yet established; she did not identify a specific expired interaction or demonstrate a failure.

**Existing contract.** The pinned dashboard is persistent and its active controls are restored after restart. Personal action confirmations and direct-search responses have bounded lifetimes (120 seconds in the current contract); obsolete actions after a relevant state change or panel relocation are rejected. The persistent shared panel and a pending mutation are different objects.

**Candidate disposition.** Preserve long-lived access to the current boss through the shared panel and proposed row controls (014); an ordinary entry point can resolve current state at click time. Do not interpret this as approval to remove occurrence/revision binding, authorization, expiry or one-time confirmation safeguards for pending mutations. Ask which controls Irina wishes to remain available or has found expired; if there is a specific malfunction, reproduce it. A change to the expiry policy is not yet proposed as a definite requirement.

**Affected baseline:** Specification §§3.2, 3.4–3.5; Amendment 003 and Amendment 014.

## OBS-007.2 — Clarify the Add Boss action

**Observation.** Irina asked whether the Add Boss button is an administrator-only action for registering bosses absent from the current list.

**Existing contract and response.** Yes: adding a boss is an administrator operation (`/add` / `/登録`), as are edits to the boss definition; normal players use the existing timer actions. Server-side permission checks remain authoritative. The user has not requested that regular players gain catalog administration access.

**Candidate disposition.** An explanation is sufficient on present evidence; no product amendment is proposed. Consider clarity of these distinctions in user help if a usability problem persists.

**Affected baseline:** Specification §3.1; deployed user guide §§1, 6.

## OBS-007.3 — Accept compact numeric time input

**Observation.** Irina reported that changing the time with incorrectly formatted input does not apply the change. She asked to allow omission of the colon, for example `0816` instead of `08:16`, to make phone input easier.

**Existing contract.** Accepted manual forms are `HH:MM` and `YYYY-MM-DD HH:MM` in JST; the maintenance reset requires an explicit full date and time. Rejecting unsupported input is consistent with that contract and is not by itself an implementation defect.

**Candidate change.** Accept the unambiguous four-digit `HHMM` short form as an additional input form for applicable manual time entry, retaining the existing formats and strict range validation, date/midnight resolution, distinction between defeat and estimated appearance, interpreted-date feedback, and mutation/confirmation semantics. Determine whether full-date forms should also accept a colonless time separately; no request to remove the explicit maintenance date or reinterpret malformed values has been made.

**Affected baseline:** Specification §§2, 3.1, 3.4; Amendment 003; related parser, help and acceptance tests. No implementation or parser-policy decision has been made.

## OBS-007.4 — Make all tracked bosses easy to reach when selecting an action

**Observation.** Irina finds the boss suggestions when invoking defeat and time correction convenient, but only the first half of the alphabetically ordered list is shown. She asked to make the full list accessible.

**Existing evidence.** The deployed system tracks 50 bosses (aggregate count recorded in the P08 evidence). The specification limits native slash-command autocomplete to 25 suggestions and requires refining a search when more match; the deployed [suggestion implementation](https://github.com/unnameddimka/noroshi/blob/47efe6bb0c44e93de39e62f495a589a3ff87fd47/src/noroshi/discord_adapter/flows.py#L244) slices the search results to the option limit. The user guide also describes the panel's additional-boss picker and name search. The reported first-half behavior is therefore consistent with a bounded suggestion list; it does not establish that other bosses are absent or inaccessible.

**Candidate disposition.** Explain that typing part of a boss name refines the suggestions. Evaluate whether a complete browsable, paginated picker or improved access/help (including planned boss-bound row actions under 014) is needed for this workflow. Do not promise 50 simultaneous native autocomplete options or bypass the platform's component limits. Exact control and whether the existing alternative is satisfactory remain open; verify on iPhone during commissioning.

**Affected baseline:** Specification §§3.1–3.2, 3.5; Amendments 010 and 014; existing search and selection rules.

## OBS-007.5 — Different access patterns for schedule and reference list

**Observation.** When looking for a particular boss and its respawn time, Irina finds the current chronological `/list` / `/一覧` inconvenient. Referring to her earlier request for a two-hour `/next` schedule, she proposed an alphabetical full list, or alternatively retaining the chronological list and introducing a command such as `/boss` followed by a name for detailed information. This clarifies that browsing the upcoming schedule and looking up a particular boss are separate user tasks.

**Candidate direction discussed with the developer.**

- Keep the shared panel a compact chronological overview with the planned boss-bound actions.
- Make `/next` / `/次のボス` show upcoming appearances during the next two hours rather than only one boss.
- Make `/list` / `/一覧` a full alphabetical reference list, retaining access to timing and status information. Determine the exact compact presentation, ordering for Japanese names, pagination and treatment of unresolved/suspended entries at Specification.
- Preserve convenient access to individual boss details. The already accepted direct text search (010) can serve this need once enabled; a separate `/boss` command is an alternative, not yet an accepted addition.

The developer approved the proposed response explaining this direction, but a formal change to the product contract still requires Development Triage. In particular, [Amendment 012](../amend/012-compact-mobile-overview.md) explicitly retained nearest-only `/next` and the chronological `/list`; this proposal changes that frozen decision and needs a separate linked amendment if accepted. Do not silently edit 012 or treat the user's expectation as already implemented. Preserve the timer uncertainty and status distinctions, explicit JST/date boundaries, access to all tracked bosses and existing action safeguards. The two-hour window was explicitly requested; a configurable horizon is not requested.

**Affected baseline:** Intent §§4.1–4.2, 4.5; Specification §§3.1–3.2 (D19, A51); Amendments 009, 012 and 014, with 010 relevant to individual lookup.

## OBS-007.6 — Unknown post-maintenance delays may actually be known zero

**Observation.** Irina reported that after maintenance there are 25 bosses that appear immediately, but their initial appearance time is shown as unknown in the bot settings. She wants tracking to start at the end of maintenance so these bosses do not lose their subsequent, individually different respawn schedules.

**Existing evidence.** The P08 catalog reconciliation (011) left 25 initial post-maintenance delays unknown among the 50 tracked bosses. The count matches her report; the exact identity of all affected bosses and applicability of the zero-delay claim have not yet been confirmed. The existing product contract explicitly distinguishes an unknown delay from a known zero: if the delay is zero, first appearance is estimated at actual maintenance end; if unknown, the schedule is unresolved and no invented estimate is produced. After a real defeat the ordinary boss-specific interval applies. For an unresolved timer, the current edit operation supports setting a known initial delay and recovering the estimate from its stored maintenance anchor.

**Candidate disposition.** Ask Irina to confirm that every one of the 25 currently unknown initial delays really is zero (or identify exceptions). If confirmed, reconcile only the affected definitions using the existing validated admin/operator path, preserving ordinary intervals and existing valid timers according to the current contract. Do not convert missing values to zero solely because the counts match; do not repeat a global reset merely to correct catalog data. Obtain explicit authorization and appropriate protected operational evidence for any actual data changes. This is provisionally a data correction under the existing model, not a reason to change the maintenance algorithm. No production data or timer has been changed in response to this observation.

**Affected baseline:** Intent §§3, 4.4; Specification §§2.1–2.3; Amendments 008 and 011; P08 catalog evidence in root STATE.md.

## OBS-007.7 — Put actionable information first in mobile push notifications

**Observation.** Irina tested alerts and found the wording too long. She explained that the generic headline about preparing to defeat the next boss consumes the visible part of the iPhone notification preview. She must leave the game to learn which boss and when; she asked to shorten the alert to the boss name, five-minute warning and game-defined appearance probability, dropping the generic introductory sentence.

**User value.** This is not only an aesthetic preference: a useful push preview reduces context switching while she is playing. It addresses part of the low-friction mobile need noted in OBS-005 without connecting to PURPLE.

**Candidate change.** Use a compact Japanese message with the boss name and actual remaining time first; show the applicable known game-defined appearance probability when available, for example `🔔 メデューサ — あと5分 (100%)` as illustrative text rather than actual timing or boss probability data. Do not guarantee appearance or invent a probability. Retain clear provisional/unconfirmed timing information and any required precise JST estimate in a compact design; account for late warnings using the actual remaining time, not an unconditional five minutes. Preserve delivery, deduplication, notification eligibility and optional role-mention semantics. Determine exact wording, layout and whether secondary detail can follow the essential first line at Specification and verify on the real iPhone notification preview. Its available length depends on client/OS and notification settings, so do not guarantee any particular truncation behavior without evidence.

This also refines Amendment 012, which retained the long literal probable label in non-compact contexts including notifications; if the label or notification content contract is changed, decide it explicitly through triage and keep uncertainty unambiguous. Amendment 013's probability is informational only.

**Affected baseline:** Intent §§4.3, 4.5; Specification §§3, 4; Amendments 012 and 013; notification rendering and commissioning acceptance evidence.

## Development Triage and open clarifications

- The developer approved publishing this bilingual observation and the discussed response to the user. Determine the actual amendments and their earliest affected stages through Development Triage, rather than reopening protected artifacts here.
- Clarify the specific buttons and desired lifetime (007.1) and verify whether all 25 currently unknown initial delays are zero (007.6). These questions do not prevent recording or evaluating the other feedback.
- Admin-only addition (007.2) is an explanation; the reported 25-option limit (007.4) is consistent with the current contract and deserves a usability assessment rather than automatic classification as a defect.
- Compact numeric entry (007.3), separating the schedule from the alphabetical reference list (007.5), and compact mobile alerts (007.7) are concrete candidates for Specification-level changes, subject to triage. Reconcile with accepted amendments and preserve unaffected behavior.
- No independent live reproduction or mobile compatibility test was performed for this record; the user's observations and the checked existing contract/code are separate evidence. Neither the active lifecycle stage nor product contracts, code, deployed service or data have been changed.

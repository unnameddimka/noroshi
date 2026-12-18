# OBS-003 — Continued user feedback: boss data, chronological list and PURPLE

**Date:** 2026-12-18. **Origin:** Further user acceptance discussion with Irina after [OBS-002](002-acceptance-maintenance-and-search.md).  
**Status:** Collected; awaiting human-authorized Development Triage. No amendment or research initiation has been authorized by this observation.

## Context

This record supplements OBS-002 with information received later. The purpose of Noroshi is still to help the group plan boss defeats, reduce manual timer maintenance and provide useful estimates ([intent](../intent.md), §§1–4). The following reports and proposals are not independently verified game behavior or an acceptance verdict. As noted in OBS-002, the root process marker still describes earlier pre-deployment work; this observation does not reconcile that discrepancy or authorize a lifecycle transition.

## OBS-003.1 — Boss-data corrections and confidence in the sources

**Observation.** Irina provided further timing information from the game and expressed doubt about the accuracy of her initial spreadsheet. In particular, the originally supplied intervals for コルーン and ベヒモス conflict with the newer reports. The new information is reported as follows:

| Boss | First appearance after maintenance | Ordinary respawn interval | Initial spreadsheet: ordinary interval |
|---|---:|---:|---:|
| コルーン (Coroon) | 6 h | 10 h | 12 h |
| メデューサ (Medusa) | 7 h | Not yet confirmed | 10 h |
| ベヒモス (Behemoth) | 6 h | 6 h | 9 h |

Medusa's ordinary interval remains unconfirmed because Irina's group did not defeat it and she could not check the defeat time in the journal. Do not equate its first-appearance delay with its ordinary respawn interval. Coroon was also reported to have a 100% appearance chance; the group has not requested numerical probability calculations.

**Additional reference.** A screenshot of another clan's timer spreadsheet was shared. It provides an additional comparator and a useful example of a compact chronological list, countdowns and a text summary for game chat. Its reported ordinary intervals for Coroon (10 h), Behemoth (6 h) and Medusa (7 h) agree with the Korean official update notes cited in OBS-002.5. The two ordinary intervals now reported by Irina agree with both comparators. This increases confidence in those sources for these specific bosses, but neither the entire screenshot nor the historical Korean data has been verified against the current Japanese サイハ2 server. The source versions, server applicability and time conventions of the other clan's table are not established. It does not establish a complete set of first-appearance delays.

**Naming.** The reference table and its generated chat summary use inconsistent Latin spellings (Pan Marod / Pan Narod). The Japanese name パン ナロード, Korean name 판 나로드 and the chat summary favor Pan Narod. Keep the Japanese in-game display name as the product's primary name and avoid creating separate records for spelling variants without evidence.

**Candidate approach for triage.** Prefer direct player-confirmed timing data from the target server over conflicting external values. Treat the official Korean notes and other clan's table as useful corroborating sources, with applicability and date limits, and treat the initial spreadsheet as potentially erroneous. Further targeted checks may justify reviewing more of the catalog together rather than asking Irina to verify every boss. Do not import wholesale corrections on the strength of two matching intervals. Preserve unknown values as unknown; distinguish first-appearance delay and ordinary interval as in OBS-002.1. No catalog or production data has been changed by this observation.

**Affected baseline.** Intent §§3–4.4, specification §§2 and 6, and the catalog configuration. This is evidence for later triage, not a decision to modify timing rules or import a particular dataset.

## OBS-003.2 — Compact chronological overview and three access paths

**Observation.** After seeing the other clan's spreadsheet/chat summary, Irina said that viewing bosses as a list is much more convenient. The developer confirmed the preference for a compact chronological overview as well as retaining the existing panel selection and the text search requested in OBS-002.2.

**User value.** The inferred reason is that a player can see the sequence of upcoming appearances at a glance and plan several raids without opening every boss separately. The list and individual action view address different needs.

**Candidate approach for triage.**

1. A compact overview of tracked bosses ordered by next estimated appearance, showing name, time and relevant status; preserve the distinction between ordinary, probable and unresolved/suspended timers. The list should serve as the main overview, not a large card for every boss.
2. Select a particular boss using the existing panel selector to reach its individual action view.
3. Type a full or partial boss name as an ordinary message in the designated panel channel; show the matching boss or explicit choices when ambiguous, then reach the same individual action view (OBS-002.2).

Keep the individual view for defeat reporting, time correction and non-appearance reporting, with consistent permissions and timer semantics across access paths. Keep the shared panel clean and personal interactions isolated. The exact presentation (including paging, treatment of unresolved entries and navigation from the list) remains for specification after triage. A compact text summary suitable for copying into game chat is another possible convenience suggested by the reference, not an accepted requirement or a substitute for the requested overview.

**Affected baseline.** Intent §§4.1–4.5; specification §§3.1–3.4 and 4. The existing list, selection and action capabilities are not assumed absent; the observation concerns their prominence and convenience in everyday use.

## OBS-003.3 — Register defeats through PURPLE: high user value, unknown feasibility

**Observation.** Irina expressed particularly strong interest in reporting boss defeats from the PURPLE/game chat without switching to Discord. The developer proposed investigating whether this is possible, not promising an integration.

This differs from automatically detecting defeat events (OBS-002.5): a player would explicitly send a message naming the defeated boss, and Noroshi would interpret that report using the same tracking logic as a Discord report. It would reduce context switching during play and the opportunity to forget to record a defeat. Discord can remain the overview, notification and administration interface; another input route could complement it.

**Current evidence and uncertainty.** Preliminary public information indicates that PURPLE Talk provides access to game-related chat, but no supported public bot API was identified in the initial search. This is not proof that no suitable interface exists or that the relevant clan chat is accessible programmatically on the target server. No integration or authorized experiment has been performed. Access, permissions, service rules, account risks and operational feasibility remain unknown. Do not assume that reading messages, replying to chat or unattended authentication is available.

**Candidate research question for Development Triage.** Is there an authorized, practical and reliable way for a player in the target Lineage2M group to report defeats through PURPLE without leaving the game environment? If Research is authorized, investigate at least the following matters as relevant:

- Availability of a supported or otherwise permitted programmatic interface to relevant chat, including clan messages.
- Ability to identify the sender and relevant chat context reliably, distinguish an intentional report from ordinary conversation and handle duplicate deliveries, ambiguous boss names and timestamps.
- Whether an acknowledgement or other clear feedback can reach the player, and how authorization and account/session handling could work without exposing credentials.
- Whether continuous operation on the existing hosting infrastructure can be supported without a continuously running game client or reliance on Irina's PC.
- Relevant service rules, permission and privacy boundaries, account-blocking risks, stability and maintenance cost. Any experiment requires its own applicable authorization; do not treat researching an interface as permission to automate a live account.

The candidate scope is manual defeat reporting through a new channel, not automatic collection of game events. A separate adapter sharing the existing tracking core is a possible design, not a selected architecture. Development Triage should decide whether the potential value justifies initiating a separate Research cycle; only its resulting product-relevant observations should inform any later product amendment. Research must not be a prerequisite for unrelated usability improvements unless an explicit dependency is identified.

**Affected baseline.** Intent §§1–2, 4–6 and the Discord-specific interface, security and operations provisions of the specification and plan. A new platform is outside the currently agreed product contract.

## Triage and scope

The developer authorized publication of this bilingual observation and, separately, a change to the general methodology. This does not initiate Development Triage or PURPLE Research, authorize any integration, reconcile the existing process marker, or authorize changes to the product contracts, code, catalog or deployed system. The items above are inputs to future Development Triage; preserve the source distinctions, known rationale and outstanding uncertainty.

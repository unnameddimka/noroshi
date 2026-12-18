# OBS-002 — Initial user acceptance feedback: maintenance reset and panel search

**Date:** 2026-12-18. **Origin:** User acceptance discussion with Irina after initial use of Noroshi on the intended server.
**Status:** Observations collected; awaiting human-authorized triage. No amendment has been accepted or integrated by this record.

## Context

The product's purpose remains to relieve players of manual boss-timer maintenance and help them gather in time for a defeat ([intent](../intent.md), §§1–2). Feedback below combines Irina's reports, the developer's clarifications and explicitly identified candidate approaches. It is not a completed acceptance verdict or independent verification. The repository's root process marker still records earlier pre-deployment work; this record does not reconcile that discrepancy or authorize a stage transition.

## OBS-002.1 — Restart tracking after game maintenance

**Observation.** The usual Wednesday maintenance does not always end at 08:00 JST. Irina requests a `リセット` button: enter the actual time maintenance ended and start the timers for all applicable bosses from that time. According to the discussion, the expected appearances shift if maintenance ends late; Irina believes the bosses start a new cycle after maintenance, but this has not been independently established for every boss.

**Known data.** The supplied boss spreadsheet distinguishes initial post-maintenance delay from ordinary respawn interval. Some bosses appear immediately; others reportedly first appear at 11:00, 19:00 or 23:00 when maintenance ends on time. Those examples are not a verified per-boss mapping. A blank or dash in the initial-delay column means missing information, not zero. Players need a way to enter a missing delay manually.

**Candidate approach for triage.** Use actual maintenance-end date/time (JST) and the known per-boss initial delay to initialize the first estimate, then use the ordinary respawn interval after a reported defeat. Represent zero and unknown separately. For an unknown delay, leave the boss in an explicitly unresolved state until a delay is supplied, a new estimate is set or a defeat is reported. Consider confirmation and authorization of the bulk reset, protection against stale actions/notifications, and the effect of repeated or erroneous reset submissions. The exact permission for a global reset, editing initial delays, recovery semantics and warning behavior for immediately due bosses are not decided.

**Affected baseline.** Intent §§3–4.4 and specification §§2–4, 6 currently describe per-boss initialization/recovery, not a maintenance-wide reset or an independent initial-delay field.

## OBS-002.2 — Search by typing a boss name

**Observation.** Irina wants to type a boss name or the beginning of one as an ordinary Discord chat message, without first navigating the panel selector or invoking a slash command. Exact matches should identify the boss; ambiguous partial matches should offer choices. Searching in the designated panel channel alone is sufficient; server-wide search is not requested. The developer and Irina prefer a clean panel channel, including cleanup of the search query and temporary response.

**Candidate approach for triage.** Reuse existing name matching and stable boss IDs; after selection, offer the same personal boss actions, without mutating another player's selection. Decide how to disambiguate ordinary conversation from a search, how to resolve multiple/no matches, whether an ephemeral response or another bounded feedback mechanism can meet the need, and when/how search messages disappear. Do not remove unrelated chat, alerts or the pinned panel. Check Discord message-content access and narrowly scoped deletion permissions before selecting an implementation; the current specification uses slash commands without Message Content Intent and deletes only recorded, qualifying bot-owned feedback. Deleting a player's message is a new permission/safety consideration, not an existing capability.

**Affected baseline.** Intent §§4.2, 4.5; specification §§3.1–3.4, 6 and 7.

## OBS-002.3 — Boss non-appearance and uncertain timing

**Observation.** The group wants to ignore numerical spawn probability in routine operation and report non-appearance manually. A boss that fails to appear must not be deleted from the boss list; it may appear again later. Irina has not tested what happens after a failed spawn and does not know whether the next opportunity follows the ordinary interval or can occur at any time.

**Candidate approach for triage.** Retain the existing non-appearance semantics (intent §§3, 4.2, 4.4 and specification §2.1): explicit `未出現` suspends automatic advancement for that boss, retaining its definition; a reported actual defeat or explicit timing correction restores tracking. A future maintenance reset may reinitialize it when the required timing data is known. Do not invent a next interval after a confirmed non-appearance. Distinguish this case from missing defeat confirmation and preserve clearly labeled provisional tracking unless triage decides otherwise. No probability calculations or new automatic game observation are requested.

## OBS-002.4 — Permissions, warning lead time and UI

**Feedback confirming existing behavior.**

- Ordinary players should be able to register defeats and recover/correct timers; boss definitions and configuration remain administratively managed under the current role split (specification §3.3). No new restriction on ordinary defeat registration was requested.
- Irina considers the five-minute pre-appearance warning ideal: players have time to enter the game, prepare and travel to the location when teleportation is unavailable. Retain this feedback as rationale; no new configurable warning lead time is requested.
- Keep the shared panel clean; personal interactions should not interfere with other users, and the separate notification channel is shared. Existing cleanup and per-user panel behavior remain useful (specification §§3.2–3.4). Ordinary chat-search cleanup is a separate proposed extension in OBS-002.2.

## OBS-002.5 — External evidence and limits

The developer asked for research into first appearances after maintenance. NCSOFT's [Korean update notes of 2025-05-28 for Eden/Elmoraden/Saiha](https://lounge.plaync.com/feed/33438?country=KR&locale=ko-KR) report first-appearance delay, ordinary interval and appearance chance separately. They suggest the following candidate values for bosses whose initial delay was not supplied:

| Initial delay | Bosses |
|---|---|
| 6 h | ベヒモス、バルボ、ティミニエル、ヒシルローメ |
| 10 h | サミュエル、忘却の鏡、ランドール、フリント、カブリオ、アンドラス、ハーフ |
| 14 h | オルフェン、グラーキ |

These are historical Korean-world data, not verified values for Japanese サイハ2. Ordinary intervals differ from the supplied spreadsheet, for example: コルーン 10 h vs 12 h, ベヒモス 6 h vs 9 h and メデューサ 7 h vs 10 h (Korean notes vs spreadsheet). The candidate values must not be imported as authoritative; the meaning of a dash in the Korean notes is also not established.

Official Japanese Reserve-world announcements demonstrate calendar-based dungeon bosses, e.g. [クストール, Saturday 22:00 (2026-03-11)](https://lounge.plaync.com/feed/61520?country=JP&locale=ja-JP) and [ゼパール, Saturday 22:00 (2026-04-01)](https://lounge.plaync.com/feed/63640?country=JP&locale=ja-JP). Irina says the group cannot defeat those bosses; fixed-schedule support is not a demonstrated present need. Whether any of the group's tracked field bosses follow an independent calendar schedule remains unknown. Treat support for such bosses as a possible later observation, not a current requirement.

Irina reports that the game chat announces drops above rare rarity, including non-boss drops; PURPLE chat contains player messages only. The in-game boss journal includes bosses whose defeat the player participated in, with drops and damage contributions. No reliable automatic boss-tracking data interface was identified. This is a reported limitation, not proof that no API exists; automatic acquisition remains outside the agreed intent.

## Triage and scope

The above records observed needs, uncertainties and candidate approaches only. The human developer authorized publication of this bilingual observation, not triage, an amendment, product-contract changes, implementation, or deployment. Reconcile the actual lifecycle state separately when authorized. During triage assess impact on the intent, specification, plan and existing evidence, and decide which proposed changes (if any) to accept. No live game behavior was independently tested as part of this observation.

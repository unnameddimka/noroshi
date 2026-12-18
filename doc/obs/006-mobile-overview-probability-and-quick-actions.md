# OBS-006 — Mobile chronological overview, respawn probability and quick actions

**Date:** 2026-12-18. **Origin:** Further user feedback from Irina during P08 controlled commissioning, after the deployment containing Amendments 009–010.  
**Status:** Collected; awaiting human-authorized Development Triage. No new amendment, implementation, commissioning verdict or deployment is authorized by this observation.

## Context

Irina reviewed the deployed Discord interface, including the iPhone client. The current contract provides a chronological dashboard and paginated list (`/list`, `/一覧`, 一覧 button), a single-next-boss view (`/next`), and personal boss actions. Direct text search (Amendment 010) is deployed but remains disabled pending the required Discord application/channel configuration. Ordinary navigation is available independently.

This feedback refines the already accepted compact-overview objective ([OBS-003.2](003-acceptance-boss-data-list-and-purple.md), [Amendment 009](../amend/009-chronological-overview.md)). It is reported user experience, not independent technical verification of the deployed candidate or formal P09 acceptance. Private correspondence and screenshots are not included in this public repository.

## OBS-006.1 — Compact, readable mobile list

**Observation.** Irina found the current list excessively verbose on a phone: a boss can occupy several lines containing full dates, JST, status, countdown, respawn interval and maintenance-related parameters. She asked to remove the extra text and preferred a concise name/time presentation.

The developer showed the following illustrative format, which Irina explicitly found much more pleasant. The developer also approved the compact direction:

```text
ボス出現予定 (JST)

⏰ 12:30　スタン
   12:45　メデューサ
   13:10　コルーン
   13:45　ベヒモス
```

**User value.** A compact line per boss in chronological order enables scanning the schedule on a phone. Keep detailed timing and maintenance parameters in the individual boss view rather than routinely expanding every list row. The example is illustrative, not live timing data.

**Candidate refinements for triage.** Consider indicating JST once in the heading, grouping or labeling day boundaries when the list crosses midnight, and using compact, understandable markers for probable estimates and elapsed, suspended or unresolved timers. Do not lose the existing semantic distinctions or silently hide unavailable estimates merely to shorten the presentation. The precise status markers, placement of sections, countdown display and pagination have not yet been agreed. User approval concerns the compact presentation, not an amendment to the current contract.

**Affected baseline.** Intent §§4.1–4.2, 4.5; specification §3.2, D19 and A51; Amendment 009.

## OBS-006.2 — See the upcoming schedule, not just the next boss

**Observation.** Irina noticed that the next-boss command returns a single boss. She asked whether it could show a list covering the next couple of hours, explaining that she wants to know whether there is time to defeat a boss and then take a meal break. The developer showed her the existing chronological list as a possible route.

**User value.** Players need to see several upcoming appearances and judge the gaps between them to plan activities outside the game.

**Open decision.** A compact chronological list may already address this need. Alternatives include a bounded upcoming-time view, optionally a requested horizon, or changing the behavior of `/next`. A separate two-hour view and any change to `/next` have not been approved; the requested horizon is an example of a useful planning window, not a frozen requirement.

**Affected baseline.** Intent §§1, 4.1–4.2, 4.5; specification §§3.1–3.2, D19 and A51.

## OBS-006.3 — Display the game's respawn probability

**Observation.** Irina's example contained `100%`. When asked what this meant, she clarified that it is the game's probability of respawn/appearance. It is not Noroshi's confidence in its estimated time and is not an indication that the previous defeat was confirmed.

**User value.** Seeing the known game-defined appearance probability alongside the estimated time may help players decide which appearances to prioritize.

**Candidate approach for triage.** If the field is accepted, consider retaining and displaying sourced, known game probabilities, including `100%` where actually established. Keep unknown values explicitly unknown (or omit the optional display); do not substitute certainty for missing data. Keep game probability conceptually and visually distinct from Noroshi's probable/unconfirmed timer label.

No complete, applicable source for these probabilities, distinction between ordinary respawn and the first post-maintenance appearance, or decision about data representation/editing has been established. Nor has any change to scheduling or non-appearance handling been agreed. Reporting a known game parameter is different from calculating numerical probabilities, which is currently outside the agreed intent. Whether to extend the catalog and presentation is a triage decision; no model, calculation, source import or data change is authorized.

**Affected baseline.** Intent §§3, 4.1–4.2 and 6; specification §§2, 3.2 and 6; source-aware catalog policy in Amendment 011.

## OBS-006.4 — Register defeat and non-appearance directly from the list

**Observation.** Irina asked for controls alongside each boss's name to register its defeat or non-appearance without selecting the boss again. She did not request a new tracking operation: both actions already exist in the individual boss view.

**User value.** The list should support common reporting actions as well as planning, reducing navigation on the phone and the chance that a player forgets to report a result. This complements OBS-006.1 and does not rely on the deferred PURPLE integration.

**Candidate approaches for triage.** Explore a per-row action control, for example a menu with 討伐 (defeat) and 未出現 (non-appearance), or a single per-row control that opens the existing private boss-action view. Additional entries such as time correction or details are agent suggestions, not user requirements. An example direction is:

```text
12:30　スタン         ⋯
12:45　メデューサ     ⋯
13:10　コルーン       ⋯
```

Check whether the current Discord API and Noroshi's client library support a suitable row layout, including Section/accessory or Overflow Menu options, their component limits, and current iPhone rendering. Potential reference material: [Discord component reference](https://docs.discord.com/developers/components/reference). No particular control, layout or technology is established as supported by the deployed version. The interactive overview may need paging or a bounded window; do not assume all tracked bosses fit simultaneously. A direct, explicit boss-bound action is preferable if feasible, but the one-control route is an alternative to assess with the user.

Preserve the existing authorization, occurrence/revision binding, confirmation where required, stale-action protection, private action isolation, feedback and timer semantics. Do not replace individual views or introduce a shortcut that bypasses these safeguards. No UI prototype, compatibility test or implementation was performed as part of this observation.

**Affected baseline.** Intent §§4.2, 4.4–4.5; specification §§3.1–3.5, D19 and A51; existing defeat/non-appearance action semantics.

## Development Triage

The developer authorized publishing this combined bilingual observation following the user discussion. Determine whether each need is satisfied by the existing contract, whether an amendment is warranted, the earliest affected artifact level and any research or verification needed. Compactness is the agreed user/developer direction; the horizon behavior, probability model/source and exact action-control design remain open.

P08 commissioning remains active; this observation does not establish that it has passed, authorize a transition or reopen a protected contract. No code, data, configuration or deployed service was changed.

# Research Intent — PURPLE integration for manual defeat reporting

**Date:** 2026-12-18
**Status:** Initial intent authorized by Development Triage.
**Origin:** [OBS-003.3](../doc/obs/003-acceptance-boss-data-list-and-purple.md), [OBS-002.5](../doc/obs/002-acceptance-maintenance-and-search.md).

## Why this knowledge is needed

Irina expressed strong interest in registering boss defeats from PURPLE/game chat without switching to Discord. Reducing context switching could make timely defeat reporting much easier and reduce missing reports. Noroshi currently provides useful manual tracking in Discord; a new reporting route might complement it, not necessarily replace it.

Preliminary investigation did not identify a supported public bot API. That does not establish that integration is impossible. The developer needs credible evidence before deciding whether the potential user value justifies a product change.

## Knowledge sought and decision informed

Determine whether a practical, reliable and permitted mechanism exists for a player in the target Lineage2M group (Japanese サイハ2) to intentionally submit a boss defeat report from the PURPLE/game environment, with adequate context and feedback, without having to switch to Discord.

The resulting knowledge should enable Development Triage to decide whether to pursue such an integration, defer it, investigate further or reject it as impractical. Evidence of unsupported access, operational fragility, excessive effort, account risk or inability to demonstrate feasibility is valuable even if no workable mechanism is found.

## Scope and boundaries

- Focus on intentional human defeat reports, not automatic detection of in-game kills, automated gameplay, numerical probability analysis or collecting unrelated chat.
- Consider platform access and service rules, account safety, permissions, privacy, reliability, operational constraints and compatibility with the current Noroshi deployment and tracking model. Distinguish documented capabilities from unverified assumptions. No requirement to operate Irina's computer continuously.
- Research may compare possible approaches without choosing or committing to a product architecture. It may inspect publicly available evidence; live account access, unattended authentication, credential handling, private chat access or platform experiments require separate applicable permission. Do not expose confidential data or circumvent platform safeguards.
- Do not change product intent, specification, plan, code, deployment or actual game/Discord data. This research is independent of the currently accepted development amendments.

The research specification will define the questions in detail. Research Triage will decide whether the evidence is sufficient and which development observations, if any, should be exported. A positive conclusion or an integration prototype is not required.

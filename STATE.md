# STATE.md — Current research state

**Mode:** Research
**Branch:** `research/boss-timing-data`
**Initiation:** Development Triage, 2026-12-18; human developer approved the independent research and initial English intent.
**Base:** `main` at `2ee82048f410d52a7aafa42712b974ee73de370d` (OBS-002.1/2.5, OBS-003.1; accepted 008–010).
**Authorization:** On 2026-12-18 the human explicitly instructed this branch to autonomously run the full forward sequence up to **Research Triage** (correcting an initial reference to Development Triage). This grants Research Specification, Research Plan, Research Observations and arrival at Research Triage under METHODOLOGY §11.2, not decisions at that triage or export to development.
**Active transition:** Research Specification → Research Plan; plan produced.
**Active stage:** Research Plan — complete.
**Next transition:** Research Plan → Research Observations (pre-authorized).

## Inputs — READ-ONLY

- [Research intent](research/intent.md), base product intent, specification, plan, observations, accepted decisions, and METHODOLOGY.md / AGENTS.md.
- At start of this sequence, main still points to the base revision. No synchronization needed.

## Outputs

- [Research specification](research/spec.md) — now read-only.
- [Research plan](research/plan.md).
- This branch-local state marker.

## Boundaries

English-only research artifacts. Research contract hierarchy is read-only upstream at each subsequent stage. No production data changes, product edits, development observations/export, live account access, unauthorized experiments, or deployment. Stop at Research Triage and present the findings, uncertainty and proposed decisions; only the human can decide disposition and authorize export. If upstream amendment or a material permission/safety barrier is necessary, stop affected work earlier. Development proceeds independently.

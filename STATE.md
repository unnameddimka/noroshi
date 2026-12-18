# STATE.md — Current research state

**Mode:** Research
**Branch:** `research/boss-timing-data`
**Initiation:** Development Triage, 2026-12-18; human developer approved the independent research and initial English intent.
**Base:** `main` at `2ee82048f410d52a7aafa42712b974ee73de370d` (OBS-002.1/2.5, OBS-003.1; accepted 008–010).
**Authorization:** On 2026-12-18 the human explicitly instructed this branch to autonomously run the full forward sequence up to **Research Triage** (correcting an initial reference to Development Triage). This grants Research Specification, Research Plan, Research Observations and arrival at Research Triage under METHODOLOGY §11.2, not decisions at that triage or export to development.
**Active transition:** Research Observations → Research Triage (authorized endpoint).
**Active stage:** Research Triage — awaiting human decision; no decision or export authorized.
**Next transition:** Human-directed disposition and selection of findings, if any, for development export under METHODOLOGY §§11.3–11.4.

## Inputs — READ-ONLY

- [Research intent](research/intent.md), base product intent, specification, plan, observations, accepted decisions, and METHODOLOGY.md / AGENTS.md.
- At start of this sequence, main still points to the base revision. No synchronization needed.

## Outputs

- [Research specification](research/spec.md) — now read-only.
- [Research plan](research/plan.md) — now read-only.
- [ROBS-001: Japanese official timing evidence](research/obs/001-japanese-official-timing-table.md) — direct inspection of the 2025-05-28 Japanese Reserve patch, normalized 42-row timing matrix, KR comparison and target report conflicts.
- [ROBS-002: Applicability and triage](research/obs/002-applicability-and-triage.md) — bounded search, limitations, targeted follow-up and proposed disposition/export.

- This branch-local state marker.

## Status and pending human decisions

Research forward work is complete within the bounded desk-research plan. New direct Japanese historical evidence supports a catalog review; 42 intervals and 24 numeric first delays, 18 dash/unknown delays. Current live values and exact maintenance anchor still need local confirmation where material. Recommend completion with selected knowledge exported as a new bilingual development observation, but no disposition or export decision has been made. No mandatory blockers to Research Triage or unrelated development. No product files or deployed data changed.

## Boundaries

English-only research artifacts. Research contract hierarchy is read-only upstream at each subsequent stage. No production data changes, product edits, development observations/export, live account access, unauthorized experiments, or deployment. Stopped at Research Triage; only the human can decide disposition and authorize export. If upstream amendment or a material permission/safety barrier is necessary, stop affected work earlier. Development proceeds independently.

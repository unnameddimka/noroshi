# STATE.md — Current research state

**Mode:** Research
**Branch:** `research/boss-timing-data`
**Initiation:** Development Triage, 2026-12-18; human developer approved the independent research and initial English intent.
**Base:** `main` at `2ee82048f410d52a7aafa42712b974ee73de370d` (OBS-002.1/2.5, OBS-003.1; accepted 008–010).
**Authorization:** On 2026-12-18 the human explicitly instructed this branch to autonomously run the full forward sequence to Research Triage under METHODOLOGY §11.2. At Research Triage the human explicitly decided to complete the research, publish the selected observations and cherry-pick them to main with bilingual documentation.
**Active transition:** Research Triage → completed; selected knowledge transferred to development under METHODOLOGY §§11.3–11.4.
**Active stage:** Research — completed.
**Next transition:** None. Development Triage evaluates the transferred observation separately; renewed research requires human authorization.

## Inputs — READ-ONLY

- [Research intent](research/intent.md), inherited product intent, specification, plan, observations, accepted decisions, and METHODOLOGY.md / AGENTS.md.
- At start of research, main pointed to the base revision. Before export, current main was [`c45212bbf21b842159b56271164580fe65d00845`](https://github.com/unnameddimka/noroshi/commit/c45212bbf21b842159b56271164580fe65d00845), with Amendment 008 integrated into the bilingual intent. The finding reinforces this revised intent and no new scheduling amendment is proposed. No upstream research contract change or development commit cherry-pick into this branch was needed.

## Research outputs

- [Research specification](research/spec.md).
- [Research plan](research/plan.md).
- [ROBS-001: Japanese official timing evidence](research/obs/001-japanese-official-timing-table.md).
- [ROBS-002: Applicability and proposed triage](research/obs/002-applicability-and-triage.md).
- Immutable evidence revision: [`22dfbadbb9db5fce28828955146d79dbff1abe3a`](https://github.com/unnameddimka/noroshi/commit/22dfbadbb9db5fce28828955146d79dbff1abe3a).

## Research Triage disposition — 2026-12-18

**Decision:** Completed by explicit human instruction. The bounded desk research is sufficient for its immediate decision purpose: first-party historical Japanese evidence now covers 42 recurring intervals and 24 first delays; 18 dash/unknown first delays remain indeterminate in the dated source. The direct Japanese source strengthens the case for reviewing the actual tracked catalog; source age, unknown fields, exact maintenance anchor and current live data remain explicit uncertainties. The human authorized publishing and transferring the selected knowledge, not changing product contracts or production data.

**Export:** [OBS-004 (English)](doc/obs/004-official-reserve-boss-timing-data.md) and [Japanese translation](doc/ja/obs/004-official-reserve-boss-timing-data.md) published together as a standalone observation-only commit [`3c5325b760a89752990d6b04e27f164259bc9660`](https://github.com/unnameddimka/noroshi/commit/3c5325b760a89752990d6b04e27f164259bc9660). The same two observation blobs were cherry-picked (Git API equivalent, with source commit provenance) into main as [`a337c85f78e7093520b9a797fde25fbad86a1b4a`](https://github.com/unnameddimka/noroshi/commit/a337c85f78e7093520b9a797fde25fbad86a1b4a). Research contracts, research observations and this state marker remain branch-local. Translation completeness and semantic equivalence were author-checked, including identical 42-row timing data; independent review is not claimed.

**Outstanding uncertainty:** no contemporary full target-server table established; original player/clan spreadsheets and current production catalog not checked. Optional targeted validation of Medusa's ordinary interval, selected initial delays and the maintenance end anchor may be considered later. No additional product amendment proposed on current evidence, and no development triage decision, catalog import, deployment or game-account experiment authorized here.

## Boundaries

Research artifacts and this branch marker remain English-only; exported product documentation is English/Japanese. No product contract, implementation, deployed data or main state marker changed by the transfer. Development remains independent and retains its own applicable stage, permissions, gates and triage decisions.

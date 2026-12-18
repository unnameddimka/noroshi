# Research Specification — Boss timing data for Japanese Saiha 2

**Date:** 2026-12-18
**Authority:** [Research intent](intent.md), approved at Development Triage. Product context: [OBS-002](../doc/obs/002-acceptance-maintenance-and-search.md), [OBS-003](../doc/obs/003-acceptance-boss-data-list-and-purple.md), [accepted Amendment 008](../doc/amend/008-maintenance-reset.md). This specifies knowledge sought, not product requirements.

## Questions

- **Q1 — Identity and scope.** Which named bosses have timing evidence relevant to the target group? Match Japanese display names to foreign names cautiously; distinguish actual boss identity from similarly named bosses, world/region variants and spelling aliases. A full roster is useful but not required; do not infer unreported tracked membership.
- **Q2 — Timing values.** For each identifiable boss, what separate initial delay from actual maintenance end and ordinary respawn interval after defeat are supported? What source, publication date, region/world and confidence apply to each value? Retain all recorded discrepancies and explicitly unknown fields.
- **Q3 — Applicability and provenance.** Is there first-party Japanese evidence specific to Saiha 2, or a wider Japanese world group explicitly including it? What do historical Korean official tables and other clan references establish, and where does cross-region/date equivalence remain unproven? Evaluate independence and source scope; agreement on several rows must not imply catalog-wide equivalence.
- **Q4 — Scheduling semantics.** Do available sources support maintenance-relative first appearances, defeat-relative intervals, fixed calendar appearances, or other mechanisms? Distinguish rules from timing data and identify any counterexamples applicable to the tracked group. Do not equate non-appearance with defeat or infer a next opportunity after an explicit failed appearance.
- **Q5 — Decision readiness.** Which individual values are directly reported for the target server, corroborated elsewhere, externally sourced but unverified locally, conflicting or unknown? Which minimal, targeted player checks would reduce decision-relevant uncertainty? Does evidence justify a scheduling-semantics observation, or merely catalog decisions under existing/accepted contracts?

## Evidence and acceptance of research outputs

Use a per-field assessment: **target reported** (player report in repository, not independently tested); **target official** (explicit applicable rule/table with clear scope and date, if found); **external corroboration** (attributed comparison, not target verification); **external only** (candidate); **conflicting** (preserve competing values); **unknown**. These labels can coexist; explain conflicts rather than assigning a numerical score. Distinguish directly inspected sources from prior project summaries; source URLs, dates, world coverage and access limitations must be recorded. Distinguish explicit 0 h from absent values; do not turn a clock time into a delay without a known anchor. No inference of numerical spawn chance.

## Sufficiency for Research Triage

A useful stopping point is a traceable partial table of values and uncertainty, a reasoned judgment of transferability, a focused list of local checks, and any implications for the already accepted maintenance-reset design. An unsuccessful search for definitive target data is a valid result if scoped and reported. All production data changes, game account access/automation, private material publication, product changes and observation export are outside this sequence. Research Triage decides sufficiency, disposition and export.

# Research Intent — Boss timing data for Japanese Saiha 2

**Date:** 2026-12-18
**Status:** Initial intent authorized by Development Triage.
**Origin:** [OBS-002.1 and OBS-002.5](../doc/obs/002-acceptance-maintenance-and-search.md), [OBS-003.1](../doc/obs/003-acceptance-boss-data-list-and-purple.md).

## Why this knowledge is needed

Noroshi's usefulness depends on reliable estimates of boss appearances. Irina's initial spreadsheet contains timing values that now conflict with newer observations. Some first-appearance delays after maintenance are missing. Historical Korean official notes and another clan's table corroborate several of the newly reported ordinary respawn intervals, but neither source has been established as generally applicable to the current Japanese サイハ2 server.

The developer needs evidence about actual boss timing and the applicability of the available sources, so catalog data can be improved without replacing uncertainty with confident-looking errors. This independently benefits the existing timer functionality and the newly accepted maintenance-reset capability.

## Knowledge sought and decision informed

Establish, to the extent supportable by evidence, the initial post-maintenance appearance delays and ordinary subsequent respawn intervals of the bosses tracked by the target player group on Japanese サイハ2. Determine how far data from different worlds, regions, dates and player-maintained catalogs can be relied upon for this group, and distinguish verified, corroborated, conflicting and unknown values.

The results should enable Development Triage and the authorized catalog operator to decide which timing values can reasonably be accepted or corrected, which require targeted confirmation from players, and whether any newly established game behavior warrants an amendment to product scheduling semantics. The research need not resolve all values to be useful.

## Scope and boundaries

- Keep initial delay, ordinary interval, actual defeat/appearance reports and any explicit non-appearance distinct. Do not equate missing data with zero, a first delay with an interval, or an external world's timing with target-server truth.
- Prioritize target-server evidence, then evaluate the provenance, date, game/server compatibility and agreement of public official sources and player-maintained references. Preserve uncertainty and conflicting claims. Use Japanese in-game names as primary identifiers and identify spelling variants carefully.
- Investigate maintenance-related timing behavior as relevant to the timing-data question. Do not expand this into automatic data acquisition, numerical spawn-probability calculations, or a product requirement for fixed-calendar bosses without a subsequent explicit development decision.
- No production catalog import, timer changes, product contract changes, game account automation or credential handling. Research may use authorized evidence and seek further confirmation only within applicable permissions. Avoid publishing private player data.
- The accepted maintenance reset can be specified and developed independently using explicit unknown values; this research is not a gate for unrelated development.

The research specification will define the questions and evidence expectations. Research Triage decides sufficiency, remaining uncertainty and which new product-relevant observations to export. Complete coverage of every boss is not required for a useful result.

# Research Intent — Forecast drift across unreported boss cycles

**Date:** 2026-12-22
**Status:** Initial intent authorized by Development Triage.
**Origin:** [OBS-011](../doc/obs/011-forecast-drift-unreported-cycles.md).

## Why this knowledge is needed

Irina reported that many expected appearances are shown at wrong times, above all after the night. The group sleeps, opposing players defeat the bosses, and nobody reports it. Noroshi then assumes that every unreported boss was defeated shortly after its expected appearance, 30 seconds by default, and adds the respawn interval. The assumption is repeated for every missed cycle. If the real defeat comes later than assumed, the difference is added each time: with ten minutes instead of thirty seconds, five missed cycles put the forecast almost 50 minutes too early. The mark ※ says that a time is unconfirmed, but not how far it may be off.

The group gets a reliable time again when it sees a boss appear and defeats it. Correcting every timer by hand each morning would be a burden, and avoiding that burden is one of the reasons for the product.

It is not known how large the errors really are, which bosses they affect, what causes them, and whether the data that ordinary use already leaves behind is enough to reduce them. Without this knowledge a change of the model would replace one guess with another.

## Knowledge sought and decision informed

Establish, as far as evidence supports it:

- how far forecasts are from later reliable reports, per boss and by the number of consecutive unreported cycles;
- how much of the error comes from the assumed time until defeat, and how much from other causes: a boss that did not appear, an awakened variant that takes longer to defeat, wrong catalog intervals, or a report matched to the wrong appearance;
- whether better assumed delays, overall or per boss, would have improved past forecasts compared with the present 30 seconds;
- whether the remaining uncertainty can be stated honestly, for example as a range or as the number of unreported cycles.

The results should enable Development Triage to choose between: leaving the model as it is; setting better delays per boss, which the product already supports without a code change; showing the uncertainty more clearly; changing the forecast model through an amendment; or collecting more data first. A finding that the data does not support any improvement is a useful result.

## Known context

- The database keeps, for 90 days by default, each occurrence with its forecast, origin, assumed delay and creation time, reported defeat times, and an audit of corrections and non-appearance reports. Forecasts can therefore probably be compared with later reports without asking the players for anything new. After an outage only a summary of the skipped cycles is stored.
- Only a few days of live history exist at the time of writing. Conclusions need more, at least two weeks as a first estimate. Methods and questions can be prepared before that.
- The notification defect of OBS-012 does not alter recorded times. It may have reduced attendance and reporting since 2026-12-20, so data from that period needs care.
- No permitted way of reading game events automatically was found in [OBS-005](../doc/obs/005-purple-reporting-feasibility.md).

## Scope and boundaries

- Keep actual defeat times, the time a report was received, manual corrections, assumed defeats and appearance times distinct. A defeat time is not an appearance time. Assumed defeats are never evidence of what happened.
- Reports exist mostly for the hours in which the group plays. Consider this selection in every conclusion, and treat the night as unknown unless evidence shows otherwise. Unknown variants and outcomes stay unknown.
- Require no additional routine input from players. If the existing data is insufficient, a minimal way of collecting more may be proposed, but not introduced.
- Automatic acquisition of game data and calculated appearance probabilities remain outside the product, as the product intent says. Machine learning is not a goal.
- Reading live data needs separate human approval: read-only, on a protected copy or as aggregates. Publish no member identifiers, server addresses, database contents or private catalog values. This repository is public.
- No change of product contracts, code, timers, catalog or the live service. Development, including the notification correction and amendments 020 and 021, continues independently and does not wait for this research.

The research specification will define the questions, measures and evidence expectations. Research Triage decides on sufficiency, remaining uncertainty and which observations to transfer to development.

# OBS-011 — Forecast drift across unreported boss cycles

**Date:** 2026-12-21. **Origin:** Irina's feedback to the developer during live use, followed by the developer's clarification and discussion of statistical calibration.
**Status:** Collected during P08; awaiting Development Triage. The developer approved recording the observation; Research is a proposed disposition, not yet an authorized transition.

## Reported behavior and impact

Irina reported that many expected appearances are currently shown at incorrect times. At night the group sleeps and opposing players defeat bosses; the group cannot see the resulting next-appearance times. If a boss does not appear or appears in its awakened form (reported as considerably harder to defeat), the timing shifts. Manually entering the correct time restores useful tracking. Manually maintaining all timers instead of continuing provisional estimates would be burdensome. The developer clarified that the group obtains a reliable new timing anchor when a boss appears in the morning and is defeated.

This feedback establishes a limitation of the available observations, not a reproduced implementation defect. The actual nighttime appearance and defeat times, non-appearance outcomes and awakened status are not known to Noroshi through the ordinary reporting workflow. Waiting for maintenance can reinitialize tracking but does not prevent recurrence.

## Current model and knowledge gap

[Intent](../intent.md) §§3, 4.2, 4.4 and 6 and [Specification](../spec.md) §§2.1–2.3 advance an unreported occurrence at expected appearance T plus assumed-defeat delay D (30 seconds by default, configurable per boss), then add the ordinary respawn interval R. Successive unconfirmed cycles remain labeled probable. A reported defeat or explicit manual correction restores the anchor; an explicit non-appearance report suspends tracking. An assumed defeat is not a measured event. Actual deviations may accumulate across multiple missed reports; the binary probable label does not express their magnitude. No safe automatic game-data acquisition route was established in [OBS-005](005-purple-reporting-feasibility.md).

## Research candidate

Investigate whether ordinary Noroshi usage can supply enough statistics to improve the usefulness of provisional forecasts without requiring additional routine input from players.

- Assess which historical predictions, anchors, actual reported defeat timestamps, manual corrections, explicit non-appearances, catalog parameters and counts of unconfirmed advances are already retained and can be reconstructed; identify missing evidence before proposing any prospective instrumentation.
- Compare forecasts made before an outcome with subsequent reliable reports. Distinguish actual defeat timestamps, report-receipt timestamps and manual next-appearance estimates; defeat time is not appearance time, and its difference from a forecast includes combat duration and potentially an uncertain occurrence match. Do not treat inferred nighttime kills or a synthetic catch-up history as ground truth. Reset or segment samples at maintenance, manual corrections and relevant catalog changes.
- Investigate game mechanics of non-appearance and awakened variants, and whether observed error changes with boss identity, the number of unconfirmed cycles and any other reliably observable factors. Unknown variant or outcome must remain unknown.
- Evaluate sample availability, reporting/selection bias (especially missing nighttime outcomes), sparse per-boss data and whether any candidate improvement generalizes to later reports. Compare with the current fixed-delay baseline using an appropriate chronological evaluation and explicit measures of forecast error and, where possible, uncertainty coverage. Consider calibrated delays, uncertainty ranges or confidence categories only when supported by evidence; no numerical probability of appearance or exact unknown nighttime event may be asserted.
- If existing evidence is insufficient, assess a minimal, privacy-preserving prospective collection design for later authorization. No extra routine player reporting should be required solely to collect statistics. Keep existing manual recovery and ordinary provisional scheduling behavior during any separately approved collection-only phase.

The goal is improved forecasts or a defensible statement of their limitations, not necessarily a predictive model or machine learning. A negative feasibility finding is acceptable. No dataset, statistical result, algorithm or collection mechanism has yet been established. This observation neither authorizes production access or telemetry changes nor changes the existing product scope (including the exclusion of automatic game-data acquisition and calculated appearance probabilities). No code, timers, catalog, live service or deployment has been modified.

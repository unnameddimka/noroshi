# OBS-013 — Catalog duration input cannot represent some minute offsets

**Date:** 2026-12-23. **Origin:** Irina reported updated first-appearance delays after game maintenance.
**Status:** Collected; awaiting Development Triage. **Severity assessment:** Medium — administrator self-service is incomplete; the affected catalog values can be stored and used by the scheduler.

## Observation and impact

The reported first-appearance delays include 3 hours 10 minutes and 7 hours 10 minutes. Administrators can edit a boss definition through `/edit` (`/編集`), including its `initial_delay_hours` option, and enter the same setting through `/add` (`/登録`). However, these particular durations cannot be entered exactly through the existing interface.

In [domain/intervals.py](../../src/noroshi/domain/intervals.py), `parse_initial_delay_hours` accepts only decimal hours with up to ten fractional digits, multiplies by 3600 using Decimal, and rejects a non-integral number of seconds. For 3:10 (11,400 seconds) or 7:10 (25,800 seconds), the exact value in hours has a recurring decimal expansion. Any permitted finite decimal approximation yields a non-integral number of seconds and is rejected. The same limitation applies to `parse_respawn_hours` for ordinary respawn intervals. The database and domain validation can already represent these whole-second durations; `format_hours` can display them as hours and minutes.

This is a deterministic limitation of the inspected input contract, not an observed Discord submission failure. The affected administrator therefore cannot reliably maintain all valid game timings independently. A separately authorized one-off operational correction of the 13 reported initial-delay values was applied using the existing database repository in a transaction after a verified backup. Readback and integrity checks succeeded; the existing cycles and notification records were not changed by the correction, and an audit entry was recorded for each change. This is not a permanent import or editing mechanism and does not change the product contract.

## Proposed disposition for Triage

- Consider accepting an unambiguous duration format `H:MM` (hours and minutes, not a local clock time) in addition to the existing decimal-hours format, in both duration fields of `/add` and `/edit`. Hours may exceed 23 subject to the existing duration limits; minutes must be 00–59. Preserve exact seconds, positive ordinary intervals, valid zero initial delay, and unknown/clear semantics. No silent rounding.
- Keep existing decimal input compatible. Update both Japanese and English command descriptions, relevant error text and maintained user guides so administrators can discover the format.
- Verify representative values including `3:10`, `7:10`, `0:00` (initial delay only), a duration exceeding 24 hours within bounds, existing valid decimals, invalid minutes and out-of-range values. Confirm that editing a known delay does not move a running timer and that a subsequent maintenance reset uses the exact stored delay. Retain the distinct absolute-time input semantics and existing authorization checks.
- Assess whether seconds-level duration entry is needed as well; do not broaden the scope automatically to bulk catalog editing or automatic game-data acquisition.

No code, specification, plan, or stage transition is authorized by this observation. The operational data correction is complete separately; the input limitation remains open.

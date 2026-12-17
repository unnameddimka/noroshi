# Amendment 006 — Material changes for warning eligibility after manual correction

**Date:** 2026-12-17  
**Origin:** [OBS-001](../obs/001-same-minute-warning.md), discovered during independent verification.  
**Scope:** Specification and downstream plan, implementation and verification; product intent unchanged.  
**Status at triage:** Accepted by the human developer; integration pending.  
**Historical record only:** Current requirements belong in the active specification and plan.

## Observation and rationale

The existing implementation deliberately reuses a successfully sent warning when a manual correction preserves the displayed JST minute and the boss was not suspended. It avoids unnecessary repeated role pings when a player merely adjusts hidden seconds. However, the same optimization also suppresses a new warning when an unconfirmed probable estimate becomes an ordinary estimate in the same displayed minute. The previous warning then describes a different level of certainty. The current specification does not explicitly define materiality for this decision.

The developer accepted preserving the useful optimization while distinguishing changes that matter to players. The full scheduling model continues to use seconds; materiality for warning reuse is a separate rule.

## Accepted change

For a successful manual correction that creates a replacement cycle, consider the change material for notification purposes if any of the following is true:

- The full displayed JST calendar date and minute of the appearance estimate changes.
- The probable/unconfirmed attribute changes (including clearing it by manual correction).
- A suspended/non-appearance timer becomes active.

A materially changed replacement cycle has independent notification eligibility under the existing warning-window, current-cycle, expiry, retry and deduplication rules. An already sent warning for the previous cycle does not satisfy the replacement cycle in these cases. No immediate warning outside the normal window is implied.

If none of these material changes occurs, a recorded successful warning of the superseded cycle may satisfy the replacement cycle, preventing a repeated warning solely due to a change in hidden seconds. If no successful warning was recorded, the replacement cycle remains eligible normally. Do not copy pending, failed or expired delivery as successful. The previously documented limitation for an already in-flight network operation remains unchanged.

Keep exact same-value no-op semantics, actual defeat reporting, automatic advancement, confirmation/authorization, audit, persistent cycle identity, probable labels, displayed time format and second-precision computation unchanged. This exception is limited to manual corrections; it is not a general equivalence of cycles by minute. Preserve old delivery history and current-cycle checks.

## Alternatives considered

- Keep the implementation unchanged and explicitly accept reuse even when certainty changes. Rejected in favor of semantic consistency of warnings.
- Make every new correction cycle independently eligible regardless of visible change. Rejected because hidden-second adjustments need not cause another role ping.

## Impact and propagation

| Artifact/stage | Accepted impact |
|---|---|
| Intent | None. |
| Specification | Earliest affected stage. Clarify §4 materiality and its relation to §2.1 correction semantics; add acceptance coverage for successful warning reuse, certainty change and suspended recovery. Preserve A10, A18, A20, A31, A40 and all other contracts. |
| Plan | Remaining-work delta only: targeted correction, tests, regression and independent review, then outstanding P07–P09 delivery work. |
| Implementation | Tighten the existing successful-delivery reuse condition in the manual correction path; retain the durable delivery model and all previous corrections. No schema change or new command/UI required. |
| Verification | Test same displayed minute with hidden-second changes, changed date/minute, probable-to-ordinary correction at the same instant, suspended-to-active recovery, no previously successful warning, window boundaries and restart/deduplication. Recheck affected behavior and preserve prior review evidence; run regression on the new candidate. |
| Operations / deployment | No substantive operational change anticipated. Existing live testing and release gates remain pending. |

Example: a recorded warning for ordinary 14:00:10 remains valid after correction to ordinary 14:00:00 on the same JST date. A recorded probable warning for 14:00:00 does not satisfy an ordinary replacement at 14:00:00. A suspended timer recovered at the same displayed minute receives independent eligibility. Moving to 14:01 is material. In every case, scheduling and window calculations use exact seconds.

On 2026-12-17 the human developer concluded triage, accepted this amendment and authorized publication and return to Intent → Specification. The existing candidate `89f965c` and its review evidence are retained. The specification, plan and implementation have not yet been amended by this record.

## Specification integration — 2026-12-17

The developer authorized integration of the accepted change and transition to Planning. D16 records the decision and rationale; §2.1 links correction cycle creation to §4.1; §4 and §4.1 define materiality, durable reuse of recorded successful delivery, independent eligibility otherwise, existing warning-window and second-precision constraints, and unchanged in-flight limitations. A46 covers the accepted scenarios; A01–A45 remain unchanged. The independent review scope includes A46. No intent, plan or implementation change is made by this integration.

English specification blob: `fb185dca86dd26263d3b66b9f509372b569c7748`; Japanese specification blob: `11e817092810bb318a73ceaead119cab8be8ce6f`. Both are included in the same commit as this record. Plan propagation, implementation delta and subsequent verification remain pending.

## Plan integration — 2026-12-17

The developer approved the remaining-work plan and transition to Implementation. R04 covers the targeted warning-reuse correction and A46 tests; R05 covers full regression, documentation consistency and candidate publication. Completed packages are no longer scheduled as implementation work. P07 retains independent review and outstanding live/upgrade evidence, P08 deployment and P09 acceptance. All 46 acceptance criteria are mapped to remaining work. Prior review evidence is retained; no implementation or new verification is claimed by this plan integration.

English plan blob: `1ca63aa99ff7b32ddc04842cff9f540d57e692f2`; Japanese plan blob: `da06bd97e1d2ba535a3d07745cccde158cea637c`. Both are included in the same commit as this record. Implementation remains pending.

## Implementation integration — 2026-12-17

R04 and R05 are complete. The manual correction path in `src/noroshi/application/tracker.py` now reuses a recorded successful warning only if the old estimate was also not probable; the conditions for the displayed JST date/minute and for a suspended timer already existed and are unchanged. No schema, command, text or operations guide change was necessary.

Tests for A46 are in `tests/integration/test_warning_reuse.py`: 25 cases, of which the four about a corrected probable estimate fail on the previous source. Corrected commit: `0d85e34a257d75b883cb50d5d58fb1a8bb31aca2`. Image: `ghcr.io/unnameddimka/noroshi@sha256:6b3e50b1a155f5ac36dd25460aafa2898b699a76f47a06749221ddc47f6b7d7e`. Full evidence is in STATE.md. Independent verification by P07 remains pending.

# OBS-012 — Notification delivery fails for long occurrence IDs

**Date:** 2026-12-22. **Origin:** Developer noticed prolonged silence in the notification channel; read-only production diagnosis during P08.
**Status:** Collected; awaiting Development Triage. **Severity assessment:** High — loss of a core product function; blocks successful live commissioning and acceptance. The developer authorized recording the observation, not implementation or deployment.

## Observed behavior and impact

On the target instance, Docker reported healthy and zero restarts since the latest start. The Discord gateway connected, the database opened, and 50 boss timers were restored. Nevertheless, `noroshi.workers.scheduler` repeatedly logged `alert not delivered`, category `http_400_50035`. The problem continued after the stop/start on 2026-12-22 (15:11–15:22 UTC).

Read-only inspection identified the running OCI revision as `512a2f3aa1d58c89a58914a4c9375449212a750b`, image ID `sha256:970650073f26511a33e6cb97a731dd79ff02d3680b3f941dadee2df65463b509`, matching the R16 deployment record. The separate on-host SOURCE_REVISION file still held the earlier revision; the running image label, not that file, establishes the inspected image identity.

Available container log snapshot through 2026-12-22 16:34:23 UTC:

| Outcome | Nonce length | Attempts | Distinct cycles |
|---|---:|---:|---:|
| Alert sent | 11 | 46 | 46 |
| Alert not delivered (HTTP 400 / 50035) | 27 | 1461 | 294 |

First observed failure: 2026-12-20 13:10:32 UTC. Last logged success: 2026-12-21 06:22:38 UTC (15:22 JST), with a short ID. Failure attempts by UTC date: 205 on Dec 20, 750 on Dec 21, 506 on Dec 22 at the snapshot cutoff. Retries are counted as attempts, not distinct lost messages; the available log is not a complete historical delivery audit. No successful long-ID delivery was observed. No current warning was sent during diagnosis.

## Likely cause

The deployed `src/noroshi/discord_adapter/gateway.py`, `DiscordGateway.send_alert`, constructs `nonce=f"noroshi-{alert.cycle_id}"` to mitigate duplicate messages after ambiguous failures. R16 changed new occurrence IDs from short sequential integers to time/random-based long integers to protect against reuse after restoring a database (see root STATE.md). A 19-digit ID plus the eight-character prefix yields 27 characters. The [Discord Create Message API contract](https://github.com/discord/discord-api-docs/blob/main/developers/resources/message.mdx#create-message) limits nonce to 25 characters. The complete separation of observed successes and failures by length supports this diagnosis strongly. Example (synthetic): `noroshi-1234567890123456789` is invalid.

The current error classifier retains only HTTP status and Discord error code, not field-level validation details. The exact rejected field has therefore not been independently observed in a response body; validate the hypothesis with a regression and authorized live delivery after correction.

## Proposed disposition for Triage

- Treat the nonce issue as an implementation regression against [Intent §4.3](../intent.md) and [Specification §4](../spec.md), not a change to timer behavior. Use a deterministic bounded representation of the full occurrence ID (e.g. decimal ID without the long prefix, possibly with a short namespace), avoiding truncation/collision and retaining retry identity. Verify supported library/API deduplication semantics. Preserve R16 occurrence IDs, existing database, delivery state, warning window, eligibility, role mentions, correction materiality and no replay of expired alerts.
- Add a regression covering old and new IDs, boundary length, stable same-cycle retry and distinct-cycle separation; ensure the request would meet the actual Discord contract, not simply a permissive mock. Retain applicable outbox/restart/expiry/dedup regressions. Independently verify the selected candidate, then authorize controlled upgrade and actual in-window delivery confirmation without unsolicited test pings or historical alert spam.
- Investigate the separately visible monitoring gap: repeated permanent failures persisted while the container was healthy. Distinguish process liveness from functional notification readiness, log safe actionable validation details and surface sustained delivery failures to operator monitoring even when no alert is currently due. Assess threshold/recovery semantics and diagnostic versus restart behavior against Specification's operational health contract; avoid restart loops on permanent API errors and avoid exposing secrets or user content. Triage may choose a separate amendment if the desired behavior exceeds the current contract; do not make a monitoring redesign a prerequisite for the urgent nonce correction without a decision.
- Check why the on-host revision marker is stale in the applicable authorized operational follow-up; do not infer a wrong deployed image from that marker alone.

Proposed priority: expedite restoration, preserve verification and production authorization gates. No code, database, timers, messages, settings, monitoring automation, or deployed service was changed. No transition is authorized by this record.

# OBS-010 — Update announcement in the notification channel

**Date:** 2026-12-20. **Origin:** Developer request following the R16 deployment and publication of the first [release notes](../release-notes/2026-12-20.md).
**Status:** Collected during P08; awaiting Development Triage. This observation does not change the product contracts or authorize implementation or a live message.

## Desired workflow

When Noroshi first starts after an update, send one message to the configured notification channel announcing that the bot has been updated and linking to the release notes for the running release. The announcement is user-facing and should be in Japanese, with the corresponding Japanese release-notes link (for example, [2026-12-20](../ja/release-notes/2026-12-20.md)).

The announcement is per update, not per process start: routine restarts, reconnects and subsequent starts of the same installed release must not repeat it. Members should be able to discover what changed without being told separately by the operator.

## Questions for Development Triage

- Determine how an installed release and its published notes are identified; distinguish an actual product update from a restart or a documentation-only build.
- Define behavior for first installation, rollback/re-upgrade, missing release notes or notification channel, and temporary delivery failures or a crash during delivery. Preserve the intended one-time behavior without repeated announcements.
- Consider a concise Japanese message without unsolicited role mentions. Use the existing configured notification channel; do not create a new channel or grant permissions for this observation.

No design, persistence mechanism or delivery guarantee has been selected. If accepted, reconcile the appropriate contract, plan, implementation and verification through the normal lifecycle. This is a new usability request, not evidence of a defect in the deployed R16 release.

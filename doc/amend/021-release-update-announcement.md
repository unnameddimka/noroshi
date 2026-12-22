# Amendment 021 — One announcement per product update

**Date:** 2026-12-22
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-010](../obs/010-release-update-announcement.md).
**Related decisions:** [002](002-containerized-deployment.md), [017](017-compact-mobile-notifications.md).

## Context and rationale

Release notes for players exist since the R16 update, but members only learn about them if the operator tells them. The developer asked for one message in the configured notification channel when Noroshi first starts after an update, with a link to the Japanese release notes of the running release. It is a usability request, not a defect.

The developer considered whether the intent has to change, because it describes notifications about bosses only. The announcement is accepted as a small convenience within ease of use, not as a new purpose of the product.

## Accepted change

- After an update that has published release notes, send one short Japanese message to the configured notification channel with a link to the Japanese notes of that release. Mention no role or member.
- Announce per release, not per process start. Restarts, reconnects and further starts of the same release do not repeat it. A rollback is not announced, and neither is returning to a release that was announced before.
- A release without published notes is not announced. This covers documentation-only builds and purely technical ones.
- The announcement is secondary. Its failure never delays or prevents tracking, warnings or the panel, and if delivery is uncertain, missing it is preferable to repeating it.
- Without a configured notification channel nothing is sent. Create no channel and request no permission for it.

## To be settled in the specification

- How the running release and its notes are identified inside the image. The notes must be published before the image that links to them.
- How the application remembers what it has announced across restarts, rollbacks and restored backups. If this needs a schema change, state its effect on rollback explicitly; compare it with alternatives that keep the schema.
- Behavior on a first installation and for a release that was skipped, and how long a temporary failure is retried.
- Exact wording, and that the link opens on the players' phones.

## Alternatives considered

- Announcing manually by the operator: possible today without a change, but easily forgotten.
- Including it in the urgent notification correction: rejected, because it may need stored state and would delay the correction and complicate its rollback.

## Impact and propagation

Earliest affected stage: Specification (§§4, 6 and 7, and a new acceptance criterion). Then the Plan, including the publication of notes before the build, implementation and tests, both user guides, operations guide, independent verification and deployment. The rules for boss warnings, their delivery records and deduplication are not changed.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

# Amendment 017 — Actionable compact mobile warnings

**Date:** 2026-12-19
**Scope:** Specification and downstream contracts; intent unchanged.
**Decision at Development Triage:** Accepted by the human developer.
**Origin:** [OBS-007.7](../obs/007-mobile-commissioning-feedback.md).
**Related decisions:** [012](012-compact-mobile-overview.md), [013](013-game-respawn-probability.md).

## Context and rationale

The generic introductory wording consumes the visible part of Irina's iPhone notification preview, forcing her to switch away from the game to see which boss is due. The existing intent already requires timely, informative warnings. Put useful information before generic explanatory text.

## Accepted change

- Put the boss name, actual time remaining to the expected appearance, and applicable known game-defined appearance probability (013) first in a concise Japanese warning. Omit unknown probabilities; never imply a guaranteed appearance.
- Remove the generic preparatory headline. For a probable/unconfirmed estimate, put a compact, unambiguous indication of uncertainty in the first line as well. This refines 012's full-label rule for warnings; preserve the meaning and retain required precise JST timing and explanatory information in a compact form, with secondary details following the actionable first line as appropriate.
- Preserve the existing five-minute warning window, actual remaining time for late warnings, notification eligibility, expiry, deduplication, safe delivery and optional authorized role mention. The probability is informational only.
- Confirm actual mobile push preview readability on iPhone during commissioning. Do not guarantee a specific truncation length or delivery behavior controlled by Discord/iOS and user settings.

Exact Japanese wording, placement of remaining required details and role mention, and concise uncertainty representation are specification decisions. This is a presentation change, not a new notification service or game integration.

## Impact and propagation

Earliest affected stage: Specification (notification content and acceptance evidence). Reconcile implementation, guide, tests, plan, deployment and acceptance; intent, timer and delivery semantics unchanged.

**Current lifecycle status:** [Amendment register](STATE.md). This decision record is frozen.

# Research Plan — PURPLE integration for manual defeat reporting

**Date:** 2026-12-18  
**Inputs:** [Intent](intent.md), [Specification](spec.md).  
**Authorized work:** Public documentary investigation and product-context analysis only.

## P1 — Establish actual communication capability (Q1, Q2)

Search Japanese and English official PURPLE / NCSOFT / Lineage2M pages and support/help material; optionally search Korean first-party material for additional context without assuming Japanese applicability. Look specifically for PURPLE Talk, clan/group channels, game synchronization, PC/mobile/web access, notifications and reachability. Search for public developer/API/bot/webhook documentation, terms for app registration, chat scopes, officially supported forwarding including third-party integrations; use Japanese/Korean/English variants. Record sources, their locale/date and exact capability established. If search is negative, identify actual search scope and avoid a universal negative claim.

## P2 — Permission and operational evidence (Q2, Q3, Q6)

Find the Japanese provider's official terms and operation policy, and any PURPLE-specific privacy/terms documentation. Identify restrictions relevant to nonstandard clients, unattended accounts, scraping, unauthorized automation and data disclosure, distinguishing published clauses from interpretations. Seek public indications of third-party integrations and sanctioned runtime/access; treat unofficial projects or human-client functionality only as leads, not proof of permission. No testing of private endpoints, accounts, credentials or production; do not download or run untrusted code.

## P3 — Compare intentional-reporting routes (Q4–Q6)

Use established capabilities and explicit unknowns to compare: a documented server-side PURPLE integration if evidenced; permitted native forwarder/bot if offered; user-triggered native share/copy or official notification handoff if evidenced; a separate minimal mobile/browser/overlay reporting interface as a partial alternative (not a PURPLE integration); existing Discord as baseline. Mention nonstandard client automation only at risk/feasibility classification level; no operational bypass instructions. For each, consider actual player workflow, supported environment, auth/consent, response, hosting, failure handling and uncertainty.

Read the applicable product intent/specification and relevant development observations. Analyze source identity, permission mapping, stable event identity, reporting syntax, time semantics, ambiguity, retry, confirmation and data minimization requirements against existing Noroshi semantics. No product design selection or implementation.

## P4 — Synthesize and stop

Publish internal observations in `research/obs/` with Q-IDs, source URLs, dates/locales where available, evidence versus inference, concrete unknowns, route comparison, decision options and recommendation. State what was and was not tested. If public sources are inaccessible or insufficient, report the limitation and a narrowly scoped next evidence step; do not perform a live experiment or make a prohibited assumption. Check every Q against the research specification and present Research Triage with options to continue, suspend, complete or terminate and independently whether to export any findings. Do not export or amend product artifacts; stop at triage.

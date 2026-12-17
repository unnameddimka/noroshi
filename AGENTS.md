# AGENTS.md — Noroshi repository rules

These rules apply to the entire repository.

## Product intent and change procedure

- MUST use the current product intent (`doc/intent.md`) as the source of product purpose and requirements. The supplied reference bot is a functional example, not an authoritative design.
- MUST preserve known rationales for significant decisions; do not invent motivations or represent engineering choices as user requirements.
- MUST keep intent, specification and plan as living documents. Discuss proposed changes before creating or modifying artifacts; wait for explicit user authorization for the relevant stage. Approval of one stage does not authorize the next stage.
- MUST propagate approved changes through the affected stages (intent → specification → plan → implementation → verification), subject to separate stage authorization. Temporary differences between document stages are allowed during this procedure; identify pending propagation explicitly, and do not implement against an outdated specification. Never silently amend a later stage merely because an earlier stage changed.

## Bilingual living documentation

- MUST use English as the canonical project documentation language. Base documentation lives under `doc/`.
- MUST maintain a complete, living Japanese translation of every project documentation file under `doc/ja/`, mirroring its relative path. For example, `doc/spec.md` corresponds to `doc/ja/spec.md`. These are not historical snapshots.
- MUST create or update the Japanese counterpart in the same commit as any creation or modification of its English source. This applies to intent, specification, plan and other project documentation, including amendments. Do not duplicate the `ja/` subtree recursively.
- MUST keep both versions semantically equivalent, including structure, requirement and acceptance-test identifiers, rationale, constraints, uncertainty, status and examples. Preserve code, identifiers, command names and technical literals where appropriate. Write natural Japanese rather than mechanically translating word for word. Write Irina's name as イリナ in Japanese.
- MUST keep changes scoped to the authorized stage: translating an existing specification does not authorize amending its requirements; translate the actual source revision, even when intent propagation is pending.
- MUST include semantic equivalence and translation completeness in independent document review. Documentation changes are incomplete until both versions are synchronized. If an inconsistency cannot be resolved, report it and do not claim synchronization.

## Repository safety

- MUST NOT commit credentials, real Discord IDs, production database contents or infrastructure secrets. This repository is public.
- MUST NOT make production changes or deploy without authorization for that stage.

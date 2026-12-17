# AGENTS.md — Noroshi repository rules

These rules apply to the entire repository.

## Product intent and change procedure

- MUST use the current product intent (`doc/intent.md`) as the source of product purpose and requirements. The supplied reference bot is a functional example, not an authoritative design.
- MUST preserve known rationales for significant decisions; do not invent motivations or represent engineering choices as user requirements.
- MUST keep intent, specification and plan as living documents. Discuss proposed changes before creating or modifying artifacts; wait for explicit user authorization for the relevant stage. Approval of one stage does not authorize the next stage.
- MUST propagate approved changes through the affected stages (intent → specification → plan → implementation → verification), subject to separate stage authorization. Temporary differences between document stages are allowed during this procedure; identify pending propagation explicitly, and do not implement against an outdated specification. Never silently amend a later stage merely because an earlier stage changed.

## Living documents and historical amendments

- MUST maintain intent, specification, plan and other active documentation as integrated descriptions of the current agreed state, within each document's scope. Incorporate approved changes directly in the appropriate sections, including requirements, technical decisions, constraints, acceptance criteria and relevant known rationales. Remove superseded statements and stale pending-stage notes. Do not maintain a baseline plus a list of patches to apply mentally.
- MUST keep historical amendment records in `doc/amend/`, with Japanese counterparts in `doc/ja/amend/`. Use stable sequential identifiers and descriptive filenames. Record the date, reason, agreed change, affected stages, authorization and available commit references. One record may track a change through several separately authorized stages. Record stage progression in the historical record rather than adding amendment-specific sections or revision banners to active documents.
- MAY consult historical amendments to recover the reasoning behind decisions, the context of earlier discussions, discarded alternatives and the evolution of requirements. The archive is supplementary evidence, not an authority for current requirements; do not infer missing motivations or reintroduce superseded decisions.
- MUST ensure technical consistency and completeness independently of the archive. If either or both amendment directories disappear, the active documentation, implementation, tests, build, deployment and operational procedures must still be usable and mutually consistent, subject to explicitly pending authorized stage transitions. No current requirement, technical decision or acceptance criterion may exist only in the archive. Historical reasoning and provenance may be lost without invalidating the technical design. Never require agents to replay historical amendments to obtain the current state.
- MUST check this property when reviewing documentation changes. During a staged change, update only the authorized active document(s), preserve an explicit pending-stage indicator where necessary outside the historical archive, and block downstream implementation until the applicable specification and plan have been reconciled. The archive must not be required to discover a pending technical inconsistency. Do not create later-stage artifacts without authorization.

## Bilingual living documentation

- MUST use English as the canonical project documentation language. Base documentation lives under `doc/`.
- MUST maintain a complete, living Japanese translation of every project documentation file under `doc/ja/`, mirroring its relative path. For example, `doc/spec.md` corresponds to `doc/ja/spec.md`. Active documents are living translations, not historical snapshots; translations of amendment records mirror the historical originals.
- MUST create or update the Japanese counterpart in the same commit as any creation or modification of its English source. This applies to intent, specification, plan and other project documentation, including amendments. Do not duplicate the `ja/` subtree recursively.
- MUST keep both versions semantically equivalent, including structure, requirement and acceptance-test identifiers, rationale, constraints, uncertainty, status and examples. Preserve code, identifiers, command names and technical literals where appropriate. Write natural Japanese rather than mechanically translating word for word. Write Irina's name as イリナ in Japanese.
- MUST keep changes scoped to the authorized stage: translating an existing specification does not authorize amending its requirements; translate the actual source revision, even when intent propagation is pending.
- MUST include semantic equivalence and translation completeness in independent document review. Documentation changes are incomplete until both versions are synchronized. If an inconsistency cannot be resolved, report it and do not claim synchronization.

## Repository safety

- MUST NOT commit credentials, real Discord IDs, production database contents or infrastructure secrets. This repository is public.
- MUST NOT make production changes or deploy without authorization for that stage.

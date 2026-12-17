# AGENTS.md — Noroshi repository rules

These rules apply to the entire repository.

## Governing documents and workflow

- MUST read and follow the reusable [development methodology](METHODOLOGY.md) and current [process state](STATE.md) before acting. The methodology defines the general lifecycle, artifact authority, amendment process, human-attention principle and independent review. This file defines their Noroshi-specific application.
- MUST use the current product intent (`doc/intent.md`) as the source of product purpose and requirements. The supplied reference bot is a functional example, not an authoritative design.
- MUST respect the active transition and write scope in STATE.md. Upstream inputs are read-only; only designated outputs and subordinate artifacts within explicit authorization may be modified. Amendment proposals may be published at any level. Discuss proposed changes before creating or modifying artifacts and wait for explicit user authorization for the relevant work. The human alone authorizes stage transitions; do not edit the methodology, project rules or state permissions to bypass this boundary.
- The active product contracts are `doc/intent.md`, `doc/spec.md`, `doc/plan.md` and their Japanese counterparts. Implementation, verification, deployment and acceptance follow the methodology and the authorized plan. P01–P09 are plan work packages; they do not themselves authorize crossing a lifecycle gate.
- Historical amendment records live in `doc/amend/`, with Japanese counterparts in `doc/ja/amend/`. Use stable sequential identifiers and descriptive filenames. After triage, freeze numbered amendment decision records. Maintain current decision and propagation status, affected stages, evidence and pending work in [doc/amend/STATE.md](doc/amend/STATE.md), mirrored in `doc/ja/amend/STATE.md`. Do not append downstream progress to numbered amendment files. A substantive change to an accepted decision requires a separate linked amendment. The root STATE.md links to the register and retains the current project stage, authorization, actionable pending contract changes and blockers, not duplicate per-amendment tracking. The archive may inform reasoning but must not be required for technical consistency or discovery of a pending blocker.
- Changes to `METHODOLOGY.md`, `AGENTS.md` or the active transition/permissions in `STATE.md` require explicit human direction. Agents may record factual progress, proposed amendments and blockers without granting themselves new authority or clearing unresolved inconsistencies.

## Bilingual living documentation

- MUST use English as the canonical project documentation language. Base documentation lives under `doc/`.
- MUST maintain a complete, living Japanese translation of every project documentation file under `doc/ja/`, mirroring its relative path. For example, `doc/spec.md` corresponds to `doc/ja/spec.md`. Active documents are living translations, not historical snapshots; translations of amendment records mirror the historical originals.
- MUST create or update the Japanese counterpart in the same commit as any creation or modification of its English source. This applies to intent, specification, plan and other project documentation, including amendments. Do not duplicate the `ja/` subtree recursively.
- MUST keep both versions semantically equivalent, including structure, requirement and acceptance-test identifiers, rationale, constraints, uncertainty, status and examples. Preserve code, identifiers, command names and technical literals where appropriate. Write natural Japanese rather than mechanically translating word for word. Write Irina's name as イリナ in Japanese.
- MUST keep changes scoped to the authorized stage: translating an existing specification does not authorize amending its requirements; translate the actual source revision, even when intent propagation is pending.
- MUST include semantic equivalence and translation completeness in independent document review. Documentation changes are incomplete until both versions are synchronized. If an inconsistency cannot be resolved, report it and do not claim synchronization.
- `METHODOLOGY.md`, `AGENTS.md` and `STATE.md` are root-level process documents maintained in English only. They are outside the bilingual product-document tree.

## Repository safety

- MUST NOT commit credentials, real Discord IDs, production database contents or infrastructure secrets. This repository is public.
- MUST NOT make production changes or deploy without authorization for that stage.

# AI-native product development methodology

**Status:** Living methodology, to be refined through practical use.

**Scope:** This document defines a project-level collaboration and artifact lifecycle. Its normative terms describe project procedures, not the configuration or capabilities of an AI service. Project roles, stage approvals and write scopes apply only within the permissions, policies and capabilities independently provided by the execution environment. If an operation is unavailable or not permitted, record the limitation and use an authorized alternative or leave the operation pending. The same scope applies to project-specific state markers and amendment records.

## 1. Persistent product intent

The product exists to meet human needs. Its intent describes the purpose, target users, desired outcomes, constraints and known reasons for those outcomes, independently of implementation choices where possible.

- MUST preserve access to the current product intent throughout the lifecycle. Every substantive artifact, decision and engineering action must be traceable to that intent, directly or through its upstream contracts.
- MUST distinguish product needs from technical solutions, assumptions and preferences. Do not silently rewrite the purpose to accommodate implementation.
- MAY revisit any requirement, including the product intent itself, when new information or human judgment warrants a change. Intent is persistent in context, not immutable.

## 2. Artifact hierarchy and lifecycle

A project uses an explicit hierarchy of artifacts, each transforming upstream information into a more concrete output. The default forward lifecycle is:

| Transition / active stage | Inputs (read-only) | Primary outputs (writable within authorization) |
|---|---|---|
| Needs → Intent | User needs, evidence, constraints | Product intent |
| Intent → Specification | Current intent | Product and technical specification |
| Specification → Plan | Intent, specification | Implementation and delivery plan |
| Plan → Implementation | Intent, specification, plan | Source, tests, build and deployment assets |
| Implementation → Verification | Intent, specification, plan, candidate implementation | Test evidence, independent review and verification results |
| Verification → Deployment | Current contracts, verified release and evidence | Authorized deployed system, deployment and operational evidence |
| Deployment → Acceptance | Current contracts, deployed product and verification evidence | User acceptance, feedback and remaining issues |

Every stage may also produce amendment proposals concerning higher-level artifacts. The human–AI working partnership (symbiont) produces both the ordinary downstream outputs and the upstream amendment proposals discovered during the stage. An amendment proposal is an output of the stage, not a direct modification of its protected inputs.

This hierarchy defines authority and dependencies, not a one-pass waterfall. Triage is a conditional stage of the lifecycle, not another level of product artifacts. When a completed stage has published unresolved amendments, the next transition is to Triage rather than the ordinary forward successor. Triage returns to the earliest stage affected by an accepted amendment, or permits ordinary progression if no accepted change requires a return and no blocker remains. All transitions remain human-controlled under section 3.

Projects may adapt stage names, artifact paths, roles and internal work breakdowns while preserving explicit ownership and upstream/downstream boundaries. Technical tests are produced with implementation; independent verification evaluates the resulting candidate. User acceptance is an actual human judgment, not a substitute for technical tests.

## 3. Human-controlled stage transitions

- MUST maintain a single explicit current project process-state marker (for example STATE.md). It identifies the active transition/stage, read-only inputs, authorized writable outputs, relevant scope, actionable pending changes, blockers and next required transition. Track individual amendment decisions and propagation in a separate amendment register (section 7); the project state links to that register and retains substantive information about blockers affecting the active work. Project-specific paths belong in the marker or project rules.
- MUST switch lifecycle stages only on explicit human instruction. Authorization to finish one stage does not imply authorization to start another. A stage transition is not evidence that the prior stage actually passed its checks.
- MUST verify current state and applicable artifact authority before acting. If state is missing, ambiguous or inconsistent with the requested action, resolve that discrepancy before modifying protected artifacts.
- MAY complete internal tasks, perform relevant checks and make bounded engineering choices autonomously within the active stage and explicit scope. Internal steps of an implementation plan do not require individual lifecycle transitions unless the human has chosen to treat them as such.
- MUST distinguish recording progress, blockers or amendment proposals from switching the stage. An agent may update factual process status but must not use that ability to grant itself permissions, clear unresolved blockers, or authorize a transition.
- MUST report completion of the stage together with its ordinary outputs, evidence and published amendments. If unresolved amendments exist, record Triage as the required next stage. Do not advance to ordinary downstream work (including independent review after implementation) before that triage. The human authorizes the transition and may conduct and conclude triage in dialogue before the state marker is updated to the authorized return stage; record the intervening decision explicitly.

## 4. Agent write boundaries

- MUST treat upstream/input artifacts as read-only during the active stage. Reading, reviewing and reporting defects in them is allowed; modifying them is not.
- MAY create or modify the designated outputs and their subordinate implementation artifacts within the authorized scope. Downstream position is a necessary permission boundary, not blanket authorization to execute all later stages. A separately gated artifact or external action still requires its own authorization.
- MAY publish amendment proposals concerning any artifact level, including protected upstream inputs. Publishing a proposal does not change current requirements or authorize its integration.
- MUST NOT bypass the boundary by editing project instructions, methodology, state permissions, translations, generated derivatives or equivalent copies of protected inputs. Changes to process rules themselves require explicit human authorization.
- MUST respect additional project rules, access permissions and safety requirements. If they conflict with the current task, report the conflict rather than expanding authority.

## 5. Iteration, triage and amendment propagation

The lifecycle is iterative at every level. Discovery during design, implementation, review, deployment or use may expose a better solution or a flaw in an earlier decision.

### 5.1 Stage outputs and publication

1. Identify the observation or problem, its impact, the affected artifacts, proposed change, known rationale, alternatives and implications; publish an amendment record when appropriate. Uncertainty and unknown rationale must remain explicit rather than invented.
2. A stage may finish its authorized work and publish its ordinary outputs and amendments together, provided the work can proceed consistently and safely under the current contracts. Do not silently change a protected contract. If a proposed amendment is necessary to resolve a blocking inconsistency, stop the dependent work, record the blocker and seek human direction; independent authorized work may continue.
3. Preserve the completed work and its evidence. At stage completion, if published amendments remain unresolved, the next required transition is to Triage, not the normal successor. Published amendments take priority over ordinary downstream review of the completed work.

### 5.2 Triage

Triage evaluates the problem that motivated each amendment, not merely the proposed solution. Its inputs are the current intent and relevant contracts, the published amendments, their evidence and the completed stage's outputs. Its outputs are explicit human decisions and an impact/return assessment; triage itself does not integrate changes into protected product artifacts.

- Present material choices, known reasons, consequences, alternatives and uncertainties to the human. Decisions may accept, reject, defer, merge or reformulate proposals. Distinguish the proposal, human decision, permission to integrate it, and completed integration.
- Assess the earliest artifact level actually affected by each accepted change. The return stage is determined by the accepted solution, not by the level the original author proposed changing. For example, a resource limitation might motivate a proposal to reduce product intent, but triage may instead decide to postpone deployment and amend only the plan.
- Determine the earliest stage affected across all accepted amendments and the downstream propagation scope. Record individual decisions and propagation scope in the amendment register, and record the actionable substantive summary, blockers and return target in the project state marker. Preserve the problem, rationale and authorized decision in the amendment record. A pending blocking change must remain discoverable even if the archive is unavailable.
- The human explicitly authorizes the next stage. If accepted changes require a return, go to the earliest affected stage. If no return is required, ordinary forward progression is possible only after the applicable gate and any remaining blockers have been addressed. Deferred amendments must retain their status and any dependency restrictions; deferral is not integration or permission to ignore a blocker.

### 5.3 Integration and propagation

1. On explicit human instruction, return to the selected stage. Integrate the authorized change into the active output and update its checks. Leave upstream inputs unchanged.
2. Review the result, report readiness and remaining discrepancies, and propagate to affected downstream stages in dependency order, each under appropriate human authorization. Do not treat agreement with a change as permission to modify every stage at once.
3. Preserve useful downstream artifacts already produced. Reconcile them against the updated contracts; reuse unaffected implementation and evidence, implement the necessary delta, and rerun affected checks. A return does not imply discarding the completed work or claiming that previously collected evidence proves the new requirements.
4. Reconcile all affected contracts and verification evidence before resuming work that depends on them. Unaffected work may continue only if authorized and demonstrably independent of the unresolved change. Any newly published amendments again follow the triage rule at stage completion.

Do not reopen unaffected stages merely to repeat the procedure. If a change affects only specification, return to specification rather than rewriting intent. If a change affects intent, reconsider all dependent artifacts. Temporary divergence during authorized propagation is acceptable only when explicit, bounded and not used to justify implementing against outdated requirements.

## 6. Living documentation

- MUST maintain active artifacts as integrated descriptions of the current agreed state within their scope, rather than a baseline plus a patch stack.
- MUST incorporate accepted changes directly in the appropriate requirements, design, plan, code, tests and operational instructions as each authorized stage is reconciled. Remove obsolete and contradictory statements.
- MUST keep the active documents technically sufficient and mutually consistent when propagation is complete. A reader must not reconstruct the current design by replaying the change history.
- MUST keep process status separate from product requirements. Record pending project-stage transitions in the project state marker and amendment-specific propagation in the amendment register; preserve actual design rationale where it helps the reader understand the current artifact.

## 7. Historical memory

- MUST keep historical amendment decision records in a designated archive separate from active documents. Records contain identifiers, date, scope, known reason, proposed/agreed change, decisions, alternatives where known, and authorization. Distinguish proposals from approved decisions. Once triage concludes, the numbered decision record is frozen; subsequent integration, implementation and verification progress is recorded in the separate register, not appended to the decision record. A substantive revision of an accepted decision is a new linked amendment requiring appropriate human authorization; a correction of a historical record requires explicit authorization and must not silently change the decision.
- MUST maintain a living amendment register (for example `amend/STATE.md`) as the single source of current amendment lifecycle status. Record each stable ID and record link, decision disposition, affected stages, per-stage propagation status, evidence/commit references, remaining work and relevant blockers. Distinguish acceptance of a proposal from integration, implementation and independent verification. Update the register when factual progress is established within an authorized stage, not as a means of authorizing a transition or marking unperformed work complete. A project's main state marker must not duplicate the per-amendment progress register; it still summarizes blockers and actionable pending contract changes that affect the current work. The register is process metadata, not a product contract or a second project-stage authority.
- MAY consult the archive to recover the reasoning behind decisions, previous constraints, rejected alternatives and product evolution.
- MUST NOT treat historical records as authoritative current contracts. An old decision may have been superseded.
- MUST preserve technical consistency, current requirements, verification criteria and operational usability independently of the archive. Removing the archive may lose historical reasoning and provenance but must not lose necessary technical information, including the existence and content of unresolved blocking changes.
- MUST test or review this independence when appropriate. The archive is memory of evolution, not a dependency of build, runtime, tests, deployment or current design.

## 8. Decision rationale

Known decision rationale is valuable context. Preserve it alongside significant current decisions or in historical records, without converting documentation into a mandatory justification exercise for every choice.

- SHOULD capture reliably known motives, constraints and alternatives from dialogue or evidence when useful. The agent may ask for clarification; the human is free not to provide a rationale.
- MUST NOT invent motives, attribute inferred preferences to the human as fact, or present agent-selected engineering details as explicit human requirements.
- MUST distinguish confirmed facts, inferred rationale, engineering recommendations and unresolved uncertainty.
- The absence of a known motivation is not a defect in an otherwise valid requirement or decision.

## 9. Optimization of human attention

The objective is to optimize the use of human attention, not minimize human participation.

- MUST support the human's ability to make competent decisions. When a decision requires human judgment, provide the relevant context, viable alternatives, consequences, trade-offs, risks, material uncertainty and an argued recommendation where justified.
- MUST calibrate detail to the importance of the decision and the human's needs. Surface consequential information, not indiscriminate logs or routine questions. Avoid hiding uncertainty or using a recommendation as a substitute for informed choice.
- MAY autonomously perform routine engineering work within explicitly granted authority. Reduce unnecessary interruptions by resolving reversible, low-impact details competently.
- MUST respect the human's right to participate at any level of detail, change priorities, request evidence or revise earlier decisions. Silence or lack of objections is not permission to exceed authority.
- Measure success by the value of the human attention used and the quality of the resulting decisions, not by the number of questions avoided or the amount of human involvement eliminated.

## 10. Independent review and evidence

- SHOULD separate design, implementation and independent review roles where practical; a reviewer should not be the same author validating their own work. If independence is unavailable, state that limitation explicitly.
- MUST review against the current intent, specification and applicable plan, including traceability, correctness, safety, usability, consistency and relevant verification evidence. Reviewers report findings and propose amendments without rewriting protected artifacts.
- MUST distinguish actual executed checks from planned tests, simulated results, assumptions and human acceptance. Record reproducible evidence, severity, impact and blockers; never claim an unperformed verification.
- MUST return substantive upstream defects through the amendment and stage-transition procedure. Implementers may correct implementation defects within their authorized stage; reviewers must not silently expand their write scope.
- MUST obtain the required human decision before proceeding through gated transitions, including deployment and acceptance. A successful build, passing tests or completed review is not itself permission to release.

## 11. Project adoption and evolution

Keep this methodology reusable and technology-neutral. A project defines concrete artifact paths, languages, tools, environments, security rules, role assignments and verification procedures in its own instructions. The current state marker applies those rules to the current work. Project-specific decisions do not become universal rules merely because they worked once.

This methodology is itself a living document. Refine it explicitly with human authorization as experience reveals better practices. Do not silently change process rules to make a particular action permissible.

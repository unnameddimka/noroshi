# AI-native product development methodology

**Status:** Living methodology, to be refined through practical use.

**Scope:** This document defines project-level collaboration, the product development lifecycle and its parallel research lifecycle. Its normative terms describe project procedures, not the configuration or capabilities of an AI service. Project roles, stage approvals and write scopes apply only within the permissions, policies and capabilities independently provided by the execution environment. If an operation is unavailable or not permitted, record the limitation and use an authorized alternative or leave the operation pending. The same scope applies to project-specific state markers and amendment records.

## 1. Persistent product intent

The product exists to meet human needs. Its intent describes the purpose, target users, desired outcomes, constraints and known reasons for those outcomes, independently of implementation choices where possible.

- MUST preserve access to the current product intent throughout the lifecycle. Every substantive artifact, decision and engineering action must be traceable to that intent, directly or through its upstream contracts.
- MUST distinguish product needs from technical solutions, assumptions and preferences. Do not silently rewrite the purpose to accommodate implementation.
- MAY revisit any requirement, including the product intent itself, when new information or human judgment warrants a change. Intent is persistent in context, not immutable.

## 2. Artifact hierarchy and lifecycle

A project uses an explicit hierarchy of artifacts, each transforming upstream information into a more concrete output. The default forward **Development** lifecycle is:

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

This hierarchy defines authority and dependencies, not a one-pass waterfall. Triage is a conditional stage of the lifecycle, not another level of product artifacts. When a completed stage has published unresolved amendments, the next transition is to Triage rather than the ordinary forward successor. Triage returns to the earliest stage affected by an accepted amendment, or permits ordinary progression if no accepted change requires a return and no blocker remains. All transitions remain human-controlled under section 3, including explicitly authorized sequences of Research transitions under section 11.2. Development Triage can also authorize a separate Research lifecycle when a knowledge gap warrants investigation (section 11).

Projects may adapt stage names, artifact paths, roles and internal work breakdowns while preserving explicit ownership and upstream/downstream boundaries. Technical tests are produced with implementation; independent verification evaluates the resulting candidate. User acceptance is an actual human judgment, not a substitute for technical tests.

## 3. Human-controlled stage transitions

- MUST maintain a single explicit current process-state marker per lifecycle branch (for example STATE.md). It identifies the mode (Development or Research; Development is the default for existing product branches), active transition/stage, read-only inputs, authorized writable outputs, relevant scope, actionable pending changes, blockers and next required transition. The development marker governs product development; each research branch has its own marker (section 11). Track individual amendment decisions and propagation in a separate amendment register (section 7); the project state links to that register and retains substantive information about blockers affecting the active work. Project-specific paths belong in the marker or project rules.
- MUST switch lifecycle stages only on explicit human instruction. Authorization to finish one stage does not imply authorization to start another, except when the human explicitly authorizes a bounded sequence of Research transitions under section 11.2. A stage transition is not evidence that the prior stage actually passed its checks.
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

### 5.2 Development Triage

Development Triage evaluates the problem that motivated each amendment, not merely the proposed solution. Its inputs are the current product intent and relevant contracts, the published observations and amendments, their evidence and the completed stage's outputs, including development observations transferred from research (section 11). Its outputs are explicit human decisions and an impact/return assessment; triage itself does not integrate changes into protected product artifacts.

- When a material knowledge gap prevents or weakens an informed product decision, the human may authorize initiation of a separate Research cycle (section 11). Research is not itself a product amendment; record any actual dependency or blocker separately.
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

The formal independent review and verification gates described here apply to Development. Research uses its own observation and triage process (section 11), without mandatory separate review or verification stages; evidence honesty and applicable permission and safety boundaries apply in both modes.

- SHOULD separate design, implementation and independent review roles where practical; a reviewer should not be the same author validating their own work. If independence is unavailable, state that limitation explicitly.
- MUST review against the current intent, specification and applicable plan, including traceability, correctness, safety, usability, consistency and relevant verification evidence. Reviewers report findings and propose amendments without rewriting protected artifacts.
- MUST distinguish actual executed checks from planned tests, simulated results, assumptions and human acceptance. Record reproducible evidence, severity, impact and blockers; never claim an unperformed verification.
- MUST return substantive upstream defects through the amendment and stage-transition procedure. Implementers may correct implementation defects within their authorized stage; reviewers must not silently expand their write scope.
- MUST obtain the required human decision before proceeding through gated transitions, including deployment and acceptance. A successful build, passing tests or completed review is not itself permission to release.

## 11. Research: a parallel knowledge-production lifecycle

Research addresses a gap in knowledge that matters to a product decision: for example, an uncertain feasibility, external constraint, user need, behavior or technical alternative. Its purpose is to obtain knowledge, not to deliver a product change. Research is a parallel, branch-local activity of the symbiont, not another mandatory stage in the ordinary development lifecycle. A useful result may be negative, inconclusive or contrary to the original hypothesis.

### 11.1 Initiation and isolation

- The symbiont MAY identify a knowledge gap and propose Research at any point in development. Research is initiated by an explicit human decision during Development Triage. Explain what decision the knowledge would inform, why obtaining it is valuable, and relevant constraints; do not treat a suggestion or a knowledge gap as authorization to open a research cycle.
- On that authorization, fork a dedicated Git branch from the development branch (normally `main`). Use a recognizable research branch name, for example `research/<topic>`. Record the initiating decision, the source branch and base revision, and the Research mode and active stage in that branch's process-state marker (normally the root `STATE.md`). The main branch retains its own marker and continues its development lifecycle independently.
- Retain the product intent, specification, plan and other relevant product artifacts from the base revision as context. They are not outputs of Research and MUST NOT be amended in the research branch. If the development branch changes, check the relevance of the changed context to the research question; selectively cherry-pick relevant already-authorized updates from development as needed, recording the revision and reconciling any affected research assumptions. Do not require continual synchronization or import the development branch's process-state marker. A research conclusion's relevance to the current product is assessed again in Development Triage.
- Research does not by itself block development. Development may continue independently where no decision or work depends on the unknown knowledge. If an actual dependency or blocker exists, record it in the appropriate development state and respect the applicable gate.
- Multiple research branches may coexist. Each has its own authoritative state marker. The Git branch list is the research index; recent commit dates are a useful indication of activity, not authoritative lifecycle status. Inspect the branch marker to determine its actual status. No separate research registry is required.

### 11.2 Research artifacts and forward transitions

Research follows its own forward chain using the same principles of persistent intent, artifact authority, explicit human stage transitions and known rationale as development. The following relative paths are the research artifact layout; the product's normal documentation tree remains separate. For example, where product observations live in `doc/obs/`, the internal research observations live in `research/obs/`.

| Transition / active stage | Inputs (read-only) | Primary outputs (writable within authorization) |
|---|---|---|
| Knowledge need → Research Intent | Initiating Development Triage decision, relevant product context, known evidence and constraints | `research/intent.md` — why the knowledge is needed, which decision it will inform and its scope |
| Research Intent → Research Specification | Research intent, relevant product context | `research/spec.md` — questions to answer and requirements for the knowledge to obtain; known constraints, uncertainty and optional sufficiency criteria |
| Research Specification → Research Plan | Research intent and specification | `research/plan.md` — the proposed methods, sources, experiments or work needed to answer the questions |
| Research Plan → Research Observations | Research intent, specification, plan and applicable evidence/constraints | `research/obs/` — findings, evidence, negative results, uncertainty and candidate conclusions; supporting materials as appropriate |
| Research Observations → Research Triage | Research intent, specification, plan, internal observations, evidence and amendment proposals | Human decisions about further research, amendment or disposition; when appropriate, development observations for export (section 11.4) |

**Optional autonomous Research sequence (trial).** The human may explicitly instruct the symbiont to carry out the forward Research stages in a branch autonomously, from the current stage through Research Observations, stopping at Research Triage. Record that instruction and its bounds in the branch marker. The instruction authorizes the intervening Research stage transitions in advance; do not require individual human approvals for each stage within that sequence. Produce and maintain the distinct Research Intent, Specification, Plan and Observations artifacts and stage marker in order, preserving upstream authority and evidence honesty. Ask for human direction at Research Triage, or earlier only when a material blocker, necessary change to a protected research contract, missing permission or safety boundary prevents the authorized work. This does not authorize crossing Research Triage, changing product contracts, accessing accounts or performing external experiments without the applicable permissions. A new autonomous sequence after Research Triage requires human direction. Development transitions are unchanged.

The research specification describes the knowledge sought, not the specifications of an anticipated product feature. Explicit sufficiency or stopping criteria MAY be included where useful but are not mandatory. Research Triage decides whether the evidence is sufficient in the context of the research purpose and available resources.

The principal research work occurs in Research Plan → Research Observations. Within the research artifacts and authorized scope, the symbiont is free to choose how to conduct that work: analyze information, consult sources, conduct experiments, create prototypes or write exploratory code, and check their results as appropriate. There is no separate Research Implementation, Verification or Review stage or required internal execution procedure. The research artifacts and applicable external permissions, constraints and safety rules govern the work. Code may be evidence or an exploratory means, but is not a required output or an approved product implementation. Do not confuse a research experiment with permission to change or deploy the product. Ordinary development verification and review gates remain intact for any eventual product change.

Each research observation SHOULD be traceable to the research question and relevant sources or experiments, and distinguish evidence, inference, limitations and unanswered questions. A failed experiment or an inability to establish a claimed capability is a valid observation; distinguish evidence of absence from an unsuccessful search. The result need not be a separate research report: observations are the primary knowledge artifacts.

### 11.3 Research Triage and research amendments

Research Triage is a distinct, human-controlled decision stage within the research branch. It evaluates the internal research observations against the research intent and specification, including their credibility, relevance and sufficiency. It may be invoked after research observations have been produced, and repeated as research progresses. Discovery at any research stage may produce internal observations or amendment proposals and return to Research Triage as appropriate.

- Research Triage may decide to **continue** under the current research contracts, **amend** the research intent, specification or plan, **suspend** the research, **complete** it when enough is known, or **terminate** it when further work is not justified. It may also decide that only some questions or findings warrant further work. Record the decision and known rationale, and obtain the human's authorization for the next stage. Completion or termination does not require a favorable answer to the original question.
- Research amendments follow the same proposal, triage, earliest-affected-stage return, authorized integration and historical-memory pattern as development (sections 4–8), applied to the research artifact hierarchy. Store them in `research/amend/`, with a branch-local amendment register (for example `research/amend/STATE.md`) recording decisions and propagation where applicable. Research Triage must not amend the product intent, specification or plan. There is no propagation to a separate research code or review stage.
- A suspended research branch retains its artifacts and state. Its marker MUST record the reason, known condition(s) for resumption and the point from which research should continue. Suspension is not completion or rejection; a human-authorized decision may resume the research when appropriate.
- Retain completed or terminated branches and their knowledge where useful. Their markers record the final disposition and any outstanding uncertainties. Previously completed or suspended research may inform later decisions; do not infer that old conclusions still apply without checking relevance.

Research Triage decides independently whether to send any product-relevant knowledge to development. It may export such knowledge even when the research continues, is suspended, is terminated or remains inconclusive. Conversely, completing research does not oblige development to act on it.

### 11.4 Transfer of observations into development

- Internal research observations remain in `research/obs/`. When Research Triage selects findings for development, the symbiont writes **new development observations**, using the existing product observation format and directory (for example `doc/obs/`), in the research branch. These are a synthesis in product context, not a mechanical copy of the internal research observations. One development observation may draw on multiple internal observations.
- The development observation MUST describe the product-relevant finding or problem, the known rationale and impact, uncertainty and relevant alternatives, with traceable references to the originating research branch, immutable source revisions and internal observation paths/evidence. It must include enough substance for Development Triage to evaluate the finding without reconstructing the research history. Follow project rules for identifiers, security and parallel language versions. Do not publish private research data, credentials or experimental materials unnecessarily.
- Commit selected development observations separately from research artifacts and experiments, so only the observation files (including required translations) are transferred. With human authorization, cherry-pick those commits into the development branch. Check the latest target branch for relevant context or identifier conflicts and resolve them within the authorized observation scope, preserving provenance. Do not merge the whole research branch or transfer its state marker, research contracts, experimental code or unrelated commits into development.
- The transferred observations are inputs to **Development Triage**. That triage decides their current product relevance, whether any product amendment is justified, the earliest level affected and what follow-up is authorized. Research Triage may only prepare and select the knowledge to transfer; it cannot authorize integration into protected product artifacts. The existing development contract and gates remain authoritative until amended through the normal human-controlled process.

The same research branch may produce several observation exports over time and may remain active or suspended independently of the development branch's stage. Preserve the research context in its own Git history; do not duplicate an index or require research branches to become part of the product's build or runtime.

## 12. Project adoption and evolution

Keep this methodology reusable and technology-neutral. A project defines concrete artifact paths, languages, tools, environments, security rules, role assignments and verification procedures in its own instructions. The current state marker applies those rules to the current work. Project-specific decisions do not become universal rules merely because they worked once.

This methodology is itself a living document. Refine it explicitly with human authorization as experience reveals better practices. Do not silently change process rules to make a particular action permissible.

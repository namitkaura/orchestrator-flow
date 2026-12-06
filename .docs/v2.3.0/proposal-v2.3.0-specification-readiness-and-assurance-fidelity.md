# Proposal: v2.3.0 — Specification Readiness and Assurance Fidelity

## Problem Statement

Orchestrator Flow v2.2.0 already provides deliberate, independently reviewed planning and implementation, three assurance levels, resumable feature history, and bidirectional native delegation between Codex and Claude Code. It is a functioning workflow, not a broken system requiring a redesign. This release addresses the consistency and substance of the engineering judgment exercised by its existing agents.

The principal problems are that formally complete specifications can leave consequential decisions unresolved or important obligations unaccounted for; the boundary between Planner-owned design decisions and Coder-owned implementation choices is not enforced consistently enough; and independent reviews can cover the relevant deliverable without sufficiently challenging whether the integrated system achieves the user's actual objective. These shortcomings can cause unnecessary clarification and rework during implementation, allow consequential defects to escape review, and lead to readiness conclusions that exceed the available evidence.

The goals of v2.3.0 are to improve specification and task readiness, clarify and enforce consequential decision ownership, strengthen independent defect discovery by Architect and Reviewer (particularly at Standard Assurance), and calibrate operational and experiment-readiness conclusions to the actual scope and depth of verification. Achieve these improvements through clearer, more effective agent guidance rather than additional workflow stages, approval gates, or speculative infrastructure.

The governing objective is to maximize meaningful, correctly implemented and independently verified work per unit of user attention. More capable agents can exercise considerable judgment without being told every individual operation to perform. However, planning and review quality still matter, especially when the user deliberately selects a stronger Planner, Architect or Reviewer than Coder. A more autonomous workflow will benefit from this foundation, but this release does not change the user's authority or introduce the future Autonomy setting.

### Formal specification completeness is not implementation readiness

Music Analyzer F01 exposed two distinct shortcomings. A detailed, mapped task plan still left consequential choices about data contracts, deterministic references, resource accounting, documentation, and experimental evidence unresolved. A subsequent revision supplied valuable detail, but some of the obligations were placed in unnumbered sections of the task list rather than inside executable tasks or their authoritative design/manual-procedure documents. Duplicated contract descriptions also introduced a conflicting scientific disposition value. Neither complete acceptance-criterion mappings nor a large number of Red/Green pairs guarantees that the assigned Coder can execute the intended work without making decisions that belong to Planner.

These are observed planning problems, not evidence that the original Planner lost its instructions during context compaction. The historical F01 planning account referenced below records the detailed examples and corrections. Do not treat its scientific requirements as universal requirements for ordinary consumer projects.

### Full review coverage is not necessarily independent adversarial scrutiny

A later independent, read-only F01 review by Gemini identified important cross-component and operational defects that earlier Standard-Assurance workflow reviews and a separate implementation audit had not identified. Some involved integrated behavior or incomplete specification decisions; others involved implementation/interface defects. Passing large test suites had not established that the decisive unanticipated scenarios were covered. A separate audit also expressed broader operational-readiness confidence than its scrutiny justified. The precise contribution of model choice, instructions, review approach and context is not established.

The earlier scoped review of particular repairs must not be misrepresented as a comprehensive readiness review of the entire experiment. Conversely, a focused repair review is not intrinsically inadequate: it can be exactly the right review for its purpose. The historical F01 review account referenced below records the motivating evidence and its limitations.

### Existing contract strengths and specific opportunities

The released native contracts already require concrete specifications, complete initial review of relevant work, meaningful testing, actual source inspection, independent role separation and proportional repair reviews. The changes should build on these strengths rather than repeat them as additional instructions.

An examination of the Codex and Claude Code role references identifies the following areas for refinement:

| Existing guidance or mechanism | Desired improvement |
| --- | --- |
| Planner specifies concrete task targets, dependencies, expected results and design references, with coverage mappings and a test-maintenance strategy. | Make executable decision completeness and authoritative placement of obligations explicit objectives, not merely structural compliance. |
| Architect checks user intent, source interfaces, feasibility, consistency and sufficient tasks/tests/documentation; the strongest explicit foreseeable-design and adversarial checks are concentrated in Maximum. | At all assurance levels, independently challenge whether the plan is ready for the assigned Coder. Standard should actively investigate consequential system-level omissions and risks. |
| Coder already implements approved decisions, owns routine engineering work and reports specification contradictions through existing coordination. | Sharpen the boundary between consequential missing specification decisions and legitimate implementation discretion without adding a new escalation procedure. |
| Reviewer covers the complete relevant implementation initially, checks code/spec/test fidelity and relevant failure paths; Standard follow-up depth is already impact-based. | Strengthen independent reasoning from governing user intent to integrated outcomes, including defects not anticipated in the spec or Coder's checks. Retain efficient, risk-proportionate follow-ups. |
| Assurance guidance, role contracts, protocol and phase references repeatedly describe final Test-Maintenance before Verification. | Clarify dependency-aware ordering when test maintenance affects the validity of costly or formal acceptance evidence. |
| The existing review wrappers carry summary, reviewed basis, scope, findings, evidence and checks; mechanical validation enforces full initial/Maximum scope and appropriate repair scope. | Use those existing mechanisms to communicate what was actually established, with appropriately bounded readiness conclusions. |

The current document reader recognizes numbered tasks and completion marks; it is not a semantic validator of prose ownership. Similarly, the review-scope validator can establish the required reported coverage category, not the quality of the reasoning performed. Neither limitation calls for a new parser, review scoring system or additional workflow gate.

## Proposed Solution

Refine the existing native role and assurance contracts to communicate the intended professional reasoning more effectively. Retain the existing workflow stages, required artifacts, assurance distinctions and genuine user authority. The main deliverable is coherent, salient instructions in both supported integrations, not new workflow infrastructure.

### 1. Improve implementation readiness and decision ownership

#### 1.1 Planner: plan from the perspective of the assigned Coder

A complete specification must communicate enough authoritative decisions for the assigned Coder to implement, verify and document the intended behavior without having to rediscover foreseeable consequential design choices.

Planner should reason from the original objective and governing user decisions through requirements, integrated design and the actual tasks. Before returning each applicable artifact for its existing approval, assess whether the decisions needed at that stage have been made and whether dependent work will be executable. The final task plan must be considered as a coherent execution plan, including its dependencies, test and manual procedures, not just a collection of individually reasonable tasks.

Preserve the distinction between required product outcomes, technical design and implementation technique:

- Requirements define observable behavior, constraints, scope and acceptance criteria.
- Design resolves consequential architecture, interfaces, data semantics, algorithms, state/error behavior and verification/evidence policies, including preservation and authorization boundaries where relevant.
- Tasks define actionable, accountable work and expected results, referencing authoritative design decisions instead of asking Coder to make them.
- Coder selects ordinary private implementation techniques, helper/function organization, equivalent local approaches and routine engineering repairs within the approved contracts.

A consequential decision is one whose alternative resolutions would materially change the intended behavior, architecture, interoperability, data meaning, scientific validity, evidence, resource use, or what counts as acceptance. The need to resolve such decisions applies at every assurance level. It does not mean specifying every local function, file edit, loop, assertion or implementation detail. Consider the actual feature's risk, complexity and the assigned Coder's capabilities when deciding what specificity is useful. A trivial local feature should remain straightforward to plan.

Where decisions are unresolved, investigate and propose a defensible resolution under the existing Planner/user decision process. Do not defer a material decision to a task with vague wording or treat Coder as the de facto product or design owner. Keep the existing draft-first clarification practice, artifact dependency order, approvals and research ownership. Unresolved consequential decisions block readiness of dependent work; do not invent a new readiness gate or prevent independent useful work on unaffected parts of the current assignment.

#### 1.2 Maintain one authoritative location and accountable task ownership

Preserve the existing document outlines, versions, Revision History, task numbers, coverage mappings and checkpoint conventions.

Under the Task List, substantive instructions and completion obligations belong to their owning numbered task. Natural grouping headings remain useful and are not themselves tasks. Do not place important implementation requirements, documentation instructions or verification obligations in detached unnumbered sections that escape task completion accounting.

Use design for substantial shared technical contracts; tasks should cite the exact relevant section or contract and state the work, dependencies and completion expectations. Put detailed manual/operator procedures in the existing optional manual-test plan when genuinely needed; the owning task identifies prerequisites, the applicable procedure, required outputs and completion evidence. Do not duplicate large design contracts within tasks or create competing authoritative descriptions.

Ordinary references between current living specification documents should use stable filenames, relative links or section references without unnecessary content-version labels. Keep each document's own required content version, revision history and exact recorded approval/review basis. Explicit version references remain appropriate for genuinely historical, immutable or frozen baselines. A stale incidental version label is not itself a substantive defect or a reason for another revision cycle if the reference still has the correct meaning.

#### 1.3 Specify consequential verification and evidence decisions before implementation

Plan verification as part of the engineering design, not as a generic instruction to run tests at the end. The approved plan should establish what evidence is needed to support the actual claim or outcome, how it will be obtained, and any important constraints on its validity.

Examples from complex work include external serialized record fields and validation semantics; independent deterministic reference values; cumulative resource accounting; state transitions across processes; artifact ownership and no-overwrite behavior; public/private reporting boundaries; concrete documentation requirements; and human annotation or operational procedures. These illustrate the type of consequential decision Planner must recognize when relevant, not a checklist that every feature must implement.

Preserve coherent Red/Green separation, meaningful behavioral and integration witnesses, explicit Documentation and Test-Maintenance where required by the existing task structure, and final repair-free Verification. Define a meaningful Planner-owned test-maintenance strategy, including what to preserve, consolidate, revise or remove and why; an explicit justified no-change outcome is valid.

The ordinary plan retains Test-Maintenance toward the end and final Verification last. If test-maintenance work affects the reliability or applicability of formal acceptance testing or costly empirical/manual evidence collection, schedule the relevant maintenance before that evidence is collected. Earlier exploratory and Red/Green checks remain valid for their purpose. Do not require an additional routine maintenance pass merely because relevant maintenance had to occur earlier; assess the need for any later work against actual dependencies and the approved strategy. Preserve the final Coder's whole-feature integration, maintenance responsibility and final Verification in exceptional phased work. Where phased work genuinely needs earlier maintenance to support a phase's approved evidence, plan it in the appropriate scope while retaining the final phase's integration/test-maintenance obligations. Reconcile the guidance in all affected role, assurance, protocol and phase references rather than leaving contradictory unconditional ordering instructions.

This is a specification-planning clarification, not a new task category, implementation phase, authority mechanism or experiment-retry policy. Existing explicit limits on operations, scientific method choices, preservation of evidence and required approvals continue to govern.

#### 1.4 Architect and Coder: enforce the ownership boundary

At Basic, Standard and Maximum, Architect independently assesses whether the proposed work can be implemented as intended and verified meaningfully by the assigned Coder. Consider whether two competent Coders could follow the same approved specification yet produce materially different outcomes because a consequential decision is missing. This is a useful reasoning lens, not a requirement to simulate multiple Coders or return a separate analysis artifact.

Check decision completeness, integrated design feasibility, task accountability and authoritative placement of obligations. Identify the actual omitted or conflicting decision, its consequences and the earliest artifact that needs correction. Judge legitimate implementation discretion as such; do not demand exhaustive internal implementation prescriptions or raise arbitrary style preferences as readiness defects. Apply normal assurance, finding severity, disposition and re-review rules. Architect remains read-only and does not become a substitute Planner.

Coder should recognize genuinely missing consequential decisions rather than silently selecting product behavior, data meaning, scientific methods, verification criteria or publication policy. Report the specific gap, evidence, affected work and decision needed through the existing Orchestrator coordination/blocker mechanism. Preserve completed valid work and continue unaffected approved tasks where appropriate. Ordinary implementation choices and in-scope code repairs remain Coder responsibilities; do not escalate merely because more than one equivalent private implementation is possible.

Keep the existing specification revision, approval and coding authorization boundaries. This release clarifies responsibility and the need to escalate; it does not introduce automatic Planner/Architect re-entry and resumption after Coder discovers a specification defect, change gate delegation, or change task numbering/reordering rules.

### 2. Strengthen independent Architect and Reviewer reasoning

#### 2.1 Review the governing objective, not only compliance with the supplied handoff

Architect and Reviewer should act as independent engineering reviewers, not as auditors who primarily confirm that an upstream agent completed the supplied checklist. Formal conformance remains necessary. It is not sufficient if a plausible consequential flaw in integrated behavior defeats the user's actual authorized objective.

Architect considers whether the complete proposed system, its combined contracts and planned verification can deliver that objective. Reviewer traces the actual integrated code, tests, documentation and relevant operational outputs back to the approved plan and governing intent, independently investigating whether the resulting system works as intended. In both roles, seek significant defects that the upstream role and existing tests did not anticipate. Investigate actual source, assumptions, interactions and evidence rather than relying on handoff assertions or the number of tests passed.

Reviewers must have access to relevant original input and subsequent governing changes in addition to current approved specifications, scope, actual source/diffs and prior evidence. Use the existing input/artifact references, structured returns, recorded decisions and native role context; supply missing references through ordinary delegation as necessary. For direct user-invoked roles, work with the supplied context and disclose consequential gaps. Do not require every historical proposal or chat to be reread in routine cases. Later valid user decisions and approved scope changes supersede original wording. Do not invent obligations, reopen deliberate exclusions, or silently implement an unapproved interpretation of the original objective. Surface genuine gaps or contradictions as findings for the existing resolution process.

Appropriate investigation might trace a complete success path and realistic failure/recovery interactions, data and optional-value semantics across components, state transitions, validity of test assertions, or whether evidence and reports can support the claimed outcome. Select meaningful risks according to the project, scope and assurance; illustrative examples should guide reasoning rather than become an exhaustive minimum checklist or fixed count of scenarios.

Preserve real independent review and native tool use. No mandatory second reviewer, provider-diversity policy, duplicated review or separate review role is introduced.

#### 2.2 Retain the difference between scope, depth and follow-up cost

All initial Architect and Reviewer reviews cover the complete relevant deliverable and applicable dependencies. This includes the existing full review of current requirements/design/tasks bodies and actual relevant source or implementation. Scope is what was reviewed; assurance determines the depth of scrutiny, evidence obligations and remediation policy. A full scope is not a claim of exhaustive reasoning.

| Assurance | Initial review | Subsequent required review |
| --- | --- | --- |
| Basic | Full relevant work; practical intended-use correctness, required contracts, preservation and obvious consequential failures. | Normally focused on the repair, broadening where consequences or evidence require. |
| Standard | Full relevant work with thorough, risk-proportionate independent adversarial reasoning. Challenge key integrated assumptions, meaningful end-to-end behavior and consequential failure paths, including defects and missing evidence not supplied by the producer. Not Maximum's exhaustive enumeration. | Normally focused or affected according to repair impact, including relevant neighboring contracts and regression/evidence applicability. Broaden to full when the architecture/systemic behavior, risk-critical lifecycle, material stage or credible inadequacy of the earlier review warrants it. |
| Maximum | Comprehensive, systematic adversarial review of all applicable work, preserving existing detailed source, evidence and fresh verification obligations. | Comprehensive re-review on every required pass, not just verification of listed repairs. |

Preserve the existing mechanical review-scope requirements: initial and Maximum passes are full, architectural/systemic repairs require full review, and Standard bounded correctness repairs include neighboring contracts (affected or full). Do not narrow these requirements. The Standard enhancement is primarily improved initial reasoning and sound judgment about review sufficiency, not automatically broader follow-ups or more cycles.

A significant changed stage or newly introduced risk can make previous narrower evidence insufficient; conversely, a fresh agent context, small reporting correction, editorial repair or user inquiry is not by itself a reason for a fresh full review. Preserve the existing applicable-evidence rules, scope rationale, stable findings, severity/deferral policy, repair allowances, stalled-loop safeguards and required user dispositions. The initial review of a nonfinal implementation phase covers its complete applicable phase and dependencies at the existing mapped review assurance; final review is whole-feature. Do not change phase selection, intermediate capability or repair counts.

Maintain the existing Maximum checklist and fresh-check obligations. Update overlapping wording only to align these refinements, not to reduce Maximum scrutiny or copy all of its requirements into Basic/Standard. A demonstrated requirement violation or failed required check must not be hidden by proportionality. Nits remain nonblocking unless an actual user decision requires follow-up.

### 3. Calibrate readiness judgments to the actual evidence

An accepted specification establishes its review result at the applicable assurance and approval basis. An accepted implementation establishes code acceptance at the applicable scope and assurance, using applicable previous evidence and the current review. Neither automatically establishes final user acceptance, permission for an external operation, or that every subsequent real-world operation has received sufficient readiness scrutiny.

When a consequential operational decision or a claim of readiness arises, assess whether the relevant integrated behavior, prerequisites, evidence and limitations have actually been examined at a level adequate for that claim. This is particularly important for expensive, irreversible or scientifically consequential operations, where locally valid components, a large test count or a narrowly verified repair may be inadequate evidence of overall readiness.

Use existing review scope, basis, summary, findings, evidence and checks to communicate the actual review, including important limitations and what has not been established. Reviewers should distinguish the investigation they performed from assumptions or inherited evidence, state consequential gaps, and avoid unqualified conclusions outside the supported scope. Retain useful applicable earlier reviews; a focused follow-up combined with adequate earlier evidence can support a broader conclusion if the basis remains applicable. Do not imply that every successful focused follow-up requires another full review.

For example:

- A follow-up verifies two corrected data-integrity defects and their neighboring contracts. It may accurately report the fixes verified without claiming that an entire experimental pipeline is ready for its next costly execution.
- Where prior review evidence is sufficiently comprehensive and still applicable, a proportionate assessment of changes and remaining prerequisites may support readiness without another full review.
- Where a newly significant stage or credible unexamined cross-component risk lacks applicable scrutiny, disclose that gap and obtain the appropriate further review/assessment through the existing roles and authority paths when needed.

The Orchestrator communicates what the actual role returns and recorded evidence support. It may route a bounded applicability question or a needed substantive review to the appropriate existing role; it must not perform code/spec inspection itself or use an applicability assessment as a substitute for required independent review. Respect the current distinction between a review pass, evidence assessment, permission to proceed and final feature acceptance. When sufficient evidence is unavailable or the necessary review is not authorized, state the limitation rather than issue an unsupported GO.

This is a quality-of-judgment and communication obligation, not a new persisted readiness flag, mandatory preoperation gate, independent readiness role, report format or automatic review trigger. Do not alter user-reserved method selection, operation limits, budget, scope authority or the semantics of existing acceptance events.

### 4. Integrate concise, intent-oriented native instructions

Review the current Planner, Architect, Coder, Reviewer, Orchestrator and assurance guidance in both native integrations before editing. The implementation should communicate the desired reasoning objectives and ownership boundaries clearly and prominently. Preserve useful concrete requirements, while consolidating redundant or ambiguous text and resolving conflicting instructions. Do not translate this proposal into a long checklist repeated in every role.

The principal expected surfaces are the two sets of role references and assurance guidance, including directly affected Maximum, workflow-protocol and implementation-phase wording. Inspect entry skills, Claude native agent definitions and any relevant user-facing documentation for consistency. Change them only where required to support the intended behavior. Keep native invocation, permission, helper, recorder, continuation and resource-access mechanisms intact. Use provider-neutral substantive expectations where appropriate without flattening the native contracts into a single cross-integration runtime or changing the legacy Copilot/Cursor integrations.

Keep fundamental role duties salient, and ensure existing start/replacement/continuation context gives each lead the applicable obligations and decision basis. No custom-agent adoption, context-compaction experiment, new instruction refresh infrastructure or role-lifecycle redesign is required. Whether long-lived agents lose instruction salience or suffer from accumulated distracting context remains an unverified hypothesis and is not part of this release.

The existing schemas and validators can express the intended review scope and evidence through fields such as summary, review_scope, scope_reason, evidence and checks, with current findings and authority mechanisms. Use those fields according to their existing semantics, without requiring duplicate descriptions or adding mandatory payload fields. Do not create a semantic Markdown validator, separate task-readiness checklist, report schema, automatic review-quality detector or new authorization/recovery machinery. If investigation during implementation reveals a concrete structural obstacle to the intended behavior, explain it and obtain a scope decision before broadening this release.

Exact final wording and distribution of instructions are implementation decisions within these requirements. Prefer the smallest coherent set of revisions that communicates the intended behavior and preserves existing obligations. The goal is substance and salience, not a specified instruction length or a word-count target.

### 5. Compatibility, documentation and preservation

Target v2.3.0 as a compatible minor release. Keep the accepted capability, assurance, role delegation, approval, disposition, task-log, checkpoint, artifact and recovery contracts intact. Preserve all five current routine user gates, separate Red/Green execution, independent review, meaningful source/test evidence, authentic role returns, final user acceptance and manual merge ownership. No default changes, new user approval semantics or automatic specification re-entry are in scope.

Existing released v2 logs remain readable and resumable with genuine historical approvals, completed work and review evidence unchanged. The existing same-major version-advancement mechanism and readiness/checkpoint-version safeguards apply; do not migrate logs, relabel old reviews as newly strengthened reviews, or automatically invalidate otherwise applicable evidence solely because role guidance changed. Apply the revised instructions to subsequent applicable work while preserving actual prior reviewed scope and assurance. Verify the canonical VERSION advancement, both native integrations' linked resources and parity expectations when implementing the release.

Update the README and relevant repository/test guidance only as needed to describe changed user-facing behavior and actual validation. Maintain the roadmap and continuity handoff consistently with the implementation and release disposition, retaining evidence limits and pending work. A selected proposal is not a shipped release. Repository maintenance uses direct coding and independent review, never Orchestrator Flow on this repository itself. Do not change consuming projects or machine-local installations as part of implementing this proposal without their separate authorization.

### 6. Verification and acceptance philosophy

These improvements refine the quality of agent reasoning. Synthetic tasks small enough to run cheaply may be too trivial to expose the differences; representative complex workflows are costly and variable, and isolated runs do not reliably attribute an observed improvement to instructions rather than model behavior. Do not attempt to prove comparative performance through an artificial benchmark program.

Use three complementary forms of evidence for **all three** selected improvements:

| Evidence | Expected approach |
| --- | --- |
| Contract correctness | Independently review the actual revised native contracts against this proposal and the released baseline. Challenge whether they convey the intended reasoning, decision boundaries, assurance distinctions, proportionality and evidence limits; inspect conflicting guidance and omissions rather than approving by stated intent. Reconcile consequential findings against the actual instructions and changed files. |
| Workflow correctness and compatibility | Run applicable existing regression checks, including the Python development suite, relevant parity/linked-resource/version and replay checks, and whitespace checks. Verify that existing workflow mechanics, task ordering and role/approval boundaries are preserved. Use proportionate native validation if it materially establishes applicable behavior. Fix actual regressions; do not add tests that merely assert particular prose or duplicate existing coverage. |
| Practical reasoning effectiveness | Observe actual consuming-project workflows over time. Look for more executable and accountable specifications, appropriate decision ownership, fewer unnecessary corrections/escalations, independently identified consequential defects, accurately scoped readiness conclusions, and efficient initial/follow-up reviews. Use practical experience to refine guidance where warranted. |

The independent contract review is an acceptance requirement; proven quantitative agent-performance improvement is not. Bounded illustrative or native scenarios are optional where genuinely useful, not mandatory planted-defect tests, model comparisons, repeated trials, exhaustive platform matrices or statistical evidence requirements. Do not claim superior reasoning performance merely because revised instructions pass independent contract review, the mechanical suite passes, or a trivial native feature succeeds. Do not introduce telemetry, persisted metrics, scorecards or mandatory quality reports.

#### Cross-host continuation

The remaining v2.2.0 validation objective is actual fresh-session Orchestrator succession through a partially completed feature, distinct from heterogeneous delegation of individual roles and the earlier seeded reassignment fixture. The user elected not to conduct a separate immediate Windows test. Incorporate this into meaningful consuming-project work, preferably during practical use of v2.3.0 where feasible.

A useful example is Codex through delivered requirements approval, Claude Code through design/tasks and Architect acceptance, and Codex through coding authorization, implementation, independent review and final acceptance. A naturally useful partial-coding boundary may provide further evidence. Use the existing host/capability override and recovery procedures. Preserve authoritative task-log history, prior approvals, real native outputs, delivered Git checkpoints, completed work and current assignment/evidence. Resume from those artifacts rather than a manually assembled conversation handoff; exercise both transition directions where practical. Record the actual outcome and limitations, distinguishing a real feature from a fixture. Do not manufacture interruptions or require another dedicated full native matrix.

This outstanding objective is not a prerequisite to planning or implementing v2.3.0. If a suitable real workflow is not yet available, disclose the remaining validation gap and carry it forward rather than manufacture evidence or delay otherwise justified work solely to obtain a behavioral benchmark. A discovered material correctness or compatibility defect remains subject to normal disposition.

### 7. Non-goals

- Changes to approval gates, delegated authority, Autonomy, automatic specification correction/resumption, or task identity/reordering policy.
- Truthful user-originated stage re-entry, general external Git reconciliation, Orchestrator-owned helper configuration, task-log restructuring, or the deferred reducer defect involving review reconsideration and replayed status.
- Additional provider integrations, legacy native updates, unrelated safeguard simplification or dedicated context-retention/custom-agent investigation.
- A new readiness subsystem, universal review checklist, mandatory additional review cycles, semantic prose parser, extra reports, workflow schema redesign or migration.
- Reopening shipped heterogeneous delegation or exact external-commit recognition; changing scientific recovery policy, running expensive experiments, or modifying active consuming-project artifacts.
- Establishing comparative model superiority, a quantified improvement in defect detection, or comprehensive proof of improved agent performance as release conditions.

## Questions

No proposal-level user decisions remain outstanding. The agreed release scope, behavioral intent, assurance boundaries, compatibility and proportional validation philosophy form the planning baseline. Determine the exact contract revisions, necessary supporting documentation and appropriate regression checks during implementation planning; raise any newly discovered consequential contradiction or need for scope expansion rather than silently changing settled policy.

This proposal is for review and explicit implementation authorization, not authorization to implement, merge, release, or resume downstream work.

## References

- Historical planning evidence (optional background, frozen at the start of v2.3.0 planning): [F01 specification-readiness account](https://github.com/namitkaura/orchestrator-flow/blob/702ebf1398f1262904b8d8bcb272ddc2b26af1bd/.docs/future-improvements/roadmap.md#5-implementation-readiness-of-approved-work), [F01 independent-review account](https://github.com/namitkaura/orchestrator-flow/blob/702ebf1398f1262904b8d8bcb272ddc2b26af1bd/.docs/future-improvements/roadmap.md#10-assurance-fidelity-independent-defect-discovery-and-readiness-confidence), and [F01 continuity evidence](https://github.com/namitkaura/orchestrator-flow/blob/702ebf1398f1262904b8d8bcb272ddc2b26af1bd/.docs/handoffs/orchestrator-flow-planning.md#4-concise-history-and-motivating-evidence). The release's scope, intended behavior and acceptance criteria are defined in this proposal; these records provide historical detail, not additional requirements.
- [Repository guidance](../../AGENTS.md), [README](../../README.md), and [proposal template](../../templates/proposal-template.md) — maintenance, installation and documentation conventions.
- Codex contracts: [Planner](../../.codex/skills/orchestrator-flow/references/planner.md), [Architect](../../.codex/skills/orchestrator-flow/references/architect.md), [Coder](../../.codex/skills/orchestrator-flow/references/coder.md), [Reviewer](../../.codex/skills/orchestrator-flow/references/reviewer.md), [Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md), [Assurance](../../.codex/skills/orchestrator-flow/references/assurance.md), [Maximum](../../.codex/skills/orchestrator-flow/references/maximum-assurance.md), [protocol](../../.codex/skills/orchestrator-flow/references/workflow-protocol.md), [phases](../../.codex/skills/orchestrator-flow/references/implementation-phases.md), [skill](../../.codex/skills/orchestrator-flow/SKILL.md).
- Claude Code contracts: [Planner](../../.claude/skills/orchestrator-flow/references/planner.md), [Architect](../../.claude/skills/orchestrator-flow/references/architect.md), [Coder](../../.claude/skills/orchestrator-flow/references/coder.md), [Reviewer](../../.claude/skills/orchestrator-flow/references/reviewer.md), [Orchestrator](../../.claude/skills/orchestrator-flow/references/orchestrator.md), [Assurance](../../.claude/skills/orchestrator-flow/references/assurance.md), [Maximum](../../.claude/skills/orchestrator-flow/references/maximum-assurance.md), [protocol](../../.claude/skills/orchestrator-flow/references/workflow-protocol.md), [phases](../../.claude/skills/orchestrator-flow/references/implementation-phases.md), [skill](../../.claude/skills/orchestrator-flow/SKILL.md), [native agents](../../.claude/agents/orchestrator-flow/).
- Existing shared contracts and mechanics (Codex paths; identical shared copies in Claude Code): [spec review wrapper](../../.codex/skills/orchestrator-flow/references/wrappers/spec_review_wrapper.schema.json), [implementation review wrapper](../../.codex/skills/orchestrator-flow/references/wrappers/review_wrapper.schema.json), [artifact validation](../../.codex/skills/orchestrator-flow/scripts/workflow_artifacts.py), [document reader](../../.codex/skills/orchestrator-flow/scripts/read_spec_body.py), [workflow reducer](../../.codex/skills/orchestrator-flow/scripts/workflow_protocol.py).
- [v2.2.0 heterogeneous delegation contract](../v2.2.0/shared-heterogeneous-delegation-contract.md), [Codex-hosted validation](../v2.2.0/codex-hosted-validation.md), [Claude-hosted validation](../v2.2.0/claude-hosted-validation.md) — preserved delegation/continuation behavior and evidence limits.
- [Development and native test guidance](../../tests/README.md), [runtime parity tests](../../tests/test_runtime_parity.py), [canonical VERSION](../../VERSION) — existing verification and compatibility mechanisms.

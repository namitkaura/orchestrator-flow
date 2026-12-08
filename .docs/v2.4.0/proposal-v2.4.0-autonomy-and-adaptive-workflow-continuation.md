# Proposal: v2.4.0 — Autonomy and Adaptive Workflow Continuation

## Problem Statement

### User attention is the limiting resource

Orchestrator Flow's purpose is to maximize meaningful, correctly implemented and independently verified work per unit of user attention. The existing v2 workflow was designed with more limited agent judgment and comparatively frequent user intervention in mind. The user may be absent for hours while the workflow waits; a routine engineering decision or repair that takes an agent minutes can therefore interrupt progress for much longer. Better proposals and more capable agents make the traditional sequence of five mandatory user gates unnecessarily restrictive for many features.

v2.2.0 established bidirectional native Codex/Claude Code delegation. v2.3.0 strengthened implementation-ready planning, consequential decision ownership and independent review. This release should let the workflow use those capabilities more independently without lowering the quality of planning, testing or independent scrutiny. Autonomy is not an alternative to Assurance.

Review-repair initiative and the hard requirement for user approvals of requirements, design, tasks and coding should be governed by one coherent Autonomy setting. Fixed repair-cycle limits stop useful work regardless of whether the latest review revealed a substantive and readily fixable defect. Those limits were introduced to avoid expensive, interminable review loops, not to prevent productive engineering.

### The lifecycle is too linear for real development

Users frequently request corrections or changes through Orchestrator, including while work is underway or after Reviewer acceptance. A legitimate request should enter the stage that owns the affected work. The current `user-change-requested` event primarily routes to specification revision; `coding-revision-started` expects an actual Reviewer finding. A user-requested implementation fix or renewed assessment does not always fit these transitions without an artificial reason or disconnected workflow.

A Coder can also discover a consequential omission in an apparently approved design. In the Music Analyzer F01 work, narrow Planner corrections, independent Architect reviews and Coder continuation were necessary when implementation encountered missing data/interface decisions. The user welcomed the ability to adapt, but a prior instruction delegating intermediate *planning* approvals did not by itself establish indefinite autonomous coding resumption. The new workflow must make the distinction between correction, approval and authority to continue explicit and durable.

Ordinary implementation defects should remain Coder-owned. Genuine specification defects should be routed to Planner, not resolved by Coder inventing a new consequential decision. Re-entry must not be confused with a failed role attempt or imply that earlier valid work is discarded.

### A revised plan should be an executable plan, not an append-only task list

In F01, completed tasks 1–68 were followed by unfinished Stage B tasks 69–74. New prerequisite Stage A3 work was appended as tasks 75–119, even though it needed to run before Stage B. The intended plan would keep 1–68 intact, insert Stage A3 as 69–113 and renumber Stage B as 114–119. This is a motivating example, not a request to modify that consuming feature.

There is a legitimate exception to contiguous completion: when an operation is blocked, Coder may perform genuinely independent approved work instead of waiting. A later revision must keep the completed task identities intact even if there is an unfinished task among them. The solution should remain readable in the task document and preserve real partial work, without introducing a permanent task-identity database.

### Recovery and history must remain genuine

The task log serves reliable resumption and useful human audit. It is not a transaction or provenance database. In particular, the ability to stop execution, start a fresh Orchestrator context, or switch between Codex and Claude Code must extend to the new adaptive lifecycle. Neither ephemeral conversation memory nor a surviving native role process can be required to know which plan and authority currently govern the work.

The released runtime has useful foundations: append-only replay, independently versioned artifacts, authentic role returns, existing coordination/yield reports, scope-bound coding authorization, Git checkpoints, and compatible version advancement. Reuse these where they serve the intended behavior; simplify assumptions that only enforce the old linear path.

## Proposed Solution

Deliver roadmap #2 (user-directed workflow-stage re-entry), #7 (Autonomy), #8 (unfinished-task reordering and renumbering), and #9 (Coder-discovered specification correction and resumption) as one coherent lifecycle and authority design for the native Codex and Claude Code integrations. Apply #16's safeguard simplification philosophy throughout, not as a separate comprehensive audit. The governing question for every transition is what needs to change, what work and evidence remain valid, and what actual authority exists. **Design for outcomes, not procedural compliance.** Use the rationale below to resolve ambiguity. Keep a control or record only when it materially serves correct work, genuine authority, independent review, reliable resumption or useful human audit. Consider its cost in normal execution and whether existing evidence or intelligent exceptional-path recovery can serve the same purpose. Do not convert examples, suggested implementation approaches or agent-judgment guidance into mandatory runtime checks, extra role turns or reports. Reuse, replace or remove affected mechanisms according to their value; the existing implementation is a starting point, not an obligation to preserve its ceremony. This is a targeted application of #16, not a separate safeguard audit.

### 1. Make Autonomy a first-class configuration setting

#### 1.1 Three independent settings

Retain Capability (including per-role model, effort and provider selection), Assurance (depth and fidelity of independent review and verification) and introduce Autonomy (delegated judgment, engineering initiative, recovery and approval gates). Do not infer one from another. Maximum Assurance with Proactive Autonomy is valid and must remain genuinely rigorous; Basic with Guided is equally valid. A user may select a stronger Architect or Reviewer than Coder, want very rigorous scrutiny without personally supervising it, or want close involvement in an otherwise simple feature. Keeping these dimensions independent allows those choices without trading away review quality or inadvertently expanding authority.

Use `autonomy_level` with values `guided`, `delegated` and `proactive`. Follow the existing repository-default and effective-feature configuration pattern so that the user's ordinary preference is reusable, individual features can choose a different level without reconfiguring the repository, and interrupted features resume with the same actual authority even after a defaults change:

- Consumer-root `.orchestrator-flow.json` may record the repository Autonomy default alongside Assurance and Capability defaults. Absence means Delegated for a **new feature**. An invalid value is a configuration error, not permission to silently select a different level.
- Present the effective Autonomy with the normal feature configuration recommendation and acceptance. Do not add a special confirmation solely because Delegated is the default. An explicit feature selection overrides the repository default without silently rewriting it. Record the actual accepted configuration and governing input in the feature log. `autonomy_level` is required in every newly initialized v2.4.0 task log; apply the repository/default selection at initialization, not as an inferred value when reading a log.
- A resumed feature uses its own effective configuration and actual recorded decisions, not later changes to repository defaults. See §6.1 for the limited older-log compatibility objective.
- Allow recorded Autonomy overrides in either direction during an active feature. The user may loosen control as confidence grows, or tighten it to oversee future decisions. Apply the change prospectively when it can safely take effect, without discarding work, evidence, existing approvals or useful agent context. A newly delegated routine gate may be passed without asking again; specific denials and reserved decisions remain binding. Do not create retrospective approvals or require reapproval of already authorized work. Honor an explicit request to pause.

#### 1.2 Presets and normal approval paths

| Aspect | Guided | Delegated (default) | Proactive |
| --- | --- | --- | --- |
| Planner judgment | Consult the user on meaningful product/design alternatives, with a recommendation. | Choose autonomously when a reasonably clear best approach exists; consult the user when materially different options are close. | Choose and justify a defensible in-scope approach even among similarly good alternatives. |
| Requirements, Design and Tasks | Individual user approval of each applicable document before dependent advancement. | Intermediate advancement delegated. | Intermediate advancement delegated. |
| Architect | Genuine independent review at the selected Assurance; Planner repairs ordinary findings autonomously within Guided's repair allowance. | Genuine independent review; autonomous in-scope correction loop. | Same as Delegated. |
| Coding authorization | Separate explicit user authorization after Architect acceptance. | One consolidated, independently reviewed specification/coding authorization after Architect acceptance. | Advance under recorded standing delegation after Architect acceptance. |
| Engineering initiative | Ordinary in-scope implementation/debugging remains autonomous; consult for nontrivial recovery or consequential choices lacking authority. | Diagnose, repair, verify and safely recover within governing limits; seek direction for close consequential choices. | Maximize proportionate initiative in diagnosis, repair, replanning and recovery within granted scope. |
| Reviewer | Genuine independent review at the selected Assurance. | Same. | Same. |
| Final acceptance | Explicit user decision. | Explicit user decision. | Explicit user decision. |
| Routine user gates | 5 | 2 | 1 |

The gate counts exclude initial feature configuration and genuinely necessary exceptional decisions. The required documents and independent lead roles remain: Planner owns consequential specification choices, Architect challenges them, Coder implements the accepted plan, and Reviewer assesses the actual implementation. Orchestrator coordinates rather than substituting its own substantive review. Fewer user prompts must not mean weaker engineering.

Delegated is the default because experience has shown that serious wrong-direction specifications are less frequent than originally feared, particularly with richer proposals developed through prior discussion. The cost of repeated intermediate interruptions now outweighs their benefit on the ordinary path. Guided remains useful when the user wants to shape a sparse proposal or particular decisions interactively; Proactive is useful when the objective and bounds are clear enough to delegate the entire implementation. These are motivations, not restrictions based on proposal length or origin.

Delegated's consolidated gate is deliberately **after** Architect has reviewed the complete specification: the user should spend attention on an independently challenged, coherent plan rather than review avoidable defects in preliminary drafts, while retaining a real opportunity to redirect the feature before implementation effort is spent. Present material decisions, changes, constraints and consequential implications, and obtain actual user authorization to code. If the user asks for changes, revise affected material and obtain appropriate renewed Architect review before that gate. Do not ask the user to approve intermediate documents they did not request to see. Proactive performs all of this substantive planning and review, but its accepted delegation authorizes in-scope implementation without the routine coding question.

Autonomy is a single preset, not separate settings for every gate, repair, approval and recovery. The three levels cover the user's normal needs; finer combinations would increase configuration decisions, conflicting semantics and testing cost without demonstrated practical benefit. Ordinary explicit user instructions and project constraints remain binding. Respect an expressly reserved scientific/method-selection decision, a no-retry rule, specific authority limits, new access requirements, resource limits and user-defined scope. Do not infer authority to waive such constraints from the Autonomy label or the existence of an Architect acceptance. A grant limited to intermediate planning decisions expires at the reserved coding boundary; it does not authorize ongoing implementation or later substantive coding-plan changes.

Retain the actual user decision when a question really belongs to the user: a new objective, missing governing intent that cannot responsibly be inferred, materially expanded scope, an unauthorized external or private operation, a budget or human-effort increase, irreversibly uncertain state, an expressly reserved choice or an unresolved must-fix exception. Do not turn routine alternatives, ordinary debugging, report corrections or safe in-scope recovery into permission questions. If scope is unclear, investigate through the responsible role before escalating.

#### 1.3 Remove the obsolete review policy

Delete `review_disposition_policy` and all associated behavior and references from both native integrations, including instructions, configuration, schemas, runtime code, native agents, examples and current user-facing documentation. Autonomy is the sole control of review-repair initiative. The former setting was never used to select an alternative behavior; retaining awareness of a superseded control would add complexity and ambiguity for agents without helping the user. There must be no remaining mention of the deleted setting in either installed skill or its runtime, including historical-log handling, compatibility instructions, diagnostics or special cases. No migration or legacy mode. Leave existing historical task logs untouched.

### 2. Delegate advancement without manufacturing approvals

#### 2.1 Preserve the basis, remove the ceremony

The current reducer requires User-authored artifact approvals and an explicit coding grant. Do not replicate these ceremonies with machine-generated approvals, or attribute a delegated decision to the User. The genuine user delegation, current specification and independent review are the authority for subsequent work.

Guided retains actual individual artifact approvals; Delegated and Proactive may advance through planning without separate approval events. Requirements, Design and Tasks remain distinct, versioned and coherent, with their existing substantive dependencies and Planner ownership. Required work and consequential unresolved questions must be addressed before dependent implementation.

Allow continuous delegated planning without artificial handoffs to Orchestrator at the old approval boundaries. Record authentic role output and publish useful artifacts at meaningful points for review and recovery. A consolidated Planner return is sufficient when no intermediate decision or handoff is needed. Do not require a separate role turn, approval event or log checkpoint solely because an intermediate user gate used to exist. The purpose is to reduce context transfer, reporting, Git overhead and unnecessary stops, while preserving the work if execution is interrupted.

Preserve the genuine basis for advancement: actual user decisions where required, the applicable delegation, the specification and its real independent review. At resumption, the workflow must be able to establish which authority applies to which version of the work. Reuse references and information already present in the log and Git; the encoding, derivation and validation of these bases are design choices, not a requirement for a new approval model or ledger. Do not infer earlier authority from the latest configuration or invent a historical approval.

A real Architect acceptance at the applicable Assurance is required before coding. Guided and Delegated require the agreed actual user coding authorization. Proactive advances within its recorded delegation without another routine authorization event. Materially changed work requires the applicable new specification review and coding authority; unaffected approvals and evidence remain usable. A genuinely editorial or progress-only change does not by itself reopen a user gate. Preserve the existing requirement for independent Architect review or applicable lighter evidence assessment of changes to reviewed specification content, including editorial changes, before the next dependent decision. Architect confirms whether the change is material or editorial within that work; a material change cannot bypass renewed authorization merely because Planner labelled it editorial. Several editorial corrections may be assessed together. Do not create a separate classification gate, report or compulsory full review for minor edits.

#### 2.2 Expected ordinary successful path

A Proactive run should be able to proceed from accepted configuration through real Planner, Architect, Coder and Reviewer work to final user acceptance without intermediate user approval or equivalent machine-approval ceremonies. Delegated adds its consolidated pre-coding user decision; Guided adds the individual specification approvals. This describes the desired reduction in friction, not a prescribed event inventory. Record actual decisions and outcomes needed for resumption and audit; do not duplicate information or require additional reports to demonstrate procedural compliance.

### 3. Use one durable stage re-entry mechanism

#### 3.1 Route by actual origin, affected work and authority

Support substantive user requests before final feature acceptance, including during an active role, between role handoffs, and after Reviewer approval. A common Orchestrator-owned re-entry event serves both user-directed work (#2) and Coder-discovered consequential specification issues (#9). The agreed distinction is its causal `requestor`: `User` or `Coder`. The schema and lifecycle are otherwise shared. Sharing the transition avoids divergent recovery behavior and duplicate implementation. The true requestor matters because a direct user request and a Coder discovery have different authority implications. Use the same event shape; its name and internal representation are design choices.

| Request or finding | Appropriate response |
| --- | --- |
| Clarification during current planning or implementation, without a new stage | Continue the actual responsible assignment; record consequential input through the existing mechanism without forcing re-entry. |
| Material requirements, design or task-plan change | Planner starts at earliest affected artifact, revises downstream material as needed, then Architect reviews; authorize implementation according to Autonomy. |
| User-requested implementation-only bug fix or correction | Coder performs the authorized correction; Reviewer independently reviews the resulting work. No fabricated Reviewer finding. |
| User requests a renewed specification or implementation assessment | Route to Architect or Reviewer using the actual applicable source and prior review context. A request for assessment is not automatically a request to edit or an approval to proceed. The resulting workflow state must reflect the actual review outcome, not a stale pre-review status. |
| Coder finds ordinary code/test defect | Coder fixes within existing ownership and authority, followed by required verification/review. No planning re-entry just for routine debugging. |
| Coder finds consequential missing/contradictory specification decision | Use the same shared re-entry route to Planner and Architect under the Autonomy-dependent rules below. |

Ordinary review repairs and clarifications should continue naturally with their genuine origins; they do not require a new re-entry ceremony.

The purpose of recording a durable re-entry event is to enable correct workflow resumption even if all execution stops or the user switches the Orchestrator provider (Codex to Claude Code or Claude Code to Codex). A replacement Orchestrator must be able to reconstruct why the workflow departed from its ordinary sequence, where it should continue, what work has been preserved, which authority applies and which decisions or reviews remain outstanding. Record the real initiating request, transition, scope and relevant continuation basis, using existing history and Git references for information that can already be recovered. Capture actual additional user authority when required; it does not change a Coder-initiated request into a user-initiated one. These are information needs for resumption and useful human audit, not a mandatory set of new fields or duplicated snapshots.

Accept requests during ongoing work without losing them on interruption. Continue useful authorized work while a decision is pending, where appropriate, but stop affected work before it conflicts with the revised direction. **Recording re-entry does not release the active writer.** Preserve single-writer Git ownership: Coder must coherently yield before Planner starts revising the specification or task plan, with partial work checkpointed only if not already preserved. Otherwise Coder could update a task number whose meaning Planner has changed. Establish the actual yield through existing coordination where sufficient; do not create a new gate or redundant checkpoint. Earlier correction can avoid substantial wasted implementation and review; do not wait for an entire feature to finish unnecessarily. Reuse ordinary native coordination and recovery rather than introducing a scheduler, suspension subsystem or compulsory sequence of request/yield/acknowledgment events. The responsible role assesses substantive impact.

#### 3.2 Coder-discovered specification defects and renewed coding gates

Even a well-reviewed specification can reveal missing consequential decisions when implementation confronts concrete data, interfaces or failures. It is often more productive to correct the relevant specification through a bounded, independent review than to try to eliminate all foreseeable uncertainty through repeated exhaustive upfront planning. This is not permission for weaker initial planning or for Coder to decide what the specification means.

Coder reports the consequential issue with enough context and actual progress for Orchestrator and Planner to act. Reuse ordinary coordination reports where sufficient. Pause dependent work lacking a valid plan; independent approved work may continue while a decision is pending, but not concurrently with Planner's revision (§3.1). The discovery is neither a completed assignment nor a failed invocation or fabricated review finding.

| Step | Guided | Delegated | Proactive |
| --- | --- | --- | --- |
| Coder reports a genuine specification defect | Ask the user whether/how to reopen planning, with the issue and recommendation. | Automatically route to Planner within authority. | Automatically route to Planner within authority. |
| Planner corrects the specification | Reinstate applicable individual document approval gates. | Intermediate decisions delegated. | Intermediate decisions delegated. |
| Architect | Independently reviews the revised specification, with depth/scope appropriate to Assurance and actual impact. | Same. | Same. |
| Resume implementation against materially revised plan | Renew user coding authorization after Architect acceptance. | **Renew user coding authorization after Architect acceptance**; present the consolidated changes and consequences. | Resume automatically within standing granted scope after Architect acceptance. |
| Final Reviewer and acceptance | Normal independent review and explicit final user acceptance. | Same. | Same. |

If Guided's user chooses not to reopen planning, follow the actual valid direction (e.g., a clarified implementation-only issue, a legitimate deferral or a differently authorized scope). Do not proceed with dependent work on an unresolved consequential defect. Delegated's renewed coding gate is deliberate: it preserves the same opportunity to inspect the actual implementation plan before committing effort to materially different work as its original consolidated gate. Automatic replanning removes the intermediate burden of coordinating the correction, not the user's authority over coding. Proactive instead avoids that interruption because the user has already delegated in-scope planning and implementation decisions; it still escalates changes beyond existing authority or expressly reserved decisions. A user-requested material specification change follows these same Autonomy-dependent approval and continuation rules; the direct request itself establishes the direction to re-enter Planner, not necessarily permission to implement whatever plan results. A clear additional user authorization may be honored within its actual bounds without asking the same question again.

#### 3.3 Make resumption durable without resetting the assignment

After the revised plan has been independently accepted and the applicable coding authority established, record the transition back to implementation so that it can be resumed after interruption or a host change. Use an existing start event if it can faithfully represent that transition, or a dedicated continuation event if needed. Do not require both. The record and existing history must establish the current plan and authority, the original logical assignment when continuing it, and the cumulative implementation basis. The exact event schema and native continuation mechanism are design choices.

Preserving the logical assignment and cumulative baseline avoids losing or repeating useful work and lets Reviewer assess the entire implemented feature rather than an isolated post-revision delta. Native context may be replaced; preserve actual completed/partial work, applicable checks, findings and repair/failure history. A planning correction is not itself an execution failure or a completed repair cycle. If an earlier assignment really finished, a subsequent correction may be a normal new assignment with its own truthful history, while final review still covers the whole feature.

**Resumption outcome:** On either host, a fresh Orchestrator must be able to determine the correct next action from the task log and Git at any meaningful interruption point, including during the correction, at a user gate, and after authorization but before coding continues. Recover relevant native outputs and reconcile delivery or ownership where needed. Do not invent returns, lose a recorded decision, duplicate an active writer, or count old evidence as new work under a different plan. Intelligent investigation during an exceptional recovery is preferable to additional normal-path tracking merely to make every possible pause mechanically self-describing.

Keep `implementation_complete` terminal for substantive work, even before merge. The user normally merges immediately after acceptance and has never needed to reopen an accepted feature; subsequent corrections can use a new feature or patch. This avoids a rarely useful new lifecycle branch and preserves the meaning of final acceptance. Existing final delivery/recovery and manual merge ownership remain.

### 4. Adapt unfinished tasks while protecting the actual execution history

#### 4.1 Completed tasks are immutable; the remainder is an execution plan

Coder normally executes numbered tasks in dependency order, preserving Red/Green and other existing task-category obligations. A blocked task may be bypassed only to perform genuinely independent approved work. Noncontiguous completion is therefore a legitimate exceptional state, not grounds for resetting progress or forcing a user interruption.

When Planner materially revises the plan, preserve every completed task's number, definition, checkbox and attributable completion. Do not rewrite completed tasks to make their old wording or references cosmetically match the revised plan. If earlier completed behavior must change, create explicit new work, with appropriate design and tests, rather than retroactively unchecking or rewriting history. Completed tasks are an account of actual work; changing their identity would make historical reviews, evidence and recovery references misleading. Their completion remains a fact even when later work intentionally supersedes the behavior.

Unfinished tasks beyond the historical completed sequence can be inserted, reordered, revised and renumbered into correct prospective dependency and stage order. Use the available future task numbers after the highest preserved historical number; do not blindly append prerequisite work after unrelated uncompleted work. Preserve genuinely completed phase identity and membership in exceptional phased plans. The unfinished portion is a prospective execution plan, not history: reordering it lets Coder follow the numbered sequence and encounter prerequisites before dependent work, instead of reconstructing an implicit alternative order or stopping at predictable blockers.

Example: preserve completed 1–68; insert 45 new prerequisite tasks as 69–113; move previously unfinished 69–74 to 114–119. All affected prospective dependency references, coverage mappings, grouping and relevant design/manual procedures must refer to the revised plan.

#### 4.2 Supersede historical gaps instead of renumbering completed work

If a prior unfinished/blocked task lies among later completed tasks and needs to change or move, Planner preserves that historical number, removes its unchecked checkbox, strikes through its task heading/definition as appropriate and adds a concise note naming the replacement task or tasks. An unchanged task that remains valid in its existing position stays as it is; supersession is not a requirement merely because later tasks have been completed. Place replacement work after the preserved historical sequence in its proper prospective order. The former task is visibly superseded, neither completed nor executable. This keeps the actual noncontiguous execution sequence understandable to the user and future agents while restoring a clear prospective plan. Removing the checkbox distinguishes replaced work from work still owed, without falsely marking it complete or inventing another task status.

For example, a plan with Tasks 5, 7 and 8 completed, Task 6 blocked and future Tasks 9–10 pending could become:

```markdown
- [x] 5. Implement initial data processing.
- ~~6. Implement result serialization.~~
  Superseded by Tasks 9–11.
- [x] 7. Implement independent reporting utilities.
- [x] 8. Test reporting utilities.
- [ ] 9. Implement prerequisite data-model changes.
- [ ] 10. **[Red]** Test result serialization.
- [ ] 11. **[Green]** Implement result serialization.
- [ ] 12. Implement final integration.
- [ ] 13. Perform final verification.
```

Do not reuse a completed or preserved superseded number for different work. Supersession can identify multiple replacements. The note and preserved text should make the relationship readable; maintain unambiguous prospective references if replacements later move, while leaving completed tasks and historical versions untouched. Do not add an unchecked box, mark the old task complete or require it in the current Coder completion inventory. Its actual attempted work and any evidence remain recoverable from history.

The existing numbered-checkbox reader already provides a natural way to exclude superseded entries from executable work. Planner and Architect own preservation, numbering, dependencies and coverage; keep mechanical checks proportionate to actual completion and recovery risks. Do not build a semantic Markdown parser, task-status extension or identity ledger merely to enforce planning judgment.

#### 4.3 Reconcile partial work against the correct version

Preserve actual progress at the time of revision, including useful work since the last consolidated Coder return or Planner draft. Existing published task marks, code, tests and checkpoints can establish that progress. Obtain a meaningful partial checkpoint or coordination handoff if needed for reliable continuation, not a new mandatory snapshot or progress report at every revision.

Task references must remain intelligible against the version of the plan in which they were made. When unfinished work is renumbered, Coder must be able to associate prior partial work, results and genuine dispositions with its current tasks; a reused number alone does not transfer evidence or permission. Use existing specification versions, Git history and the supersession notes. When affected work cannot otherwise be related reliably, explain the consequential renumbering in the existing `tasks.md` Revision History and direct the resumed Coder to it as needed. No mandatory mapping format, separate schema field or routine report is required. There is no need to map every task or give tasks permanent UUIDs.

Planner reconciles the revised plan and prospective references, and Architect assesses the actual preservation, dependencies and remaining obligations as part of normal specification review. Coder carries forward useful implementation and evidence, repeating work or checks when correctness, evidence applicability or the selected Assurance requires it. Reviewer assesses the resulting implementation and evidence at the applicable Assurance. Preserve genuine completed phase identities, evidence and whole-feature obligations in exceptional phased work; adapt the remaining plan where needed. No additional phase mechanism is justified.

### 5. Keep repair loops productive and engineering recovery proportionate

#### 5.1 Preserve the purpose of repair limits without arbitrary stops

The existing ordinary Basic allowance is one completed repair/re-review cycle, Standard two, and Maximum has no fixed allowance but uses stall safeguards. These controls were intended to limit repeated low-value review, usage and time. The new policy must distinguish actual productive correction from stalled or disproportionate iteration. Repeated review loops have previously consumed substantial elapsed time and model usage/tokens for diminishing benefit. The aim is to control that cost while allowing agents to resolve consequential defects without leaving the workflow idle until the user returns.

Use the following working design for the three presets:

- **Guided:** retain the existing deterministic repair-cycle limits, user direction and stalled-loop safeguards, including applicable intermediate-phase allowances. Continue ordinary in-scope Planner and Coder repairs within granted authority without a separate findings-disposition question. Retain applicable document approvals and consult the user on consequential choices. Do not turn harmless nits into repair loops.
- **Delegated:** treat the existing Basic/Standard allowances as guidance for reassessing proportionality, not as unconditional user gates. Proceed when another repair has a reasonably clear and worthwhile path. If meaningful alternatives are close and the choice is consequential, ask with a useful recommendation. On repeated unsuccessful repair, investigate the cause and pursue a clearly justified alternative or escalate.
- **Proactive:** use the same proportionality objective, with broader initiative to select defensible in-scope alternatives, consult the appropriate role, reconsider an unsuccessful approach and make justified further attempts. Do not stop simply because several viable approaches exist. Escalate when no credible proportionate path remains, actual authority is insufficient or residual uncertainty/risk requires the user.

The difference between Delegated and Proactive should be the same judgment boundary used for planning, not another quantitative threshold: Delegated independently takes a reasonably clear course; Proactive can select a defensible course among competing alternatives. Guided retains a predictable opportunity for the user to redirect an extended repair loop because that mode is intentionally more supervised.

Under Guided, an actual user-authorized stage re-entry opens a fresh allowance for the review loop it creates, so earlier repairs do not immediately exhaust a later correction's allowance. Preserve earlier repair history and applicable user limits. Ordinary review repairs, clarifications, interruptions and context replacements are not themselves re-entries and do not reset allowances. A Coder-initiated reopening of planning under Guided requires user direction before it can reset an allowance.

Under Delegated and Proactive, remove unconditional user-intervention gates based solely on completed cycle count or mechanical stall heuristics. Counts, repeated identical findings, failed attempts and lack of meaningful change remain useful signals, not a reason to repeat essentially the same unsuccessful approach. The actual engineering question is whether important defects remain, meaningful progress is occurring, a different attempt has a credible prospect of resolution and the expected benefit justifies the additional effort. Orchestrator owns the Delegated/Proactive decision to continue, change approach or escalate, using actual role returns, remaining findings, meaningful progress and the producer's proposed approach where available. Consult the responsible role if the judgment depends on specification or code content. No per-iteration plan, new mechanical gate, scoring algorithm, usage monitor, arbitrary numerical threshold, mandatory persisted assessment or separate repair manager.

A productive third Standard repair addressing a new consequential integration defect should not be interrupted merely because two previous repairs succeeded. Repeated failure on the same defect should cause real reassessment rather than automatic iteration. End the review loop when the work meets the applicable acceptance criteria; do not pursue diminishing-value polishing. At every Autonomy, actual must-fix exceptions require user authority, explicit denials and limits remain binding, and Assurance must not be lowered to escape a difficult review. Preserve established rules for should-fix findings, nonblocking nits, valid dispositions, independently reviewed implementation and fresh evidence at the applicable Assurance.

Retain actual repair history and user limits, but remove mechanically enforced count/stall gates for Delegated and Proactive. A re-entry, report correction, checkpoint or context replacement is not a repair cycle or failure merely because it occurs. Do not broaden this into a separate audit of unrelated safeguards.

#### 5.2 Engineering recovery and evidence

Ordinary engineering failures should not require the user to authorize each debugging step. For example, a costly F01 diagnostic operation failed before serializing its final result; isolated investigation suggested a validation/type problem, but did not establish the precise offending field in the live operation. The user wanted diagnosis, a narrowly verified repair and safe continuation within the authorized recovery contract, not another permission question merely to investigate. Reproducing the failure in an isolated fixture rather than repeating the expensive operation protects resources and scientific integrity.

The desired outcome is safe recovery and continuation within granted scope, with meaningful verification and independent review as required by the applicable Assurance and project contract, without a user interruption for ordinary debugging or a new mandatory review gate for every repair. Choose diagnosis, reproduction, correction and verification proportionate to the actual problem; an isolated reproduction is useful when it reduces risk or cost, not a mandatory ceremony for every bug. Distinguish execution failure from a valid unfavorable scientific result, preserve applicable evidence and resource accounting, and respect frozen methods, project recovery policies and actual authority. Do not overwrite evidence or repeat valid experiments to obtain a better result. A code identity change alone does not invalidate earlier results. Higher Autonomy cannot waive an explicit project prohibition or appropriate a decision expressly reserved to the user.

Apply v2.3.0's distinction between consequential defects and harmless procedural/reporting imperfections and the #16 principle above. Investigating a rare recoverable failure when it happens can be cheaper than burdening every feature with preventive bookkeeping. Preserve real Git delivery, existing checkpoint-recovery authority and exact external-commit authorization; the external-history model is not in scope.

### 6. Compatibility, runtime design and native integration boundaries

#### 6.1 Target v2.4.0 with genuine backward compatibility

All pre-v2.4.0 features are complete. The user expects to use the new workflow on new features, so no active-feature migration is needed. Target v2.4.0 if supported v2.3.0 logs can still be read, used and safely resumed with actual history, approvals, evidence and granted authority intact, without compromising §1.3 or requiring disproportionate compatibility machinery. The added required Autonomy setting is a distinct compatibility question: older logs lack it, and the existing version-advancement event records only the old and new versions. Generic unknown-field tolerance does not supply a missing required setting. Make a bounded investigation into whether a simple version-aware requirement and recorded user choice at upgrade or override can safely establish Autonomy, without inferring authority from a default. Do not build an old execution mode simply to retain a minor version.

**General schema-evolution rule:** Implement this in the current release: when reading an existing supported task log, ignore fields not recognized by the current schema, including fields within historical events and payloads. Such fields must not influence validation, reference processing, replay or decisions; merely relaxing schema validation is insufficient if other processing still interprets them. Preserve original records and authentic returns unchanged. The purpose is to make future field removals routine without retaining knowledge of them, named exceptions, deprecated-field lists or migrations. Validate new records strictly against the current schema. Unknown fields do not excuse missing required fields, invalid recognized values, removed enum values or event types, unsupported versions, or absence of actual authority or evidence. Review each future field removal for whether supported histories retain the same or narrower authority; never silently broaden it. This is a design/review obligation, not a new mechanism. Choose the simplest adequate implementation, not a general migration or normalization framework.

Retain historical meanings and actual approval and checkpoint evidence; upgrading an old log must not implicitly grant new-feature Delegated authority. Reuse the existing compatible version advancement, retaining its readiness boundary and historical checkpoint-version checks as agreed unless new evidence justifies changing them. If older-log resumption is supported, honor actual recorded authority; do not presume an upgrade authorizes new work. If the resumption path is not supported, stop before mutation. New renewed-assessment routes must establish the correct resulting state; do not reproduce #12's defect in new behavior or expand this into an unrelated historical-replay correction.

If the compatibility criterion cannot be met simply, report the concrete cost or incompatibility and ask the user to choose whether to authorize the compatibility work, explicitly accept the incompatibility under v2.4.0, or select v3.0.0. Do not independently choose a breaking minor release or spend disproportionate effort on compatibility. No active work needs migrating, and completed histories remain untouched.

#### 6.2 Implement one shared behavioral design in the existing architecture

Implement the new behavior in the existing native Codex and Claude Code integrations. The same feature log must lead to equivalent decisions and continuation on either host; preserve byte-identical shared runtime/schema copies and native role contracts, recorders, installation and delegation mechanisms. Internal native execution need not be identical. This protects cross-host portability without a universal runtime or a lowest-common-denominator abstraction.

The relevant existing code includes the schemas, shared replay/next-action reducer, artifact validation and task reader, checkpoint/recovery code, native contracts and both recording paths. Inspect how authority references, active invocation, review applicability and task-plan changes interact rather than assuming the present linear transitions still apply. These are investigation pointers, not a prescribed list of files to modify. Simplify or replace affected mechanisms when a smaller solution meets the desired outcomes; leave unrelated mechanisms alone. Use ordinary role judgment for substantive plan or evidence reconciliation, with deterministic safeguards only where they materially protect trustworthy state, authority or delivery.

Preserve genuine independent reviews and authentic native returns, the current symlink installation and runtime parity conventions, and actual Git ownership/delivery. Maintain this repository through direct development and independent review, not by invoking Orchestrator Flow on itself. Leave deferred Copilot/Cursor integrations unchanged. Follow repository versioning and maintenance guidance.

### 7. Documentation, verification and acceptance

#### 7.1 Documentation

Align both native integrations and README with the agreed behavior. Carry concise rationale into the relevant role guidance so agents understand the outcomes and can exercise sound judgment, rather than copying this proposal or imposing procedural checklists. Explain the new configuration, gates, adaptive continuation and readable task supersession. Update affected schemas, examples and references as needed. Keep the roadmap and handoff consistent with actual decisions and released behavior, without duplicate reports or unnecessary documents.

#### 7.2 Verification

Establish that the new workflow delivers meaningful, correctly implemented and independently reviewed work with fewer unnecessary interruptions and less routine bookkeeping. Use proportionate deterministic tests for changed runtime semantics, genuine native behavior and independent source review. Do not try to mechanize agent judgment or prove superior reasoning/token efficiency through synthetic benchmarks.

The following are acceptance **outcomes**, not a requirement to run a separate test for every listed condition, replay every interruption point or build a new test matrix. Combine evidence from existing tests, focused new tests, inspection of the implementation and a small number of useful native exercises.

| Area | What must be established |
| --- | --- |
| Autonomy and authority | The selected modes have the agreed gates, decision initiative, overrides and repair behavior. No obsolete setting or fabricated approvals remain. Explicit limits and reserved decisions survive; Delegated cannot resume materially revised coding before the renewed grant, including when a material change was misclassified as editorial. |
| Adaptive continuation | User- and Coder-originated re-entry share the durable mechanism and route real work to the appropriate roles, including a user implementation correction after review, without conflicting writers or stale task numbering. An interruption or provider switch preserves the correct next action, actual history, current authority and cumulative work. Completed features remain terminal. |
| Task and evidence continuity | A revised plan executes in dependency order while retaining completed tasks, checkbox-free historical supersession and applicable partial work. References remain meaningful in their own plan version, and old evidence or authority does not attach to different work. Existing phase semantics remain sound where affected. |
| Proportionate recovery and review | Productive repairs can continue under Delegated and Proactive beyond old mechanical limits; Guided retains its agreed limits. Genuine stalled work or unresolved consequential risks are addressed appropriately. Independent Architect/Reviewer work and Assurance remain intact. |
| Compatibility | Demonstrate the §6.1 criterion to the extent feasible without extra machinery. Generic unknown-field reading preserves original history; invalid recognized data, unsupported events/versions and missing authority are not accepted as valid. Report actual incompatibility instead of engineering named exceptions. |

Use the existing regression suite, parity, linked-resource and repository checks, with targeted new coverage of material changed behavior. Run the applicable full suite on the release candidate. Reuse existing fixtures and native test kits; a representative phased regression is useful if relevant logic changes, not a demand for a dedicated live phase exercise.

Exercise actual Codex and Claude Code workflows with genuine independent role returns and delivered checkpoints. In particular, demonstrate an interruption during adaptive correction and continuation on the other host with the same feature and log. A preferred economical exercise is to run a Coder-discovered specification correction and task renumbering under Delegated on Codex, stop with the independently reviewed revised plan awaiting renewed coding authorization and the workflow state delivered, then resume on Claude Code through the actual authorization, implementation, review and final acceptance. This is an illustrative scenario, not a prescribed host order or additional test. It matters because deterministic replay alone cannot establish native prompt behavior, authority use, or real continuation after the original context is gone. Select economical scenarios that establish the new behavior, not an exhaustive combination of modes, Assurance, providers, phases or failures. Reuse satisfactory evidence and do not repeat previously demonstrated native capabilities without a reason.

Independently review the actual implementation against the proposal, including whether obsolete machinery was genuinely removed and whether the ordinary path is simpler. Focus follow-up on consequential defects and affected interactions rather than polishing or repeating broad reviews. Distinguish established outcomes, limitations and unverified cases, and confirm the version criterion before release.

### 8. Non-goals

Keep the release focused on the common user-directed and agent-discovered correction paths. The user generally requests changes through Orchestrator rather than making external edits; solving that rarer problem or the other deferred improvements now would dilute the benefit of this release and increase implementation, review and maintenance cost. A hypothetical useful feature does not justify its inclusion without a practical need.

- General external-change reconciliation (#13), already-performed external code/spec changes or relaxing the shipped exact external-commit acknowledgment (#3).
- A comprehensive safeguard audit (#16), task-log readability redesign (#1), deferred reconsideration replay fix (#12) as a standalone workstream, Orchestrator-owned helper capability (#4), additional providers (#14), legacy native integration modernization (#15), or context-retention research (#17).
- A fourth user-facing configuration setting, granular gate-permutation controls, legacy-mode UI, fabricated machine approvals, a parallel authority ledger or generalized retry/transaction/scheduling framework.
- A permanent task identity database, UUID migration, rewriting completed task definitions or historical logs, semantic Markdown parser, or redundant task-progress records.
- Reopening accepted features, automating the user's final merge, changing the approved independence or Assurance model, or treating higher Autonomy as permission for reserved decisions, unapproved experiments or evidence manipulation.
- Modifying downstream projects or active Music Analyzer specifications, running Orchestrator Flow on its own repository, or starting implementation/validation merely because this planning proposal exists.

## Questions

The user-facing decisions form a sufficient planning baseline. No further policy choices are required before reviewing the proposal. The repair behavior and authority boundaries in §§1–5 reflect the agreed proposal-review reconciliation; exact event names and internal reference encoding remain implementation design choices, not additional configuration knobs.

Resolve internal mechanics by choosing the simplest design that meets the intended outcomes. Raise genuine contradictions, material policy trade-offs or an unavoidable major-version decision, not routine engineering choices. Proposal creation is not implementation, testing, merge or release authorization.

## References

- [Planning continuity handoff](../handoffs/orchestrator-flow-planning.md) — released baseline, motivation, native behavior and engineering/validation constraints.
- [Future improvements roadmap](../future-improvements/roadmap.md) — selected #2/#7/#8/#9, cross-cutting #16, deferred #13 and version criterion.
- [v2.3.0 proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md) and [candidate validation](../v2.3.0/candidate-validation.md) — substantive review/decision ownership and released cross-host continuation evidence.
- [v2.2.0 shared heterogeneous delegation contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) — established provider, invocation and recording boundaries.
- [Repository guidance](../../AGENTS.md), [README](../../README.md), [proposal template](../../templates/proposal-template.md) — maintenance, installation and document conventions.
- Codex skill [protocol](../../.codex/skills/orchestrator-flow/references/workflow-protocol.md), [Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md), [Planner](../../.codex/skills/orchestrator-flow/references/planner.md), [Coder](../../.codex/skills/orchestrator-flow/references/coder.md), [recovery](../../.codex/skills/orchestrator-flow/references/workflow-recovery.md), [schemas and role references](../../.codex/skills/orchestrator-flow/references/) and [shared runtime](../../.codex/skills/orchestrator-flow/scripts/) — current lifecycle and implementation touchpoints.
- Claude Code [native skill and references](../../.claude/skills/orchestrator-flow/), [native agents](../../.claude/agents/orchestrator-flow/) and [transcript recorder](../../.claude/skills/orchestrator-flow/scripts/claude_log.py) — host-specific execution and shared runtime parity.
- [Development and native validation guidance](../../tests/README.md), [runtime parity tests](../../tests/test_runtime_parity.py) and [live kits](../../tests/live/README.md) — focused regression and cross-host verification.

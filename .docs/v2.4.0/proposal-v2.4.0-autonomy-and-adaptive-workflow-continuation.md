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

Deliver roadmap #2 (user-directed workflow-stage re-entry), #7 (Autonomy), #8 (unfinished-task reordering and renumbering), and #9 (Coder-discovered specification correction and resumption) as one coherent lifecycle and authority design for the native Codex and Claude Code integrations. Apply #16's safeguard simplification philosophy throughout, not as a separate comprehensive audit. The governing question for every transition is what needs to change, what work and evidence remain valid, and what actual authority exists.

### 1. Make Autonomy a first-class configuration setting

#### 1.1 Three independent settings

Retain Capability (including per-role model, effort and provider selection), Assurance (depth and fidelity of independent review and verification) and introduce Autonomy (delegated judgment, engineering initiative, recovery and approval gates). Do not infer one from another. Maximum Assurance with Proactive Autonomy is valid and must remain genuinely rigorous; Basic with Guided is equally valid.

Use `autonomy_level` with values `guided`, `delegated` and `proactive`. Follow the existing repository-default and effective-feature configuration pattern:

- Consumer-root `.orchestrator-flow.json` may record the repository Autonomy default alongside Assurance and Capability defaults. Absence means Delegated for a **new feature**. An invalid value is a configuration error, not permission to silently select a different level.
- Present the effective Autonomy with the normal feature configuration recommendation and acceptance. Do not add a special confirmation solely because Delegated is the default. An explicit feature selection overrides the repository default without silently rewriting it. Record the actual accepted configuration and governing input in the feature log.
- A resumed feature uses its own effective configuration and actual recorded decisions, not later changes to repository defaults. The user has confirmed that no pre-v2.4.0 features are outstanding; normal use of this release starts new features. Do not infer broader authority from an older log without an Autonomy setting (see §6.1).
- Permit explicit Autonomy changes in either direction during an active feature through the existing user-override pattern. Record the actual change, apply prospectively at a coherent boundary and retain valid prior authority, work and evidence. A user may loosen control as confidence grows or tighten it to oversee future decisions. Do not retroactively manufacture approvals, revoke completed work, reset repair allowances or force a fresh native session solely because the setting changes. An explicit instruction to pause or inspect current work is honored separately. On loosening, an otherwise applicable pending routine gate may become delegated; a specific denial or reserved decision is not silently overridden. On tightening, newly encountered gates use the new setting; previously authorized work does not need gratuitous retrospective approval.

#### 1.2 Presets and normal approval paths

| Aspect | Guided | Delegated (default) | Proactive |
| --- | --- | --- | --- |
| Planner judgment | Consult the user on meaningful product/design alternatives, with a recommendation. | Choose autonomously when a reasonably clear best approach exists; consult the user when materially different options are close. | Choose and justify a defensible in-scope approach even among similarly good alternatives. |
| Requirements, Design and Tasks | Individual user approval of each applicable document before dependent advancement. | Intermediate advancement delegated. | Intermediate advancement delegated. |
| Architect | Genuine independent review at the selected Assurance. | Same; autonomous in-scope correction loop. | Same; autonomous in-scope correction loop. |
| Coding authorization | Separate explicit user authorization after Architect acceptance. | One consolidated, independently reviewed specification/coding authorization after Architect acceptance. | Advance under recorded standing delegation after Architect acceptance. |
| Engineering initiative | Ordinary in-scope implementation/debugging remains autonomous; consult for nontrivial recovery or consequential choices lacking authority. | Diagnose, repair, verify and safely recover within governing limits; seek direction for close consequential choices. | Maximize proportionate initiative in diagnosis, repair, replanning and recovery within granted scope. |
| Reviewer | Genuine independent review at the selected Assurance. | Same. | Same. |
| Final acceptance | Explicit user decision. | Explicit user decision. | Explicit user decision. |
| Routine user gates | 5 | 2 | 1 |

The gate counts exclude initial feature configuration and genuinely necessary exceptional decisions. The independent lead roles and required documents remain; fewer user prompts does not mean less substantive work. Planner retains ownership of consequential specification choices, Architect independently challenges them, Coder implements the accepted plan, and Reviewer independently assesses the actual implementation. Orchestrator continues to coordinate through metadata, real role returns and bounded diagnostics, rather than taking over substantive role work.

Delegated's consolidated gate is deliberately **after** Architect has reviewed the complete specification. Present material decisions, changes, constraints and consequential implications, and obtain actual user authorization to code. If the user asks for changes, revise affected material and obtain appropriate renewed Architect review before that gate. Do not ask the user to approve intermediate documents they did not request to see. Proactive performs all of this substantive planning and review, but its accepted delegation authorizes in-scope implementation without the routine coding question.

Autonomy is a single preset, not separate settings for every gate, repair, approval and recovery. Ordinary explicit user instructions and project constraints remain binding. Respect an expressly reserved scientific/method-selection decision, a no-retry rule, specific authority limits, new access requirements, resource limits and user-defined scope. Do not infer authority to waive such constraints from the Autonomy label or the existence of an Architect acceptance. A grant limited to intermediate planning decisions expires at the reserved coding boundary; it does not authorize ongoing implementation or later substantive coding-plan changes.

Retain the actual user decision when a question really belongs to the user: a new objective, missing governing intent that cannot responsibly be inferred, materially expanded scope, an unauthorized external or private operation, a budget or human-effort increase, irreversibly uncertain state, an expressly reserved choice or an unresolved must-fix exception. Do not turn routine alternatives, ordinary debugging, report corrections or safe in-scope recovery into permission questions. If scope is unclear, investigate through the responsible role before escalating.

#### 1.3 Remove the obsolete review policy

Delete `review_disposition_policy` and all associated behavior and references from both native integrations, including instructions, configuration, schemas, runtime code, native agents, examples and current user-facing documentation. Autonomy is the sole control of review-repair initiative. There must be no remaining mention of the deleted setting in either installed skill or its runtime, including historical-log handling, compatibility instructions, diagnostics or special cases. No migration or legacy mode. Leave existing historical task logs untouched.

### 2. Delegate advancement without manufacturing approvals

#### 2.1 Preserve the basis, remove the ceremony

The current reducer requires a User-authored `spec-artifact-approved` for each artifact, uses approval references for progress and editorial updates, and requires an explicit `user-authorization-recorded` for coding at the current material scope. Simply letting Orchestrator impersonate the User or adding machine-generated replicas of all these events would preserve unnecessary ceremony and corrupt attribution.

For new delegated advancement, derive the applicable document basis from the genuine current Planner return, its exact artifact versions and the recorded configuration/user delegation that permitted advancement. Preserve explicit user approval events when the user really made those decisions. Under Delegated and Proactive, there should be no routine per-document machine-approval event merely to satisfy the old reducer. Requirements, Design and Tasks remain distinct, versioned artifacts with their existing substantive dependencies and Planner ownership. Required work, unresolved questions, contradictory artifacts or absence of a valid role return still block dependent advancement.

Use existing genuine handoffs and checkpoints. Preserve meaningful incremental Planner returns when needed for a user decision, interruption, correction or coherent recovery; do not require a return-to-Orchestrator ceremony at every former user gate solely to manufacture a delegated approval. A consolidated authentic Planner return can carry the current artifact bases where the accepted planning authority permits continuous work. Retain distinct completed artifact checkpoints as appropriate under the existing ownership rules. Do not duplicate the consolidated specification return after a gate.

The preferred implementation is to extend the existing reference and derived-state model rather than create a second approval registry. Direct approval references still identify real User decisions; a delegated basis identifies the actual producing output and the applicable recorded delegation, not an event labeled as a user approval. Update the existing approval-basis references in progress/editorial changes and review inputs to admit truthful delegated bases. Derive them deterministically at the appropriate historical boundary, rather than inferring them later from the latest Autonomy or a current checkbox. A specific representation (for example, a reference to the actual producing output with the effective delegation established through configuration history) is an implementation choice, provided it is unambiguous, verifiable and does not falsely imply a user decision.

A real Architect review remains a prerequisite for coding. Guided and Delegated retain an actual user coding grant against the current accepted specification. Proactive uses the genuine configuration/delegation reference and actual current Architect acceptance as its coding basis; avoid an additional routine authorization event. Reuse the current scope-change/authorization logic (including the material-scope epoch where useful) to prevent an older grant from authorizing a materially different plan. Delegation is bounded by the accepted objectives and constraints, not just the existence of a configuration event.

Preserve exact version, source and review relationships at each historical gate. Unaffected artifacts and satisfactory prior evidence do not require artificial revisions or repeated approvals. Material changes invalidate the affected basis and require the appropriate downstream reconciliation and review; a preserved editorial or checkbox-only update does not become a material scope change. Never turn an unreviewed revised plan into an accepted one merely by keeping an old review ID.

#### 2.2 Expected ordinary successful path

A Proactive run can record initialization with accepted delegation, authentic Planner specification return(s), Architect start and actual review, Coder start with current plan and authority basis, cumulative implementation return, Reviewer start and actual review, then explicit final acceptance/delivery. A Delegated run adds the actual consolidated coding decision; Guided adds its actual individual artifact approvals. No artificial user approvals or separate machine-approval ceremonies are required.

This is an intended reduction in ordinary-path events and interruptions, not a prohibition on meaningful additional records. Record actual user choices, materially relevant changes, required role returns and exceptional recovery when they matter. Keep authentic returns unchanged, human-readable and referenced rather than replacing them with summaries or duplicating them across records.

### 3. Use one durable stage re-entry mechanism

#### 3.1 Route by actual origin, affected work and authority

Support substantive user requests before final feature acceptance, including during an active role, between role handoffs, and after Reviewer approval. A common Orchestrator-owned re-entry event serves both user-directed work (#2) and Coder-discovered consequential specification issues (#9). The agreed distinction is its causal `requestor`: `User` or `Coder`. The schema and lifecycle are otherwise shared. A suitable event name is `workflow-stage-reentered`; exact naming of new events may be aligned with existing protocol conventions.

| Request or finding | Appropriate response |
| --- | --- |
| Clarification during current planning or implementation, without a new stage | Continue the actual responsible assignment; record consequential input through the existing mechanism without forcing re-entry. |
| Material requirements, design or task-plan change | Planner starts at earliest affected artifact, revises downstream material as needed, then Architect reviews; authorize implementation according to Autonomy. |
| User-requested implementation-only bug fix or correction | Coder performs the authorized correction; Reviewer independently reviews the resulting work. No fabricated Reviewer finding. |
| User requests a renewed specification or implementation assessment | Route to Architect or Reviewer using the actual applicable source and prior review context. A request for assessment is not automatically a request to edit or an approval to proceed. |
| Coder finds ordinary code/test defect | Coder fixes within existing ownership and authority, followed by required verification/review. No planning re-entry just for routine debugging. |
| Coder finds consequential missing/contradictory specification decision | Use the same shared re-entry route to Planner and Architect under the Autonomy-dependent rules below. |

Preserve ordinary Architect-to-Planner and Reviewer-to-Coder repair loops with their genuine findings and role origins. The new event must not be needed for every routine repair or clarification, nor misrepresent a Coder request as a user-originated change. Do not introduce a generic event for every possible role movement.

A durable re-entry must identify the actual initiating request or coordination report, the affected/current and target stage, reason and scope, and the relevant existing plan/assignment and continuation basis. Reference existing events and Git checkpoints instead of copying wrappers, full task inventories or evidence. Capture any genuine additional user decision where required. For user requests, include the real statement or reference to its recorded input. For Coder discoveries, cite the genuine coordination report; a Guided user decision to allow re-entry does not erase the Coder origin. Preserve actual causal attribution when dispatching and recording the resulting normal role outputs.

Record a request that must wait for an active role at the first safe opportunity. Use existing user-request recording for pending input where useful, and existing Coder coordination/yield reporting for Coder-originated requests. Avoid recording the same request twice when the transition itself can faithfully capture it. Do not lose an accepted pending request on restart; do not mark a transition effective while an old writer may still act on superseded authority. Coordinate a coherent yield and reconcile actual native liveness, pending outputs and Git delivery before conflicting ownership or dispatch. No new scheduler, watchdog or routine suspension protocol is needed.

If a role is already doing relevant work, preserve useful native context and continue that assignment when appropriate. If a requested change makes the current work unsafe or obsolete, stop dependent work at a coherent boundary, preserve partial work and relevant evidence, and revise the plan. Do not wait for the entire feature to finish merely to honor a user request. Use actual role output to classify material impact; Orchestrator does not inspect product/specification bodies or perform the role's substantive work.

#### 3.2 Coder-discovered specification defects and renewed coding gates

Coder identifies the actual consequential issue, affected contracts/tasks, impact, preserved progress and credible next steps in the existing typed `coding-updated` coordination report or a minimal extension of it. Do not claim assignment completion, report a fictitious failure or invent an Architect finding. Pause dependent work lacking a valid plan. Independently approved work can continue while appropriate, before a coherent yield; serialize Git ownership.

| Step | Guided | Delegated | Proactive |
| --- | --- | --- | --- |
| Coder reports a genuine specification defect | Ask the user whether/how to reopen planning, with the issue and recommendation. | Automatically route to Planner within authority. | Automatically route to Planner within authority. |
| Planner corrects the specification | Reinstate applicable individual document approval gates. | Intermediate decisions delegated. | Intermediate decisions delegated. |
| Architect | Independently reviews the revised specification, with depth/scope appropriate to Assurance and actual impact. | Same. | Same. |
| Resume implementation against materially revised plan | Renew user coding authorization after Architect acceptance. | **Renew user coding authorization after Architect acceptance**; present the consolidated changes and consequences. | Resume automatically within standing granted scope after Architect acceptance. |
| Final Reviewer and acceptance | Normal independent review and explicit final user acceptance. | Same. | Same. |

If Guided's user chooses not to reopen planning, follow the actual valid direction (e.g., a clarified implementation-only issue, a legitimate deferral or a differently authorized scope). Do not proceed with dependent work on an unresolved consequential defect. Delegated's renewed coding gate is deliberate; automatic replanning is not automatic permission to implement a changed plan. Proactive still escalates changes beyond existing authority or expressly reserved decisions. A user-requested material specification change follows these same Autonomy-dependent approval and continuation rules; the direct request itself establishes the direction to re-enter Planner, not necessarily permission to implement whatever plan results. A clear additional user authorization may be honored within its actual bounds without asking the same question again.

#### 3.3 Make resumption durable without resetting the assignment

Once the revised specification is independently accepted and coding authority established, record an explicit durable continuation transition when returning to an interrupted coding assignment (a provisional name is `coding-resumed`). Reuse existing start/return events where they can truthfully represent a transition, rather than multiplying events. The necessary record must establish the original logical Coder assignment and cumulative implementation baseline, the current accepted plan and applicable authority, and the causal re-entry. Native context identity may change; preserve logical assignment, actual earlier work/checks and failure accounting. A resumption is not a retry caused by an execution failure, a new feature or a fresh implementation from zero. Do not relabel pre-revision evidence as newly produced under a later plan.

If the prior Coder assignment was already genuinely completed, a user-requested correction may start a new normal corrective assignment; preserve actual prior outputs and a whole-feature cumulative result for subsequent Reviewer assessment. Do not pretend that a completed invocation was merely paused. A review repair already in progress retains its real causal finding and relevant repair accounting through a necessary planning correction; re-entry alone is not an additional review-repair cycle. Avoid resetting counters or abandoning outstanding findings to evade review.

The transition design must be reconstructable from the authoritative log and Git on either native host without relying on one host's conversation state. From a fresh context, identify the active or yielded assignment, current specification basis, pending user decision if any, required next role, and whether coding may resume. Support interruption after a request, after a coherent yield, during revised planning, during/after Architect review, at the renewed coding gate and after the resumption record but before dispatch. Recover actual unrecorded role returns and existing delivery state before dependent work; do not repeat genuine user decisions or invent a native return. Reject or reconcile genuinely stale outputs; useful work already completed under a valid earlier basis remains historical evidence, not a current completion claim for a different task plan. Preserve native provider/model assignments and truthful review evidence on host changes.

The existing `implementation_complete` state remains terminal for substantive feature work, including accepted but unmerged features. Do not add a reopening workflow. Subsequent changes are a new feature, follow-up or patch, with its own workflow. Preserve existing final checkpoint/recovery, relocation/version behavior where supported and manual user merge ownership.

### 4. Adapt unfinished tasks while protecting the actual execution history

#### 4.1 Completed tasks are immutable; the remainder is an execution plan

Coder normally executes numbered tasks in dependency order, preserving Red/Green and other existing task-category obligations. A blocked task may be bypassed only to perform genuinely independent approved work. Noncontiguous completion is therefore a legitimate exceptional state, not grounds for resetting progress or forcing a user interruption.

When Planner materially revises the plan, preserve every completed task's number, definition, checkbox and attributable completion. Do not rewrite completed tasks to make their old wording or references cosmetically match the revised plan. If earlier completed behavior must change, create explicit new work, with appropriate design and tests, rather than retroactively unchecking or rewriting history.

Unfinished tasks beyond the historical completed sequence can be inserted, reordered, revised and renumbered into correct prospective dependency and stage order. Use the available future task numbers after the highest preserved historical number; do not blindly append prerequisite work after unrelated uncompleted work. Preserve genuinely completed phase identity and membership in exceptional phased plans.

Example: preserve completed 1–68; insert 45 new prerequisite tasks as 69–113; move previously unfinished 69–74 to 114–119. All affected prospective dependency references, coverage mappings, grouping and relevant design/manual procedures must refer to the revised plan.

#### 4.2 Supersede historical gaps instead of renumbering completed work

If a prior unfinished/blocked task lies among later completed tasks, Planner preserves that historical number, removes its unchecked checkbox, strikes through its task heading/definition as appropriate and adds a concise note naming the replacement task or tasks. Place replacement work after the preserved historical sequence in its proper prospective order. The former task is visibly superseded, neither completed nor executable.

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

The existing fence-aware `numbered_tasks()` reader recognizes numbered checkboxes, so removing the checkbox naturally excludes a superseded entry from the executable inventory. Prefer this simple representation over a new task status or identity ledger. Ensure applicable checks still recognize reserved historical numbers and completed-task preservation where necessary. Do not turn Markdown into a fully parsed semantic specification. Planner and Architect remain responsible for correct task content, ordering, coverage and references.

#### 4.3 Reconcile partial work against the correct version

Use the latest genuine published task progress at the coherent yield as the preservation baseline, not merely the last Planner-authored version or last consolidated Coder return. Coder can have completed significant work between its ordinary checkpoints and final wrapper. Account for actual completed/partial work, authorized task dispositions, relevant results, work in progress, and any still-active operation before Planner changes the plan. Preserve applicable code, tests and evidence; never silently discard them, infer success from later completion marks, or transfer a prior task-result exception to a different task that happens to reuse a number.

Historical task references are understood against the task plan in effect when recorded, using existing versions, producer references, logical assignment and published Git snapshots. For coordination returns that do not already establish the necessary task-plan basis unambiguously, carry or derive the minimal reference needed. A resumed Coder must have the revised current task basis and be able to relate its prior partially performed work to current task(s). Prefer a concise revision-local old-to-new relationship in the Planner handoff only for affected unfinished work or references where needed; the supersession note already expresses the historical-gap case. Do not require a mapping for every untouched future task, UUIDs, a duplicate task history or a global identity database.

Planner must reconcile retained work, newly required work and relevant prospective references, increment the material tasks version and preserve real Revision History. Architect challenges the resulting execution order, preservation, dependencies and remaining obligations. Coder resumes with the genuine cumulative implementation baseline, current plan and actual applicable verification. Reviewers assess current work and the applicability of earlier results; evidence keeps its original producer and scope. Historical findings and dispositions must not be reinterpreted against a different task merely because a number was reused.

For exceptional implementation phases, retain completed phase identity, task membership, historical review and genuine evidence. Reconcile prospective phase membership and assignment when the revised plan requires it; do not impose a phase system on ordinary work. Earlier acceptance does not prove that changed integration or new dependencies remain valid. Final whole-feature review, Test-Maintenance and Verification remain as prescribed by the approved plan and Assurance.

### 5. Keep repair loops productive and engineering recovery proportionate

#### 5.1 Preserve the purpose of repair limits without arbitrary stops

The existing ordinary Basic allowance is one completed repair/re-review cycle, Standard two, and Maximum has no fixed allowance but uses stall safeguards. These controls were intended to limit repeated low-value review, usage and time. The new policy must distinguish actual productive correction from stalled or disproportionate iteration.

Use the following working design for the three presets:

- **Guided:** retain the existing deterministic repair-cycle limits, user direction and stalled-loop safeguards, including applicable intermediate-phase allowances. Continue normal in-scope coding repairs within granted authority. Do not turn harmless nits into repair loops.
- **Delegated:** treat the existing Basic/Standard allowances as guidance for reassessing proportionality, not as unconditional user gates. Proceed when another repair has a reasonably clear and worthwhile path. If meaningful alternatives are close and the choice is consequential, ask with a useful recommendation. On repeated unsuccessful repair, investigate the cause and pursue a clearly justified alternative or escalate.
- **Proactive:** use the same proportionality objective, with broader initiative to select defensible in-scope alternatives, consult the appropriate role, reconsider an unsuccessful approach and make justified further attempts. Do not stop simply because several viable approaches exist. Escalate when no credible proportionate path remains, actual authority is insufficient or residual uncertainty/risk requires the user.

Under Delegated and Proactive, remove unconditional user-intervention gates based solely on completed cycle count or mechanical stall heuristics. Counts, repeated identical findings, failed attempts and lack of meaningful change remain useful signals, not a reason to repeat essentially the same unsuccessful approach. The actual engineering question is whether important defects remain, meaningful progress is occurring, a different attempt has a credible prospect of resolution and the expected benefit justifies the additional effort. No new scoring algorithm, usage monitor, arbitrary numerical threshold, mandatory persisted assessment or separate repair manager.

A productive third Standard repair addressing a new consequential integration defect should not be interrupted merely because two previous repairs succeeded. Repeated failure on the same defect should cause real reassessment rather than automatic iteration. End the review loop when the work meets the applicable acceptance criteria; do not pursue diminishing-value polishing. At every Autonomy, actual must-fix exceptions require user authority, explicit denials and limits remain binding, and Assurance must not be lowered to escape a difficult review. Preserve established rules for should-fix findings, nonblocking nits, valid dispositions, independently reviewed implementation and fresh evidence at the applicable Assurance.

The existing reducer can retain meaningful repair accounting and history; it should not mechanically force the old count gates for delegated new behavior. Preserve actual historical repair decisions and additional-cycle grants. Avoid counting re-entry, report correction, ordinary checkpoint or context replacement as a repair cycle or failure. Do not broaden this change into a separate audit of every existing role-retry or checkpoint safeguard.

#### 5.2 Engineering recovery and evidence

Within granted scope, diagnose an actual failure, reproduce it with appropriate isolated evidence, make a narrow correction, verify it, assess applicability of prior evidence, recover safely and continue. Distinguish failure to execute or serialize a result from a valid unfavorable scientific observation. Respect project recovery policies, actual cumulative resource use, frozen inputs/methods, original evidence identity and authorization limits. Do not overwrite prior evidence or repeat valid experiments to obtain a better result. A project-specific prohibition or new consequential decision is not automatically waived at higher Autonomy.

Use the v2.3.0 distinction between consequential defects and harmless procedural/reporting imperfections. Prefer bounded agent-assisted recovery to normal-path safeguards that introduce false stops or unnecessary overhead. Retain checks that materially protect actual authority, independent review, valid evidence, Git delivery and reliable resumption. Preserve existing explicit checkpoint-recovery rules and exact external-commit authorization; do not use this release to change the external-history model.

### 6. Compatibility, runtime design and native integration boundaries

#### 6.1 Target v2.4.0 with genuine backward compatibility

The user has confirmed that all pre-v2.4.0 features are complete and that normal use of v2.4.0 will be on new features. No active-feature migration, legacy execution mode or special support for adopting Autonomy mid-feature from an older release is needed. The target minor release should still read, use and safely resume supported v2.3.0 logs with actual history, approvals, role returns, evidence and granted authority intact, provided this is achievable without compromising the complete removal required by §1.3 or adding disproportionate compatibility machinery. New events and settings that older readers cannot understand are not inherently a major-version break.

Reuse the existing append-only reducer, event-position configuration history, `version_at` and `workflow-version-advanced` mechanism where useful. Preserve historical event meanings, actual user decisions, approval references and checkpoint history. Older histories without Autonomy do not acquire the new-feature Delegated default. In the unlikely event that an older feature needs resumption, honor its actual recorded authority and do not advance on a newly inferred delegation; use the conservative Guided gates where a fresh decision is necessary, or obtain explicit user direction if safe continuation cannot be established simply. Do not retain a parallel operational policy or introduce an upgrade-specific user interface.

**General schema-evolution rule:** When reading an existing task log, ignore fields not recognized by the current schema, including fields within historical events and their payloads. Only recognized fields contribute to validation of current workflow meaning, replay and decisions. Preserve the original stored fields, authentic role returns and historical prefix unchanged; ignoring an unfamiliar field is not permission to delete or rewrite it. Apply this generically from the current schema, not through named exceptions, deprecated-field lists or migration code. New workflow records use the current schema. Unknown fields do not excuse missing required fields, invalid recognized values, unsupported event types or workflow versions, or missing actual approval, evidence or authority. Do not mistake an unrecognized event or decision for harmless extra metadata.

Prefer small, shared changes. Preserve actual checkpoint version and delivery evidence and the existing version-advancement readiness boundary where applicable. Keep configuration and authority validation sound; do not weaken them merely to claim compatibility. This is a task-log reading rule, not permission for producers to invent new fields or for invalid new configuration to pass unnoticed. No log migration, field-specific compatibility exceptions, second runtime, compatibility database or speculative old-feature transition machinery.

Specifically assess the old approval-dependent reducer branches, current material-scope authorization, review applicability and next-action selection, historical checkpoint interpretation, workspace validation of task progress/phases, and the two native log writers. Old review/status replay must not silently change as a side effect of new stage transitions. Roadmap #12's pre-existing reconsideration/catch-up issue remains deferred; if the new routes directly interact with it, distinguish a necessary new-path correction from changing old historical replay and raise any material scope conflict.

If the agreed compatibility criterion cannot be met within these simplification boundaries, raise a focused versioning decision rather than compromising them or implementing a second runtime. There are no active older features to migrate or finish. Leave completed historical logs untouched. The version choice is a compatibility acceptance criterion, not a requirement to preserve a minor number at all costs.

#### 6.2 Implement one shared behavioral design in the existing architecture

Use the released source as the starting point, not a replacement state machine. The main touchpoints are the common/configuration/task-log and wrapper schemas; `workflow_protocol.py` replay, configuration, role context, approval/authorization, review and next-action logic; `workflow_artifacts.py` validation; `validate_orchestrator_artifacts.py` recording/workspace checks; `read_spec_body.py` task reading; and checkpoint/recovery reference handling where affected. In particular:

- Existing approval and authorization references are typed, and both artifact progression and coding start depend on them. Revise those assumptions together with the new delegated basis, not by skipping validation.
- The current reducer ties role return recording to current status and logical invocation. Shared re-entry/resumption must preserve the ability to record the actual expected return, identify its plan and reject genuinely incompatible late output without losing applicable work.
- Historical task/phase completion is checked using published Git artifacts. Reconcile completed marks using the real latest producer progress at revision time, and evaluate historical task/phase references against their own applicable plan rather than a newer renumbered inventory.
- Review sufficiency, findings/dispositions, active review scope and pending continuation must agree with the revised accepted source. Reuse valid prior evidence when appropriate; perform actual renewed review at the appropriate Assurance and impact scope. Avoid stale assurance-gap/catch-up routing that skips the necessary new review or returns to the wrong stage.
- Preserve real start/return attribution and artifact checkpoint ownership. The checkpoint validators recognize existing producer invocation events and historical log prefixes. A new route must be consistent with actual Git delivery and native invocation identity, not require counterfeit checkpoints or duplicate role outputs.

Keep shared runtime and schema copies byte-identical in both v2 skills, enforced by the existing parity tests. Keep substantive native contracts, recorders and launchers in their respective integrations. The Codex host's shared handoff recorder and Claude's transcript-based `claude_log.py` must understand the revised actual events/returns, including coordination and resume. Preserve authentic guest outputs in both native delegation directions. No universal cross-provider runtime, new helper subsystem, dispatch ledger, mandatory wrapper files or unnecessary transport redesign.

Maintain this repository by direct development and independent review, not by invoking Orchestrator Flow on its own repository. Do not modify the deferred Copilot/Cursor integrations. Retain the canonical VERSION and real relative resource symlinks, existing installation model, role separation, actual Git delivery, user final merge and applicable recovery safeguards. Update VERSION only as part of the authorized release implementation.

### 7. Documentation, verification and acceptance

#### 7.1 Documentation

Align both native entry/Orchestrator/Planner/Architect/Coder/Reviewer and relevant shared guidance, protocol/recovery/phase references, schemas and examples with the effective Autonomy and adaptive lifecycle. Update README's user-facing configuration, default, overrides, gate behavior, re-entry and recovery guidance. Explain completed task preservation and the readable supersession representation in the task-writing contract. Do not add authoring bureaucracy, separate approval instructions for every combination, a new mandatory report or a separate task-log summary. Keep the accepted proposal, cross-release roadmap and continuity handoff consistent when implementing and releasing; avoid duplicating their content. Keep repository-maintenance guidance and user-specific private account details out of consumer workflow policy.

#### 7.2 Verification

Use focused deterministic tests of actual runtime semantics and authentic role-return shapes, existing regression and parity/resource tests, independent implementation reviews, and proportionate native exercises. No requirement to prove superior agent reasoning or token savings statistically. Test the engineering outcomes and meaningful authority/resume boundaries, not literal instruction wording.

| Area | Representative acceptance evidence |
| --- | --- |
| Configuration and approval | New-feature default, explicit modes and repository/feature override semantics; changes both directions during execution; actual user gates versus delegated advancement; verify complete removal required by §1.3 throughout both native integrations and current documentation; no fabricated approval; reserved decision/explicit denial preserved. |
| Initial lifecycle | Guided retains five routine gates; Delegated independent Architect before the consolidated coding decision; Proactive genuine Architect and Reviewer with final user acceptance only as its routine gate. No dependent dispatch from missing/invalid spec or insufficient review. |
| Shared re-entry | Real user request and Coder report through the same event with truthful requestor; affected specification correction during work, user implementation-only correction after Reviewer acceptance, user-requested renewed assessment, clarification staying in current assignment; no invented finding or completion. Terminal feature not reopened. |
| Post-coding correction | Guided user choice before Planner, including legitimate alternative to re-entry; affected document gates; Delegated new coding grant after Architect; Proactive in-scope resumption; out-of-scope correction or reserved choice blocked pending actual authority; planning-only authorization does not extend to coding. |
| Task/evidence continuity | Insert/reorder/renumber unfinished work; preserve actual completed definitions and latest checkpoint marks; noncontiguous completed tasks with checkbox-free supersession and multiple replacements; no reuse of preserved IDs; correct current completion inventory, dependencies and version-local partial-work references; preserve actual prior evidence and task dispositions without transferring authority to reused IDs. Include an applicable phased-plan case. |
| Repair loops | Guided real cycle/stall gates; productive beyond-guideline repair continues under Delegated/Proactive; repeated failed repairs prompt proportionate reassessment; actual denial/limit and must-fix authority preserved; nits nonblocking and Assurance intact. Do not test subjective judgment with a superficial string-matching benchmark. |
| Interruption and resume | Stop/reconstruct at meaningful new transition boundaries, including before Planner correction, before renewed coding authorization, after authorization but before resumed dispatch; preserve cumulative Coder baseline, actual assignment identity and current plan. Reconcile delivery, pending native returns and writer liveness before conflicting work. |
| Compatibility | Assess the compatibility criterion in §6.1 with representative released v2.3.0 logs and existing regression fixtures where practical. Verify generic tolerance of unfamiliar fields at log and nested historical-event/payload levels, unchanged historical records, and continued rejection of invalid recognized values, missing required data and unsupported events/versions. Preserve actual approvals, overrides, checkpoints and applicable phase/evidence references without broadening authority. Do not require migration or old-feature Autonomy adoption tests, or introduce named field exceptions to make compatibility tests pass. Report any remaining incompatibility honestly. |
| Native behavior | Actual Codex and Claude Code workflow execution exercising the new gate and correction routes, with genuine independent role returns and real checkpoints. Demonstrate stopping and continuing an adaptive correction across hosts with the same log/feature, without manual state repair or fabricated returns. Use targeted exercises rather than a full Cartesian product of modes, providers, phases and Assurance. |

Select the most economical meaningful native scenarios and reuse existing disposable consumer test kits and cross-host continuation evidence mechanisms where practical. Observe actual user-prompt behavior and true role independence; deterministic tests alone cannot establish that native agents follow the behavioral contract. Clearly distinguish observed native outcomes, deterministic assertions, accepted limitations and unverified combinations. Do not demand exhaustive repeat runs merely to eliminate a hypothetical recoverable edge case.

Run the applicable full repository development suite, parity and linked-resource checks, and whitespace/JSON validation on the actual implementation candidate. Independently review the implementation against this proposal and the real code, schemas, native contracts and test evidence; focus reconciliation on consequential defects and affected interactions. Preserve the v2.3.0 outcome-oriented review philosophy. Establish compatibility before finalizing the version and release; do not claim the proposal itself proves safe replay.

### 8. Non-goals

- General external-change reconciliation (#13), already-performed external code/spec changes or relaxing the shipped exact external-commit acknowledgment (#3).
- A comprehensive safeguard audit (#16), task-log readability redesign (#1), deferred reconsideration replay fix (#12) as a standalone workstream, Orchestrator-owned helper capability (#4), additional providers (#14), legacy native integration modernization (#15), or context-retention research (#17).
- A fourth user-facing configuration setting, granular gate-permutation controls, legacy-mode UI, fabricated machine approvals, a parallel authority ledger or generalized retry/transaction/scheduling framework.
- A permanent task identity database, UUID migration, rewriting completed task definitions or historical logs, semantic Markdown parser, or redundant task-progress records.
- Reopening accepted features, automating the user's final merge, changing the approved independence or Assurance model, or treating higher Autonomy as permission for reserved decisions, unapproved experiments or evidence manipulation.
- Modifying downstream projects or active Music Analyzer specifications, running Orchestrator Flow on its own repository, or starting implementation/validation merely because this planning proposal exists.

## Questions

The user-facing decisions form a sufficient planning baseline. No further policy choices are required before reviewing the proposal. The proportional repair behavior in §5 is the proposed refinement of the user's agreed Guided versus delegated treatment of repair limits; the exact event names and internal reference encoding are implementation design choices, not additional configuration knobs.

The technical design must establish a credible compatible interpretation and validate it during authorized development. Raise only genuine contradictions or material trade-offs that cannot be resolved within the accepted behavior, particularly if preserving v2.3.0 usability would require disproportionate machinery. A necessary major-version change requires an explicit decision. Do not silently substitute weaker authority or review rules, or treat proposal creation as implementation, testing, merge or release authorization.

## References

- [Planning continuity handoff](../handoffs/orchestrator-flow-planning.md) — released baseline, motivation, native behavior and engineering/validation constraints.
- [Future improvements roadmap](../future-improvements/roadmap.md) — selected #2/#7/#8/#9, cross-cutting #16, deferred #13 and version criterion.
- [v2.3.0 proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md) and [candidate validation](../v2.3.0/candidate-validation.md) — substantive review/decision ownership and released cross-host continuation evidence.
- [v2.2.0 shared heterogeneous delegation contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) — established provider, invocation and recording boundaries.
- [Repository guidance](../../AGENTS.md), [README](../../README.md), [proposal template](../../templates/proposal-template.md) — maintenance, installation and document conventions.
- Codex skill [protocol](../../.codex/skills/orchestrator-flow/references/workflow-protocol.md), [Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md), [Planner](../../.codex/skills/orchestrator-flow/references/planner.md), [Coder](../../.codex/skills/orchestrator-flow/references/coder.md), [recovery](../../.codex/skills/orchestrator-flow/references/workflow-recovery.md), [schemas and role references](../../.codex/skills/orchestrator-flow/references/) and [shared runtime](../../.codex/skills/orchestrator-flow/scripts/) — current lifecycle and implementation touchpoints.
- Claude Code [native skill and references](../../.claude/skills/orchestrator-flow/), [native agents](../../.claude/agents/orchestrator-flow/) and [transcript recorder](../../.claude/skills/orchestrator-flow/scripts/claude_log.py) — host-specific execution and shared runtime parity.
- [Development and native validation guidance](../../tests/README.md), [runtime parity tests](../../tests/test_runtime_parity.py) and [live kits](../../tests/live/README.md) — focused regression and cross-host verification.

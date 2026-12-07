# Orchestrator Flow — Planning Continuity Handoff

**Updated December 7, 2026 · Released baseline v2.3.0.** This is the durable, release-independent re-entry map. The [future-improvements roadmap](../future-improvements/roadmap.md) owns the cross-release backlog and selected next direction. Read release-specific proposals and evidence for details.

## 0. New-thread re-entry and working agreements

1. **Read this complete handoff and the [future-improvements roadmap](../future-improvements/roadmap.md).** Use `main` for the released baseline or an explicitly authorized development branch for current release work; honor a newer branch explicitly identified by the user and verify live GitHub refs rather than trusting an old SHA. Read both from the relevant branch. Expand long files in bounded ranges when needed. For questions about v2.2.0, consult the [shared delegation contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) and relevant implementation/validation/review records in §5 on demand.
2. **Released baseline:** [v2.3.0 — Specification Readiness and Assurance Fidelity](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.3.0) is on `main`. It ships #5/#6/#10 while preserving the existing gates and runtime semantics. The 231-test Windows regression suite, independent reviews and live continuation through final acceptance support the release. See [validation and limitations](#v230-release-validation) and the [approved proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md).
3. **Previous native integration milestone:** v2.2.0 was squash-merged and tagged on December 1, 2026 at `4b3b8991dcd43a10e6a70875c464bb5459afc7f7`. It added bidirectional native lead and helper delegation. Both directions passed native Windows validation and independent review. Subsequent macOS runs exercised real features and active-check cancellation without integration-code changes. The Windows suite passed 230/230, and each macOS run passed 229 tests with one expected PowerShell-only skip. See §3 and the [Claude-hosted](../v2.2.0/claude-hosted-validation.md#macos-validation) and [Codex-hosted](../v2.2.0/codex-hosted-validation.md#macos-validation) validation records.
4. **Selected subsequent direction:** Autonomy and Adaptive Workflow Continuation — **#2 user-requested stage re-entry, #7 Autonomy, #8 unfinished-task reordering, #9 Coder-discovered specification correction**. Apply #16 simplification as a cross-cutting principle, not a separate audit. The user typically requests changes through Orchestrator; direct external changes (#13) are rare, so defer #13. Choose **v2.4.0** if the new runtime can read, use and safely resume existing v2.3.0 task logs with genuine history/authority; otherwise **v3.0.0** may be justified. Design/implementation still require separate authorization. #3/#11 are shipped; v2.3.0 ships #5/#6/#10; #12 remains deferred, #17 remains solution-neutral research. Consult the [roadmap §0](../future-improvements/roadmap.md#0-current-priorities-and-status) for the agreed scope, dependencies and version criterion.
5. **Working method:** Maintain this repository with direct Codex/Claude coding and independent reviews, **never by invoking Orchestrator Flow on itself**. The GitHub repository is the source of truth. Work autonomously within accepted scope. Obtain explicit authorization for new implementation scope, branch publication, merge/release or downstream-project work; do not treat completed v2.2.0 authority as a standing grant.
6. **Document roles and historical integrity:** This handoff contains re-entry, released baseline and concise rationale; the roadmap owns future requirements and priorities; release folders contain the accepted proposals, PoC findings, validation and critical reviews. Integrate changes into the relevant existing sections instead of appending dated blobs; link to authoritative detail rather than reproducing entire reviews. Do not rewrite historical task logs or mischaracterize older failed tests as current defects.
7. **Governing principle:** Optimize meaningful, correctly implemented and independently verified work per unit of **user attention**. Preserve explicit user authority, substantive independent Architect/Reviewer scrutiny, actual Git delivery and resumable history. Prefer intelligent recovery on rare exceptional paths over preventive machinery imposed on every successful execution. The two legitimate purposes of the event log are **reliable resumption and useful human audit**.
8. **Privacy:** Never put user-specific subscriptions, account prices/tiers, usage balances, renewal timing, credentials or personally identifying account details into committed proposal/continuity documents. Workflow support and testing should remain subscription-agnostic.

**Retain the distinct future autonomy decisions:** The [roadmap #7](../future-improvements/roadmap.md#7-autonomy-delegated-judgment-user-gates-and-engineering-recovery) and [#9](../future-improvements/roadmap.md#9-coder-discovered-specification-defects-correction-and-resumption) define the three modes. Guided seeks user direction before Coder-initiated Planner escalation; Delegated automatically replans/reviews but needs renewed coding authorization; Proactive can resume within accepted scope. Existing active features retain actual authority. #2 addresses user requests routed through the workflow and #8 preserves completed work while allowing unfinished-task changes. These directions are selected for a subsequent release.

## 1. Principles and motivation

### Why v2 was created

The motivating example was the user's FEC bot: a private repository, running from the user's laptop, serving roughly a dozen active users on one private Discord server. An API-provider migration worked very well, but the workflow spent approximately two and a half usage allocations hardening it. Repeated Architect and Reviewer passes kept reopening the whole specification or implementation and discovering increasingly minor improvements.

That outcome was too expensive for the project's consequences. Small, recoverable bugs would have been acceptable. The purpose of v2 was to match the cost of planning, implementation, and assurance to the work, while preserving deliberate engineering and useful recovery.

The governing instruction is **“perfection is the enemy of good.”** It applies to this workflow and its maintenance just as much as to the projects it produces. **November 21 refinement:** the event log exists for resumption and human audit, while the *actual work* deserves substantive verification. Workflow bookkeeping should be the minimum needed for those two objectives, never an end in itself.

- Optimize the ordinary successful path. Resumption is important but exceptional; extra bounded reconstruction during recovery can be preferable to permanent bookkeeping on every successful operation.
- Preserve enough information for the next agent and a future resume. A perfect process audit is not a deliverable.
- **Historical assumption:** the user may be available for unusual decisions but may also be **absent for hours** while agents wait. Do not rely on immediate user attention for routine work or build a transaction framework, watchdog, permission ledger, migration system or elaborate recovery protocol to eliminate every hypothetical question. Favor autonomous diagnosis/repair; stop for genuine decisions or unsafe state.
- Classify findings by actual project consequences and agreed assurance. Technical complexity alone does not make a private project mission-critical.
- Maximum preserves meaningful rigorous review. It does not justify useless diagrams, duplicate reports, polishing loops for nits, or administrative ceremony.
- Simpler process does not mean vague planning. The user has seen weaker Coders produce incoherent work when too much design is left implicit. Concrete requirements, design, task targets, dependencies, and test expectations remain valuable.

The user prioritizes Codex and Claude Code. GitHub Copilot and Cursor should eventually remain usable and behaviorally consistent, but their native updates need their own proposal ([roadmap #15](../future-improvements/roadmap.md#15-update-legacy-native-integrations)).

### Stronger frontier models and scarce user attention

This is the user's **overriding optimization goal**, not a separate subsystem or an assertion that all proposed autonomy changes have shipped.

#### Models and initial workflow assumptions have changed

Orchestrator Flow was first designed roughly a year before this conversation, using much older models. At that time, relatively unreliable planning, uncertain recovery, missed implementation details and weak judgment made many explicit approval steps, rigid transitions and mechanical safety checks seem worthwhile. **The user now has substantially greater trust in current frontier-model results than even six months ago**, let alone at the workflow's inception. This is a user observation and change in working assumptions, **not a claim that any model is infallible**.

Modern agents can better plan from rich proposals, reason through consequential choices, investigate ambiguous evidence, fix routine bugs, seek independent review and reconstruct the current state from a readable, meaningful history. **An old control designed to compensate for weak models can now actively prevent stronger models from using their capabilities.** When considering each legacy event, validation or user gate, ask: *Would we design this constraint today, for the user's actual projects and current model capabilities?* Do not preserve it solely because it existed in older versions.

This does **not** invalidate the user's emphasis on substantive reviews. They may assign **Coder a weaker model than Planner or Architect**, so excellent task specification, complete design contracts and independent review of **actual implementation against the actual specification** remain vital. Never infer that code is correct just because the plan is detailed or the Coder claims compliance. Model improvements support **more autonomy in how rigorous review gets done**, not abandonment of quality, evidence or scientific validity.

#### The priority is meaningful work per unit of user attention

**The central objective is to keep the user from becoming the throughput bottleneck** and enable substantially more useful work to be accomplished autonomously. The user often does not watch the Orchestrator continuously; a routine clarification or five-minute engineering fix may leave a feature idle for hours. A bit more agent execution time spent investigating, comparing options, repairing, testing or consulting another agent is usually a better tradeoff than requiring the user's immediate involvement. **Optimize for meaningful, correctly implemented and independently verified work per unit of user attention**, not minimum model runtime or maximum procedural controls.

User involvement should be **exceptional and high-value**. Ideally the user supplies a sufficiently bounded objective, works on something else, then returns to substantial completed and independently reviewed work, a clear record of what happened and only genuinely necessary decisions. An agent encountering uncertainty does **not automatically require the user to resolve it**. First investigate, obtain relevant evidence, use an appropriate helper or lead role, compare alternatives, make a justified decision **within the delegated objective and limits**, verify it, and continue.

Escalate when the user's own judgment or new authority is truly needed: substantive goals or scope outside the proposal, closely contested alternatives under **Delegated** rather than **Proactive**, explicitly reserved scientific/method-selection decisions, new external/private access, higher budgets or human effort, consequential irreversible actions, or state too uncertain to resume safely. Routine debugging, safe in-scope recovery and ordinary design choices should not become approval ceremonies. An explicit prohibition or scientific integrity constraint cannot be ignored under the banner of autonomy.

This reinforces the selected **Guided / Delegated (default for new features) / Proactive** direction: Guided for deliberate participation, Delegated for an independently Architect-reviewed consolidated specification/coding gate and final acceptance, Proactive for end-to-end in-scope execution with **final acceptance as its only routine user gate**. Keep actual reserved decisions and Assurance independent. The details, correction gates and truthfulness of delegated authority belong to the [next-release roadmap](../future-improvements/roadmap.md#selected-subsequent-direction-autonomy-and-adaptive-workflow-continuation-v240-or-v300), not the current runtime.

#### Verify the work; minimize workflow ceremony

The event log has **exactly two legitimate underlying purposes**: **reliable resumption after interruption/context loss** and **useful human-readable audit**. It must retain enough genuine information to know what happened, what was completed, actual approvals and constraints, unresolved issues, active ownership and next action. Original role output matters because it serves those purposes; it is not a separate justification for infinite bookkeeping.

**Rigorous verification applies to the actual work**—concrete requirements, implementation, meaningful tests, independent Architect/Reviewer scrutiny and trustworthy evidence. Workflow mechanics need only as much rigor as materially serves reliable resumption, actual authority and human audit. The accepted v2.3.0 contracts explicitly apply outcome-oriented proportionality at every Assurance level: harmless process/reporting deviations are nonblocking, while validation refusals, consequential evidence/authority gaps and unsafe state still require resolution. Correct necessary reporting defects within the existing assignment; keep authentic returns intact rather than polishing or reconstructing them. Prefer carrying satisfactory work forward. Meticulous scrutiny of these reusable instructions during maintenance serves many future projects; it must not turn into procedural perfectionism inside those projects.

Evaluate a proposed control by its concrete risk, actual consequence, likelihood and recoverability, not merely by whether a failure can be constructed. Can the agent investigate and recover independently? Does prevention justify its implementation/maintenance cost, routine execution overhead, context use and potential interruptions of otherwise valid work? Ordinary successful runs can vastly outnumber rare exceptions, and the preventive mechanism itself can cause false stops. **A technically valid failure scenario is not necessarily an actionable finding.** Prefer a bounded recovery cost when the rare failure is recoverable; preserve narrow controls that protect consequential authority, independent review, evidence integrity or genuinely unsafe state.

The v2.2.0 reviews demonstrated this tradeoff: the initial Codex-hosted launcher lost unnecessary file/command predeclarations and platform-specific containment. A rare final-answer/stream-closure failure remains recoverable from native context and Git and was documented rather than hardened. By contrast, a stale helper assignment after an accepted override, dropped native warnings and a mismatched guest review passing the gate warranted small, targeted corrections. The released recorder alignment replaced the existing recording step rather than creating a new approval or provenance system. The earlier v2.1.3 external-commit patch solved a real blocker, but its remaining routine commit-authorization restrictions are now candidates for simplification in [roadmap #13](../future-improvements/roadmap.md#13-general-external-change-reconciliation-and-workflow-continuation), not reasons to add more exceptions.

**Prefer behavioral consistency between native integrations where reasonably practical.** A host change should not needlessly change the fundamental workflow. Internal implementations need not be identical; retain native tools and provider constraints, and avoid disproportionate machinery for symmetry. Initial independent reviews should seek consequential defects not already supplied by the implementer or an earlier reviewer. Reconcile independent findings against the actual code/specification and existing evidence; follow-up reviews should concentrate on corrections and their affected interactions rather than restart a full hardening exercise. Do not convert these principles into another subsystem, durable checklist or approval gate. The targeted future simplification of existing safeguards is now tracked separately in [roadmap #16](../future-improvements/roadmap.md#16-simplification-of-existing-workflow-safeguards); the specific external-history problem remains #13.

## 2. Released workflow baseline and native integration boundaries

This describes the established v2.2.0 mechanics and the v2.3.0 instruction refinements. The five existing routine user gates and runtime/schema semantics remain intact in v2.3.0. Later Autonomy, user-directed re-entry, task reordering and Coder-discovered specification correction are selected directions, not yet implemented. Historical logs, actual evidence and existing authority are not retroactively relabeled. See the [v2.3.0 proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md) for exact approved scope.

### v2 roles, state and approval contracts

This carries forward the v2.0/v2.1 role and state contracts, including v2.2.0 provider selection and recording behavior. v2.3.0 refines substantive role/assurance instructions without changing these mechanics; the native runtime contracts and schemas remain authoritative.

#### Roles, ownership, and user gates

The pipeline remains **Planner → Architect → Coder → Reviewer**, coordinated by Orchestrator. Lower assurance does not bypass a lead role or a required document. Direct standalone role use remains supported with its own supplied context; it must not invent orchestrated approvals.

| Role | Responsibility |
| --- | --- |
| Orchestrator | User interaction; configuration; branch initialization; approvals and decisions; `task_log.json`; current `known-issues.md`; log checkpoints; recovery coordination. |
| Planner | Requirements, design, tasks, optional research, their artifact checkpoints, and incremental/consolidated specification handoffs. |
| Architect | Read-only specification review at the applicable assurance. |
| Coder | Intentional implementation, test, documentation, and task-checkbox edits; artifact checkpoints; cumulative implementation handoff. |
| Reviewer | Read-only implementation review at the applicable assurance. |
| Helpers | Bounded exploration/research and execution of specified checks; concise evidence returned to their owning lead. They do not intentionally edit project files or publish checkpoints. |

Orchestrator preserves its context by using structured outputs, metadata, file names/statuses, and concise mechanical diagnostics. It does not inspect specification/research bodies, product source, tests, or patches. Delegate content questions. Since v2.1.0, open questions in the input are evidence for Orchestrator's difficulty assessment, not questions for it to ask: Orchestrator never asks the user product or requirements questions itself, and Planner returns them for routing. These are consumer runtime boundaries, not restrictions on an agent maintaining this workflow repository.

Requirements must be approved before dependent design, design before dependent tasks, and tasks before Architect review. Material upstream changes require the affected approvals in that order. Unaffected documents do not need artificial revisions or repeated approvals. Architect acceptance is separate from the user's initial coding authorization; Reviewer acceptance is separate from final feature acceptance.

Questions from delegated roles pass through Orchestrator. Use real native role delegation; do not quietly simulate the roles in the Orchestrator's own context. A platform limitation needs an explicit design/user decision, not an invisible loss of separation.

#### Capability and assurance are different settings

**Capability** selects model and reasoning/effort for each of Planner, Architect, Coder, Reviewer, and helpers. The shared schema accepts an optional `exploration_helpers` assignment for exploration and research; otherwise `helpers` covers both exploration and check execution. Released v2.2.0 supports these categories and provider selection in both hosts. Different role assignments are intentional: a stronger reviewer than producer is valid. **Assurance** selects the feature's process/review standard and is shared across the lead roles, apart from the explicitly defined intermediate phase reviews.

**Released v2.2.0 provider selection:** `capability.platform` identifies the active Orchestrator host. Each accepted role/helper assignment can specify an optional `provider`, independent of model and effort. Omission defaults to the Orchestrator host even when a helper's owning lead is a guest on the other provider. Native same-provider execution and whole-workflow continuation remain supported; see the [shared contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) and §3. The earlier v2.1.3 single-host assignment limitation is superseded for Codex and Claude Code.

Consumer-root `.orchestrator-flow.json` contains `assurance_level` and `capability_defaults`, with maps for configured platforms. It does not belong in `AGENTS.md`, because those project instructions may also be used without Orchestrator Flow.

At first setup, the user and Orchestrator establish repository defaults. For each new feature, Orchestrator recommends a complete configuration and the user accepts or overrides it. The effective feature settings are recorded in `task_log.json`; later repository-default edits do not silently change an existing feature. Accepting a feature recommendation does not silently rewrite repository defaults.

Current task-log configuration fields include `workflow_version`, `assurance_level`, `capability`, and `review_disposition_policy`. Capability records the platform, resolved role assignments, and acknowledged limitations. The current schema already recognizes `codex`, `claude-code`, `github-copilot`, and `cursor`; each role/helper assignment uses `model` and `reasoning_effort` and may include `provider` under v2.2.0. Native inheritance and unavailable effort controls must be represented honestly using the contract's supported conventions, with user acceptance where required.

Accepted capability changes apply **prospectively** at a coherent boundary. Preserve approved work, logical assignment, cumulative reporting baseline, context where usable, and repair allowances. A model/effort change does not invalidate useful completed or in-flight work. A helper-only change affects subsequent helpers without requiring the lead to restart. The guest helper relay resolves the current assignment on dispatch; communicate accepted changes to continuing native leads at coherent boundaries, arranging a yield if needed before a specific next helper. If the continuing lead cannot access the new route, the Orchestrator coordinates the accepted helper and returns its evidence.

Do not restore the rejected dispatch-provenance design: no `role-dispatch-started`, execution-segment lineage, per-dispatch configuration matching, helper capability ledger, or retrospective proof of which model produced every portion of an artifact. Use real native controls and verify supported settings when selecting/using them; prompt text claiming a model is not a native model selection. Unavailable requested settings require user direction, not automatic substitution.

The user prefers cheaper suitable helpers, such as Luna in Codex, rather than routinely using Sol for them. This is a cost preference, not a fixed cross-platform model mapping. Some live tests intentionally used different assignments to verify that accepted choices stuck. Do not copy their test settings as universal runtime defaults.

#### Assurance, findings, and when to stop

Initial Architect and Reviewer coverage includes the entire relevant specification/implementation at **every** assurance. Assurance changes depth, classification, evidence expectations, and follow-up scope; it does not permit conveniently omitting a file or document.

| Behavior | Basic | Standard | Maximum |
| --- | --- | --- | --- |
| Scrutiny | Intended behavior, meaningful preservation, and obvious consequential failures; recoverable limitations can be acceptable. | Thorough, risk-proportionate independent challenge of integrated assumptions, end-to-end behavior and consequential failure paths. | Comprehensive adversarial review and active revalidation of decision-critical evidence. |
| Follow-up review | Normally focused on the repair; expand when consequences/evidence warrant. | Focused, affected, or full according to repair impact. | Comprehensive on each required pass. |
| Should-fix findings | Weigh benefit, likelihood, impact, and the entire cost of another repair/review cycle. | Normally fix; defer with concrete grounds, such as disproportionate rework or risk. | Preserve rigorous repair and justified-deferral standards. |
| Nits | Normally defer and record concise known issues. | Nonblocking; do not create polishing cycles. | Still nonblocking; address straightforward nits alongside necessary repairs only. |
| Ordinary repair allowance | One completed repair/re-review cycle before further direction. | Two completed cycles before further direction. | Existing rigorous loop and stall safeguards. |

**Completed nit-only reviews accept at every assurance, including Maximum.** The factual issue may receive a different severity at different assurance levels; what remains a nit at Maximum is still nonblocking. An explicit user request to repair or reconsider one remains binding through the ordinary decision/repair path. Nits never excuse missing required work or failed required checks.

Must-fix exceptions require actual user disposition. Do not silently weaken a requirement. Preserve findings, authority, and rationale without reopening a settled decision absent new evidence or its agreed revisit condition. Initial reviews, checkpoints, and small reporting corrections are not repair cycles.

The built-in `review_disposition_policy` is `spec_user_code_auto`: user disposition before Planner repairs, ordinary in-scope Coder repairs allowed. Alternatives are `all_user` and `within_scope_auto`. This policy is an explicit feature field, not a repository-default field. All policies preserve material document approvals, user product decisions, operational authority, loop limits, and explicit final acceptance.

An assurance increase may require additional review work before the affected gate, including when a lower-assurance initial review was already running. Capability changes alone do not create that gap. Reuse sufficient applicable evidence: unchanged Maximum work remains applicable after Maximum → Standard → Maximum. Do not infer insufficiency solely from the last override or add a new full review merely because the agent context changed.

#### Deliberate planning and Red/Green remain mandatory

The user explicitly rejected combining implementation and tests into loosely defined work to save planning cost. Preserve separate Red and Green stages at every assurance. Scale the depth of tests and review instead: Basic can cover intended use and obvious edge cases without exhaustively defending every remote possibility.

Requirements define observable behavior, relevant edge cases and acceptance; design resolves consequential technical and evidence decisions; numbered tasks own execution, dependencies, documentation and completion evidence, citing shared design contracts and manual procedures instead of duplicating them. Planner assesses readiness for the assigned Coder; Architect independently challenges missing consequential decisions; Coder retains equivalent private implementation choices. See v2.3.0's shared definition in `assurance.md`. The next release's automatic correction/resumption mechanisms remain future design.

Preserve the current task categories and their boundaries: behavior-free Scaffolding where needed; test-only Red; minimum production Green with source/API documentation; production-only Refactor; optional EdgeCase pairs for hardening existing behavior; concrete Documentation; explicit Test-Maintenance; repair-free final Verification. Planner owns test-maintenance strategy, including justified no-change results. Under v2.3.0, maintenance is ordinarily late but must precede formal or costly evidence collection where validity depends on it; final Verification remains last. Preserve whole-feature integration, maintenance responsibility and final Verification in phased work.

Size Red/Green pairs around coherent behavioral changes, not one pair per assertion and not one enormous pair for the whole feature. Planner uses Markdown headings for natural groups that become Coder checkpoint boundaries. A group is not an extra state, approval, phase review, or mandatory return to Orchestrator.

Coder delegates execution of applicable tests, lint/type checks, builds, and planned manual checks to helpers. It retains intentional edits, interpretation, and repairs. Exploration helpers answer bounded source questions; reuse suitable helper contexts across related work instead of spawning one per task. Keep tested work stable and return concise commands, actual outcomes, useful counts, and exact relevant failures rather than filling Coder's context with successful tool output. Basic/Standard can reuse fresh applicable results after checking relevant changes; reporting corrections and checkbox updates alone do not require retesting. Maximum preserves its comprehensive fresh-check obligations.

Diagrams are useful only when they clarify something. They are not mandatory even at Maximum.

#### Documents, versions, and handoffs

Consumer feature artifacts normally live together under `.docs/specs/{feature}/`. The user's intended use places the completed proposal/bug-report input beside its task log and specifications. Repository-maintenance documents such as proposals and this handoff belong in repository-level `.docs/` folders, not artificial consumer spec folders.

- `requirements.md`, `design.md`, and `tasks.md` are required. Each has its own integer `Content version: N` from the first draft and a final top-level `## Revision History` with useful changes and rationale.
- Do not put workflow state, approval metadata, branch names, or Git hashes into those specification documents. The task log and Git already own that information.
- **Checking off tasks does not increment the tasks content version or add revision history.** Coder changes actual completion marks only, preserving task wording, Planner provenance, and the existing approval basis. Planner owns substantive task changes.
- Routine readers exclude the final Revision History before loading content. Read all required current bodies, and recover truncated chunks without skipping content. Do not create a separate read-audit artifact.
- `research.md` is optional when useful, organized into purpose/scope, investigations/findings, open questions, and sources/references. It is a current-state research document, not a scratch dump. It has no content version, Revision History, or independent approval gate; substantive changes are reported through Planner and the log.
- `known-issues.md` captures current deferred findings/accepted limitations with enough rationale and scope to be useful. It is not a second append-only history or a requirement to fix every recorded item.

Planner returns incremental complete structured outputs at approval boundaries. Its **final tasks draft already includes the consolidated Planner handoff**: current final state, requirements/design/tasks context, material decisions and reasons, constraints, and dispositions. After unchanged tasks approval, Orchestrator can send that same return plus approval context to Architect. Do not call Planner again merely to obtain a duplicate consolidation. The handoff describes the final agreed behavior, not the conversation's back-and-forth.

Coder normally returns one cumulative completion/repair wrapper for its assignment, covering work before and after interruptions against the original baseline. Ordinary artifact checkpoints need no interim completion wrapper or Orchestrator acknowledgement. Genuine progress/blocker coordination is distinct from claiming completion.

Record actual complete native JSON, not a pointer/status object or a rewritten summary. Give each fact one place rather than duplicating inventories and test results across fields. Minor report-only omissions are corrected in the same assignment without a formal failure, new repair cycle, empty checkpoint, or automatic retest. Genuine execution failure or repeatedly unusable output still uses bounded recovery.

Normal operation creates **no temporary wrapper files or snapshots**. A concrete tool/recovery need can justify a temporary file, removed after safe recording/recovery; it must not become committed spec-folder debris. Each platform's recorder accepts the actual return once, derives metadata, and validates and reads back internally. Native Codex returns use the shared validator's `record-handoff` command; native Claude Code returns use `claude_log.py record-return` from the subagent transcript. For heterogeneous returns, the Codex host uses `codex-hosted/guest.py record` with the complete authentic Claude handoff event, and the Claude host uses `claude_log.py record-return --guest-output` from the actual Codex launcher output. Both pass the original wrapper unchanged to shared recording and distinguish capture, validation and checkpoint delivery. See §3 for the mismatch rule. The Codex recorder fixed a demonstrated Windows Unicode corruption problem without making the agent prove every transport step. Preserve explicit UTF-8 handling when adapting this behavior.

#### Git ownership, checkpoints, and final acceptance

The user supplies a feature name, which may contain a version or just a description. An explicit branch selection wins; otherwise use the feature name, usually matching the spec directory. Never add a `claude/`, `codex/` or other prefix, or an invented product version. Validate the name and obtain direction for a conflict. Record the integration branch, remote, and baseline.

Use the existing local checkout. A request for a separate/fresh chat does not authorize a worktree. No agent force-pushes or performs the final merge.

| Completed update | Publisher and checkpoint boundary |
| --- | --- |
| Specification/research draft or substantive revision | Planner publishes its owned artifacts before the handoff/approval boundary. |
| Natural coding group, meaningful partial work, or completion | Coder publishes implementation, tests, docs, and actual task progress. A deliberately Red checkpoint is described honestly. |
| Authoritative task-log update, user approval/request/override, review return, disposition, or final acceptance | Orchestrator publishes the log and its related owned artifacts. Related records from one logical update may share a checkpoint. |

Each checkpoint is committed and pushed. Do not batch away distinct completed drafts or approval gates; do not commit after every file write or command. Serialize Git ownership and use coherent yields when Orchestrator needs to record an asynchronous decision during producer work. Preserve unrelated staged, unstaged, and untracked changes.

Artifact checkpoints and log checkpoints intentionally differ. A legitimate Planner/Coder commit may contain no `task_log.json`. Commit metadata identifies the feature, publisher, kind, and relevant assignment; log checkpoints identify the event range. Do not create routine checkpoint events, success receipts, or recursive commits to record successful pushes.

On a failed/uncertain push, preserve local work and actual attempt evidence and follow the existing bounded, user-directed recovery. Commit the recovery authorization before its one permitted push; successful remote ancestry proves delivery without another receipt. Other blockers pause only dependent work. Since v2.1.0, a checkpoint attempt journal counts only records on the run's own branch and remote whose commits are in the current checkpoint's ancestry, so an earlier run of the same feature can't block a rerun.

On resume, Orchestrator examines the log, native ownership/output, branch/baseline, and recent Git metadata plus changed-file names/statuses, paging further if necessary. It still does not read product/spec diffs. Coder can inspect its own checkpoints, diffs, code, tests, and task progress to reconstruct cumulative work and distinguish historical checks from newly executed checks. Do not infer old test success from a checkbox or duplicate an active writer. Released v2.2.0 retains v2.1.3's exact authorized external-commit reconciliation. The proposed simplification of routine external history and substantive continuation is [roadmap #13](../future-improvements/roadmap.md#13-general-external-change-reconciliation-and-workflow-continuation); it does not yet change the runtime or its current authorization requirements.

After Reviewer acceptance, obtain the user's explicit final feature acceptance, record/deliver completion, and generate one meaningful conventional squash-commit message describing the complete change against the integration baseline. A request for a commit message is not acceptance. **The user manually merges; neither Orchestrator nor any other agent does it.** Maintenance commits/branches/pushes in this source repository require separate user authorization.

#### Exceptional implementation phases

Phases were accepted only for unusually large features whose Coder context genuinely needs to be split. Task count or multiple checkpoint groups is not sufficient justification; no fixed threshold was agreed. Even the substantial FEC bot migration was thought unlikely to need them.

An approved phase has stable task membership and a cumulative phase return. Subsequent phases use fresh Coders; repair/recovery preserves useful context. Basic has no intermediate reviews; Standard uses Basic intermediate reviews; Maximum uses Standard. Final review always uses full feature settings.

Intermediate Reviewer capability retains the full Reviewer's resolved provider and model and uses the agreed effort mapping `max → high`, `xhigh → medium`, `high → low`; unsupported/unmapped settings require a decision. Standard and Maximum intermediate stages have one and two repair cycles respectively, separate from final-review allowances. The final Coder owns whole-feature integration, final Test-Maintenance/Verification, the consolidated whole-feature return, and all final-review repairs, including earlier-phase code.

Claude Code's per-call efforts can express this mapping; native phase execution remains untested on both platforms. Do not silently substitute a guessed equivalent, and do not make phase infrastructure part of every ordinary feature.

#### Versions and compatibility

Workflow semantic versioning is separate from integer template versions, per-document content versions, and a consumer product's version. Both reusable input templates currently have template version 2; completed proposals remove the template-version line and authoring guidance.

The initial v2.0.0 deliberately does not migrate pre-v2 or missing-version logs. Old completed features stay untouched; an unusual request to use an incompatible log stops for explicit user-directed handling. The discarded prerelease shapes from disposable tests also did not justify a migration framework.

**Future patch/minor readers must keep supported older logs valid and usable.** Existing v2 logs should remain readable and safely resumable by compatible minor releases without invented decisions. For the next release, the explicit criterion is whether v2.3.0 `task_log.json` remains readable, usable and resumable with actual authority and evidence intact. If so, choose v2.4.0; if the design requires a major incompatibility, choose v3.0.0 with an explicit active-feature disposition. Older readers need not understand new logs. The new-feature Delegated default must not silently change authority on existing logs.

v2.1.0 added Claude Code without breaking 2.0.0 logs; v2.1.1 added nested placement and authorized relocation; v2.1.2 added narrowly authorized external specification-input commits; v2.1.3 generalized exact authorized external-commit recognition. **Released v2.2.0** adds optional provider assignments and one compatible-major, audited `workflow-version-advanced` event before v2.2.0-only behavior. Startup/resume advances a supported earlier log while preserving its actual prior history and approvals. The existing O34 readiness conditions and O35 per-checkpoint historical version checks remain intentionally in force; see the [shared contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) and [Codex-hosted acceptance](../v2.2.0/review-codex-hosted-implementation-claude.md). At release the user confirmed no incomplete feature required recovery of intermediate, unreleased launcher outputs; no migration of those experimental formats is needed. v2.3.0 uses the same compatible-major advancement mechanism and preserves actual prior evidence. The selected next direction uses the compatibility criterion above; #12's reducer correction remains a separate replay-compatibility decision. A canonical VERSION bump reaches both integrations through their symlinks.

### Claude Code native integration — established in v2.1.0

The [v2.1.0 proposal](../v2.1.0/proposal-orchestrator-flow-v2.1.0.md) records the reasoning. These native Claude behaviors remain the baseline, extended by the heterogeneous route in §3. Earlier test limitations are historical where v2.2.0 supplies further evidence.

- **Installation:** two user-level links, `~/.claude/skills/orchestrator-flow` and `~/.claude/agents/orchestrator-flow`, as subfolders beside the user's other skills and agents. A venv inside the skill runs every workflow script; only the startup check uses `python3`.
- **Start:** the user types `/orchestrator-flow`, because the skill sets `disable-model-invocation`. A request in other words that Claude follows by hand asks once, before the run starts, then runs as if invoked.
- **Startup check:** every invocation, including a resume, checks:
  - the running Claude Code version, read from `$CLAUDE_CODE_EXECPATH`, against a minimum of 2.1.296
  - the venv
  - environment overrides that defeat per-call model or effort
- **Roles:** the main conversation is Orchestrator, on the session's own model. Planner, Architect, Coder and Reviewer are real `flow-*` subagents with Claude-native contracts. Each starts in the background, never as a fork, with the accepted model and effort passed on every call. Models are short names such as `opus`, `sonnet`, `haiku` or `fable`. Start prompts open with `Orchestrator-Feature` and `Orchestrator-Invocation` lines.
- **Capability:** separate from assurance, as in Codex. Orchestrator recommends settings per feature, with a reason for each, and the user accepts or overrides them. The starting repository defaults are:
  - Planner: opus/xhigh
  - Architect: opus/max
  - Coder: opus/high
  - Reviewer: opus/max
  - `exploration_helpers`: sonnet/medium
  - `helpers`: haiku/medium
- **Helpers:** `flow-explorer` and `flow-runner`, started by their lead. Explorers use `exploration_helpers` when it's set and `helpers` otherwise; runners use `helpers`. Under a background lead, helpers run asynchronously: the lead ends its turn while it waits, and the hand-back wakes it.
- **Recording:** the Claude-only `claude_log.py`:
  - records role returns straight from subagent transcripts (`record-return`), and runs before every message to a lead
  - validates Orchestrator's own entries (`append-entry`)
  - finds a lead's agent ID from its start-prompt lines (`find-agent`)

  Notice text is never copied into the log.
- **Continuation and resume:** leads are continued by agent ID with SendMessage, across approvals and repairs, while their model and effort still match. After an interruption, the user resumes the same session and runs `/orchestrator-flow` again. A lead whose helper was lost with the session is continued by message and reruns that work with a fresh helper.
- **Runtime:** Claude keeps its own copy of the shared runtime, byte-identical to Codex's and enforced by a parity test. Contracts and the Claude-only scripts stay platform-specific.
- **Permissions:**
  - Auto mode is recommended; acceptEdits with the README's allow rules is the alternative.
  - Whole-workflow headless operation was not supported by the original v2.1.0 native integration. v2.2.0 uses `claude -p --agent flow-<role>` for individual guests, and additionally demonstrated a real headless Claude Orchestrator with a user-decision test driver. The latter is specific native validation evidence, not a claim that arbitrary unattended headless usage is supported.
  - The workflow never changes the session's mode.
- **Versioning:** 2.1.0 is additive. 2.0.0 logs stay valid, an absent `exploration_helpers` keeps its 2.0.0 meaning, and Claude logs record `platform: "claude-code"`.
- **Rules tightened by the native tests:** the initial task log and repository defaults are created with the Write tool, never a shell redirect or heredoc. The two changes that apply to both platforms, no product or requirements questions from Orchestrator and run-scoped checkpoint journals, are in the v2 behavior above.
- **Not in scope:**
  - no Copilot or Cursor changes
  - no runtime shared by reference
  - no migration of pre-v2 Claude logs
  - the original v2.1.0 headless and Windows coverage gaps are historical; see §3 for precisely what v2.2.0 native tests established

### Native integration and maintenance boundaries

The first v2 implementation attempted to make other platforms load shared files from the Codex integration and gutted much of their substantive native guidance. The user rejected this. Those platform folders were restored, and v2.0.0 was intentionally completed for Codex only. v2.1.0 then added Claude Code with its own native contracts and runtime copy.

The implementation also built export/copy/materialization machinery and treated links as text pointers. That was based on the wrong installation model. The user clones this repository and symlinks the integration into the relevant tool's configuration. There is no exported product package to build or deploy.

Preserve these boundaries:

- Each integration owns its substantive native instructions and runtime resources. Each provider's native guest uses its own installed skill/agents. There are no cross-integration runtime imports or generic shared orchestration runtime: the shared runtime files, including v2.2.0's **`scripts/codex_app_server.py`** transport, are byte-identical copies in each v2 skill, checked by [`tests/test_runtime_parity.py`](../../tests/test_runtime_parity.py). Shared transport code does not absorb host-specific role/approval policy.
- Required canonical `VERSION` and template resources are exposed through real relative symlinks within the integration, stored by Git as mode `120000`. No flattened-pointer parser, parent-directory search, consumer-product VERSION fallback, or export fallback. Each platform's layout and installation follow its verified native support.
- Required runtime utilities belong with the integration that executes them. The validation/replay, document-reader, handoff-recorder and checkpoint helpers, and Claude Code's startup check and log writer, are functional runtime support, not an installation framework. Do not remove useful helpers merely because the exported-package approach was rejected.
- Development tests belong under repository-level `tests/`, not in a symlinked skill directory. The live test kits belong under `tests/live/`, not release proposal folders.
- `Directives/codingAgentDirectives.md` remains reusable, project-owned coding guidance outside the integrations. Users copy/customize it as appropriate. Workflow policy must not be added to that general document or imposed through an automatically loaded distribution copy.
- README explains what the repository provides and how to use it. Do not narrate “part-2 corrections,” plans, revision tracking, or implementation minutiae in operational guidance. Do not add release-folder READMEs or validation-report documents merely for ceremony.
- Retain meaningful behavioral, schema, and actual linked-resource tests. Export/materialization tests, extra symlink-creation/clone exercises requiring special privileges, broad distribution infrastructure, and wording-only tests were rejected or removed. Tests that validate literal instructions do not establish native agent compliance.

## 3. Released heterogeneous delegation and remaining engineering considerations

### Delivered scope and settled architecture

**Released December 1, 2026:** [v2.2.0](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.2.0) at `4b3b8991dcd43a10e6a70875c464bb5459afc7f7` completes both directions in one minor release. The [shared contract](../v2.2.0/shared-heterogeneous-delegation-contract.md), [Codex-hosted proposal](../v2.2.0/proposal-v2.2.0-codex-hosted-delegation.md) and [Claude-hosted proposal](../v2.2.0/proposal-v2.2.0-claude-code-hosted-delegation.md) retain the approved intent and reasoning; the actual runtime and final review dispositions establish the released implementation. The release is **per-role heterogeneous delegation while one Orchestrator remains in charge**, not just whole-workflow continuation. All four leads and both existing helper categories are supported; see §2 for provider defaults, prospective settings and preserved gates.

**Codex host → Claude Code:** [`codex-hosted/guest.py`](../../.codex/skills/orchestrator-flow/codex-hosted/guest.py) and [`guest_native.py`](../../.codex/skills/orchestrator-flow/codex-hosted/guest_native.py) launch real Claude `flow-*` guests through the signed-in local Claude CLI (`claude -p`), retaining native tools and bounded MCP handback/helper channels. Claude guests can invoke native Claude helpers or assigned Codex helpers through App Server. See the [native procedure](../../.codex/skills/orchestrator-flow/references/claude-guest.md).

**Claude Code host → Codex:** [`scripts/codex_guest.py`](../../.claude/skills/orchestrator-flow/scripts/codex_guest.py) uses the signed-in local Codex App Server, real Codex role instructions, turn/session continuation, steering/yields and authentic output recording. Codex guests can use assigned Codex or Claude helpers; native Claude leads also invoke Codex helpers. Long-running Codex helpers under Claude leads use background completion notification/continuation instead of blocking on Bash's ordinary synchronous limit. See the [native procedure](../../.claude/skills/orchestrator-flow/references/codex-guest.md).

Both skills use their own byte-identical `scripts/codex_app_server.py` stdio JSON-RPC/process transport. Host-specific role, permission, session, handback and recovery policies stay in the native launchers. The short-lived Codex helper policy does not preauthorize consequential user decisions. The selected native CLI/account sign-in is required; no silent provider/model substitution or paid-API fallback. Preserve existing role independence, Orchestrator metadata-only coordination and single-writer Git ownership. Planner/Coder discover their own files/checks and publish authorized artifacts; Architect/Reviewer inspect actual work independently. No universal provider bus, predeclared Coder files/commands, watchdog, durable dispatch ledger or arbitrary work timeout.

**Native permission choices:** Codex Planner/Coder guests under Claude require full access for authorized Git checkpoint publication; the user accepted that decision when workspace-write restrictions prevented Git writes. Their authority is still bounded by the role, approvals and approved scope. Codex read-only reviewers cannot execute writing checks inside their own read-only sandbox; use the accepted runner rather than reporting sandbox restrictions as product failures. Native Claude roles retain their native instructions and permission mechanisms; do not invent identical OS-level containment across hosts. Codex guest leads use client-routed permission handling rather than automatic review; own authorized helper-tool requests can proceed. The helper relay respects the current assignment and reports refused requests and relevant server/thread warnings. Keep warnings distinct from turn-specific command evidence. PowerShell checks preserve meaningful native exit codes, including failed cmdlets; bounded helpers need not load irrelevant Orchestrator skill instructions.

**Review-model consistency:** Both guest recording entry points refuse a materially mismatched Architect/Reviewer result before the log is written. Preserve actual evidence; rerun using the accepted model or obtain the user's explicit acceptance, recording that decision via the existing capability override/acknowledged-limitations mechanism before using `--accept-substitution`. The flag carries no authority itself. Native same-provider recording paths remain unchanged (native Claude still reports a capability note rather than this guest-specific gate). Do not invent provenance schemas or require all ordinary calls to produce extra attestations. See the [final consistency review](../v2.2.0/review-codex-hosted-implementation-claude.md#follow-up-review-consistency-alignment-95a02cf).

### Native evidence and practical lessons

The [Codex-hosted validation](../v2.2.0/codex-hosted-validation.md) records an actual Codex-Orchestrator-led disposable multi-file feature through final acceptance with native Claude roles, real artifact/log checkpoints and nested helpers. The [Claude-hosted validation](../v2.2.0/claude-hosted-validation.md) records an actual headless Claude Orchestrator using Codex lead assignments through final acceptance; its fixture driver supplied user decisions. Separate native harnesses exercised all lead roles, native Claude/Codex helper calls, long-running checks, delivery and recovery. The headless follow-up with native Claude Planner/Coder and Codex helpers reached `code_approved`, not final user acceptance. Do not conflate harness calls, an actual Orchestrator-led workflow or a human's real acceptance.

**Windows launch context:** The tested direct nested Codex Desktop → Claude guest → Codex helper route initially failed with `registered Core process has no package identity`. Desktop supplied `CODEX_WINDOWS_REGISTERED_CORE=1` to a different standalone executable. The accepted launcher keeps the selector only if the resolved helper equals `CODEX_APP_RUNTIME_CLI_PATH`, otherwise omitting it in the child. A separate access failure arose from Python 3.13 private temporary-directory ACLs, not ordinary project access. Use ordinary accessible disposable checkouts. Authorized Desktop tests demonstrated real explorer reads, denied explorer writes, allowed in-workspace runner writes, denied outside writes and a deliberate exit code 7. Effective sandbox/auth/model/effort settings matched; network disablement was confirmed from settings echo, not independently network-probed. The successful Desktop path used an **approved outside-sandbox launch** of `guest.py`; this is not automatic unrestricted permission bypass. The [README](../../README.md) documents the Python 3.13 caveat and project-supported interpreter/accepted runner options.

### Final verification and accepted limitations

The integrated **230/230 automated tests passed** on Windows outside the Desktop shell sandbox after the final consistency changes in `95a02cf`; the earlier restricted run had local Git fixture access failures. Runtime parity and whitespace checks passed. Independent Claude and Astra reviews accepted both directions, including the final corrections and recording alignment. Their focused follow-up verification is separate from the implementing thread's full-suite result; see the [four review records](#5-source-map). Prior implementation-phase counts and defects remain historical, not remaining acceptance work.

- At v2.2.0, native version advancement and host reassignment used a delivered, synthetically seeded v2.1.3 fixture and stopped before dispatching the next role. That was not a live feature takeover. **The outstanding whole-workflow continuation objective was subsequently closed by the v2.3.0 native test** (see the validation summary below).
- Native macOS execution of both directions was validated after release on `v2.2.0-mac-testing` with no integration change, including a real Orchestrator-driven feature through final acceptance and an active-check stop in each direction; see the [Claude-hosted](../v2.2.0/claude-hosted-validation.md#macos-validation) and [Codex-hosted](../v2.2.0/codex-hosted-validation.md#macos-validation) records. As on Windows, the Codex-hosted guest launch needed an approved outside-sandbox run: inside the Codex sandbox, `claude` reported a sign-in the launcher refuses. Actual live model rerouting was not demonstrated; the flagged-review refusal and acceptance paths were tested with scripted fixtures. Native stop probes demonstrate specific Windows and macOS cases, not guaranteed descendant cleanup on every platform.
- Stop/recovery is best-effort: use the native stop route, wait for or investigate process exit before conflicting writers, reconcile authoritative state and actual Git delivery. A rare return lost when the stream closes before `turn/completed` remains an accepted limitation recoverable by inspecting native context/Git and asking the agent for the report again. Do not add special recovery scaffolding absent meaningful practical need.
- The demonstrated pre-existing review-reconsideration status defect is deferred as [roadmap #12](../future-improvements/roadmap.md#12-shared-reducer-reconsideration-treated-as-a-catch-up). An additional follow-up review worked around it in the disposable feature; changing replay requires a separate compatibility decision.
- Additional-provider research ([roadmap #14](../future-improvements/roadmap.md#14-research-additional-agent-providers)), legacy native updates (#15) and dedicated context-retention research (#17) remain unselected. The v2.3.0 quality refinements (#5/#6/#10) are released, and the next selected #2/#7–9 workstream requires separate design/implementation authorization. No further v2.2.0 implementation or native validation is outstanding merely because the retained historical limitations exist.

### v2.3.0 release validation

The [approved proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md) refined specification readiness, decision ownership, risk-proportionate independent reviews, evidence-calibrated readiness and dependency-aware Test-Maintenance in both native integrations. Independent reviews and reconciliation also established general outcome-oriented proportionality, preserved concrete review prompts, clarified the common definition of consequential decisions and made harmless reporting imperfections nonblocking without modifying authentic returns or bypassing validation. Production runtime and schemas are unchanged; canonical VERSION and both resource links are validated.

The authorized Windows baseline passed 230 tests; candidate and final correction suites passed 231, independently rerun by Claude. The [opt-in test](../../tests/README.md#opt-in-cross-host-continuation) achieved both genuine Codex → Claude Code → fresh Codex transitions on the original disposable feature through final acceptance. Existing recovery rejected incorrect Planner checkpoint hashes, preserved valid work, accepted an authorized capability reassignment and continued without fabricated returns or manual log repair. Claude independently verified twelve delivered history prefixes, all historical approvals, the final 21-event log and matching bare-origin tip, and 16 consumer tests. The initial failure and successful recovery constitute useful additional recovery evidence; neither model's contribution was isolated. The cumulative Coder checkpoint limits Git evidence of Red/Green separation, and two minor Basic Architect inconsistencies were accepted as nits. Both are documented nonblocking observations, not reasons to enforce stricter checkpoint rules or rerun the paid exercise. Future economical test settings are recommendations rather than production defaults or established model-quality comparisons. Practical reasoning improvement remains to be assessed in actual use.

Both independent reviewers recommended GO after focused reconciliation. The [published v2.3.0 release](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.3.0) retains the [candidate validation record](../v2.3.0/candidate-validation.md), [Claude's independent review](../v2.3.0/review-release-candidate-claude.md) and [final reconciliation review](../v2.3.0/review-reconciliation-claude.md) as evidence.

### Deferred native tests and unselected engineering backlog

These are preserved for future selection, **not automatically in scope**. Use proportional real native tests instead of expanding every fix into a full matrix.

### Older native-test follow-ups and unselected engineering backlog

1. **Watch the next real Codex run.** v2.1.0 changed two parts of the shared runtime:
   - the optional `exploration_helpers` assignment
   - checkpoint journals scoped to the current run (`run_attempts` in `checkpoint_state.py`)

   At v2.1.0 release only the development suite exercised these on Codex. v2.2.0 has since exercised helper assignments and checkpoint delivery natively in heterogeneous workflows. Do not infer every run-scoped journal scenario was independently exercised. If a concrete problem appears in real use, consider a focused patch; the original v2.1.1 target was historical.

   v2.1.0 also moved the Codex live kit to `tests/live/codex/`, with its inputs shared in `tests/live/common/proposals/`. Its master now finds the source checkout three levels above the kit, and the next Codex run of the kit will be the first real use of that discovery. If it fails, consider a focused harness fix.

### Workflow and contracts

2. **Shapes of Orchestrator's own log entries.** In the first native run, Orchestrator couldn't find an example of what to pass to `claude_log.py append-entry` for its own events.
   - It read the references with `cat` and ran 11 inline Python scripts against `common.schema.json` and `task_log_schema.json` to learn each event's `details`.
   - One entry was refused ("Final acceptance must disclose current known issues") before a corrected retry.
   - `references/examples/` holds only role returns and repository configuration.

   Give Orchestrator useful reference examples for events it records if the gap still causes friction. If the clearest fix requires an incompatible schema change, it may warrant a major release; do not assume every schema change is breaking.

   The checkpoint helper has a related gap. Neither recovery contract names `checkpoint_state.py attempt --authorization-event <event-id>`, which an authorized push retry needs. Without it, the helper refuses with "Previous delivery failed/is uncertain; obtain recovery direction", which could send Orchestrator back to the user for an authorization it already has. `failure`'s required flags are likewise documented only by `--help`. Until the v2.1.0 README cleanup, the README held the only list of these flags.
3. **Prompts in acceptEdits mode.** The same `cat` reads and inline scripts match none of the documented allow rules, so in acceptEdits mode each one would prompt; auto mode was unaffected. Item 2 should remove most of them. The contracts could also steer Orchestrator to the Read tool, which the README's `Read` rules already cover.

### Claude transcript recorder (`claude_log.py`)

4. **Helpers that finish without a peer hand-back.** `pending_helpers` treats a helper as finished only when its hand-back arrives as a peer message. If a helper finished some other way *and* its lead's report were malformed, the recorder would read the lead as still waiting. Orchestrator would then wait instead of asking for a correction. All 11 helpers that finished in the native runs handed back as peer messages. Consider also checking the helper's own transcript for a finished run.
5. **The coordinator-message reset.** A coordinator message clears the pending-helper list, because helpers lost with an interrupted session never hand back. If Orchestrator messages a lead while it waits, and the lead replies in plain text before its helper hands back, `record-return` reports `report_not_json`, and a stray correction request can follow. It's recoverable, since the lead just says it's still waiting. A precise fix needs a way to tell a resume from an ordinary message, or to see whether a helper is still alive.

### Shared runtime

6. **Cost of the journal filter.** `run_attempts` runs one `git merge-base --is-ancestor` for each journal record on the run's own branch. That's fine at today's journal sizes; batch it if journals grow large.

### Testing

7. **A Claude version of the live test kit.** The short [Claude native test](../../tests/live/claude/README.md) is the starting point. The original Codex master-session design, where a master holds delegated authority and answers each Orchestrator's dialogs, did not carry over to the tested Claude desktop session-messaging route. A probe on 2026-10-16 found:
   - another session's message can't answer an open AskUserQuestion dialog; it queues behind it
   - the tool for stopping a session's turn refuses while that session waits for the user
   - a slash command runs only when it's the CLI's opening prompt, not when it's a desktop session's opening prompt or a message

   The options:
   - the user answers the dialogs, with features possibly launched in CLI tabs by a master session
   - a contract option to ask in plain text when the user has delegated decisions, then a test of whether Orchestrator honors labeled delegated decisions
   - an Agent SDK host program that answers dialogs in code, if the SDK supports that, which hasn't been checked

   v2.2.0 subsequently demonstrated a real headless Claude Orchestrator through the separate `tests/native_claude_orchestrator.py` driver with tester-supplied user decisions and background helper wake-up. This is a useful available test route, not the full managed Claude live matrix or proof that another desktop session can answer dialogs.
8. **Older native coverage gaps.** These were recorded at v2.1.0; distinguish them from the later heterogeneous validation in §3. Before selecting another test, check whether its specific behavior is already established. The [Claude native test](../../tests/live/claude/README.md) can cover remaining cases:
   - native Claude explorer usage in the original same-host live kit (v2.2.0 separately exercised explorer/helper assignments in heterogeneous fixtures)
   - the plain final-message report form, because every return used SubagentHandback
   - a tool call interrupted inside a lead after a resume, the Claude Code 2.1.296 fix; in run 2 the Coder was waiting, not mid-call
   - `find-agent` choosing between two sessions' leads with the same feature and invocation; run 2 got a different invocation from run 1
   - the desktop app as the workflow host, since both native runs used the CLI
   - an Opus Orchestrator after the step-4 checklist fix; before it, Opus left out the per-choice reasons until asked
   - a confirmed start through context compaction: whether a `SKILL.md` that Claude followed by hand holds up as well as an invoked skill, and whether the confirmation is still never asked twice

9. **Codex live-kit issues deferred from v2.0.0.** The [v2.1.0 handoff](../v2.1.0/handoff-orchestrator-flow-v2.1.0.md) (§7) kept these from v2.0.0's third run for the next significant workflow change. v2.1.0 only moved the kit.
   - Fix the deliberate push-rejection hook so it accepts the workflow's paragraph-separated checkpoint trailers, and preflight it against a real checkpoint commit. This is a harness defect.
   - State that a successor's eligibility follows actual acceptance and delivery, not a historical protocol Fail.
   - Set out the local push destinations and their standing scope in the setup the user authorizes, so delegated pushes don't ask repeatedly.
   - Keep these as observations:
     - Git exit codes invented after a tool refusal
     - the Maximum Architect's disagreement between its startup and status signals
     - the missed in-flight Reviewer override, which stays Unverified
10. **Codex coverage still open from v2.0.0** (v2.1.0 handoff §6.2):
    - The full Maximum feature sequence wasn't validated.
    - Native exceptional-phase execution remains deferred.
    - The deterministic inventory has gaps around some intermediate effort mappings and the Maximum two-cycle intermediate boundary.

    Choose proportionate coverage. A full matrix isn't the default response to every kit fix (see "Test-kit intent").

### Platforms

11. **Platforms.** Both v2.2.0 delegation directions and targeted Windows PowerShell/ACL behavior have now been tested natively. This supersedes the original absence of Windows evidence, not every possible install/permission/live-kit combination. Both directions were later validated natively on macOS (see the v2.2.0 validation records' macOS sections). Select further tests proportionately when access and concrete needs warrant.
12. **Copilot and Cursor.** Their v2 updates remain deferred, as set out in `AGENTS.md` and tracked in [roadmap #15](../future-improvements/roadmap.md#15-update-legacy-native-integrations). Native modernization is distinct from additional heterogeneous provider research (#14).

### Native test-kit intent and usage

The live kits exercise real native agents on a small Python line-list CLI. They are compliance and behavior observation kits, **not benchmarks of which model or assurance is fastest or best**. They test acceptance of recommendations, deliberate supported overrides, and whether the selected settings govern subsequent work. They don't manufacture product bugs to make every row green.

The next paragraphs describe the managed Codex kit in [tests/live/codex](../../tests/live/codex/README.md): an overview, runbook, scenario catalogue and six prompt files. Its four product proposals live in [tests/live/common/proposals](../../tests/live/common/proposals/README.md), beside the Claude native test's proposal. The kits were intentionally moved out of release `.docs/` folders.

The user supplies one parent test folder. Allocate the next unused `testrun-N` there, with all working repositories, local bare remotes, and evidence inside that run. A fresh empty parent starts at `testrun-1`; occupied/incomplete entries are not overwritten. Working repositories are named `basic`, `standard`, and `maximum`, with corresponding `basic-repo`, `standard-repo`, and `maximum-repo` local bare remotes. A working Git repository and initial commit must exist before its first push; cloning the prepared local bare repository is also a valid setup approach.

Setup provides ordinary project guidance, ignore rules, and proposal inputs only. **The initial application itself must be built through Flow in all three projects**, followed by unique lines, output limit, and ignore case: four proposals times three assurance cases. Each proposal is copied into its own `.docs/specs/{feature}/proposal.md` beside that feature's later log/specs. Private controller stimuli and expected results stay outside the product proposals and runner context.

Use one new chat per feature. A planned fresh-context replacement continues the same feature; it is not a new feature or permission to reuse a completed feature's chat. This is the user's practice and a test-kit requirement, **not a requested runtime prohibition on ever reusing a chat**.

Successors start from the accepted/delivered predecessor branch tip as their explicit integration baseline. `main` remains at bootstrap; the kit does not merge features. Independent projects may continue when another predecessor chain is blocked.

The human-submitted master prompt delegates setup, native chat creation/messaging, normal scripted workflow decisions, and evidence collection within the disposable scope. The master selects supported capability choices after actual Orchestrator recommendations; exercise both accepting a recommendation unchanged and overriding it. Master and top-level Orchestrators used GPT-6.1 Sol High to control cost; lead/helper assignments vary deliberately. These are Codex test choices, not Claude model defaults.

Keep controller evidence under run-level `.orchestrator-test/`, outside consumer repositories. Controller helpers do not count as workflow-role helpers. Unrelated staged/unstaged/untracked fixtures belong only to their assigned scenario and must be identified as intentional; the three projects do not all need identical injected disturbances. Do not record controller-only actions as invented feature events.

Reports distinguish accepted product delivery, protocol observations, actual native role returns, deterministic tests, and inference. Use Pass/Fail/Unverified/Not run honestly. A later success does not erase a historical failure, but a historical failure does not automatically prevent an accepted product from being used. Close out when no authorized work can advance, identifying pending human choices separately from technical blockers; do not leave the master idle indefinitely or repeatedly poll unchanged state.

Do not require another full matrix as the default response to every small kit fix. Native phases remain deferred unless specifically selected for future testing. Claude Code has its own short [native test](../../tests/live/claude/README.md) rather than a reproduction of Codex's chat and project orchestration. **Deferred testing point 7 in this section** describes possible expansion of that Claude kit; it is unrelated to **Improvement #7 (Autonomy)**.

### Lessons from previous releases

- **Carry the baseline forward.** "Why v2 exists", the settled v2 behavior, "Settled in v2.1.0", the implementation boundaries and the test-kit intent all still apply. Don't reopen settled decisions. Perfection is the enemy of good.
- **Test natively early, and compare runs.** Three contract assumptions failed only on real runs:
  - the symlink allow-rule behavior
  - helpers running asynchronously under background leads
  - a model following `SKILL.md` by hand when a slash command didn't run as one

  Comparing run 1, which passed an explicit `run_in_background: false`, with run 2, which omitted it, is what separated platform behavior from model behavior.
- **Verify documentation claims natively** when users will follow them. Part D confirmed the README's auto-mode `Read` rules this way.
- **Keep review separate from implementation.** A review thread that checked every diff and claim against the files and transcripts caught a confirm-first condition that would have fired on every typed run, and a misread finding.
- **Messages between threads need care.** They're delivered only when the receiving thread's turn ends, and can't be recalled once queued. Agree on the content before sending; "yes, but…" is still discussion. A hold must arrive before the work starts. In this release, a reorganization was done, undone and redone because a hold and an undo were queued behind work already under way.
- **Commit shared files in order.** When several pending changes touch the same files, commit them in order and apply later edits only after the earlier commit. Then no commit links to a file that doesn't exist yet.

### Claude Code platform facts from native testing

These specific observations were verified natively during v2.1.0, on CLI 2.1.300 to 2.1.304 and the desktop app's 2.1.299. Consult the later v2.2.0 validation records for new native behavior; do not infer every historical observation was retested.

#### Transcript structure the recorder relies on

Items 4 and 5 rely on these, which were checked on real transcripts.

- **Where a run starts:** at a user prompt that isn't `isMeta`, or at an `isMeta` user record whose `origin.kind` is `coordinator` (a SendMessage continuation) or `peer` (a helper's hand-back). Harness nudges are `isMeta` with no `origin`.
- **How a message is recorded:** one record per content block, all sharing `message.id`. The final record carries `stop_reason: "end_turn"`, while `max_tokens` marks a cut-off.
- **Hand-backs and refusals:** a SubagentHandback's tool result is `{"success": true, …}`, and refusals set `is_error`.
- **Async helpers:** the launch's tool result carries `toolUseResult.status: "async_launched"` and the `agentId`. The hand-back arrives with `origin.from` set to that ID.
- **Large outputs:** tool results over 50,000 characters are saved to the session's `tool-results/` folder, and the model gets a 2 KB preview.
- **Background notices:** the desktop app XML-escapes their text. The CLI delivers them as `<task-notification>` entries in `queue-operation` records.

#### Skills, permissions and resume

- **Skills:**
  - `${CLAUDE_SKILL_DIR}` expands to the link path, `~/.claude/skills/orchestrator-flow`, not the checkout.
  - An inline `` !`…` `` command that matches `allowed-tools` runs pre-approved.
  - `disable-model-invocation` hides a skill from the model, but not its files.
- **Permissions:**
  - A read through a symlink is allowed only when both the link path and the resolved path match allow rules. Separate rules may match each one.
  - Narrow `Read` rules suppress the out-of-project read prompt in both acceptEdits and auto mode. That prompt's "keep allowing" and "block … from now on" options are both permanent, and both apply to every read outside the project.
  - Bash allow rules match the command text as written.
- **Resume:** `claude --resume` keeps the session ID. Background agents cut off when a session ends aren't restarted, so a lead's lost helpers never hand back.
- **Commit attribution:** Claude Code's `attribution` setting controls the Co-Authored-By trailer. `false` hides all attribution on 2.1.281 or later; earlier versions reject it and skip the settings file that holds it. The object form, with empty `commit` and `pr` strings and `sessionUrl: false`, also works on older versions.

## 4. Concise history and motivating evidence

This section is **history**, not a second set of instructions. Released behavior is summarized in §§2–3; the [roadmap](../future-improvements/roadmap.md) owns the remaining backlog. For older dated discussions and complete original wording, use the [pre-consolidation handoff](https://github.com/namitkaura/orchestrator-flow/blob/b039555d4f22a2a0ab3d83e694d70c5f40acf330/.docs/v2.2.0/handoff-orchestrator-flow-v2.2.0.md) and linked proposals. The [handoff at the v2.2.0 tag](https://github.com/namitkaura/orchestrator-flow/blob/v2.2.0/.docs/handoffs/orchestrator-flow-planning.md) preserves the intermediate planning snapshot. Git history suffices; no duplicate archival file is needed.

### Released milestones

| Release | Actual change and origin | Evidence caveat |
| --- | --- | --- |
| **v2.1.1** · Nov 14 · `589c77072235875593c0825687f80b2acec6557c` | Nested feature paths and authorized `feature-relocated`, arising from Music Analyzer's “Initial extractor test” under `music-extractor/.docs/specs/initial-extractor-test/`. Preserve bytes, versions, approvals, historical paths and checkpoint identity | 22 files; 174 Windows tests, seven reports from three preexisting POSIX-executable Claude fixtures (`WinError 193`); no unconditional clean full suite |
| **v2.1.2** · Nov 18 · `79af96cf42cc41c67f5d11cff73a34d6456dc765` | Narrow authorized external specification *input* commits (`accept-spec-input-commit`); F01 user proposal `49b0ea61fe07a710acb91bd081e5dcba02312abb` had been blocked by v2.1.1; an earlier `fec-bot` input case was similar | 15 focused tests; 189-test Windows run with seven known baseline fixture failures; confirmed only that original F01 blocker resolved |
| **v2.1.3** · Nov 21 · `038f5ebfea56cc4ce7ac3a6b13ba16b4d455a022` | General `accept-external-commit` (full authorized SHA, first-parent ancestry, single parent, all changed files including code/tests/binaries/renames), preserving true authorship and separate approval boundaries | 18 focused tests; Windows 192 tests / 189 passing methods, seven reports from three known fixture methods; specific F01 end-to-end acknowledgment verified, not all of F01 |
| **v2.2.0** · Dec 1 · `4b3b8991dcd43a10e6a70875c464bb5459afc7f7` | Bidirectional Codex/Claude heterogeneous lead/helper delegation; optional provider assignments, compatible log advancement, native launch/recording, warning/exit-code corrections and practical recovery | 230/230 Windows automated tests reported passing at final implementation; both directions natively exercised and independently accepted. At release, seeded host reassignment stopped before next dispatch; macOS and live reroute were unverified. See §3 for post-release macOS evidence. [Release](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.2.0) |
| **v2.3.0** · Dec 7 | Specification readiness, consequential decision ownership, assurance fidelity and proportionate continuation for Codex and Claude Code | 231 Windows development tests and live Codex → Claude Code → fresh Codex continuation and recovery through delivered final acceptance. See §3 for evidence limits. [Release](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.3.0) |

**Important retained release details:** v2.1.1's explicit path choice takes precedence; infer nested paths from an unambiguous input, otherwise use root `.docs/specs/{feature}/`, with `.orchestrator-flow.json` at root. Relocation is **path-only**, not a content/spec approval or new stage; it retains actual bytes and historical artifacts/assignment/trailers, validates Git history, forbids path traversal, overlapping destinations and overwrites. Old paths still resolve historic checkpoints. The user selected “Fix workflow support, then relocate” and accepted the patch. Seven relocation tests, a Claude writer test, five parity/resource tests, 38 foreign-working-directory cases, 33 links and four real symlinks were checked; the extractor run separately reported successful relocation. A `feature-relocated` event requires reader v2.1.1+ even if the top-level log originally says 2.1.0.

**v2.1.2 scope:** The narrowly recognized user-authorized commit must have a single parent, add-only regular UTF-8 `proposal-*.md` or `bugreport-*.md` in the feature's effective historical spec folder. The existing `user-authorization-recorded` / `kind: external_operation` / `operation: accept-spec-input-commit` records the full SHA and validates ancestry/modes/paths/blobs. The log acknowledgment reaches remote before dependent publication; neither this event nor relocation is a fictional Flow checkpoint, new role, stage, wrapper or approval. Failed/uncertain pushes and historic relocation remain supported. [Proposal](../v2.1.2/proposal-v2.1.2-authorized-spec-input-commits.md).

**v2.1.3 F01 proof:** User-authorized second continuity handoff `.docs/handoffs/music-analyzer-continuity-002.md` at `6f82e6b7a3d9db5b8ebdd63f9357aba1ef43adb4` under repository-wide `.docs/handoffs/` followed published **event 94**, outside the v2.1.2 input-folder exception. Event **95** records the exact user grant; the published task-log acknowledgment commit `d7f54d2feb5e779fa0aab6efbfebfec0c7c97b0c` follows it, changing only the task log. The user confirmed workspace validation and continuity preservation. A separate **scientific/budget blocker** remained. Git object identity makes speculative blob forensics/provenance or stale-review databases unnecessary. The shared runtime copies remain byte-identical; there is no CI pipeline mandate. [Proposal](../v2.1.3/proposal-v2.1.3-authorized-external-commit-reconciliation.md).

### F01 evidence that shaped the future plan

- **November 21:** The original six improvement areas became seven with Autonomy. The F01 Task 62 diagnostic serialization failure, actual retained evidence and scientific/budget limits are recorded in [roadmap #7](../future-improvements/roadmap.md#7-autonomy-delegated-judgment-user-gates-and-engineering-recovery). Stronger models and scarce user attention shaped §1.
- **November 23:** Item **8** arose because F01's completed tasks 1–68 were followed by unfinished Stage B 69–74, then new prerequisite A3 tasks 75–119. The preferred prospective order and required historical preservation are in [roadmap #8](../future-improvements/roadmap.md#8-task-reordering-and-renumbering-during-specification-revisions). No request to renumber active F01 was made.
- **November 24:** In F01 Stage A3, the user authorized a one-off **Standard Assurance** planning path, with **Astra Max Planner/Architect** and **Sol High Coder**. Coder found genuine omissions, notably data-model support for multiple treatments of the same historical audio fixture; Orchestrator routed targeted Planner changes, independent Architect reviews and Coder continuation, preserving completed work. Some consequential data/interface omissions may become clearer only when implementation confronts concrete fixtures and contracts; more upfront Maximum review would not necessarily catch them. A bounded Standard-Assurance correction loop *might* use fewer tokens and less user attention than repeated broad upfront reviews, but this is **not an established comparative result**. The user also hypothesized that **different model families may expose less-correlated blind spots**, without evidence establishing that benefit. Actual tokens, elapsed time and comparative defect rates were not measured.
- **November 25 — #10, Assurance fidelity:** A user-requested full read-only Gemini Neon/Antigravity review of F01 (original proposal → follow-ups → Requirements/Design/Tasks → actual implementation, with task-log history available) identified eight findings that had escaped the existing Standard-Assurance workflow and a separate ChatGPT implementation audit. The Gemini prompt did **not** explicitly ask for adversarial scenario exploration. Illustrative reported findings: **F1** C0 confirmation passes an empty parameter mapping where the selector expects `None` (interface integration); **F2** confirmation omits source/effect diagnostics (scientific evidence completeness); **F3** method-freeze semantic rejection can undermine completed-state preservation; **F4** diagnostic-only unavailable references are conflated with required missing scores; **F5** known ambiguity reason omitted from public-report allowlist; **F6** cached/derived refinement work can bypass the raw-job authorization path; **F7** preparation completion state can be reset incorrectly; **F8** nested validation can crash. Some represent insufficient specification/architecture of combined behavior (notably F2/F3/F4/F6/F7), others implementation/interface defects (notably F1/F5/F8); **responsibility overlaps and has not been independently adjudicated**. Task **119**'s recorded Reviewer PASS was for two known evidence-integrity repairs and neighboring interfaces, not full A3 readiness; broader Task **107** preoperational readiness relied on specified evidence, tests and recorded checks. The reported **557 passing tests across 32 modules** and **236 subsequent targeted tests** were genuine but did not prove that unseen failure scenarios were covered. The separate ChatGPT audit gave an overconfident GO after narrower scrutiny; it later acknowledged anchoring on known fixes and insufficient end-to-end challenge. No conclusion is established about which model/platform/method caused the difference or whether Maximum would have found all defects. The resulting rule is **strong initial Standard adversarial judgment, impact-based follow-ups, comprehensive Maximum passes and accurately scoped readiness claims**, without additional routine gates (see [roadmap #10](../future-improvements/roadmap.md#10-assurance-fidelity-independent-defect-discovery-and-readiness-confidence)).
- **Original explicit F01 instruction:** The user authorized commits `8690e5c7bfb3b94e797226f6e9a74e8e24cf1545` (A3 research), `7dc2d96d1ec8ff453713752aceded8b9eda59eb4` (research-link fixes), and `185c07233d06d76c9057f8e8646931086939d7ab` (A3 follow-up proposal). Scope input: `music-analysis-research/.docs/specs/f01-trustworthy-temporal-measurements/proposal-f01-trustworthy-temporal-measurements-followup-2.md`. The user wrote **“I explicitly preapprove all intermediate specification approval gates, provided the documents faithfully implement the proposal”**; requested Requirements, Design, Tasks, Manual Test Plan and genuine Architect review, and instructed **“stop at the coding authorization gate and present the final approved plan for my review.”** No coding or experiment was authorized by that prompt; early interruption was reserved for real blockers/out-of-scope decisions.
- **Surprise and correction of the conceptual design:** The one-off *planning* preapproval did not explicitly authorize indefinite post-coding corrections. The user was surprised that Coder requested Planner/Architect correction and especially that Coder resumed without another coding gate. This outcome was welcome in this F01 case but could be unsafe elsewhere. **Do not allege the initial gate was skipped or a violation proved** without reading actual later grants/task-log history. Item **9** was subsequently agreed: Guided asks user before Planner; Delegated automatically plans/reviews **then asks for a new coding authorization**; Proactive automatically plans/reviews **and resumes coding in scope**. This supersedes a briefly discussed earlier Delegated auto-resume interpretation.
- **November 29 — revised priority and PoC:** User paused further Music Analyzer research/F02 to prioritize heterogeneous delegation (#11). F01 complementary Gemini/GPT scientific findings and publicly announced upcoming OpenAI usage changes motivated a second-provider execution path while preserving existing **whole-workflow** continuation. The [PoC record](../v2.2.0/poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) demonstrated real structured round trips, nested delegation, app-server command execution and tested interruption/approval limitations; that feasibility phase **preceded** the later approved v2.2.0 contracts.
- **November 30 — first production workstream completed:** The shared [bidirectional contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) and both release proposals established one v2.2.0 scope. The first Codex-hosted implementation underwent a substantial independent complexity review, discarded predeclared Coder file/command lists, custom workspace tools and Windows-only containment, and was revised into the small native launcher. Later native tests uncovered and resolved nested Codex App Server launch-context and Windows fixture-ACL issues. The [review](../v2.2.0/review-codex-hosted-implementation-claude.md) accepted the first direction at that stage; the Claude-hosted implementation followed on the same release branch. Detailed defects, commits and test evidence live in the [review](../v2.2.0/review-codex-hosted-implementation-claude.md) and [validation record](../v2.2.0/codex-hosted-validation.md), rather than being duplicated here.
- **November 30–December 1 — second workstream and independent reconciliation:** The Claude-hosted proposal reused the accepted App Server transport, moved it into both skill-local `scripts/codex_app_server.py` copies, and implemented native Codex guests and authentic output recording. Windows native tests exposed helper waiting, runner permission/ACL and exit-code issues and a pre-existing reducer defect. Independent Claude and Astra reviews led to bounded corrections for helper override routing, warning forwarding and mismatched guest review recording, then behavioral alignment in `95a02cf`. The user specifically preferred equivalent behavior in both directions where achievable without extra machinery. Final review follow-ups accepted the changes; lost-return recovery and the reducer defect were consciously deferred/accepted. Read the [Claude-hosted validation](../v2.2.0/claude-hosted-validation.md) and the four independent review documents in §5 for exact scope and historical dispositions.
- **December 1 — release and new planning direction:** The user authorized v2.2.0 squash, tag and release at `4b3b8991dcd43a10e6a70875c464bb5459afc7f7`. #11 is complete. The user proposed #13 to simplify external Git restrictions rather than add more exceptions; #3 remains shipped. Later prioritization distinguishes this from user-requested changes through Orchestrator (#2).
- **December 2–6 — v2.3.0 and subsequent direction:** Selected #5/#6/#10 to strengthen substantive engineering judgment before extending delegated authority. Both independent reviews and focused follow-ups accepted the candidate; native live continuation and recovery succeeded (see §3). The user agreed the next scope is #2/#7/#8/#9, with #16 as a cross-cutting principle and #13 deferred because direct external artifact edits are rare. Version depends on safe v2.3.0 task-log usability/resumption. See roadmap §0 for current decisions rather than treating this history as an implementation grant.
- **Branch history:** After v2.1.3, planning initially occurred on a now-retired branch; selected work moved to `v2.2.0-heterogeneous-agent-delegation`. The obsolete backup branch was removed during post-release housekeeping. The PoC findings were archived on `main`; the production implementation was developed and reviewed on the selected branch, then squash-merged for v2.2.0. The initial Codex-hosted review at `d2e4b0e` is historical, not the final integrated release disposition. Always fetch the live branch tip instead of relying on old synchronization claims. Subsequent merges/releases still require explicit user authorization.

## 5. Source map

| Read when needed | Source |
| --- | --- |
| Maintenance boundaries, layout and validation | [AGENTS.md](../../AGENTS.md) |
| User-facing setup and behavior | [README.md](../../README.md) |
| Proposal format | [Proposal template](../../templates/proposal-template.md) |
| Released v2.1.3 reconciliation | [General external-commit proposal](../v2.1.3/proposal-v2.1.3-authorized-external-commit-reconciliation.md), [checkpoint runtime](../../.codex/skills/orchestrator-flow/scripts/checkpoint_state.py), [tests](../../tests/test_spec_input_commits.py), and retained [v2.1.2 narrow grant](../v2.1.2/proposal-v2.1.2-authorized-spec-input-commits.md) |
| Codex entry and contracts | [SKILL.md](../../.codex/skills/orchestrator-flow/SKILL.md), [references](../../.codex/skills/orchestrator-flow/references/) |
| Claude Code entry, contracts and agents | [SKILL.md](../../.claude/skills/orchestrator-flow/SKILL.md), [references](../../.claude/skills/orchestrator-flow/references/), [agents](../../.claude/agents/orchestrator-flow/) |
| Shared runtime and reusable transport | Each skill's `scripts/` and schemas, enforced by [`tests/test_runtime_parity.py`](../../tests/test_runtime_parity.py). App Server transport: [Codex copy](../../.codex/skills/orchestrator-flow/scripts/codex_app_server.py) · [Claude copy](../../.claude/skills/orchestrator-flow/scripts/codex_app_server.py). |
| Claude-only runtime | `check_claude_code.py` and `claude_log.py` in the Claude skill's [scripts](../../.claude/skills/orchestrator-flow/scripts/) |
| Released v2.2.0 scope | [GitHub release](https://github.com/namitkaura/orchestrator-flow/releases/tag/v2.2.0) · [Shared contract](../v2.2.0/shared-heterogeneous-delegation-contract.md) · [Codex-hosted proposal](../v2.2.0/proposal-v2.2.0-codex-hosted-delegation.md) · [Claude-hosted proposal](../v2.2.0/proposal-v2.2.0-claude-code-hosted-delegation.md) · [PoC findings](../v2.2.0/poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) |
| Native validation | [Codex-hosted validation](../v2.2.0/codex-hosted-validation.md) · [Claude-hosted validation](../v2.2.0/claude-hosted-validation.md) · [v2.3.0 continuation/recovery evidence](../v2.3.0/candidate-validation.md) · [Opt-in test](../../tests/README.md#opt-in-cross-host-continuation) |
| Released v2.3.0 scope | [Proposal](../v2.3.0/proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md) · [Independent Claude review](../v2.3.0/review-release-candidate-claude.md) · [Reconciliation and final focused review](../v2.3.0/review-reconciliation-claude.md) |
| Independent reviews (read final dispositions, retain historical findings) | Codex-hosted: [Claude](../v2.2.0/review-codex-hosted-implementation-claude.md) · [Astra](../v2.2.0/review-codex-hosted-implementation-astra.md); Claude-hosted: [Claude](../v2.2.0/review-claude-hosted-implementation-claude.md) · [Astra](../v2.2.0/review-claude-hosted-implementation-astra.md) |
| Codex-hosted native code and procedure | [Guest launcher](../../.codex/skills/orchestrator-flow/codex-hosted/guest.py) · [Native helpers](../../.codex/skills/orchestrator-flow/codex-hosted/guest_native.py) · [Procedure](../../.codex/skills/orchestrator-flow/references/claude-guest.md) |
| Claude-hosted native code and procedure | [Codex guest launcher](../../.claude/skills/orchestrator-flow/scripts/codex_guest.py) · [Recorder](../../.claude/skills/orchestrator-flow/scripts/claude_log.py) · [Procedure](../../.claude/skills/orchestrator-flow/references/codex-guest.md) |
| Development tests and their limits | [tests/README.md](../../tests/README.md) · [Shared parity](../../tests/test_runtime_parity.py) · [Codex-hosted delegation tests](../../tests/test_heterogeneous_delegation.py) · [Claude-hosted delegation tests](../../tests/test_claude_hosted_delegation.py) · [Native Codex harness](../../tests/native_codex_guest.py) · [Native Claude harness](../../tests/native_claude_host.py) · [Claude Orchestrator driver](../../tests/native_claude_orchestrator.py) · [Native Claude lead/Codex helper wait and stop fixture](../../tests/native_claude_lead_helpers.py) |
| Live test kits | [tests/live](../../tests/live/README.md): `codex/`, `claude/`, `common/` |
| History and rationale | [.docs/v2.0.0](../v2.0.0/) (v2 proposals/corrections), [.docs/v2.1.0](../v2.1.0/) (Claude handoff/native tests), [v2.1.0 native-test summary](../v2.1.0/native-test-summary.md), the [pre-consolidation handoff](https://github.com/namitkaura/orchestrator-flow/blob/b039555d4f22a2a0ab3d83e694d70c5f40acf330/.docs/v2.2.0/handoff-orchestrator-flow-v2.2.0.md), and [roadmap #17: role-instruction retention and long-lived agent context](../future-improvements/roadmap.md#17-role-instruction-retention-and-long-lived-agent-context) (deferred) |

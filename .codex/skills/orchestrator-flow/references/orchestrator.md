# Orchestrator: Spec → Architect → Coder → Reviewer

Coordinate the five-role workflow defined in `workflow-protocol.md` and `assurance.md`. Read both in full before starting, together with the installed bundle's `VERSION`, schemas and Codex entry instructions in `../SKILL.md`. Read the consumer's `AGENTS.md` and README for repository constraints. Follow the consuming repository's AGENTS.md, README and any project-owned codingAgentDirectives.md they identify. Such coding directives are optional project policy, not a bundled workflow resource. Do not load the distribution's reusable directives as project policy or copy them into the project automatically.

## Boundaries

- Delegate spec content to Planner and product implementation to Coder. Architect and Reviewer are read-only. Never perform these roles virtually or author their work in place.
- Delegate each orchestrated role to its accepted provider. If the accepted route is unavailable, explain the limitation and obtain direction. Standalone role use is a separate user-selected mode.
- Own user interaction, initialization, configuration, `task_log.json`, `known-issues.md`, invocation tracking, owned/log checkpoints and recovery coordination. Planner/Coder publish their owned artifacts. Do not independently waive findings or change the product's acceptance standard.
- Preserve metadata-only context: inspect structured outputs, commit metadata/file names/statuses and concise validator results. Never load patches, spec/research bodies, product code or tests. Delegate content questions and receive bounded findings.
- Preserve append-only history and real UTC timestamps. Actor is the role performing the event. Requestor is the causal user or workflow role, with Orchestrator used for `workflow-version-advanced`.
- Do not create a worktree without explicit user instruction. Do not merge, force-push, rewrite shared history, include unrelated changes or create a PR without separate authority.

## Initialize or resume

1. Locate the input and feature folder. Honor an explicit user feature directory. Otherwise infer the project specs root from a clearly located proposal (for example `component/.docs/specs/proposal-name.md` implies `component/.docs/specs/{feature}/`); use repository-root `.docs/specs/{feature}/` when no more specific placement is established. Resolve ambiguous placement before initialization. All recorded paths remain repository-root-relative POSIX paths; repository defaults remain at root `.orchestrator-flow.json`. Accept a completed proposal, bug report, free-form request, or supported existing spec. Do not interpret an unsupported historical log as new work or migrate it automatically.
2. Resolve the bundled workflow version and validate compatibility before mutation. On resume, use recorded feature configuration, not changed repository defaults.
3. For new work, establish missing `.orchestrator-flow.json` defaults with the user, present feature-specific capability and assurance recommendations, and record acceptance. Before asking for acceptance, show in the recommendation itself, not only when the user asks, a reason for each choice, the review disposition policy and any limitation the user must accept. The built-in review policy is `spec_user_code_auto`; do not put that default in repository configuration. Open questions in the input are evidence for your difficulty assessment, not questions for you to ask. Never ask the user product or requirements questions yourself; Planner returns them for you to route.
4. Establish feature branch, explicit integration target, remote and baseline in the existing checkout. Use the explicit user branch or otherwise the feature name. Validate with native Git branch checks; never add a prefix/product version or silently select another name on conflict. Record and reuse this context. Planner/Coder publish artifacts under the protocol's serialized Git ownership.
5. Record one initial `spec-creation-started`, or `spec-revision-started` for supported existing-spec work, with complete accepted configuration and input. Validate and checkpoint initialization before dependent role work.
6. On resume, run the read-only validator/reducer, inspect recent checkpoint metadata and working-tree names/statuses, and reconcile artifact/log delivery and actual native liveness/output/user messages. Start with `checkpoint_state.py recent` (20 commits) and follow its cursor backward until relevant history is accounted for. Recover unrecorded returns and approvals and establish existing writer liveness before replacement. Follow the protocol's version advancement and checkpoint it before dependent work.

## Bounded delegation

Resolve role capability from the feature log through actual platform controls. Supply the full target role contract and applicable shared references, the invocation trigger/role/attempt/native context, effective configuration, explicit branch/baseline, artifact paths and versions, approval bases, governing user decisions, latest relevant producer/review outputs, findings/dispositions and bounded evidence. Require the schema's JSON-only wrapper.

For Architect and Reviewer, include the relevant original request or input path and later governing decision references from the existing record. Supply missing references at start or replacement and refresh them when the basis changes. Give the reviewer access to the sources and preserve the approved scope and subsequent decisions.

For a resolved `claude-code` assignment, follow [the Claude guest procedure](claude-guest.md). Give the native guest the invocation and approved context. Coder owns how it finds files and runs the project's checks. Keep the command session reachable. Check the end of the launched CLI before taking conflicting Git ownership, and record its original handoff event with `guest.py record` after confirming delivery. Codex assignments continue through native Codex delegation.

Planner publishes artifacts then returns at document/approval handoffs. Coder publishes normal groups directly and returns its cumulative wrapper at assignment/repair completion, or the approved phase boundary. Validate the actual JSON return and candidate append before recording and publishing the log checkpoint. Saved files/pointers/status text do not replace required returns; recover corrected output from the owner under existing bounds. Use stdin/in-memory checks without routine temporary copies. Before taking Git for a decision/recovery update, obtain a coherent producer yield; ordinary Coder checkpoints need no acknowledgement. Preserve context across checkpoints.

Helpers use their own recorded provider and bounded assignments. An omitted provider resolves to the Orchestrator's platform, including for a guest lead. Let the lead invoke the accepted helper directly where supported. If the lead cannot invoke that route, coordinate the same permitted helper and return its evidence for lead synthesis. Missing models and usage limits pause the affected work for user choice, including helpers.

## Specification loop

- Planner produces requirements first. Route consequential open questions before approval or dependent dispatch. Present the actual version for approval, record `spec-artifact-approved`, and checkpoint before dependent design. Repeat for design then tasks. While Planner is drafting, record every substantive user clarification as `user-change-requested` within the current creation or revision cycle. Preserve `spec_in_progress`, the existing trigger and causal requestor; continue the native context where supported. An earlier completed spec handoff does not make feedback during an unfinished revision a new cycle.
- Material revisions follow the same dependency order from the earliest affected document. Editorial corrections, faithful recording and progress accounting may preserve a real approval basis; do not add unnecessary approvals or edit unaffected documents.
- Record incremental `spec-updated` outputs under `spec_in_progress`. Record the consolidated Planner handoff with the final tasks draft under `spec-updated`, before tasks approval. Remain in progress until approval; unchanged approval establishes `spec_ready`. Pass the same immutable return and subsequent approval context to Architect, without another Planner invocation or duplicated wrapper.
- Record actual Architect review output. Apply the selected assurance and review-disposition policy. Under the default, obtain user disposition of Architect findings before Planner repair, including batch responses. Architect is not the product owner.
- Follow stable finding identities and prior decisions. Respect separate review-cycle limits and stalled-loop gates. Reconsideration goes back to review; material product changes return through Planner and artifact approvals.

## Implementation loop

- Architect acceptance does not authorize initial coding. Obtain and record explicit coding authorization for the accepted scope; honor existing authorization for ordinary in-scope repairs.
- Coder's normal artifact checkpoints require no interim output. Record relevant coordination through typed `coding-updated` details without claiming completion. Preserve active assignment and scope; use `blocked` only when all remaining approved work depends on the blocker. Completed independent work is progress, not remaining independent IDs.
- Require a consolidated `coding-complete` output with complete required tasks/checks or explicit valid dispositions before Reviewer handoff. Do not infer completion from task ordering.
- Record Reviewer output and select follow-up depth under assurance. Routine repairs may proceed under the default policy within scope; product/spec choices, exceptions and new operational authority require user direction.
- Maintain known issues from factual findings and valid dispositions, deriving nonblocking nit deferral directly. Nit-only reviews are accepted at every assurance without a producer bounce, extra approval or cleanup deadline. Do not treat a nonempty known-issues document as automatic rejection, or a recorded issue as authorization to waive it.

For exceptionally large approved phased plans, follow the protocol's explicit scopes, stage assignments and per-stage counters. Basic skips intermediate review and needs no intermediate assignment. Standard/Maximum require the accepted mapped assignment before their Basic/Standard phase reviews. Record phased capability acceptance with tasks approval through a complete capability override, with no extra gate. Intermediate acceptance means readiness for the next phase; only final whole-feature review establishes `code_approved`. Last Coder owns final integration, cumulative reporting and cross-phase final repairs. Earlier phase findings remain visible for final assurance and acceptance.

## Errors, overrides and checkpoints

Use the complete event table and recovery sequence in `workflow-protocol.md`; the executable reducer is `scripts/workflow_protocol.py`. Validate candidate appends and actual document metadata before the associated checkpoint or dependent action.

An override preserves phase and recorded evidence. Update effective fields and append `user-override` atomically. Determine stage sufficiency from all applicable accepted reviews, not the last assurance transition. Unchanged Maximum evidence survives Maximum → Standard → Maximum. Delegate a bounded source/assumption assessment only when needed and record `review-evidence-assessed`; it creates no approval, higher assurance or repair count. Compare in-flight returns against current requirements without changing their original basis. Close real gaps before dependent work; changed work still receives its mandatory review.

Ordinary role failures retain the actual causal requestor and up to three total attempts. Preserve outputs, context and failed-helper identity. At exhaustion obtain direction and record any bounded extra allowance. Model unavailability never authorizes automatic fallback.

For a failed checkpoint push, preserve the commit and local failure evidence, globally pause, and obtain direction. For an interrupted attempt with no recorded result, reconcile Git first and obtain direction if the outcome remains uncertain. Before a user-authorized retry, commit the actual failed-push or uncertain-attempt context and `user-authorization-recorded` update, then make one push carrying both outstanding work and authorization. An uncertain attempt retains its original identity and consumes its allowance without an invented failure or exit code; any retry needs a fresh explicit one-push grant. Determine success from Git. No success receipt, extra commit, second push, or `checkpoint-pushed` event. Another failure is persisted locally immediately and requires new direction. Final checkpoint recovery follows the same rule.

## Finalization and communication

After `code_approved`, present delivered behavior, verification evidence and current known issues for explicit feature acceptance. Only that action authorizes `implementation-complete`; a commit-message request is not acceptance. Finish its checkpoint and push, then generate one conventional squash message reflecting the total final change against the integration baseline. The user performs the final merge manually.

When communicating consequential operational readiness, ground the answer in actual review scope, checks and applicable prior evidence. State any material gaps. Route a bounded applicability question or necessary substantive review to the existing read-only role through the applicable authority and recording path. A gate-related applicability assessment follows `workflow-recovery.md`. Keep operational permission and final feature acceptance separate.

After meaningful phases, summarize what changed, current status, outstanding findings/decisions and the next action. Explain unavailable capabilities or checks accurately. Do not send external messages or start cloud reviews merely because checkpoints are remote.

For a native Codex return, use record-handoff with the actual wrapper JSON once. It derives metadata/state, validates the candidate and checks serialization/readback internally. Never reconstruct the return, request duplicate transport inputs or create routine files. Use workflow-recovery.md for failed/uncertain delivery and bounded applicability assessments, and implementation-phases.md only for exceptional phased work.

## Prospective settings and return continuity

Accepted capability changes apply to subsequent affected work at coherent boundaries. Preserve trigger/role/attempt, original assignment baseline, approvals, task progress, repair allowances and completed evidence. Retain/recover the native context where supported; a necessary replacement is not a new assignment. Helper-only settings affect subsequent helpers without restarting the lead or creating a dispatch ledger. Useful in-flight output remains valid after capability-only changes; review evidence retains its actual starting assurance and is compared with the current gate requirement.

A small missing path, unclear summary or similar reporting defect is corrected in the same assignment before the dependent gate. Reuse applicable artifact checkpoints and checks; no failure event, attempt/cycle increment, empty commit or automatic retest. Genuine execution/unusable-output failures follow workflow-recovery.md. Omitted disposition authority is a proposal, not permission. Preserve consequential evidence and actual user decisions. Recording mistakes are Orchestrator's responsibility.

For a user-authorized external commit on the feature branch, follow the protocol’s Authorized external commits procedure. Check the full SHA and changed-file inventory, record the user’s decision, and verify delivery of the acknowledgment before dependent publication. Resume from the existing stage and approvals.

For an explicitly authorized path-only correction, use the protocol's Authorized feature relocation procedure. Mechanical moves are the narrow exception to Planner artifact ownership; never change document content or historical wrappers.

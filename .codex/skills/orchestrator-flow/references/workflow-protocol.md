# Orchestrator Flow protocol

This is the Codex v2 runtime contract. Read this skill's `VERSION`, never a consumer product version. Claude Code has its own v2 integration with the same protocol and task log; GitHub Copilot and Cursor retain their native contracts, and their v2 updates are deferred. Repository maintenance does not activate this consumer workflow.

Use this reference for normal coordination. Roles read their own contract and `assurance.md`; consult `workflow-recovery.md` for interrupted/failed work, `implementation-phases.md` for an approved phased plan, and `maximum-assurance.md` when the applicable review assurance is Maximum.

## Ownership and inputs

| Role | Ownership |
| --- | --- |
| Orchestrator | User interaction, configuration, initialization, approvals, task log, known issues, log checkpoints and recovery coordination |
| Planner | Requirements, design, tasks, optional research/manual test plan, their artifact checkpoints and handoffs |
| Architect | Read-only specification review |
| Coder | Intentional implementation/test/documentation edits, task completion accounting, artifact checkpoints and cumulative completion |
| Reviewer | Read-only implementation review |

Helpers explore or execute specified checks; they do not intentionally edit project files or publish. All user questions pass through Orchestrator. Orchestrator reads metadata, structured returns and concise mechanical diagnostics, never product patches, source/tests or spec/research bodies. Delegate content questions to the responsible role.

Accept a free-form request, completed proposal/bug-report path, or supported existing spec. Use a lowercase feature identifier separated by hyphens or dots. Honor an explicit user feature directory. Otherwise infer the project specs root from a clearly located proposal (for example `component/.docs/specs/proposal-name.md` implies `component/.docs/specs/{feature}/`); use repository-root `.docs/specs/{feature}/` when no more specific placement is established. Resolve ambiguous placement before initialization. All recorded paths remain repository-root-relative POSIX paths; repository defaults remain at root `.orchestrator-flow.json`. Approved documents and subsequent recorded decisions govern over superseded input wording. Follow the consuming project's instructions and the project-owned coding directives they identify.

## Authorized feature relocation

A path-only move requires explicit user authorization and a 2.1.1+ runtime. Pause/yield writers, reconcile delivery, and perform any required workflow version advancement first. Orchestrator may mechanically move the existing feature folder and explicitly authorized proposal/input files without reading or authoring their bodies. Planner retains content ownership. Keep file bytes, document versions, historical wrappers, checkpoint hashes/trailers, producing/approval references, configuration, native assignment and workflow state intact. Do not restart the run, rewrite published history, add duplicate logs or use junctions.

Append one `feature-relocated` event with actor Orchestrator, requestor User, unchanged status and details `{from_dir, to_dir, user_statement, references, input_moves}`. references cite relevant prior user direction; input_moves is a list of `{from, to}` for source files outside the feature folder, including a proposal moved into the new feature folder (empty when none). Move every tracked feature file through the folder move, including optional research/known issues; do not list them as inputs. Update only top-level feature_dir and the four required document/log refs to the destination. Paths must be contained, canonical relative POSIX paths, with no traversal, symlink escape, overlapping directories or reused location. Preserve the complete old history prefix.

Before publication, validate the candidate with `task-log - --previous <old-authoritative-log> --workspace <repository-root>` while the old authoritative log is still available as validator input (an in-memory replay(previous=...) plus validate_workspace is equivalent and needs no durable snapshot). The candidate must reflect the moved filesystem, including its log at the destination. The mechanical check compares moved regular files against the prior Git blobs using Git checkout filters for pending files; this is content-preserving Git identity, so move files directly without reserialization. It rejects missing/duplicate/unlisted destinations, content/version changes, untracked feature-folder additions and overwritten targets. The relocation gets its own single-event Orchestrator log checkpoint with the new Orchestrator-Log path and normal feature/log/role trailers. Stage only the exact old/new paths. Validate and inspect again after commit; record the attempt, publish once and inspect delivery under the existing failure rules.

Historical checkpoint trailers and wrappers keep their original paths. Helpers resolve each checkpoint's recorded log location and artifact paths; effective current snapshots use the destination. A no-content Planner acknowledgement uses current refs, unchanged versions, no artifact_changes and the original applicable published artifact checkpoint. Cite any pending stage-reentry-requested feedback in causes; this acknowledgement clears feedback without inventing a new draft, version, approval, assignment or artifact checkpoint. Relocation itself does not approve documents or clear product feedback.

## Authorized external commits

After writers have yielded Git ownership, reconcile existing checkpoints and outstanding push attempts. Verify the full object ID, its single parent on the active feature branch's first-parent history after the baseline, and the complete parent-to-commit inventory (paths, statuses, modes and object IDs).

With runtime 2.1.3+, use `accept-external-commit` for an exact user-authorized commit adding, modifying or deleting ordinary regular files, including binaries, mode changes, renames and mixed changes. Git identifies the contents. Compare the inventory with the user's stated scope. Clarify a material discrepancy and delegate read-only content inspection only to resolve a genuine ambiguity. Authoritative log paths, including historical locations, require a genuine log checkpoint. Symlinks and gitlinks are outside this operation.

The 2.1.2+ `accept-spec-input-commit` operation retains its narrower scope. Every change must add a regular `proposal-*.md` or `bugreport-*.md` file inside the feature directory recorded at that commit. The validator checks these blobs for strict UTF-8 text without NUL bytes.

Use `user-authorization-recorded`, actor `User`, requestor `User`, with the current status. Set `kind` to `external_operation`, `operation` to the authorized operation, `decision` to the actual decision, and `scope` to the full resolved commit ID. Preserve the user's exact statement covering the whole commit and relevant event references. Set `limits` to `{"max_attempts": null, "additional_cycles": null, "phase": null}`, and `failed_attempts` and `uncertain_attempts` to `[]`. An unambiguous existing instruction supplies authority. Each separate commit requires its own decision.

Validate the candidate on stdin using `python <skill-dir>/scripts/validate_orchestrator_artifacts.py task-log - --previous <authoritative-log> --workspace <repository-root>`, then write and verify that exact append to the authoritative log. Workspace validation can use this pending grant to prepare its checkpoint.

Acknowledge Git history at the current stage. A passive handoff leaves existing blockers and operational limits in force. Preserve authorship and use existing role handoffs, reviews and approvals for substantive work. When the user requests a specification change, retain any active revision assignment and follow the ordinary Planner revision sequence from the earliest affected artifact. Related entries may share the log checkpoint.

Publish the acknowledgment as a normal Orchestrator log checkpoint. Establish its delivery with `checkpoint_state.py inspect` before dependent Planner or Coder publication. The push helper checks every outgoing producer, including work beneath a later log checkpoint. An already-published input needs no separate push. Preserve the SHA and event range of any intervening local log checkpoint. Reconcile failed or uncertain delivery through the existing bounded recovery procedure.

Across both operations, the last decision for the same SHA in a candidate or checkpoint range governs acceptance at that boundary. Apply the eligibility rules of the operation named by that decision. After delivery, a later denial or deferral governs future reliance. If delivery of the original acknowledgment is uncertain when authority is withdrawn, establish its actual remote ancestry first.

## Configuration and authority

Consumer-root `.orchestrator-flow.json` records `assurance_level` and `capability_defaults` for configured platforms. Each platform maps planner, architect, coder, reviewer and helpers to model/effort assignments. Setup establishes missing defaults. Before Planner runs, present feature recommendations and obtain acceptance of the complete resolved configuration. Record it in the first start event and effective log fields. Feature acceptance leaves repository defaults unchanged; resume uses the feature settings.

Assurance is basic, standard or maximum for the entire feature, independently of capability. Difficulty concerns ambiguity, unfamiliar interfaces and integration; assurance concerns project consequences, exposure, reversibility and user preference. Technical difficulty alone does not select Maximum.

Capability contains the active Orchestrator platform, the role assignments and acknowledged limitations. An assignment's optional `provider` (`codex` or `claude-code`) selects its execution provider. Omission resolves to the active platform, including for helpers owned by a guest lead. `exploration_helpers` selects exploration when present; otherwise `helpers` covers both categories. Resolve model and effort through the selected provider's native controls. `platform_default` means accepted native inheritance, and `not_supported` requires an accepted effort limitation. Obtain direction if the selected settings are unavailable. Intermediate review uses the full Reviewer's resolved provider and model with the accepted mapped effort.

Autonomy controls delegated judgment and user gates independently of Assurance and Capability. The optional repository default is `autonomy_level`. An absent value resolves to Delegated, including when reading a supported older log. Write the accepted effective value explicitly at initialization. A feature override leaves repository defaults intact.

| Autonomy | Planning and coding | Ordinary findings |
| --- | --- | --- |
| `guided` | Individual Requirements, Design and Tasks approvals, then a coding grant after Architect | Repair within existing cycle and stall limits. Consult on consequential alternatives. |
| `delegated` | Delegated planning, then consolidated specification and coding authorization after Architect | Repair while there is a reasonably clear, worthwhile in-scope course. |
| `proactive` | Delegated planning and implementation from the accepted scope after Architect | Choose a defensible in-scope course among viable alternatives. |

All modes require independent Architect and Reviewer work and explicit final user acceptance. Apply overrides prospectively. For an explicit pause that must survive resumption, record the actual user decision with kind `external_operation`, operation `continue-workflow`, and feature name as scope. A later grant resumes the feature. Preserve actual denials, specific authority, and reserved decisions. When progress stalls, change approach if there is a credible and proportionate one, or bring the user the actual decision required. Preserve real repair history, and use existing allowances as reassessment guidance in Delegated and Proactive. User-authorized re-entry opens a fresh Guided allowance for the affected loop.

An explicit `user-override` carries `changes: [{target, previous, new}]`, the user statement and any rationale. Allow only /assurance_level, /autonomy_level, complete /capability, or a complete /capability/roles/{role}. Platform changes replace capability. Reject overlapping targets and false previous values. Append history and update effective fields atomically, then checkpoint.

Capability changes apply prospectively to subsequent affected work. Retain assignment, baseline, completed work, approvals and repair allowances. Continue the native context when supported; otherwise replace it at a coherent boundary without duplicating a writer. Accept useful in-flight output after a capability-only change. Helper-only changes affect subsequent helpers without restarting the lead. No dispatch event, configuration-bound lineage or helper ledger is required.

An invocation is `{trigger_event_id, role, attempt, context_id?}`. Trigger/role identifies the assignment; native context may change; attempt advances for a genuine recorded execution failure, not a setting change or small report correction. Review starting assurance and stage come from the start event's position in history. Returns retain actual assurance; capability changes cannot relabel Basic review work as Maximum.

## Ordinary planning and review

1. Establish the existing checkout's feature branch, integration branch, remote and baseline. Record accepted input and effective configuration, validate the new log with `task-log --new`, then deliver initialization before dispatch.
2. Planner establishes Requirements, Design and Tasks in dependency order. Guided records exact-version approvals before dependent work. During delegated planning, publish meaningful work and use a consolidated return if no intermediate decision or handoff is needed.
3. Record the consolidated handoff with the final tasks draft. Architect reviews those exact artifacts once the applicable gates are met. Pass the same handoff to Architect if Guided tasks approval arrives unchanged.
4. After Architect acceptance, Guided and Delegated record a real coding grant covering the current reviewed plan. Present material decisions and implications at this gate. Proactive cites the accepted standing delegation. For any Coder start, cite the current spec handoff in `source_ref` and the applicable `authorization_ref` (kind `authorization`) or `delegation_ref` (kind `event`); resume-action exposes the derived `coding_basis`. Keep scope limits and express denials binding.

## Adaptive continuation

Use `stage-reentry-requested` for a substantive redirect, including after Reviewer acceptance and before final acceptance. Orchestrator records the real requestor (`User` or `Coder`), `request`, `target` (`Planner`, `Architect`, `Coder`, or `Reviewer`), and applicable `references`. Planner redirects name `earliest_artifact`. A Coder discovery routes to Planner and cites its actual `coding-updated` return. Guided needs actual direction before reopening planning. Record that as `user-authorization-recorded` with kind `external_operation`, operation `resolve-stage-reentry`, scope equal to the redirect event ID and a reference to that event. The causal requestor remains Coder. A denial or deferral closes this redirect. Follow the user's actual direction within the original assignment's authority.

Record requests while work is active. The existing invocation still owns its work and can return. Obtain its ordinary handoff or coherent Coder yield before a new assignment takes ownership, preserving partial work when needed. Start Planner with the request in `references`. An active Planner can handle the request in the same assignment by citing it in the actual return's `causes`. For an in-scope implementation correction or a renewed assessment, cite the redirect in the appropriate ordinary start event's `reentry_ref`. Use the applicable completed handoff for assessment. Superseding a pending redirect requires an actual user request that cites it. Clarifications within an assignment can use the existing scoped user-direction mechanism.

Architect independently checks changed specification content at the applicable Assurance. Use the existing assessment path for a genuinely editorial change where earlier review remains applicable. If Planner labelled a material change editorial, Architect reports the actual issue and Planner records the material correction. Material revisions require the applicable approvals and coding authority. When continuing unfinished Coder work, record `coding-started` with a `continuation_ref` to the original trigger and the same logical invocation. Bind the start to the current plan and authority, and deliver it before dependent writes. A replacement native context receives the cumulative baseline and applicable prior work. A finished assignment followed by a new correction gets a new start.

## Documents and retrieval

Required documents start with a title and `Content version: N` immediately below it. Start at 1; each completed content update increments independently by one and appends meaningful changes/reasons in the final `## Revision History`. Include the initial draft; separate completed updates remain separate versions. Restoring old content creates a new version. No approvals, workflow state, branches or Git metadata belong in document bodies.

Coder may change actual numbered task-checkbox markers outside fenced code only. Report `change_kind: progress` on tasks with equal non-null previous/current versions and the existing approval reference where one applies. Preserve content version, Revision History, Planner producing reference and approval. Mechanical comparison normalizes newlines and those markers only. Other content remains Planner-owned. Later completion never implies earlier tasks completed.

Use `scripts/read_spec_body.py <path> --offset 0 --max-chars 8000`. The result is `{start_offset, next_offset, eof, text}` in decoded newline-normalized character offsets. Continue from next_offset through eof. Discard a truncated chunk and reread its starting offset with a smaller bound; never infer unread lines. Fence-aware retrieval excludes the final Revision History before output, including when chunks split long lines, Unicode or fences. Plain body and explicit --history modes remain available; no read-audit artifact.

Initial Architect and Reviewer reads cover all three complete current bodies. Tasks have no appendices: technical contracts belong in design, empirical evidence in optional research, process history in the log. Research uses Purpose and Scope; Investigations and Findings; Open Questions; Sources and References. It has no content version, Revision History or separate approval gate. Planner owns substantive corrections.

## Compact returns and recording

The four schemas under `wrappers/` are authoritative; `common.schema.json` holds local definitions. Every wrapper has a meaningful summary. Omit irrelevant optional collections/placeholders instead of emitting empty inventories.

| Return | Required core |
| --- | --- |
| Planner | context, output_kind (incremental/consolidated), summary, artifacts, checkpoint_commit |
| Coder | context, summary, artifacts, checkpoint_commit, task_progress, checks; always cumulative |
| Architect/Reviewer | context, summary, reviewed_output_ref, assurance_level, review_scope, accepted, issue_details |

Include applicable changes, causal references, material decisions with reasons, constraints, impacts, questions, dispositions and evidence. Coder's changed/new/deleted files form one cumulative inventory; checks contain actual commands/selections, statuses, useful counts, expected Red outcomes and failures. Do not repeat checks as CLI/test-result inventories. Material non-verification operations belong in the summary or relevant evidence.

Producer checkpoint_commit identifies already-published artifacts, not the containing log commit. Consolidation/report correction without content changes may reuse the applicable checkpoint. An incremental Planner return before any artifact/research exists may have null artifacts/checkpoint and specific blocking questions; no empty commit, approval or review readiness follows. Ordinary clarification still uses draft-first planning.

Embedded reviews reference the source handoff for versions/commit and the review start for prior-review context, stage and initial/follow-up status. Approval context current at review start remains available, including for an earlier phase reviewed after a spec revision. Standalone wrappers use context null; reviews supply reviewed_artifacts, reviewed_commit (nullable), review_kind and reviewed_output_ref null, with actual report/source descriptions instead of invented event references. Repair follow-ups include repair_class, changed_surfaces, scope_reason and meaningful_change.

Keep current findings (including accepted limitations) in issue_details, current responses in dispositions, and repaired identities in unique, disjoint resolved_findings. Preserve earlier reasons/authority/evidence in summary and sources. Unresolved findings cannot vanish. Finding IDs remain S-<first-review-start-id>-<ordinal> or C-<first-review-start-id>-<ordinal>; standalone uses 0.

Structured historical references are `{event_id, kind}`, referring backward to an existing event/wrapper of the declared type. Only schema-declared references are validated; narrative phrases and ordinary numbers are not parsed as history.

For Claude guests, use [the guest recording command](claude-guest.md#handoff-and-stop). For native Codex returns, use `validate_orchestrator_artifacts.py record-handoff - --log <authoritative-log> [--workspace <consumer-root>]` with the actual native wrapper JSON **once**. The helper derives event, next ID, UTC recording timestamp, role, causal requestor and resulting state, embeds the parsed object unchanged, validates the candidate and optional workspace, writes only the authoritative log and checks readback internally. The in-memory API is `prepare_handoff(previous, native_return)`. Commit/push remain separate.

Malformed/pointer/status-only output cannot advance a completion gate. Resolve validation refusals before dependent work. The producer corrects reporting defects in the same assignment before the dependent gate when necessary for validation or reliable use of the handoff. Harmless reporting imperfections are nonblocking and stay in the authentic recorded return. Corrections use no failure event, retry dispatch, repair cycle, empty commit or automatic retest. Actual execution failure, unusable output or repeated inability to return a usable report uses bounded recovery. Valid adverse findings are not execution failure. Recording errors belong to Orchestrator, not the producer; see recovery guidance.

Use UTF-8 stdin. On PowerShell set `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)` before piping literal Unicode JSON. Serialization/readback checks are internal; do not ask agents to supply transport proofs or a second copy. Other validators also accept primary input -, and observations may use stdin when the log comes from a file. Candidate validation uses `task-log - --previous <authoritative-log>`. No routine wrapper files, snapshots or archives; exceptional temporary copies need a concrete tool/recovery necessity, stay outside durable project content and are removed after validated durable recording.

For Orchestrator-authored details, pipe the object `{actor, requestor, event, details}` to `validate_orchestrator_artifacts.py append-entry - --log <task_log>`. It derives metadata and verifies the append.

## State and events

Use exactly these statuses: spec_in_progress, spec_ready, spec_in_review, spec_approved, spec_changes_requested; coding_in_progress, coding_complete, blocked, code_in_review, code_approved, code_changes_requested; implementation_complete.

History has contiguous string IDs, real UTC timestamps, actor, causal requestor, resulting status and exactly one compatible details/wrapper payload. The installation-generated `workflow-version-advanced` event uses Orchestrator as its requestor. Validate candidate append and complete history before checkpoint/dependent work. No persisted pending-action or duplicate state registry.

| Event | Actor / causal requestor | Effect |
| --- | --- | --- |
| spec-creation-started | Planner / User | Initialize once; spec_in_progress |
| spec-revision-started | Planner / User, Coder or Architect | Begin authorized revision; spec_in_progress |
| feature-relocated | Orchestrator / User | Move effective refs only; preserve state, content versions and historical identity |
| stage-reentry-requested | Orchestrator / User or Coder | Remember a substantive redirect while preserving the active assignment |
| spec-updated | Planner / its start requestor | Record actual draft/consolidation; spec_ready only with valid approvals/context |
| spec-artifact-approved | User / Planner | Approve exact version/producing output; enable spec_ready when the final gate is satisfied |
| spec-review-started | Architect / Planner | spec_in_review; initial or required follow-up |
| spec-reviewed | Architect / Planner | spec_approved or spec_changes_requested under actual conditions/current gates |
| review-findings-dispositioned | User / relevant producer or reviewer | One actual decision, including batch findings; no duplicate user-approval event |
| review-evidence-assessed | Architect / Planner or Reviewer / Coder | Exceptional bounded applicability assessment; preserve phase, no new acceptance |
| coding-started | Coder / Planner or User | Start or resume coding under the applicable reviewed scope and authority |
| coding-revision-started | Coder / Reviewer | Repair the active review's scope within current authority |
| coding-updated | Coder / its start requestor | Coordination details only; preserve assignment, or blocked if no independent approved work remains |
| workflow-version-advanced | Orchestrator / Orchestrator | Record compatible forward version advancement and preserve workflow state |
| coding-phase-complete | Coder / its start requestor | Nonfinal scoped completion; coding_in_progress pending phase gate |
| coding-complete | Coder / its start requestor | Whole-feature cumulative completion; coding_complete |
| code-review-started | Reviewer / Coder | code_in_review |
| code-reviewed | Reviewer / Coder | code_approved or code_changes_requested; accepted intermediate phase returns to coding_in_progress |
| user-override | User / User | Preserve phase; apply accepted configuration |
| user-authorization-recorded | User / User | Preserve phase; grant/deny/defer only stated operation and bounds |
| subagent-error | Failed role / its actual start requestor | Preserve phase and genuine failure evidence |
| implementation-complete | Orchestrator / User | Explicit accepted feature; implementation_complete, then deliver checkpoint |

Wrapper acceptance strings remain true, false, conditional. Open must-fix conditions yield false; remaining lesser acceptance conditions yield conditional; nits alone yield true at every assurance. An outstanding explicit user request to fix, clarify or reconsider a nit is a remaining condition. Both unresolved results use changes_requested, not an extra conditional state. Actual user decisions can close conditions; changed work still needs its required review.

## Findings, checks and implementation

Apply `assurance.md` before deciding remediation. Dispositions support fix, defer, accept_limitation, reject, reconsider and clarify with rationale. Omitted authority is a proposal, not permission. User disposition events record the actual decision; later returns cite it. Policy authority cannot override a contrary user instruction or waive must-fix. A fix response is intent until review resolves the finding.

Nits are nonblocking by default. Derive their default deferral and concise known issues directly from review/policy; no producer bounce or extra approval solely for nits. If the user explicitly requests a fix, record that actual decision through review-findings-dispositioned and use the existing repair path and allowances. Keep the decision's user authority through matching producer responses until follow-up review resolves the work. Do not invent a cleanup deadline. Required review work, evidence, tasks and checks remain necessary. Acceptance ends the loop without polishing or an unnecessary limit prompt.

With current coding authority, Coder executes the approved concrete design/tasks with separate Red/Green stages at every level. Planner defines coherent behavioral steps, natural groups, documentation, and evidence-aware Test-Maintenance and final Verification under `assurance.md`. Helpers explore/run tests; Coder owns edits and interpretation. Basic/Standard reuse fresh applicable results and check at meaningful integration boundaries; Maximum retains comprehensive fresh review work.

Ordinary Coder checkpoints need no interim wrapper or acknowledgement. coding-updated records meaningful coordination using invocation, summary, relevant progress/blockers/references and optional scope. Record yielded true only for an actual coherent yield; absence means false. Completed independent tasks are progress, not remaining independent IDs. Completion requires every actual required task/check or valid explicit exception. The cumulative return covers the original assignment baseline, including pre-interruption work.

## Checkpoint cadence

Planner publishes each substantive draft/revision/research update before returning. Coder publishes natural approved groups, meaningful partial work and completion/repairs. Orchestrator separately validates, commits and pushes actual log updates and its known-issue/configuration changes. Related events may share a logical log checkpoint; never batch away completed drafts or gates. Describe Red/incomplete work accurately. Ordinary checkpoints, polls and successful pushes create no events.

Serialize Git ownership through the active producer and coherent yields. Before Orchestrator takes Git for an asynchronous decision/recovery, pause/yield the producer. Helpers never publish. Stage only owned changes; for wholly owned paths an explicit `git commit --only ... -- <paths>` can exclude unrelated staged files. Mixed files require owned hunks or direction. Orchestrator delegates content inspection; it sees names/statuses and concise checks. Never force-push, discard unrelated work or merge.

Every checkpoint has Orchestrator-Feature, Orchestrator-Checkpoint (artifacts/log), Orchestrator-Role. Producer artifacts also have Orchestrator-Invocation: <trigger>/<role>/<attempt>, and Orchestrator-Phase when applicable. Log commits have Orchestrator-Log and a contiguous Orchestrator-Events range. Artifact-only commits omit log/event ranges. Orchestrator may publish its own artifact-only change without a delegated invocation. No dispatch trailer and no containing commit's own hash in events.

Before each push, record attempt identity using `checkpoint_state.py attempt`; it writes local Git-metadata evidence only. After failure use failure, preserve the commit, globally pause and follow `workflow-recovery.md`. A commit failure blocks dependent work. Success is established by Git inspection, not a success receipt. Runtime utilities do not dispatch agents, commit, push or merge.

## Known issues, completion and compatibility

Orchestrator derives known-issues.md from applicable unresolved findings and valid dispositions, including default nit deferral. Include ID, impact, severity, response/reason, sources and useful workaround/revisit conditions. Distinguish possible future work from accepted limitations with no planned fix. Remove fixed entries; rejected/historical resolutions remain in history/Git. Listing an issue does not grant permission.

After whole-feature code approval, present delivered behavior, verified results and limitations for explicit user acceptance. Record implementation-complete, deliver its checkpoint, then supply one conventional squash message describing the total change relative to the integration baseline. Include useful grouped implementation/spec/documentation/test coverage and evidence-backed results; no invented counts. The user merges manually. A commit-message request is not completion authority. After completion only necessary checkpoint recovery and explicitly authorized path-only relocation are allowed.

A released reader supports logs from 2.0.0 through its own version within major 2. Stop before mutation for missing, pre-2, other-major or newer writer versions. Reconcile delivery, unrecorded approvals/returns and actual role liveness first. When the installed version is newer and compatible, run `validate_orchestrator_artifacts.py advance-version <authoritative-log> --workspace <consumer-root>`. If an assignment is active, supply `--invocation paused` or `--invocation not_started` only when verified. The writer appends one `workflow-version-advanced` event with `from_version` and `to_version` and updates `workflow_version` in the same validated change. Append any subsequent accepted new-version configuration after the transition and include it in the same normal Orchestrator log checkpoint when applicable. Deliver the checkpoint before dependent dispatch. Equal versions continue normally. Recognized historical data retains its meaning. Unknown stored fields are ignored during processing and preserved in the raw history. New entries are validated strictly.

Continue a whole feature in another host at a coherent role boundary. Use the existing log and delivery inspection for any unfinished work. Record the user's accepted complete `/capability` override. Re-resolve host-relative assignments against the new active platform and retain explicit providers unless the user changes them. Transfer workflow state through the log and checkpoints. Native execution handles remain with the originating harness.

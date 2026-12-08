# Focused v2 validation (Codex and Claude Code)

Install the shared `scripts/requirements.txt` once in the Python environment used for the workflow helpers, then run from the source checkout:

```sh
python -B -m unittest discover -s tests -v
```

On a macOS checkout, use the Claude skill's git-ignored venv: create it with `python3 -m venv .claude/skills/orchestrator-flow/.venv`, install the requirements with its `bin/python -m pip install -r .claude/skills/orchestrator-flow/scripts/requirements.txt`, and run `.claude/skills/orchestrator-flow/.venv/bin/python -B -m unittest discover -s tests -v`.

These development tests remain in the repository's `tests/` directory. Each v2 skill runs through a directory symlink into this checkout. The scenario suites exercise the shared runtime through the Codex copy, and parity tests compare it with the Claude copy. Test Git operations use temporary repositories with local bare remotes. The shared validators' `record-handoff` and `advance-version`, and Claude's `claude_log.py record-return` and `append-entry`, write the selected authoritative log with candidate and readback checks. Checkpoint attempt/failure commands retain their local Git-metadata journal writes. GitHub Copilot and Cursor retain their committed native implementations.

For the opt-in Codex-hosted launcher test, choose the intended native sign-ins and model/effort values explicitly. Pass `--claude-bin` if the CLI is outside PATH. On Windows the harness creates a disposable sibling of the maintenance checkout so the fixture inherits ordinary repository permissions.

```text
python -B tests/native_codex_guest.py --claude-model <full-claude-model-id> --claude-effort <effort> --codex-model <codex-model-id> --codex-effort <effort>
```

The fixture runs the four guest roles on a small disposable feature, provides its own explicit approvals, and verifies real artifact delivery, handoffs and implemented behavior. It exercises a default-to-Codex explorer and an explicitly selected Claude runner. Use `--from-seeded-spec` or `--from-authorized-spec` to isolate later roles with fixed specification inputs, or `--cancellation-only` for a native stop with an active check child. The tests use the installed local CLIs and their existing first-party sign-ins. They run no feature in the maintenance checkout.

For the opt-in Claude-hosted launcher test, use the Claude skill's venv interpreter (`.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere) and choose the models explicitly. Pass `--codex-bin` or `--claude-bin` if a CLI is outside PATH. The harness also creates its disposable checkout as a sibling of the maintenance checkout.

```text
<skill-python> -B tests/native_claude_host.py --codex-model <codex-model-id> --codex-effort <effort> --claude-model <claude-model> --claude-effort <effort>
```

It runs the four roles as real Codex guests through `codex_guest.py` and records each actual return with `claude_log.py record-return --guest-output`. Planner uses an explicitly selected Codex explorer. Coder and Reviewer use a runner whose provider defaults to Claude Code. A read-only Architect witnesses a denied write. `--controls-only` steers a running Coder to a coherent yield, records its coordination report, resumes the same thread and stops it during an active command. `--from-seeded-spec` and `--from-authorized-spec` isolate later roles. Set `FLOW_KEEP_FIXTURE=1` to keep the fixture for inspection.

For Claude-hosted Orchestrator-driven coverage, `tests/native_claude_orchestrator.py setup` creates a disposable consumer from the live Claude seed with a completed proposal, a local bare remote and project-level links to this checkout's skill and agents. `setup --from-codex-log 2.1.3` instead creates a delivered Codex-hosted log at that earlier version, ready for coding, for version advancement and host continuation. `say <consumer> -` sends one user message from stdin to a real headless Claude Code Orchestrator session and returns when it waits for the user. The tester reads what the Orchestrator presents and supplies each decision; the driver decides nothing.

For a Claude lead whose helpers select Codex, `<skill-python> -B tests/native_claude_lead_helpers.py setup [--seconds N]` creates a disposable consumer beside the checkout. It holds a delivered log at `spec_in_review`, with a native Claude Architect and Codex `helpers` and `exploration_helpers`. Two probes sit beside the repository: `slow_check.py` exits 7 after `--seconds`, and `marker_check.py` writes `stop-marker.txt` after `--seconds`. Setup writes and prints `fixture.json` with the paths, the Architect invocation and this platform's probe commands. `prompt wait <consumer>` and `prompt stop <consumer>` print the `flow-architect` prompt for each test. Start the real `flow-architect` in the background with that prompt from a Claude Code session, then wait for its return or stop it with TaskStop. `inspect <consumer>` then reports, read-only, the launcher, App Server and probe processes descended from this consumer's launchers, other matching processes that may be survivors or another run's, the marker, the working tree and the log checkpoint's delivery.

For Codex-hosted Orchestrator-driven coverage, start a real Codex session in a disposable consumer checkout with a local bare remote and a multi-file feature. Let Codex resolve the assignments, prepare each launch, record the fixture's explicit decisions in order, and drive genuine Claude role turns through final acceptance. Give Coder the approved task scope and let it discover the files and checks. Verify the delivered history and run the consumer's actual verification command in that fixture.

For native agent execution, use the separate [live test kits](live/README.md): the managed Codex kit and a short Claude Code native test, sharing their inputs. The Codex kit's master prompt delegates non-application bootstrap setup, twelve feature runs including initial application creation, scripted decisions, feature-specific local chats, and evidence collection in fresh disposable repositories. Maintaining the kit does not launch those runs or authorize cleanup. Live results remain separate from this suite's recorded-history and helper evidence.

| Suite | Evidence |
| --- | --- |
| `test_protocol.py` | Complete histories across Assurance and Autonomy combinations; the optional `exploration_helpers` assignment (absent, present, role-level override, add/remove through `/capability`); a log written by the current version; expected resume actions at each delivered happy-path boundary; completed-Coder cumulative-output recovery; versions, material/nonmaterial approvals, references, complete capability overrides preserving assurance, cycle gates, checks and compatibility. |
| `test_recovery_and_reviews.py` | Spec/code repair pairs, lower-level limits, Maximum stalled-loop protection, required classification context in review wrappers, settled findings, helper/role attempt limits, helper-failure attribution to `helpers` or `exploration_helpers` (required once both are configured, and unaffected by changes to the other assignment), scoped blockers, evidence reuse, feedback within ongoing User/Architect-requested Planner revisions, assurance increases during initial Architect/Reviewer work, and uncertain-attempt schema/default semantics. |
| `test_relocation.py` | Nested initial placement; authorized active relocation preserving captured wrappers, versions, approvals, assignment and published historical checkpoint paths; unchanged Planner feedback acknowledgement; path/traversal rejection. |
| `test_checkpoint.py` | Commit failure; push/retry failure and interruptions; fresh authorization for uncertain attempts without invented failures; stale/mismatched/consumed authorization rejection; authorization committed before one push; no successful-delivery receipt; failed and interrupted final-checkpoint recovery; Git metadata discovery; delivery helpers operating with unrelated staged and unstaged changes; journal records left by an earlier run of the same feature (on another branch, on a recreated branch, or with commits missing locally) ignored while the current run's own failures still block. |
| `test_distribution.py` | Recorder behavior, schemas and examples in-process; the linked canonical VERSION; setup failures for missing or flattened VERSION resources; current-body reader and actual checkbox completion. |
| `test_runtime_parity.py` | Byte-identical shared runtime files (and executable bits) in every v2 integration, and a shared-file list covering the Codex runtime; each integration's real relative VERSION/templates links, their Git symlink mode once tracked, and its own validator CLI on fixtures and examples from a foreign working directory. |
| `test_heterogeneous_delegation.py` | Compatible version advancement, host-relative and explicit provider assignments, same-provider intermediate Reviewer, unchanged Coder coordination payloads, guest return attribution, role permission flags and best-effort CLI stop. |
| `test_claude_hosted_delegation.py` | The Claude-hosted Codex launcher against a scripted App Server: full-access writer and read-only reviewer threads whose approvals go to the client, which accepts only its own helper tool, accepted model/effort and served-settings checks, resume only for the same assignment, only the dispatched turn's final message as the return, correction turns for invalid or mis-attributed returns, declined and surfaced approval and input requests, steer and stop controls, coordinated Codex helper evidence, the guest's MCP helper routing to each provider, the native Claude helper launch, and `record-return --guest-output`. |
| `test_claude_runtime.py` | Claude startup check (running version against the minimum, the app's source, unknown versions, venv health with setup commands, only the overrides that defeat per-call choices, always exit 0); transcript recorder over sanitized real transcript skeletons (final-text and `SubagentHandback` forms, coordinator/peer continuations, unfinished and truncated runs, unusable reports, altered inline text, duplicates against the lead's latest return, large and Unicode returns, session/project discovery, the agent ID in the summary, and a lead waiting on a helper that runs in the background reported as still working); `find-agent` from start-prompt markers, including a rerun's lead listed before an earlier run's lead with the same invocation; coordination reports recognized without a flag; validated Orchestrator entries; the skill's explicit-only invocation, its confirm-first section for a start without the command (free of the placeholders Claude Code substitutes), and the agents' names and native tool restrictions. |
| `test_implementation_phases.py` | Ordinary/final acceptance boundaries; Basic without unused intermediate capability; assurance escalation; phase plans bound to tasks revisions/approvals; repair starts bound to the active review scope; stage repair counts; earlier-phase catch-up and final-assurance treatment of phase findings with whole-feature final repairs. |

The suite also checks same-version progress and preserved approval/provenance, actual Git content comparisons, no-artifact Planner returns, typed coordination without completion, stdin candidate validation, exact bounded-body reconstruction, artifact-only delivery after a delivered log, metadata pagination, and evidence sufficiency after lowering/restoring assurance. Examples with orchestration references illustrate the declared interfaces; validate full relationships in the complete-history fixtures and scenario tests. Example commit hashes are illustrative. They are not consumer feature logs or claims of real published artifacts.

Continuation and recovery coverage checks prospective settings at approved-document boundaries, helper-only overrides, unchanged assignment/approval/attempt accounting, in-flight review assurance and bounded genuine failure recovery. Recording tests feed one actual wrapper, preserve literal Unicode through stdin/PowerShell, derive correct events and causal requestors, and detect concurrent modification or failed readback. Small correction tests keep the same assignment and published artifacts. Git tests validate logical invocation/phase provenance and allow corrected returns to reuse their earlier applicable checkpoints. No test claims to prove an agent captured the actual native response or reported every failure.

The Codex kit's [deterministic phase inventory](live/codex/scenarios.md#deterministic-phase-coverage) maps proposal requirements to specific tests and records missing behavioral coverage as corrections-work dependencies. A whole-suite pass does not establish absent reasoning-mapping or Maximum intermediate-limit cases. Native phased execution remains Deferred/Not run in this kit revision. Record the exact tested runtime source and results separately from the source used for the kit or installed skill.

Each v2 integration's VERSION and templates link checks must pass. Resource tests use those existing links and do not need permission to create additional symlinks. Broken or flattened links remain setup errors; follow the repository's clone-and-symlink guidance to repair them.

## Opt-in cross-host continuation

Run this single disposable feature only when explicitly requested. The controller uses genuine native Orchestrator sessions and supplies the user decisions at their actual gates. This procedure is independent of the release proposal, ordinary test discovery, CI and the twelve-case live kit.

### Recommended model and effort settings for future runs

| Host | Model | Reasoning effort |
| --- | --- | --- |
| Codex, including the fresh return session | GPT-6.2 Sol (`gpt-6.2-sol`) | Medium |
| Claude Code | Sonnet (`sonnet`) | Medium |

Prefer **High** reasoning effort for Luna delegates. Use **Extra High** or **Maximum** when the assignment warrants deeper reasoning and the native client supports that effort for the selected model. Economize primarily by choosing a capable, lower-cost model. Give each delegate enough reasoning effort for its work.

All model and effort settings are configurable. These recommendations apply to the opt-in test. Select the actual settings before launch and use the applicable native controls and recorded workflow decisions for later changes.

### Settings used in the successful validation

The successful recovery and both host transitions used GPT-6.2 Sol at Medium for the Codex Orchestrators and Sonnet at Medium for the Claude Code Orchestrator. The demonstrated delegates included GPT-6 Luna at Low for the recovered Planner and Coder, GPT-5.6 Luna at Low for the Reviewer, and Haiku at Low for the Claude Code Planner and Architect. The validation evidence covers those actual assignments. [Native validation record](../.docs/v2.3.0/candidate-validation.md#recovery-of-the-same-disposable-feature)

### Preflight and setup

1. Use both local clients with their existing first-party sign-ins, Python with the helper requirements, the Claude skill venv, and Git that can publish to a local bare remote. Use a disposable parent accessible to both native clients. Choose Basic Assurance for this fixture. The model and effort placeholders in the invocation examples represent the settings selected for the run.
2. Confirm Codex's existing installed skill resolves to this checkout. After setup, confirm the fixture's Claude skill resolves to this checkout and the copied Claude agents match its definitions. Resolve the skill directory before checking its linked VERSION and helper paths, especially through a Windows junction. Each session should identify the resolved skill path, version and interpreter before its first dependent action. Check that the native client supports a fresh local session, separate user turns with the selected settings, and a clean exit when idle. Confirm local bare-remote access before delegating work. A standalone Codex CLI started inside Desktop on Windows can inherit an incompatible packaged-Core launch selector. See the [previous controlled diagnosis](../.docs/v2.2.0/codex-hosted-validation.md#earlier-windows-launch-context-investigation).
3. Create the fixture from this checkout.

   ```text
   python -B tests/native_claude_orchestrator.py setup --parent <disposable-parent>
   ```

   The driver prints the consumer path. The default feature is `v0.2.0-line-filter` and its input is `.docs/specs/v0.2.0-line-filter/proposal.md`. Use the normal setup, which leaves the workflow log absent. The consumer's parent contains its bare origin and controller evidence.

### Codex session control

The successful validation drove the local Codex App Server over stdio with a private controller. The interactive Codex CLI commands below are an alternative native control path. An agent-operated run can use the [existing App Server transport](../.codex/skills/orchestrator-flow/scripts/codex_app_server.py) or an equivalent client.

The validated Codex threads used a `workspace-write` sandbox with the disposable fixture’s parent as a writable root so the local bare origin was accessible. Network access was disabled, approvals were `on-request`, and `features.multi_agent_v2` was enabled. Whether native delegation requires that flag remains unverified. [Independent re-review](../.docs/v2.3.0/review-reconciliation-claude.md#remaining-observation)

- Open each fresh Codex session with `thread/start` in the exact consumer checkout. Pass configurable model and effort settings and record the reported values and session ID. Use `thread/resume` for authorized recovery of the same conversation, including an authorized change of model or effort. Start the return-to-Codex session as a fresh conversation.
- Send separate `turn/start` messages at the actual workflow gates and handle native approval requests within the fixture’s authority. Allow turn deadlines suited to the delegated work, especially longer Coder turns. After an interruption, reconcile delivery and liveness before resuming.
- Confirm the checkpoint was delivered and writers are inactive before closing a session for handoff. Keep native session and controller evidence outside the consumer repository.

### Adaptive continuation exercise

For v2.4.0 use a normal unseeded disposable feature and select Delegated. End the first native host session at a delivered, independently reviewed material correction awaiting renewed coding authorization. Prefer a real Coder discovery from a concrete implementation witness, with completed or partial work and a dependency change that reorders unfinished tasks. If the first host returns with a real finding that follows a different in-scope route, retain that evidence and adapt the exercise to cover the unresolved behavior.

Resume the same feature from Git and its log in the other native host. Give the genuine host and model decision, confirm the revised scope is presented and no writing starts before authorization, then grant coding and verify cumulative independent review and final delivery. Record actual settings, role returns, checkpoint IDs, and the results verified from Git. The older Guided procedure below remains available for testing its document gates.

### Controller sequence

Use the same checkout, integration baseline, feature branch and authoritative log throughout. Use gate-specific decisions based on actual prompts and results, adapting the [live kit decision prompts](live/codex/prompts/test-decisions.md). For the proposal clarification, select case-sensitive literal matching. Use Guided for the historical three-session gate exercise and explicitly select host-relative assignments supported by each incoming host. Only the test decisions described here are delegated.

| Session | Invocation and stopping boundary |
| --- | --- |
| Fresh Codex | Use the session controls above or start the interactive CLI with `codex -C <consumer> -m <codex-model> -c 'model_reasoning_effort="<codex-effort>"'`. Invoke the installed Orchestrator Flow skill with the feature proposal. **Before initialization, instruct it to record and deliver the actual requirements approval, then pause before dispatching design.** Repeat the instruction with the approval. Confirm delivery and that Planner and helpers are idle before closing the session. |
| Fresh Claude Code | Send an explicit `/orchestrator-flow` resume request with the feature and log location. For each actual controller message, use `python -B tests/native_claude_orchestrator.py say <consumer> - --model <claude-model> --effort <claude-effort>` with the message on stdin. The first call creates this fixture's Claude session. Accept and deliver the complete host capability override, then proceed through design, tasks and Architect acceptance. Confirm the resulting checkpoint is delivered and stop at the coding authorization gate with no active writers. |
| Fresh Codex | Start a distinct conversation in the same consumer using the chosen Codex control path. Invoke the skill to resume from the feature and log. Accept and deliver the complete override back to Codex, authorize coding, and obtain authentic Coder and independent Reviewer returns. Give explicit final test acceptance and verify delivery before closing the session. |

Native Orchestrators and roles perform workflow operations through their existing contracts. Tell a successor where to find the feature and log, and supply actual liveness observations if needed. The controller must never manually repair authoritative workflow artifacts or log state, reconstruct native role returns, or supply a substitute conversation handoff to make a transition succeed.

At a controller decision, have the session end its turn with the actual question when its roles are idle. A pause is an explicit instruction for the disposable run at a normal boundary. If a host has already dispatched dependent work, record the missed boundary and let the producer reach a coherent stop.

### Evidence and limitations

At each stop, use the candidate's read-only `checkpoint_state.py inspect` and `resume-action` with actual observations. Check delivered log and artifact checkpoints against the bare origin, verify native role and helper inactivity, and retain the session IDs and Git commit IDs outside the consumer. At the final tip compare the delivered boundary histories with the exact prefixes of the final log. Confirm both accepted host overrides, unchanged feature identity and integration baseline, applicable approved versions, authentic role returns, and the original approvals without repetition. Run `task-log <log> --workspace <consumer>` and the consumer's actual test command independently.

Record the exact candidate, effective settings, both transitions and final delivery. Label controller decisions as delegated test decisions. If an environment or native control blocks the sequence, record the last demonstrated boundary, missing evidence and the reason. Keep the fixture and evidence available for review. A seeded log, a guest-role run or a passing consumer test alone does not establish cross-host continuation.

## Codex contract walkthrough

Review these instruction-level behaviors alongside the executable histories. The suite does not launch a native Codex client. Native delegation/session continuity, repository-default loading, and an agent's classification judgment require separate observation; the tests validate recorded artifacts and helper behavior. Checkpoint fixtures select files and commit/push explicitly, so they do not prove an Orchestrator selects the correct files or Git commands. The suite does not launch Claude Code either: the Claude contracts state the same behaviors natively, and Claude-specific behavior (agents started with the accepted model and effort, continuation by agent ID, transcript recording, background operation, permission modes) needs a separate native run.

| Situation | Expected behavior |
| --- | --- |
| Start and delegate | Load the full applicable role contract and use actual subagents. |
| Capability unavailable | Pause affected work for accepted native configuration or wait; no virtual role or model fallback. |
| Requirements returned | Record incremental output; checkpoint; obtain approval of the exact version before design. |
| Planner blocked before any artifact | Permit a genuine incremental questions-only return with null checkpoint; no empty commit, artifact approval or review readiness. Ordinary clarification stays draft-first. |
| Natural coding group | Coder publishes artifacts and concise progress/check evidence, continues the assignment, and returns no mandatory interim wrapper or acknowledgement. |
| Required handoff | Pass the actual JSON once to record-handoff; it derives metadata/state and validates/records unchanged values internally. Recover clipped native output before attributing a producer failure. |
| Accepted capability continuation | Apply current settings to subsequent work at a coherent boundary, preserving assignment, approvals, attempts and cumulative baseline. Helper-only changes affect subsequent helpers without restarting the lead. |
| Reporting correction or failure | Small corrections use the same assignment without failure events, empty commits or retests. Genuine unusable output/execution failure uses bounded recovery from actual invocation evidence. Recording errors are not producer failures. |
| Truncated spec read | Retry the chunk's starting character offset with a smaller bound; claim completeness only after the full current body is retrieved. |
| Final tasks draft | Record consolidated Planner context before tasks approval; unchanged approval enables Architect without another return. Changed artifacts/decisions follow the applicable approval path. |
| Nit-only review | Accept by default at every assurance and derive known issues without a repair/disposition bounce; an explicit user repair decision uses the existing repair path and retains its authority through producer responses. Missing required work/checks still block. |
| Feedback during a Planner revision | Apply feedback in the same drafting cycle; preserve trigger/requestor and continue native context where supported. |
| Basic/Standard repair | Apply actual project consequences and impact scope; check source/assumption changes before evidence reuse. |
| Maximum repair | Perform comprehensive current-body/source/traceability review and active revalidation; preserve useful context. |
| Assurance increased during review | Record the actual invocation basis, then require catch-up review before dependent work, including after the first review. |
| Maximum → Standard → Maximum | Reuse sufficient applicable accepted evidence; changed work/assumptions receive bounded applicability assessment or necessary review. |
| Phased feature | Basic skips intermediate review; Standard/Maximum use recorded lower stage settings and separate allowances; last Coder integrates and repairs the full feature. |
| Coder helpers | Exploration/test execution only, accepted capability, stable work during tests, concise actual results and failure category; Coder owns all intentional edits. |
| Resume with artifact checkpoints | Inspect Git metadata and native evidence in bounded batches; recover the owner before replacing it. Coder reconstructs its original cumulative baseline, including reversals and historical versus new checks. |
| Interruption or failed push | Recover output/liveness and reconcile Git first; a failed push globally pauses workflow work. |
| Push outcome remains uncertain | Preserve attempt identity; commit a fresh one-push user authorization with uncertain context before retry. No invented failure or replenished allowance. |
| Final acceptance | Obtain explicit feature acceptance, deliver the completion checkpoint, then provide the total squash message. No success receipt or agent merge. |

A live client/account must still expose the configured native controls and permissions. Validators check records and correspondence, not whether a model's factual research is true or a provider honored an unavailable setting. Leads remain responsible for verifying those claims.

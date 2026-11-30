# Focused v2 validation (Codex and Claude Code)

Install the shared `scripts/requirements.txt` once in the Python environment used for the workflow helpers, then run from the source checkout:

```sh
python -B -m unittest discover -s tests -v
```

On a macOS checkout, use the Claude skill's git-ignored venv: create it with `python3 -m venv .claude/skills/orchestrator-flow/.venv`, install the requirements with its `bin/python -m pip install -r .claude/skills/orchestrator-flow/scripts/requirements.txt`, and run `.claude/skills/orchestrator-flow/.venv/bin/python -B -m unittest discover -s tests -v`.

These development tests remain in the repository's `tests/` directory. Each v2 skill runs through a directory symlink into this checkout. The scenario suites exercise the shared runtime through the Codex copy, and parity tests compare it with the Claude copy. Test Git operations use temporary repositories with local bare remotes. The shared validators' `record-handoff` and `advance-version`, and Claude's `claude_log.py record-return` and `append-entry`, write the selected authoritative log with candidate and readback checks. Checkpoint attempt/failure commands retain their local Git-metadata journal writes. GitHub Copilot and Cursor retain their committed native implementations.

For the opt-in Codex-hosted launcher test, choose the intended native sign-ins and model/effort values explicitly. Pass `--claude-bin` if the CLI is outside PATH.

```text
python -B tests/native_codex_guest.py --claude-model <full-claude-model-id> --claude-effort <effort> --codex-model <codex-model-id> --codex-effort <effort>
```

The fixture runs the four guest roles on a small disposable feature, provides its own explicit approvals, and verifies real artifact delivery, handoffs and implemented behavior. It exercises a default-to-Codex explorer and an explicitly selected Claude runner. Use `--from-seeded-spec` or `--from-authorized-spec` to isolate later roles with fixed specification inputs, or `--cancellation-only` for a native stop with an active check child. The tests use the installed local CLIs and their existing first-party sign-ins. They run no feature in the maintenance checkout.

For Orchestrator-driven coverage, start a real Codex session in a disposable consumer checkout with a local bare remote and a multi-file feature. Let Codex resolve the assignments, prepare each launch, record the fixture's explicit decisions in order, and drive genuine Claude role turns through final acceptance. Give Coder the approved task scope and let it discover the files and checks. Verify the delivered history and run the consumer's actual verification command in that fixture.

For native agent execution, use the separate [live test kits](live/README.md): the managed Codex kit and a short Claude Code native test, sharing their inputs. The Codex kit's master prompt delegates non-application bootstrap setup, twelve feature runs including initial application creation, scripted decisions, feature-specific local chats, and evidence collection in fresh disposable repositories. Maintaining the kit does not launch those runs or authorize cleanup. Live results remain separate from this suite's recorded-history and helper evidence.

| Suite | Evidence |
| --- | --- |
| `test_protocol.py` | Complete histories across assurance/policy combinations; the optional `exploration_helpers` assignment (absent, present, role-level override, add/remove through `/capability`); a log written by the current version; expected resume actions at each delivered happy-path boundary; completed-Coder cumulative-output recovery; versions, material/nonmaterial approvals, references, complete capability overrides preserving assurance, cycle gates, checks and compatibility. |
| `test_recovery_and_reviews.py` | Spec/code repair pairs, lower-level limits, Maximum stalled-loop protection, required classification context in review wrappers, settled findings, helper/role attempt limits, helper-failure attribution to `helpers` or `exploration_helpers` (required once both are configured, and unaffected by changes to the other assignment), scoped blockers, evidence reuse, feedback within ongoing User/Architect-requested Planner revisions, assurance increases during initial Architect/Reviewer work, and uncertain-attempt schema/default semantics. |
| `test_relocation.py` | Nested initial placement; authorized active relocation preserving captured wrappers, versions, approvals, assignment and published historical checkpoint paths; unchanged Planner feedback acknowledgement; path/traversal rejection. |
| `test_checkpoint.py` | Commit failure; push/retry failure and interruptions; fresh authorization for uncertain attempts without invented failures; stale/mismatched/consumed authorization rejection; authorization committed before one push; no successful-delivery receipt; failed and interrupted final-checkpoint recovery; Git metadata discovery; delivery helpers operating with unrelated staged and unstaged changes; journal records left by an earlier run of the same feature (on another branch, on a recreated branch, or with commits missing locally) ignored while the current run's own failures still block. |
| `test_distribution.py` | Recorder behavior, schemas and examples in-process; the linked canonical VERSION; setup failures for missing or flattened VERSION resources; current-body reader and actual checkbox completion. |
| `test_runtime_parity.py` | Byte-identical shared runtime files (and executable bits) in every v2 integration, and a shared-file list covering the Codex runtime; each integration's real relative VERSION/templates links, their Git symlink mode once tracked, and its own validator CLI on fixtures and examples from a foreign working directory. |
| `test_heterogeneous_delegation.py` | Compatible version advancement, host-relative and explicit provider assignments, same-provider intermediate Reviewer, unchanged Coder coordination payloads, guest return attribution, role permission flags and best-effort CLI stop. |
| `test_claude_runtime.py` | Claude startup check (running version against the minimum, the app's source, unknown versions, venv health with setup commands, only the overrides that defeat per-call choices, always exit 0); transcript recorder over sanitized real transcript skeletons (final-text and `SubagentHandback` forms, coordinator/peer continuations, unfinished and truncated runs, unusable reports, altered inline text, duplicates against the lead's latest return, large and Unicode returns, session/project discovery, the agent ID in the summary, and a lead waiting on a helper that runs in the background reported as still working); `find-agent` from start-prompt markers, including a rerun's lead listed before an earlier run's lead with the same invocation; coordination reports recognized without a flag; validated Orchestrator entries; the skill's explicit-only invocation, its confirm-first section for a start without the command (free of the placeholders Claude Code substitutes), and the agents' names and native tool restrictions. |
| `test_implementation_phases.py` | Ordinary/final acceptance boundaries; Basic without unused intermediate capability; assurance escalation; phase plans bound to tasks revisions/approvals; repair starts bound to the active review scope; stage repair counts; earlier-phase catch-up and final-assurance treatment of phase findings with whole-feature final repairs. |

The suite also checks same-version progress and preserved approval/provenance, actual Git content comparisons, no-artifact Planner returns, typed coordination without completion, stdin candidate validation, exact bounded-body reconstruction, artifact-only delivery after a delivered log, metadata pagination, and evidence sufficiency after lowering/restoring assurance. Examples with orchestration references illustrate the declared interfaces; validate full relationships in the complete-history fixtures and scenario tests. Example commit hashes are illustrative. They are not consumer feature logs or claims of real published artifacts.

Continuation and recovery coverage checks prospective settings at approved-document boundaries, helper-only overrides, unchanged assignment/approval/attempt accounting, in-flight review assurance and bounded genuine failure recovery. Recording tests feed one actual wrapper, preserve literal Unicode through stdin/PowerShell, derive correct events and causal requestors, and detect concurrent modification or failed readback. Small correction tests keep the same assignment and published artifacts. Git tests validate logical invocation/phase provenance and allow corrected returns to reuse their earlier applicable checkpoints. No test claims to prove an agent captured the actual native response or reported every failure.

The Codex kit's [deterministic phase inventory](live/codex/scenarios.md#deterministic-phase-coverage) maps proposal requirements to specific tests and records missing behavioral coverage as corrections-work dependencies. A whole-suite pass does not establish absent reasoning-mapping or Maximum intermediate-limit cases. Native phased execution remains Deferred/Not run in this kit revision. Record the exact tested runtime source and results separately from the source used for the kit or installed skill.

Each v2 integration's VERSION and templates link checks must pass. Resource tests use those existing links and do not need permission to create additional symlinks. Broken or flattened links remain setup errors; follow the repository's clone-and-symlink guidance to repair them.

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

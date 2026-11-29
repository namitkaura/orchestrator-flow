# Review: shared heterogeneous delegation contract (Claude Code perspective)

Independent review of [`shared-heterogeneous-delegation-contract.md`](shared-heterogeneous-delegation-contract.md) at `b6cd1e8`, against the [shared-contract proposal](proposal-v2.2.0-shared-contract.md), the [PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md), and the released v2.1.3 Codex and Claude Code integrations, shared schemas, reducer and tests. No other review was consulted.

## Verdict

**Sound direction, revise before design review.** The draft's factual claims about the schemas, reducer and PoC are accurate (verified list below), and its four requirements target real gaps. However, it misses three cross-harness facts in the code that change the design: the feature-wide `helpers` assignment cannot serve a guest lead, the guest runs its **own** installed integration (which replays the task log), and both Orchestrator contracts currently *forbid* non-native role execution. It also contradicts the Claude contract on whole-workflow continuation, and two requirements (§2's evidence clause, §4's progress/direction reporting) go beyond what is needed or what a metadata-only Orchestrator can enforce.

## Verified claims

These statements in the draft hold against the code and evidence:

- `assignment` allows only `model` and `reasoning_effort` and is closed (`additionalProperties: false`) — `common.schema.json` `$defs/assignment`.
- `capability_defaults` is keyed by platform with full role sets — `repository_config.schema.json`.
- `Replay.assignment` returns `capability.platform` for every role, including the `intermediate_reviewer` substitution — `workflow_protocol.py` `Replay.assignment`.
- `check_compatibility` rejects a newer writer version, and `replay(previous=...)` treats `workflow_version` as immutable — `workflow_artifacts.py` `check_compatibility`, `workflow_protocol.py` `replay`.
- Claude's recorder selects the report from the subagent transcript before calling the shared `record_handoff` — `claude_log.py` `record_return`/`select_report`.
- The PoC observations cited (zero-command `completed` turn, recalled output of a killed command, `auto_review` approval treating the host prompt as user authorization, MCP child reaching the network past the read-only sandbox, commands surviving `turn/interrupt` on 0.172.0, Claude `priority:"next"` queuing to the next turn, routed decline only) all match the findings document.

## Confirmed defects

### D1 · High · One feature-wide `helpers` assignment cannot serve a guest lead (§1)

**Evidence.** `roles.helpers` and `roles.exploration_helpers` are single feature-level assignments (`common.schema.json` `$defs/roles`). Every lead starts its own helpers with that assignment: Codex `coder.md` ("Delegate execution ... to helpers using the accepted helper capability"), Claude `workflow-protocol.md` §Starting and continuing roles, and Claude `flow-reviewer.md` ("Run checks through `flow-runner` helpers"). The PoC recommendation says to keep nested delegation out of the first integration, and Codex `orchestrator.md` §Bounded delegation forbids unsupported nested delegation.

**Consequence.** In a mixed feature, a Codex guest Coder receives a Claude model name, or the reverse. It can only honor it through cross-provider nesting, which is excluded. Otherwise it silently substitutes its own provider's model, which both contracts forbid. "Apply helper settings through the existing rules wherever helpers are supported" (§1, last sentence) does not resolve this. It only defers it.

**Needed.** Name it as a design decision with the real options:
- (a) The Orchestrator runs helper work for a guest lead under the *existing* fallback ("If a lead cannot spawn helpers under its platform, coordinate permitted helper work yourself and return its evidence to the lead", in both `orchestrator.md` files). This needs no schema change but costs one guest round trip per check batch.
- (b) A helper assignment resolved per lead provider. This is a schema change.
- (c) Cross-provider nested helpers. The PoC deferred these.

Option (a) is the reuse-first candidate and fits read-only roles that need few checks.

### D2 · High · Guest-side installation and version precondition is missing (§2, Compatibility)

**Evidence.** AGENTS.md says no integration loads another's implementation. So a guest role must follow its own platform's role contract and scripts: Claude roles run `<skill-dir>/.venv/bin/python …`, and Codex roles run `scripts/read_spec_body.py` and `checkpoint_state.py`. Guest Planner and Coder call `checkpoint_state.py attempt` before every push. It runs `replay(log)` on the authoritative log with the *guest installation's* reader (`checkpoint_state.py` `record_push_attempt` and `main`). Claude roles also depend on `check_claude_code.py`'s minimum version and the venv.

**Consequence.** The guest's integration is a second log reader in the same run. If its VERSION or schemas differ from the host's (for example, a 2.2.0 host writing a provider field and a 2.1.3 guest skill), the guest writer fails at its first checkpoint. Read-only guests can also validate their wrappers against different schemas. The Compatibility bullet considers only "readers of existing logs" and "both updated integrations", not a mismatched pair in one delegation.

**Needed.** A minimal shared precondition: before launch, the host verifies that the guest provider's Orchestrator Flow integration is installed in the guest environment and that its workflow VERSION can read the log. Otherwise the route is blocked under §1's limitation rule. The checks themselves (version, venv) stay native.

### D3 · Medium · Both contracts require native subagents for roles; the draft does not name the amendment

**Evidence.** Codex `SKILL.md` §Native execution says "Orchestrated Planner, Architect, Coder and Reviewer work requires actual native subagent delegation". Codex `orchestrator.md` §Boundaries says "You MUST use actual native delegation". Claude `orchestrator.md` §Boundaries says "You MUST start orchestrated roles as real subagents (`flow-planner`, …)". The draft's "Existing workflow contract" table presents the existing rules as applying "to either execution route".

**Consequence.** Read literally, the current contracts prohibit the guest route. An integration could also over-correct and drop the rule's purpose, which is that a role is never performed virtually by the Orchestrator.

**Needed.** One requirement: an accepted guest assignment satisfies "actual delegation" only when a real agent of the selected provider runs it. The Orchestrator still never performs the role itself. On Claude, a guest is not a `flow-*` agent, so the structural `disallowedTools` boundary in `flow-reviewer.md` and `flow-architect.md` must be re-established by the guest's own permission controls. §3 covers this outcome. Say explicitly that this is the replacement.

### D4 · Medium · Whole-workflow continuation is asserted but contradicted by the Claude contract (preamble, Compatibility)

**Evidence.** Claude `workflow-protocol.md` §Compatibility (final line) says "Switching an in-progress feature between platforms is not supported." The v2.1.0 proposal lists the same as a non-requirement. Codex `workflow-protocol.md` §Configuration and authority allows it ("Platform changes replace capability"), and `tests/test_protocol.py::test_overrides_preserve_phase_and_reject_false_previous` exercises a `/capability` override to `claude-code`. The draft, the proposal, the roadmap and the planning handoff all call this an existing, preserved capability.

**Consequence.** The Compatibility bullet's instruction to "carry explicit provider selections through the accepted host transition" builds on behavior that one of the two integrations disclaims. A Claude Orchestrator that follows its contract would refuse the transition that the draft promises to preserve.

**Needed.** Resolve which statement is authoritative before defining how provider selections survive a host change. Either correct the Claude sentence (and confirm the Claude recorder's `capability_note` copes with a foreign-vocabulary log), or downgrade "whole-workflow continuation" in the draft to the reducer-level capability it actually is.

## Recommendations

### R1 · Medium · Narrow §2 to binding; drop the guest-only "evidence of work" gate

§2 requires "evidence of the role work claimed, such as inspection of the specific review basis". The Orchestrator is metadata-only (both `orchestrator.md` §Boundaries: never load spec bodies, code or patches), so it cannot verify that a Reviewer inspected anything. The PoC's false `completed` is model behavior that native subagents can equally show.

Where checks are possible, they already exist:
- `record-handoff --workspace` verifies producer checkpoints (`validate_orchestrator_artifacts.py` `validate_workspace`).
- Accepted reviews cannot carry unresolved required checks (`workflow_artifacts.py`).
- `change_wrapper` requires `checks`.

A guest-only standard would be either unenforceable or redundant. The genuinely new part is correlation and authenticity: the right turn, not a stale or recalled one, and not retyped by the host model. Also note that the existing invocation `context_id` (opaque string, `common.schema.json` `$defs/invocation`) can hold the guest session or thread ID without a schema change.

### R2 · Medium · State the mapping of provider outcomes to the reducer's liveness vocabulary (§4)

`resume_action` accepts `invocation` ∈ {`running`, `completed`, `paused`, `not_started`}. With a prior error and `paused`/`completed`/`not_started`, it can recommend `retry_role` (`workflow_protocol.py` `resume_action`). A host that maps a provider `interrupted` turn to `paused` while its command is still alive (PoC, 0.172.0 retest: commands ran to completion after interrupt) would invite a duplicate writer.

The one cross-harness agreement needed is short:
- Unverified cleanup is `running` (or omitted, giving `establish_invocation_liveness`), never `paused`.
- A completed guest turn without an authentic wrapper is not `completed`.

This is smaller and more checkable than §4's general prose.

### R3 · Low · Trim §4's progress and direction reporting

The existing contracts route questions at turn boundaries: Claude `workflow-protocol.md` says roles return questions and blockers in structured output and the Orchestrator continues them. Mid-run user changes are recorded as `user-change-requested` and cited in the next return's `causes`, which already proves application. "Report whether direction was queued, applied or awaits another turn" and "bounded progress" are not workflow invariants for native roles.

Keep only what safety needs: the host stays able to stop a guest while it runs. That also removes any dependence on experimental `dynamicTools`/`ask_host`, which the draft's own lifecycle bullet already allows.

### R4 · Low · Bound the guest permission envelope by the host session (§3)

§3 says "enforce the assignment's effective scope" but not relative to what. The Claude contract says "Never change the session's permission mode". A Claude host launching Codex with `workspace-write` and `approvalPolicy: never` could grant more than the user's chosen Claude mode allows.

State that the guest's launch envelope is no broader than the role's native envelope under the user's current host permissions, and that only out-of-envelope requests are routed. Routing every routine guest Coder edit to the user would make writers unusable. Also cite the existing Claude rule on reporting refusals, classifier blocks and warnings instead of restating it.

### R5 · Low · Name the evidence limits that bear on §4's stop guarantee

All stop and cleanup evidence is Windows-only, with single samples. Claude-guest graceful cleanup of an active tool child was not tested (Test A table). The Codex path relies on an experimental terminate call or a whole-App-Server kill, whose child-reaping mechanism "was not examined". POSIX process-group behavior differs and is the maintenance platform in AGENTS.md. The outcome-based wording of §4 is right, but the decisions section should list macOS/Linux verified stop as unproven for both directions.

## Unresolved design choices (correctly or newly surfaced)

- **Provider encoding and log eligibility** (draft Compatibility). The analysis is accurate. A 2.2.0 writer adding fields to a log whose immutable `workflow_version` is `2.1.3` makes a v2.1.3 reader fail at `validate_shape` before mutation, so refusal holds, but with a misleading error. This favors requiring new logs, or a version rule, for mixed assignments. Any schema change touches the byte-identical parity set (`tests/test_runtime_parity.py`) in both integrations.
- **Helper strategy for guest leads** (D1). New. It must be decided alongside role coverage.
- **Role coverage.** The read-only-first recommendation is supported, and more strongly than the draft says. Claude guest writers depend on mid-run coherent yield (`flow-coder` yields on message). The PoC showed Claude `priority:"next"` input queuing until the turn ended, so a Claude guest Coder may not yield until its assignment finishes.
- **Continuation authority** (D4). New.

## Not needed

These are already covered by existing rules and need no new text beyond a citation:
- Single-writer Git: workspace validation checks `publishing_role == actor`.
- Actor and requestor derivation: `record_handoff`.
- No automatic model or account fallback: both protocols' §Configuration and authority.
- Metadata-only context: both `orchestrator.md` §Boundaries.
- Small reporting corrections.

The draft mostly reuses these appropriately.

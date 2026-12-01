# Review: shared heterogeneous delegation contract (Claude Code perspective)

Independent review of [`shared-heterogeneous-delegation-contract.md`](shared-heterogeneous-delegation-contract.md) at `b6cd1e8`. It was checked against the [shared-contract proposal](proposal-v2.2.0-shared-contract.md), the [PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md), and the released v2.1.3 Codex and Claude Code integrations, shared schemas, reducer and tests. The first pass was written without consulting another reviewer. This revision adds the follow-up discussion: the user's and GPT-6's responses, and my response to each. A [second-round review](#second-round-review-of-a0678eb) of the revised draft at `a0678eb` is at the end.

## Operating context (added in follow-up)

Orchestrator Flow is a personal system. One user runs it on their own computers, from one checkout that both integrations symlink, to get autonomous work from agents against approved, reviewed specs. It is not enterprise or production software. The working principle is that **perfection is the enemy of good**. Machinery that slows or blocks legitimate work costs more than an occasional hiccup that the agents or the user can handle during execution. The user always works through the Orchestrator and never talks to role agents directly. The Orchestrator records consequential user interactions in the task log, for example `user-change-requested`, `user-override`, `user-authorization-recorded` and `review-findings-dispositioned` (event table in both `workflow-protocol.md` files). Capable agents also work around small contract flaws in practice, and ask when they cannot.

I reassessed every finding in that light. My bar for keeping a requirement is now: **can it cause damage that is hard to notice or undo**, as opposed to an inconvenience that surfaces and gets fixed on the spot?

## Verdict

**The direction is sound. Lighten the draft rather than extend it.**

The draft's factual claims about the schemas, reducer and PoC are accurate (listed below). For personal use, the contract needs only a short list of additions. Two of them guard against silent damage and should stay firm:
- an interrupted turn is not a stopped one;
- guest approvals are not user authority.

The rest are one-line clarifications or decisions to make while implementing. Several of my first-pass recommendations should be dropped or shrunk (see the table at the end).

## Verified claims

These statements in the draft hold against the code and evidence:

- `assignment` allows only `model` and `reasoning_effort` and is closed (`additionalProperties: false`). Source: `common.schema.json` `$defs/assignment`.
- `capability_defaults` is keyed by platform with full role sets. Source: `repository_config.schema.json`.
- `Replay.assignment` returns `capability.platform` for every role, including when it substitutes `intermediate_reviewer`. Source: `workflow_protocol.py` `Replay.assignment`.
- `check_compatibility` rejects a newer writer version, and `replay(previous=...)` treats `workflow_version` as immutable. Sources: `workflow_artifacts.py`, `workflow_protocol.py` `replay`.
- Claude's recorder selects the report from the subagent transcript before calling the shared `record_handoff`. Source: `claude_log.py` `record_return`.
- The PoC observations the draft cites match the findings document:
  - a `completed` turn that ran zero commands;
  - recalled output from a killed command;
  - `auto_review` approving a call by treating the host prompt as user authorization;
  - an MCP child reaching the network past the read-only sandbox;
  - commands surviving `turn/interrupt` on 0.172.0;
  - Claude `priority:"next"` input queuing until the next turn;
  - routed approval tested for decline only.

## Findings, responses and final positions

### D1 · Guest helpers · High → **Low (decide during implementation)**

**Finding.** `helpers` and `exploration_helpers` are single feature-level assignments, and leads start their own helpers with them. Sources: `common.schema.json` `$defs/roles`; Codex `coder.md`; Claude `flow-reviewer.md` ("Run checks through `flow-runner` helpers"). A guest lead would receive the other provider's helper model name. Cross-provider nested calls were deferred by the PoC.

**Response (GPT-6, user).** The ambiguity is real. Investigate the existing Orchestrator-coordinated helper fallback before adding per-lead provider configuration or nesting.

**My position: agree.** Both `orchestrator.md` files already say that if a lead cannot start helpers, the Orchestrator runs the permitted helper work and returns the evidence. That is the reuse-first answer and needs no schema change. Two practical notes:
- The guest prompt should tell the guest that helper work comes through the Orchestrator. Otherwise it may start its own helpers with an unaccepted model.
- Architect and Reviewer have no structured way to request helper work. A guest reviewer would end its turn with a plain request and get the evidence on its next turn. The PoC did not test this, but an agent asking in plain text is exactly the kind of hiccup that resolves during execution.

The round-trip cost for Coder's many check runs is a reason to start with read-only roles, not a reason to add machinery.

### D2 · Integration version compatibility · High → **Low (warning only)**

**Finding.** The guest runs its own platform's integration. Guest writers call `checkpoint_state.py attempt`, which replays the whole task log with the guest's reader. Mismatched versions would fail at the first checkpoint.

**Response (GPT-6, user).** Both skills are symlinks into one checkout on one machine, so they always run the same release. Parity tests and release verification cover shared files. The user never uses separate worktrees for the installed skills. At most, record the starting workflow version and warn when a guest reports a different one.

**My position: agree with the downgrade and with warning-only.** The README installs both skills from one checkout, and both `VERSION` files link to the same root `VERSION`. The scenario needs a deliberately split installation. Two facts for the warning's design:
- **The starting version is already recorded.** `workflow_version` is a required, immutable task-log field. An older guest reader already hard-stops on a newer log through `check_compatibility`, before mutation. The harmful direction is covered today.
- **Compare against the host's version, not the log's.** The log keeps its starting version after an upgrade ("Resume keeps the recorded workflow version"). So a guest whose `VERSION` differs from the log's is often legitimate, and that comparison would warn falsely. The cheap check is: the host states its own `VERSION` in the guest prompt, and the guest mentions it if its own differs. That is a warning, not a gate.

**User follow-up: advance the log's version when the host upgrades.** If the host runs a newer workflow release, the log should record that version. The feature can then use the newer release's features, and the log always states the release it is really running under. That also removes the false-warning problem above, because the guest can compare its own `VERSION` directly with the log's.

**My response: agree. This is a good, small improvement.** **User decision: it is part of this feature**, not a later roadmap item. It touches the shared runtime and both protocols. Points for implementation:

- **Use an event and update the field.** Top-level fields are the quick-read summary of the log: version, locations and effective configuration. They may change, but every change needs a history event that records it. The log already works this way:
  - `user-override` updates the effective configuration fields, and replay rejects a log whose fields disagree with override history.
  - `feature-relocated` updates `feature_dir` and the artifact refs, and replay checks them against relocation history.

  The version update follows the same pattern. A small Orchestrator event records the from and to versions on the first resume under a newer host, and the top-level `workflow_version` is updated with it. Replay derives the current version from history and requires the field to match.
- **What changes in the runtime:**
  - `replay(previous=...)` currently treats `workflow_version` as immutable. It should accept a change only together with the new event.
  - `check_compatibility` should keep reading the top-level field, which now holds the current version.
  - The event also shows when the feature started using newer behavior.
- **It generalizes an existing special case.** Relocation already needs a newer reader: `replay` checks for a `feature-relocated` event and requires a 2.1.1 reader. An honest top-level version makes that kind of per-feature reader check unnecessary in future.
- **Older history keeps its meaning.** Minor releases within major 2 are additive ("Future compatible additions preserve meaning"), and the current reader already validates old entries this way. Once the version is advanced, an older checkout refuses the log before mutation through `check_compatibility`, which is the right outcome.
- **It answers the draft's open question.** The draft's Compatibility bullet asks whether active v2.1.3 logs can opt in to provider selections or need new logs. With this event, an active log opts in when its version advances to 2.2.0, so mixed assignments don't force a new log.
- **Same major only.** Keep the existing rule that major 3 would need explicit design review. Bump only within major 2.

With that in place, the D2 safeguard is one line in the guest prompt contract: if the guest's `VERSION` differs from the log's `workflow_version`, say so and continue unless the guest cannot read the log.

**Dropped from the first pass:**
- the readiness check before launch;
- harness-version pinning in the shared contract.

If a guest's venv or binary is broken, it will fail loudly at its first command and the Orchestrator will report it. Native integrations can still pin the Codex binary for experimental App Server calls as an implementation detail.

### D3 · Native-delegation clause · Medium → **Low (one-sentence amendment)**

**Finding.** Codex `SKILL.md` and `orchestrator.md` require "actual native subagent delegation". Claude `orchestrator.md` requires real `flow-*` subagents. Read literally, both forbid the guest route.

**Discussion.** Not separately contested. Some amendment is unavoidable, because that is the feature itself.

**My position.** One sentence is enough: an accepted guest assignment counts as real delegation. The Orchestrator still never performs a role itself. Low severity, because no one will misread the intent once the feature exists.

### D4 · Whole-workflow continuation · Medium → **Low (correct the documentation)**

**Finding.** Claude's `workflow-protocol.md` says switching an in-progress feature between platforms is not supported. The draft, proposal, roadmap and planning handoff say it already works.

**Response (GPT-6, user).** GPT-6 found the same contradiction independently. Distinguish an outdated instruction from a real runtime limitation before changing the contract.

**My position: agree.** The evidence suggests both are partly true:
- The reducer accepts a platform change through a complete `/capability` override, and `tests/test_protocol.py` covers it.
- No live cross-host run is recorded.
- A Claude Orchestrator can only continue leads by Claude agent ID, so it cannot pick up a role a Codex Orchestrator left in progress.

The accurate statement is: continuation works at a boundary where no role is in progress. That is how the user would naturally switch hosts anyway. Fix the wording and make no runtime change.

### R1 · Result verification · Medium → **Low (narrowed)**

**Finding.** §2's "evidence of the role work" is unenforceable by a metadata-only Orchestrator, or it duplicates existing validation:
- workspace checkpoint checks;
- required checks on accepted reviews;
- `checks` required on `change_wrapper`.

The new part is authentic return attribution.

**Response (GPT-6).** Agrees. Avoid a universal proof-of-work requirement and reuse role-specific validation.

**My position: agreed, settled.** The contract text needs only three points:
- record the return from the matching guest turn;
- pass the guest's bytes to the recorder rather than retyping them;
- a completed turn with no wrapper is no return.

The existing `context_id` can hold the guest session or thread ID.

### R2 · Interrupted is not stopped · Medium → **Medium (keep firm)**

**Finding.** Treating an interrupted guest as paused can lead resume to recommend a retry. Source: `resume_action` may return `retry_role` with `paused`. In the PoC's 0.172.0 retest, interrupted commands **ran to completion** in two of three trials.

**Response (GPT-6).** Strongly agrees.

**My position: keep this one, even under the personal-use lens.** It is the one issue that fails silently instead of loudly. A command that finishes after an "interrupt", for example a test write, a file edit or a push, while a replacement writer starts, gives two writers on one branch with nothing announcing it. Agent adaptability does not help, because neither agent knows the other is still running. The rule stays tiny: before replacing a guest writer or taking Git, confirm the guest's processes are gone. The tested way is to end that delegation's process. Otherwise, treat the guest as still running. It applies in both directions: graceful cleanup of a Claude guest's running tool was also untested.

**User follow-up: agreed.** The Orchestrator must make sure the guest's processes are gone before a stop counts. Settled.

### R3 · Progress and steering · Low → **Low (graded, no new state)**

**Finding.** §4's progress reporting and "queued/applied" direction reporting are not workflow invariants. User changes are already recorded and cited in the next return's `causes`.

**Response (GPT-6, user).**
- GPT-6: responsiveness was an explicit PoC objective. Keep useful progress visibility, optional steering and reliable stopping, without new workflow state.
- User: they always go through the Orchestrator, which records every consequential interaction. A substantive redirect is therefore in the log even if everything dies, and resume picks it up.

**My position: agree with both.** My first pass understated the PoC objective. The user's point removes my concern about steering a writer outside the recorded path:
- **Substantive redirects** go through the Orchestrator and become `user-change-requested`, `user-override` or a disposition.
- **Status, yield and stop requests** need no event.

Final shape:
- **Required:** the host stays reachable, and it can stop a guest (with R2).
- **Expected where the transport gives it for free:** passive progress. It worked in both directions.
- **Optional:** same-turn steering and status requests. Codex `turn/steer` worked. Claude input queued until the turn ended.

Do not record "queued vs applied". The next return's `causes` already shows whether a change was applied.

### R4 · Permission boundaries · Low → **Low (one explicit setting)**

**Finding.** Guest permissions must not exceed the role's envelope or the user's host permissions.

**Response (GPT-6).** Agrees, without demanding approvals for operations that are already authorized.

**My position: agree.** Launching the guest in a role-appropriate mode is enough:
- read-only sandbox or tools for Architect and Reviewer;
- the normal write mode for Planner and Coder under coding authorization.

Do not route routine in-scope approvals. One concrete item from the PoC is worth keeping, because it is silent: **set the guest's approval reviewer explicitly**. Codex's default `auto_review` approved a tool call by treating the host-written prompt as user authorization. Use `approvalsReviewer: "user"` so requests reach the host, or a launch mode that needs no approvals. A guest-side approval must never stand in for the user's decision on a consequential action. MCP isolation is a nice-to-have, not a requirement.

### R5 · Stop evidence is Windows-only · Low → **Dropped**

The user runs on their own machines. If a stop fails on another OS, it will show up when the user first uses it there. Ending the delegation's process tree remains the default, and R2's rule covers the risk.

## What the contract actually needs (minimum list)

1. **Provider on the assignment.** An optional per-assignment provider, defaulting to the active platform (draft §1). The encoding remains the draft's open decision. With the version-update event (D2), active v2.1.3 logs opt in by advancing to 2.2.0. Any schema change goes into the byte-identical parity set for both integrations.
2. **Guest counts as delegation.** One sentence amending the native-delegation clause (D3).
3. **Return attribution.** Record the guest's own wrapper from the matching turn, unretyped. Existing validation does the rest (R1).
4. **Interrupted is not stopped.** Confirm the guest has stopped before replacing a writer or taking Git (R2).
5. **No borrowed authority.** Launch the guest in the role's permission mode, and set its approval reviewer so guest approvals never stand in for the user (R4).
6. **Stop and progress.** The host stays reachable and can stop a guest. Progress and steering are used where available (R3).
7. **The log's version tracks the host.** When a newer host resumes a feature, the Orchestrator appends a version-update event and updates the top-level `workflow_version` with it, within major 2 (D2). This is part of this feature.

Decide during implementation, without contract machinery:
- the helper fallback (D1);
- the version warning in the guest prompt (D2), comparing against the log once its version tracks the host;
- the continuation wording fix (D4);
- read-only roles first, which the evidence supports.

## Severity changes

| Item | First pass | Final |
| --- | --- | --- |
| D1 guest helpers | High | Low, decide during implementation |
| D2 version compatibility | High | Low, warning only; the version-update event is in scope for this feature |
| D3 native-delegation clause | Medium | Low |
| D4 continuation wording | Medium | Low |
| R1 return attribution | Medium | Low, narrowed |
| R2 interrupted is not stopped | Medium | **Medium, keep** (agreed) |
| R3 progress and steering | Low | Low, graded |
| R4 permissions | Low | Low, one setting |
| R5 Windows-only stop evidence | Low | Dropped |

## Second-round review of `a0678eb`

Re-review of the revised [contract draft](shared-heterogeneous-delegation-contract.md) at `a0678eb`, after the user-settled directions were added to the [proposal](proposal-v2.2.0-shared-contract.md).

### Verdict

**Ready for implementation.** Every item on the minimum list above is covered, and none of the remaining issues blocks implementation. The three wording fixes below would tighten it.

| Minimum-list item | Where the revised draft covers it |
| --- | --- |
| 1. Optional provider on the assignment, defaulting to the active platform | Assignment and helper settings |
| 2. An accepted guest counts as real delegation (D3) | The opening paragraph |
| 3. Record the guest's own wrapper unchanged; existing checks do the rest (R1) | Role context and authentic returns |
| 4. Interrupted is not stopped (R2) | Interaction, stop and recovery, second paragraph |
| 5. Choose guest approval handling explicitly so guest approvals never stand in for the user (R4) | Role authority and Git ownership |
| 6. The host stays reachable and can stop the guest; progress and steering where available (R3) | Interaction, stop and recovery, first paragraph |
| 7. A version-update event plus a top-level `workflow_version` update, checked by replay against history (D2) | Workflow version and host continuation |

### Recommendations Codex set aside

I agree with each one.

- **Mandatory host routing for guest helpers:** My final position on D1 was already to use the existing fallback. The draft keeps that fallback without making it a required hop.
- **Per-launch version handshake:** Not needed. Both integrations run from one checkout and read the same `VERSION`, and the draft says to report genuine unexpected incompatibility.
- **Proof-of-work and queued-versus-applied progress:** These match my narrowed R1 and graded R3.

### Remaining wording fixes (all Low)

1. **"Or are contained" softens the firm stop rule.** The stop paragraph allows guest processes to be "stopped or are contained so they cannot continue acting". The user agreed that a guest's processes must be gone before it counts as stopped (R2). Either drop "contained" or define it narrowly: the process can no longer run commands or write to the workspace, branch or log. Otherwise containment becomes the easy way around the rule.
2. **Both native protocols contradict the version update.** The compatibility paragraph of each `workflow-protocol.md` says "Resume keeps the recorded workflow version" (Codex line 180, Claude line 213), which directly contradicts the new behaviour. The draft's "Align both native protocols" sentence names only Claude's platform-switch wording. Add the version sentence to that alignment so implementation does not miss it.
3. **The helper default has a consequence worth one sentence.** An unset helper provider resolves to the active platform even when the lead is a guest. That is consistent, because helper model names are provider-relative. But under a Codex host, a Claude Coder's helpers then default to Codex, so they need a cross-provider call or the host fallback. With one feature-level helper assignment and no per-lead profiles (a user-settled direction), cross-provider helpers are therefore the normal case whenever leads are mixed, not an edge case. Stating this ensures the implementation tests that path.

### Claims re-checked

- `check_compatibility` in `workflow_artifacts.py` rejects a log written by a newer version than the reader, as the draft says.
- The `user-override` path updates the top-level effective fields together with the appended event. That is the precedent the version update follows.

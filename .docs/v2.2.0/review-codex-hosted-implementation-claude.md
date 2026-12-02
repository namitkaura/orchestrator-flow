# Review: Codex-hosted delegation implementation (Claude Code perspective)

Independent review of commit `9d9826b` ("feat: add Codex-hosted Claude Code delegation") on `v2.2.0-heterogeneous-agent-delegation`. The commit was checked against the [shared contract](shared-heterogeneous-delegation-contract.md), the [Codex-hosted proposal](proposal-v2.2.0-codex-hosted-delegation.md), the [Claude-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md), the [PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) and the [validation handoff](codex-hosted-validation.md). I read the actual code: the four `codex-hosted/` modules, the shared runtime and schema diffs, the native instruction changes, the tests and the opt-in native harness. I also ran the Windows suite and checked the local Claude Code 2.1.332 CLI help for the native flags the design depends on.

This is the **second revision** of the review. The first version, from commit `64396c1`, was revised after the user's feedback, which is recorded below together with my response. Where the two disagree, this version supersedes the first.

## The bar for this review

**The purpose of the flow is a good outcome, not a protected process.** Correct software or a sound experiment comes from proper specifications, user approvals, independent review and a reviewed implementation. The approval and review structure is the product:
- user approvals of requirements, design and tasks;
- independent Architect review;
- explicit coding authorization;
- independent Reviewer evaluation;
- finding handling;
- final acceptance.

It is not a complexity target, and nothing here weakens it.

Everything else has to justify itself against one test. **Does it prevent a failure that is obvious from the code and would happen often, and that an agent could not simply handle in conversation?** If it does not, it should not stop the flow.

The following do **not** justify a stop:
- rare or hypothetical failures;
- process anomalies such as an odd task-log entry, a mismatched hash or an unexpected HEAD;
- anything Git checkpoints let the next pass revert;
- anything the Reviewer would see in the diff.

Each safeguard costs every normal run in time, tokens and stop risk. A stop is only worthwhile when the *outcome* is at stake, and then it should come as a question to the user.

The flow must also behave the same on Windows, macOS and other platforms. **The only intended platform difference is Claude Code versus Codex.**

## User feedback on the first version and my response

| User's point | Response |
| --- | --- |
| **M1:** a 15-minute timeout that kills a 20-minute task defeats autonomy and makes the flow failure-prone. | **Agreed.** One clarification: the 15-minute, 3-minute and roughly 4-minute limits are *in the implementation* (`guest.py:488`, `guest_workspace.py:228-234`, `guest.py:348`, `guest_native.py:227-229`). I did not propose them; my finding was against them. But my first fix kept "a generous per-check limit", and that was still wrong. **Revised:** no hard timeouts of any kind. |
| **M2:** requiring `.exe` commands is terrible, because the flow runs on more than Windows. | **Agreed.** The `.exe` requirement is the implementation's, at `guest.py:169-174` for checks and `guest.py:66` for the `claude`/`codex` binaries. My finding was against it. But my first fix only proposed resolving through `PATHEXT`, which kept the predeclared-command machinery. **Revised:** remove predeclared paths, predeclared checks and every `.exe` test entirely. |
| **M3:** guests should simply use their own harness's tools, as a Haiku agent in Claude Code or a Luna agent in Codex naturally does. | **Agreed, and that is the root cause.** The implementation launches Claude with `--tools ""` (`guest_native.py:79`). That removes every native tool and substitutes a custom MCP workspace with reduced capabilities. The Codex helper likewise runs with its shell disabled (`guest_native.py:218-222`). **Revised:** M3 is not a separate fix. It disappears once guests keep their native tools (S1). |
| **M4:** nothing should be platform-specific; a stop that leaves a process running is not the end of the world, because Git checkpoints let damage be reverted; stopping an active Coder is very rare. | **Agreed; this reverses my first recommendation.** I had proposed keeping the Windows Job Object and adding a POSIX process-group path. Both are platform-specific machinery for a rare manual event, and they burden every run. **Revised:** delete the Job Object and do not add process groups. Stop by ending the guest CLI process with the ordinary cross-platform process API. Accept that a stray descendant could survive; the next checkpoint diff or the Reviewer catches it, and Git reverts it. The contract amendment below says so. |
| **S1–S3:** always use native tools; anything simpler and smoother is better. | **Agreed.** S1 now carries most of the review. S2 and S3 stand, and the new M5 extends the same reasoning to the remaining process-integrity stops. |
| General: no rigorous scaffolding for rare cases; no hash checks; a task-log oddity does not matter; stop only for outcome failures. | **Agreed.** I re-ran the whole review against this rule. The revised verdict, findings, components, contract changes and tests below follow from it. Shared-runtime gates outside this commit are noted as a follow-up rather than findings, because the review was scoped to `9d9826b`. |
| Call out every place where the implementation overcomplicates things against these goals. | **Done** in the [complete overcomplication catalogue](#complete-overcomplication-catalogue). It covers the guest modules, the Codex instructions and the shared-runtime changes in this commit. It also corrects one of my own first-version recommendations: keeping `--restricted` (O19). |

## Verdict

**The workflow core is right. The guest layer should be reduced to a thin, platform-neutral launcher for a guest that keeps its native tools. Do that before the Claude-hosted direction, so the second implementation does not copy the current shape.**

- **Approval structure: preserved.** I found no path that weakens it.
- **Shared runtime: good; keep it, with two gates softened.** This covers the optional provider field, the version-update event, atomic log writes and intermediate-Reviewer provider matching. It is small, matches the contract and is tested. The exceptions are the liveness preconditions on version advancement and the per-checkpoint version check (O34, O35).
- **Guest layer: almost all of it fails the bar.** About 1,100 lines (`guest.py` 511, `guest_native.py` 241, `guest_process.py` 120, `guest_workspace.py` 237) mainly do four things:
  - replace the guest's native tools with weaker custom tools;
  - make the metadata-only Orchestrator predeclare Coder files and commands;
  - impose hard timeouts;
  - add Windows-only containment and a dozen integrity gates that stop the turn on process anomalies.

  Each of these reduces autonomy or blocks a platform, and none protects the outcome beyond what the approvals and the Reviewer already do.
- **What should remain, about 250–350 lines:**
  - launch the native CLI with the real `flow-*` agent;
  - check sign-in, without refusing over the environment;
  - capture a schema-validated return through one `handback` tool;
  - start a cross-provider helper;
  - end the process when asked.

## Answers to the required questions

1. **Does it preserve the core review and approval process?** Yes.
   - Guest Coder launch requires current coding authorization (`guest.py:142-146`).
   - Planner drafting requires approved upstream artifacts (`guest.py:83-84`).
   - Every return goes through `prepare_handoff` and workspace validation before recording.
   - Architect and Reviewer have no write tools.
   - The guest runs without permission prompts, so it cannot approve anything for the user.

   The simplifications below keep all of this.
2. **Does it preserve normal agent autonomy?** No. Guests lose their native tools, cannot choose their own files or commands, and are killed by timeouts (M1–M3).
3. **Is the runtime unnecessarily complicated?** Yes, substantially (S1, M4, M5).
4. **What should remain, be simplified or be removed?** See the [component table](#components).
5. **Are any safeguards disproportionately brittle?** Yes. The main ones are:
   - the hard timeouts;
   - predeclared scope and the `.exe` tests;
   - Windows-only containment;
   - the hash, HEAD and log-equality gates;
   - the stops for delivery reconciliation;
   - refusing to launch over environment variables;
   - the exact tool-inventory match and the mid-turn model abort.

   The [complete overcomplication catalogue](#complete-overcomplication-catalogue) lists all 37 items by location.
6. **Should the contract or the Claude-hosted proposal change?** Yes. The contract needs four changes: a best-effort stop rule, a scope sentence, an outcome-over-process principle and the requestor exception. The Claude-hosted proposal needs a short engineering-direction paragraph.
7. **What must be corrected before the next implementation?** Decide S1 and the contract changes, then remove M1, M2, M4 and M5 in the Codex-hosted code. Nothing in the shared runtime blocks the next implementation.

## Must fix

### M1 · Hard timeouts kill legitimate work

**Evidence.**
- The lead turn defaults to `--timeout 900` (`guest.py:488`).
- Each check has 180 seconds, and a timeout **stops the entire guest turn** (`guest_workspace.py:228-234`).
- Helper turns have 220 seconds (`guest.py:348`) and 230 seconds (`guest_native.py:227-229`).

**Consequence.** Ordinary Green steps, builds and test suites routinely exceed these limits. The turn ends as `stopped` with unpublished work, the Orchestrator re-dispatches, and the retry hits the same limit. The user returns hours later to a stalled flow. That is exactly the failure autonomy is meant to avoid.

**Fix.** Remove every hard timeout. A long-running command simply runs. Native Claude and Codex roles have no such limits today, and none has been needed. A genuinely hung guest remains visible through its progress stream, and the user can stop it, which is the rare manual case.

### M2 · Predeclared Coder files and commands, and `.exe`-only executables

**Evidence.**
- The Orchestrator must supply `write_paths` and `checks` (`guest.py:127-146`). The guest can write only inside those paths and run only those check IDs (`guest_workspace.py:97-99`, `:222-224`).
- Checks must resolve to an `.exe` (`guest.py:169-174`). The `claude` and `codex` binaries must also be `.exe` (`guest.py:66`).

**Why it fails the bar.**
- The Orchestrator does not read source, tests or specification bodies, so it cannot know which files a task touches or which commands the project uses. Every guess that misses forces a yield and a new dispatch.
- Under the existing contract, the Coder chooses its own commands (Claude `coder.md:26`).
- The restriction protects nothing real. The approved checks execute whatever code the Coder writes.
- The `.exe` test fails on macOS and Linux everywhere, and on Windows for `npm`, `gradlew`, `mvn` and scripts.

**Fix.** Remove predeclared paths, predeclared checks and every `.exe` test. Coding authorization covers the approved tasks; the Coder chooses its files and commands, exactly as a native Coder does. Find binaries with `shutil.which` and nothing more.

### M3 · Guests lost their native tools

**Evidence.**
- Claude runs with `--tools ""` (`guest_native.py:79`). In place of the native tools it gets custom `read`/`files`/`spec`/`diff`/`status`/`write`/`remove` tools, with these losses:
  - no search;
  - a listing clipped at 12,000 characters (`guest_workspace.py:108-114`);
  - only the first 12,000 characters of check output (`:235-237`);
  - single-substring text edits only;
  - no shell and no web access.
- The Codex helper runs with its shell disabled (`guest_native.py:218-222`).

**Fix.** As the user says, a guest should use its own harness's tools. That is S1; there is no separate fix to make.

### M4 · Platform-specific containment

**Evidence.**
- The guest refuses to start off Windows (`guest.py:396`).
- `guest_process.py` is a ctypes Windows Job Object that raises an error on POSIX (`:16-17`). It also adds a gate-byte launcher (`:98-120`) and a 10-second "still active" error (`:65-68`).
- `CREATE_NO_WINDOW` is used unconditionally (`guest.py:345`, `guest_native.py:50,229`) and does not exist on POSIX.

**Why it fails the bar.**
- The machinery exists to verify that every descendant process has stopped after a manual stop. Manual stops are very rare.
- If a descendant survived, Git checkpoints make the damage recoverable. The next writer's working-tree check or the Reviewer's diff would show it.
- Every normal run pays for that rare case, in code, in platform coverage and in stop risk: for example, "still has active processes" ends the turn as blocked.

**Fix.**
- Delete `guest_process.py`.
- Launch the guest CLI with a plain `subprocess.Popen` that is identical on every platform. Stop it with `terminate()`, then `kill()` if it does not exit.
- Use no creation flags, or a flag only where it has a cosmetic purpose, guarded by `os.name`.
- Accept a stray descendant as a recoverable, rare event (see the amended stop rule).

### M5 · Process-integrity gates stop the flow on anomalies an agent could handle

The guest layer stops or blocks the turn on many conditions that are not outcome failures:

| Gate | Where | Revised handling |
| --- | --- | --- |
| Hash of the task log at launch must match before tools start | `guest.py:154`, `:263` | Remove |
| The task log must be byte-identical during and at the end of the turn | `guest_workspace.py:84`, `guest.py:465` | Remove. If the Orchestrator recorded something meanwhile, the recorder sees it when the return is recorded. |
| Branch and HEAD must equal launch values before every write | `guest_workspace.py:85-86` | Remove. The checkpoint and Reviewer diff show what changed. |
| Prior delivery must be reconciled before dispatch, publish or return | `guest.py:118-119`, `:466-469`; `guest_workspace.py:188-190` | Report it, and let the role or the Orchestrator push or retry in conversation. Do not block the turn. |
| Push failure or uncertain delivery raises and yields ownership | `guest_workspace.py:206-212` | With native tools, the Coder retries the push like a native Coder. Escalate only if it keeps failing. |
| Path checks for symlinks, junctions, hardlinks, reserved names and invalid characters | `guest_workspace.py:28-77` | Remove, as S1 does. |
| Attempt-number and recovery-gate re-derivation at launch | `guest.py:113-117` | Remove. The Orchestrator already decides dispatch. Keep only the checks the approval structure needs: coding authorization for Coder and approved upstream artifacts for Planner. |
| Refusal over environment overrides; exact tool inventory; mid-turn model abort | `guest_native.py:28-43`, `:153-156`, `:160-164` | See S2 and S3. |

**Keep one gate:** the handback validation. It returns diagnostics to the guest *inside the turn*, and the guest corrects them in conversation. That is the right pattern, and it should be the model for the rest: tell the agent what is wrong and let it fix it, instead of ending the turn.

## Simplify

### S1 · Guests keep their native tools

Launch the guest as the real agent, with its own harness's tools:
- **Claude guest:** `claude -p --agent flow-<role>`, with the same tools that role has in the Claude-native flow.
- **Codex guest or helper:** the same tools and settings a native Codex role of that kind gets.

Role boundaries come from what each native role already has:

| Role | Native tools | Boundary |
| --- | --- | --- |
| Architect, Reviewer, explorer | Read and search tools, web lookup, native helper agents | No edit tools, as in their native agent definitions |
| Planner | Read tools plus edit tools | Writes its spec files and research, as native Planner does |
| Coder | Read tools, edit tools and shell | Same authority as native `flow-coder`; Orchestrator-owned files are protected by its contract, as today |

`--permission-mode dontAsk` with role-appropriate allowed tools keeps "no borrowed authority": the guest cannot get approvals from the user, and it never waits on a prompt.

Otherwise, run the guest the way the native agent runs. My first version kept `--restricted`, which ignores user and project settings. I withdraw that: the native Claude flow uses the user's settings, and stripping them makes the guest a different agent from the one the user configured. The same goes for disabling hooks and connectors (O19).

Keep a small MCP server only for what native tools cannot do:
- **`handback`/`coordinate`:** the validated in-turn return.
- **`helper`:** only for a cross-provider helper. Same-provider helpers use the native `Agent` tool.
- **`question`/`progress`:** only if reading the stream is not enough.

Checkpoints are published with `git` and `checkpoint_state.py`, as the native contracts already specify.

This removes most of `guest.py` and nearly all of `guest_workspace.py`, and it resolves M2 and M3.

### S2 · Strip conflicting environment variables instead of refusing to launch

`guest_native.py:28-43` refuses to launch when variables such as `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` or `OPENAI_API_KEY` are present. Many users keep these set for other tools. Remove them from the child's environment instead. The init event's `apiKeySource` still shows which sign-in was used.

### S3 · Relax the startup and mid-turn checks

- **Tool inventory.** Do not require an exact advertised tool set (`guest_native.py:153-156`); any CLI update would break every launch. At most, check that the named tools are present.
- **Model.** Do not abort mid-turn on a model change (`:160-164`). The Claude protocol already treats Fable's automatic fallback as an acknowledged limitation. Report the served model with the return and let the Orchestrator note it. Never discard the turn's work over it.

## Complete overcomplication catalogue

This lists every place in `9d9826b` that adds machinery, limits or stops beyond what a good outcome and the approval structure need. M1–M5 and S1–S3 above are the most consequential ones; they are listed again here by location so the catalogue is complete.

Each entry gives one action:
- **Remove:** delete it.
- **Native:** S1 replaces it with the harness's own tool or behaviour.
- **Soften:** report it and continue, instead of stopping.

### Launch and request handling (`guest.py`)

| # | Where | What it does | Why it violates the goal | Action |
| --- | --- | --- | --- | --- |
| O1 | `guest.py:396`, `guest_process.py` | Windows-only launch and Job Object | Platform-specific code for a rare manual stop (M4) | Remove |
| O2 | `guest.py:60-67` | `claude` and `codex` must be `.exe`, with a hard-coded `~/.local/bin/claude.exe` fallback | Fails on every non-Windows platform | Remove; use `shutil.which` |
| O3 | `guest.py:90-96` | Request keys are a closed set; context is capped at 60,000 characters; the invocation must have exactly three keys | A long but legitimate context or an extra field blocks the launch | Remove the caps; ignore unknown keys |
| O4 | `guest.py:105-119` | Re-derives at launch: current-version log, `capability.platform == "codex"`, Git root case-folded equality, role per status, trigger, attempt number, recovery gate, review yield, log equality and delivered checkpoints | It duplicates the Orchestrator's dispatch decision. Any disagreement, such as a case difference in a path, stops the launch. The recorder already enforces the approval structure when the return is recorded. | Remove, keeping at most the coding-authorization check |
| O5 | `guest.py:70-88`, `:138-141` | `planner_paths` re-implements the revision-scope and approval-order logic to compute where Planner may write | It is a second copy of the protocol's ordering rules, used only to restrict file writes. The Planner contract and the recorder already govern this. | Native |
| O6 | `guest.py:127-146`, `:167-174` | Predeclared `write_paths` and `checks`, with `.exe`-only checks (M2) | It requires knowledge the Orchestrator does not have | Remove |
| O7 | `guest.py:154`, `:164-166`, `:263-264` | SHA-256 hash of the task log in the manifest, checked again when the tool server starts | A hash check over process state, which the user explicitly does not want | Remove |
| O8 | `guest.py:399-400`, `:412-413` | The request file and control directory must be outside the checkout; the control directory must not already exist | An ordinary path choice fails the launch | Remove |
| O9 | `guest.py:404-407` | A resume handle must match workspace, feature, invocation and route exactly | If anything in that tuple changes (a settings correction, a moved checkout), resuming is refused, although the native CLI resumes by session ID alone | Soften: resume by session ID, and fall back to a fresh session if the CLI cannot resume |
| O10 | `guest.py:466-469` | A valid return is withheld as `unrecorded_return` and the turn reports `blocked` when checkpoint delivery is uncertain | The work is done and valid, but the flow stops over a push status | Soften: hand back the return, then push or retry in conversation |
| O11 | `guest.py:488`, `:348` | 15-minute lead and 220-second helper timeouts (M1) | They kill ordinary work | Remove |

### The custom tool server (`guest.py`, `guest_workspace.py`)

| # | Where | What it does | Why it violates the goal | Action |
| --- | --- | --- | --- | --- |
| O12 | `guest.py:212-255`, `guest_workspace.py` | Fourteen custom tools replace the native ones (M3) | The guest is weaker than the same agent running natively | Native; keep only `handback`/`coordinate`, the cross-provider `helper` and optionally `question`/`progress` |
| O13 | `guest.py:295-299` | A `contract` tool that reads the role's reference files from an allowlist | Native `Read` does this | Native |
| O14 | `guest.py:280-284` | A `.ready` file handshake: every tool call polls for up to 5 seconds and fails with "the host has not verified this native session" | A timing race that can fail tool calls for no outcome reason | Remove |
| O15 | `guest.py:40-57`, `:228-229` | Expands `$ref`s to build the `handback` input schema, then validates the input again with `jsonschema`, then runs full `prepare_handoff` validation | Three layers of validation for the same object | Simplify: accept `wrapper` as an object and run only `prepare_handoff`, returning its diagnostics to the guest |
| O16 | `guest.py:301-330` | The helper tool enforces a 5,000-character request cap and requires the runner checks to be predeclared IDs. A helper timeout touches the stop file, which **kills the lead**. | A slow helper ends the whole role turn | Remove the caps and the stop; a helper failure is a message to the lead |
| O17 | `guest.py:355-359`, `:380-383` | A runner must execute every requested check ID or the helper call fails; evidence is only `{check_id, exit_code}` | If the model reasonably skips or merges a check, the work is discarded. The lead also cannot see the failure output. | Native: the runner reports its own results, as in the native flow |
| O18 | `guest_workspace.py:28-77`, `:82-86`, `:145-215`, `:222-237` | Path checks for symlinks, junctions, hardlinks, reserved names and invalid characters; log byte-equality and HEAD equality before every write; a single-substring edit tool capped at 150,000 characters; a custom commit, push and delivery-verification implementation; a 180-second check that kills the turn | Each line is a new stop on a process anomaly, and the native Coder already commits and pushes with `git` and `checkpoint_state.py` | Native |

### The native CLI layer (`guest_native.py`)

| # | Where | What it does | Why it violates the goal | Action |
| --- | --- | --- | --- | --- |
| O19 | `guest_native.py:78-84` | `--restricted`, `--tools ""`, `--disable-slash-commands`, `disableAllHooks`, `disableClaudeAiConnectors`, `--system-prompt-snapshot off` | The guest is stripped of the user's own settings, hooks, connectors and tools, so it is not the agent the user configured. I wrongly kept `--restricted` in my first version. | Remove; keep `--agent`, `dontAsk` and the role's allowed tools |
| O20 | `guest_native.py:28-43` | Refuses to launch over environment overrides (S2) | A common API key in the environment blocks every launch | Soften: strip the variables |
| O21 | `guest_native.py:46-59` | Sign-in check requires four exact Claude JSON fields. The Codex check requires the literal line "Logged in using ChatGPT". It runs again for every helper. | Any wording or field change in either CLI blocks all launches | Soften: check once per launch that the CLI reports logged in; report the method |
| O22 | `guest_native.py:18-19`, `:62-68` | Hard-coded effort lists and a model-name regex | A new effort level or model spelling from either vendor is rejected until this file is edited | Remove; pass settings through and let the CLI reject what it does not support |
| O23 | `guest_native.py:95-98`, `:148-152`, `:160-164` | Exact model and effort matching at init and on every assistant event (S3) | It aborts mid-turn on an acknowledged fallback | Soften: report the served model with the return |
| O24 | `guest_native.py:153-156` | Exact tool-inventory match (S3) | Any CLI update breaks every launch | Remove |
| O25 | `guest_native.py:145`, `:200-201` | The session init and the result must carry the exact session ID and `user_message_uuids == [turn]` | It depends on a stream field that a CLI update could rename; the `handback` tool already attributes the return | Soften: use the `handback` input as the attribution, and treat the stream identity as a report |
| O26 | `guest_native.py:206-208` | A nonzero CLI exit fails the turn **even after a valid handback** | Valid, finished work is thrown away over an exit code | Soften: a valid handback wins |
| O27 | `guest_native.py:216-239`, `guest.py:339` | The Codex helper runs with `-s read-only`, its shell and exec disabled, `--ignore-user-config --ignore-rules`, in a **temporary directory outside the repository**. It fails if Codex executed any command and requires exactly one thread and an exact turn sequence. | A Codex explorer can see the code only through the custom MCP tools, and a Codex runner cannot run anything. The exact-sequence check breaks on any Codex output change. | Native: run in the workspace with the same settings a native Codex helper of that kind uses, and take its final message |
| O28 | `guest_native.py:49-50`, `:227-229` | 20-second sign-in timeout, 230-second helper timeout, `CREATE_NO_WINDOW` | Timeouts and a Windows-only flag | Remove the timeouts; guard the flag with `os.name` |
| O29 | `guest.py:352`, `guest_native.py:241`, and the diagnostics throughout | Helper reports clipped to 6,000 characters; diagnostics clipped to 600–900 | The lead loses evidence it asked for | Remove the clipping, or set it far higher |

### Instructions (`claude-guest.md`, `orchestrator.md`, `SKILL.md`)

| # | Where | What it does | Why it violates the goal | Action |
| --- | --- | --- | --- | --- |
| O30 | `claude-guest.md:9-17` | Tells the Orchestrator to reconcile delivery and liveness before every dispatch, and to author `write_paths` and `checks`, with "exact native executable" guidance | It makes every dispatch a ceremony and asks the Orchestrator for knowledge it does not have | Rewrite: dispatch is the invocation plus context |
| O31 | `claude-guest.md:25` | "The declared MCP tools check the accepted workspace, role and scope on each mutation" | It documents O12 and O18 | Rewrite for native tools |
| O32 | `claude-guest.md:35-39` | Stop procedure: keep the session attached until `active_processes: 0` is verified; otherwise preserve ownership and run the recovery reference | Verified termination is the rule this review amends; this paragraph makes a rare stop into a recovery procedure | Rewrite: end the process, then compare the working tree with the last checkpoint |
| O33 | `orchestrator.md` step 6, `SKILL.md` | "Establish existing writer liveness before replacement" and "deliver an applicable version advancement before dependent work" | They add stops at every resume | Soften, in line with O34 |

### Shared-runtime changes in this commit

These are in the byte-identical shared files, so they change both integrations together. They are smaller than the guest-layer items, and none blocks the Claude-hosted direction, but they follow the same pattern.

| # | Where | What it does | Why it violates the goal | Action |
| --- | --- | --- | --- | --- |
| O34 | `validate_orchestrator_artifacts.py:219-237`, `workflow_protocol.py:1073-1077`, and the `--invocation paused/not_started` flag | Version advancement is refused unless delivery is reconciled, no return or approval is unrecorded, and an active role is verified as paused or not started | Recording "this log is now 2.2.0" is bookkeeping. Gating it on liveness means an uncertain push or a running guest prevents using providers at all. | Soften: append the advancement with the next Orchestrator log write, with no liveness precondition |
| O35 | `checkpoint_state.py:355-356`, `workflow_protocol.py:1009-1010` | Each committed checkpoint's `workflow_version` must equal the version derived at that position, or the checkpoint check fails | A consistency check over recorded process state. It can fail only if something odd was written, which is the case the user does not want to stop for. | Remove |
| O36 | Shared-protocol text (`workflow-protocol.md`, host switching) | "Reconcile ... actual guest liveness and delivery" before continuing in another host | It makes switching hosts a reconciliation procedure | Soften: switch at a role boundary and continue |

### Tests and harness

| # | Where | What it does | Action |
| --- | --- | --- | --- |
| O37 | `tests/test_heterogeneous_delegation.py` (225 lines), `tests/native_codex_guest.py` (386 lines), `tests/test_checkpoint.py` additions | They pin the gates above. The native harness also plays the Orchestrator by hand. | Delete the tests for the removed gates along with the gates. Keep the provider-resolution, version-event and handback-recording tests. Replace the harness with the one real Orchestrator-driven run in [Testing-only](#testing-only). |

**What stays.** Seven pieces survive the catalogue:
- provider resolution;
- the version event as a plain recorded event;
- the launcher;
- the `handback` tool and its in-turn diagnostics;
- the cross-provider helper call;
- terminate/kill for stops;
- the existing recorder.

That is the whole mechanism the contract needs.

### Components

| Component | Recommendation |
| --- | --- |
| Shared runtime changes: provider, version event, `advance-version`, `write_verified_log`, intermediate-Reviewer provider | **Keep.** Soften the advancement preconditions (O34) and remove the per-checkpoint version check (O35). |
| `guest.py` | **Reduce to the launcher:** build the prompt and context, keep the session and resume handle, run the `handback` tool and the cross-provider `helper`, and record the final return. Keep only the coding-authorization and approved-upstream checks. Remove the workspace tool specs, `write_paths`, `checks`, `.exe` tests, hashes, the log-equality and HEAD gates, delivery blocks and the timeout. |
| `guest_native.py` | **Keep, slimmed:** the CLI invocation with native tools, stream parsing and sign-in reporting. Apply S2 and S3. Let the Codex helper keep its native tools and settings. Remove `CREATE_NO_WINDOW` and the timeout. |
| `guest_process.py` | **Remove.** Use plain `Popen` with terminate/kill. |
| `guest_workspace.py` | **Remove,** except `validate_return`, which moves into `guest.py`. |
| `claude-guest.md` | **Rewrite to match.** Drop `write_paths`, `checks`, the `.exe` guidance and the stop-verification procedure. |

## Accept as-is

### A · Coder autonomy (preliminary concern)

**Confirmed.** It is covered by M2 and S1.

### B · Helper commands run with normal OS permissions

**Accept.** Native Claude runners and Coders already run commands with the user's OS permissions, and the checks are the project's own tests and builds. This is not a new risk, and adding a sandbox would be the kind of scaffolding this review argues against.

### C · `workflow-version-advanced` records requestor = Orchestrator

**Accept; it is a legitimate exception.** The installation upgrade is the real cause of the event, so `Orchestrator` is the honest value. The code is consistent with itself (`task_log_schema.json:2290-2291`, `workflow_protocol.py:494-495`). Three sentences say the requestor is never Orchestrator: Codex `workflow-protocol.md:126`, Claude `workflow-protocol.md:153` and Claude `orchestrator.md:11`. Each needs "except `workflow-version-advanced`" so that an agent reading them is not confused.

### Other things checked and accepted

- **The version update is implemented as agreed:**
  - one event plus the top-level update;
  - replay derives the effective version;
  - providers require 2.2.0 or later.

  Its liveness preconditions and per-checkpoint version check are over-built (O34, O35).
- **Return attribution:** the wrapper comes from the `handback` tool input and names the session and turn. That covers the PoC's false-success case with little code. Keep it.
- **Wrapper relay:** the Orchestrator relays the wrapper to `record-handoff`, matching native Codex returns.
- **Same-provider behaviour:** with no `provider` set, existing configurations resolve as before (`workflow_protocol.py:255-259`).

### Follow-up outside this commit

The user's rule — no hash checks, and no stops over task-log oddities — also applies to parts of the **v2 shared runtime**, which predate this commit. One example is the relocation hash check at `validate_orchestrator_artifacts.py:145-151`. More generally, validator diagnostics can block recording when the outcome is fine.

That audit is outside this review's scope. I recommend adding it to the [roadmap](../future-improvements/roadmap.md) as a separate item:
- classify each validator and replay gate as *fixed in conversation*, *warning* or *outcome-blocking*;
- keep only the outcome-blocking gates as stops.

It should not delay the Codex-hosted fixes.

## Testing-only

**What the native evidence establishes.** A real Claude Code guest ran each lead role on Windows through the bridge. It published checkpoints, returned wrappers the shared recorder accepts, and called a Codex explorer. That is good evidence for launching, attribution and recording.

**What it does not establish.**
- **That a real Codex Orchestrator can follow `claude-guest.md`.** `tests/native_codex_guest.py` writes each request itself, including the hand-chosen `write_paths` and `checks` (`:238-246`).
- **Anything about realistic scale.** A one-function fixture cannot reach the timeouts or the tool limits.

**The seven Windows failures.** They are pre-existing and not regressions; this commit does not change their files. All are in `test_claude_runtime.ClaudeStartupCheckTests`:
- Most come from POSIX shell-script fake binaries (`WinError 193`).
- One reflects a real platform gap: `check_claude_code.py:73` hard-codes `.venv/bin/python`, while a Windows venv uses `Scripts\python.exe`.

The same platform-neutral rule applies here. Fix that path, and the documented `bin/python` commands, before testing the Claude-hosted direction on Windows.

**Recommended testing.** One test only:

> After the simplification, run one real Codex-Orchestrator-driven feature on a small but realistic project, once on Windows and once on macOS.
>
> The project should have more than one module, a test command that is a script or wrapper, and a check that takes longer than a few minutes. Judge the run by the outcome: an approved, reviewed and working feature without user intervention beyond the approvals.

The first version's timeout unit test is withdrawn, because there are no timeouts to test.

## Contract and proposal changes

### Shared contract

**1. Stop rule: best effort, recoverable through Git.** Replace "verify that all relevant guest processes, commands and helpers have ceased executing" with:

> To stop a guest, end the guest CLI process with the ordinary process API on every platform. Do not require platform-specific verification that every descendant has ended. Before a replacement writer starts, compare the working tree with the last delivered checkpoint; any unexpected change is handed to the replacement writer or reverted through Git. Interrupting a turn without ending the process is not a stop.

What this trades: a rare stray descendant could write after the stop. The next writer's working-tree check, the checkpoint diff or the Reviewer shows it, and Git reverts it. In exchange, no platform-specific containment is needed, and every platform behaves the same.

**2. Scope sentence.** Add to "Role authority and Git ownership":

> Coding authorization covers the approved tasks. A guest role uses its own harness's native tools with the same authority as the native role. The guest Coder chooses its files, checks and commands. Do not require the Orchestrator to predeclare implementation paths or commands.

**3. Outcome over process.** Add a short principle to the contract:

> Safeguards guard the outcome and the approval and review structure. Process anomalies, such as a changed log, an unexpected HEAD, a failed push or a model fallback, are reported to the agent or the Orchestrator and handled in conversation. They stop the flow only when they put the outcome at stake, and then as a question to the user. Hard time limits are not used.

**4. Requestor exception.** The `workflow-version-advanced` event has requestor `Orchestrator`. Add this in both protocols, and in the contract if it repeats the rule.

### Claude-hosted proposal

Add a short "Engineering direction from the first implementation" paragraph:
- **Native tools.** The Codex guest keeps its native tools and the same settings a native Codex role of that kind uses. Do not port the MCP workspace layer.
- **No predeclared scope.** The Orchestrator does not predeclare paths or commands.
- **No hard timeouts.**
- **Stop.** End the guest process with the ordinary process API, under the best-effort stop rule. Use no Job Objects or process groups.
- **Platform-neutral.** Use identical code paths on Windows and macOS, with binaries found through `PATH`. Fix the Claude skill's Windows venv paths first.
- **Return.** Keep the shared recorder path and a single validated `handback`, with diagnostics fixed in conversation.

## Severity summary

| Item | Class | Blocks the next implementation? |
| --- | --- | --- |
| M1 hard timeouts | Must fix: remove them all | Yes |
| M2 predeclared paths and checks, `.exe` tests | Must fix: remove them | Yes |
| M3 guests lost their native tools | Must fix, through S1 | Yes, as a design decision |
| M4 Windows-only containment | Must fix: delete it and use plain terminate/kill | Yes, with the stop-rule amendment |
| M5 process-integrity stops | Must fix: remove them or report and continue | Yes, with the outcome-over-process principle |
| S1 native tools; thin MCP only for return and cross-provider helper | Simplify | Decide before the Claude-hosted work |
| S2 strip environment overrides | Simplify | No |
| S3 tool inventory and model abort | Simplify | No |
| A Coder autonomy | Confirmed (M2, S1) | — |
| B helper OS permissions | Accept | No |
| C version-event requestor | Accept, with a one-line wording fix | No |
| Catalogue O1–O37: every overcomplication by location | Remove, native or soften, as listed | O1–O33 with the fixes above; O34–O37 no |
| Shared runtime and version update | Accept, with O34 softened and O35 removed | No |
| Shared-runtime gate audit (no hash checks, outcome-only stops) | Roadmap follow-up | No |
| Seven Windows test failures | Testing-only; not a regression. Fix the venv path before Claude-hosted Windows tests | No |
| One real Codex-Orchestrator-driven run on Windows and macOS | Testing-only | After the fixes |

## Reconciliation with an independent GPT-6 assessment

The user shared a second assessment of this review and of `9d9826b`. It agrees with the direction: a thin, cross-platform launcher, native tools, no predeclared scope, no timeouts and no Job Objects. It also qualifies several points. I checked each one against the code and the installed CLIs, and traced the checkpoint cases in temporary repositories built with the existing `test_checkpoint` fixtures. **Where this section differs from earlier sections, this section wins.**

### R1 · The standard for keeping a safeguard: refined

**GPT-6 is right; the bar changes.** "Obvious and frequent" was too narrow. The test is net practical benefit:
- the probability and consequence of the failure;
- whether Git or a conversation can recover from it;
- what the safeguard costs in interruptions, maintenance, brittleness and lost autonomy.

A check that never fires on a valid run, and that protects state the workflow cannot rebuild, is worth keeping even if the failure is rare. **Stop the flow** only when continuing would break:
- the review process;
- the approval process;
- the outcome;
- the ability to resume from authoritative state.

### R2 · Native permissions: S1 made concrete

**GPT-6 is right that `dontAsk` alone breaks autonomy.** In `-p` mode, `dontAsk` denies every tool call that no allow rule covers, so a Coder could not edit or run anything. It is also right that removing `Edit` and `Write` does not stop writes through Bash. The smallest configuration that works uses flags present in the installed `claude` CLI (`--agent`, `--permission-mode`, `--allowedTools`, `--disallowedTools`):

| Guest | Launch | Effect |
| --- | --- | --- |
| Planner, Coder | `--agent flow-<role> --permission-mode dontAsk --allowedTools Bash Edit Write NotebookEdit WebFetch WebSearch` | Edits, runs tests and publishes with no prompts and no path or command lists |
| Architect, Reviewer, explorer, runner | `--agent flow-<role> --permission-mode dontAsk --allowedTools Bash WebFetch WebSearch` | Can run `git`, tests and lookups; their agent definitions already remove the edit tools |
| Codex helper | `codex exec -C <repo> -s read-only` for an explorer; `-s workspace-write` for a runner | Runs in the repository with its normal shell and the user's Codex configuration |

What this does and does not do:
- **Read-only roles stay read-only by contract**, exactly as in the native Claude flow, where `flow-reviewer` also has Bash. It is the same boundary as today, not a weaker one.
- **No guest permission decision stands in for the user.** `dontAsk` never asks anyone and no permission-prompt tool is configured. External operations still go back to the Orchestrator as questions under the existing authorization rules.
- **The user's own deny rules still apply,** because deny rules take precedence over allow rules.
- **There are no recurring prompts** and no predeclared files or commands.

This replaces the vague "role-appropriate allowed tools" in S1. It also corrects O27. The current Codex helper can read code and run predeclared checks through the bridge; the defect is that it cannot use its own shell to find and run the right work. A runner still reports every required check it ran or skipped. The existing completion rule (every required task and check, or a valid exception) keeps a skipped check from being counted as passed, and the lead fixes the omission in the same assignment.

### R3 · Protecting Orchestrator-owned files: my earlier suggestion was overstated

In chat I suggested one native deny rule as the protection for `task_log.json`, `known-issues.md` and `.orchestrator-flow.json`. Against GPT-6's five questions:

1. **Can native rules restrict those paths?** In Claude Code, yes: `--disallowedTools "Edit(**/task_log.json)"` and similar rules.
2. **Do they cover the shell?** No. Edit rules cover Claude's own file tools, not Bash or the scripts it runs.
3. **Does Codex have an equivalent?** Not that I found. Codex sandboxes by writable root, not by denied path.
4. **Would it cause refusals in legitimate work?** No; roles never need to edit these files.
5. **Is protection already sufficient?** Mostly, and it is cross-provider and independent of the tool used:
   - **Committed history is protected.** A commit that writes the task log without being a valid Orchestrator log checkpoint is refused before the push by the mandatory `checkpoint_state.py attempt` step. Trace: "Artifact checkpoints do not write the task log or carry event ranges" (`checkpoint_state.py:265-266`). External commits that touch the log are refused by `:131`.
   - **Damage to committed history in the working copy is detected.** Trace: truncating the working log makes `inspect_delivery` refuse with "Committed history differs from authoritative append-only history" (`:354`). `git checkout -- <log>` restores it, after which delivery reads `delivered`.
   - **Residual risk.** A guest could edit entries the Orchestrator recorded during the producer's turn but has not checkpointed yet, or could forge entries deliberately. That exposure is identical to the native Claude and Codex roles, which all have a shell. The contract covers it, as it does today.

**Recommendation.** Add no new runtime code. Add one contract sentence: if the working log is damaged, the Orchestrator restores it from its last log checkpoint and re-records its own later entries. For Claude guests, the deny rule may be added as a free guard against accidental edits, described as exactly that and not as a boundary.

### R4 · Replay and checkpoint invariants: the gate audit is reworded, and O35 is reversed

**GPT-6's list is right**, and the follow-up audit must name it as exempt:
- append-only history, with validated and replayable events;
- the Orchestrator as the only writer of task-log decisions;
- checkpoint trailers sufficient to find artifact and log checkpoints;
- the links between artifact work, recorded approvals and published checkpoints;
- rebuilding state without inventing decisions or approvals.

Reword the audit: **keep checks that protect authoritative state and meaningful evidence; remove incidental checks that add friction without improving the outcome or recoverability, or that duplicate another guarantee.** Hashes and consistency checks are not removed just because they are bookkeeping.

**O35: I withdraw "Remove"; keep it.** Before this commit, `workflow_version` was immutable: `510da73`'s `workflow_protocol.py:980` held it fixed across appends. So a log written by the validator can never fail the per-checkpoint check at `checkpoint_state.py:355-356`; it fires only on a hand-edited snapshot. It costs a valid run nothing and protects authoritative state, which meets R1.

**O34: GPT-6's version is right.** Keep `advance-version` as a plain writer and drop its delivery, liveness and `--invocation` preconditions. The event must come before the first entry that uses a v2.2.0-only selection. Log order guarantees that, and the event is delivered with the next normal log checkpoint, with no separate ceremony.

**O36: agreed.** Switch hosts at a coherent role boundary. Undelivered artifacts and unfinished work are still found through the task log and the existing delivery inspection; only the extra reconciliation procedure goes.

### R5 · Malformed checkpoint trailers: my earlier remedy was wrong

**What the traces show:**
- **Before the push, the case is already caught and fixable.** I traced three malformed shapes on an artifact commit: a missing space, a wrong feature and a repeated trailer. Every one was refused by `record_push_attempt`, which every publisher must run before pushing, through `checkpoint_history` (`checkpoint_state.py:88`, `:243-244`, `:247-249`). Resetting or amending the unpushed commit restored `delivered`. A malformed log trailer is also refused before the push: `event_commits` does not see the commit, so delivery reads `uncommitted` and `attempt` refuses it.
- **After the push, the block is permanent.** That happens only when a publisher skipped `attempt`, or a person pushed by hand. From then on, `inspect_delivery`, `attempt` and workspace validation (and therefore `record-handoff`) all refuse. A later corrective commit does not help. An exact-commit `accept-external-commit` grant does not help either: `tests/test_spec_input_commits.py:343-349` pins that a malformed trailer cannot fall back to an input. The block can hit artifact commits and log commits.

**GPT-6 is right that "treat it as an ordinary commit" does not work.** It moves the failure to `external_commit_prerequisites` (`:286`), which needs a user grant. It would also still refuse a log commit at `:131`, and it would hide which producer did the work.

**The smallest correction:**
- **v2.2.0, no code.** S1's native guests publish through `git` and `checkpoint_state.py attempt`, as the native contracts already require. Add one sentence to the Planner and Coder contracts: if `attempt` refuses the trailers of your own unpushed checkpoint, amend that commit and retry; it was never published. Optionally, make the refusal name the malformed trailer instead of saying "do not include unrelated commits", which suggests the wrong fix.
- **Roadmap, both integrations.** Let the existing exact-commit `accept-external-commit` grant cover a pushed malformed commit that does not touch the task log. The commit is then honestly recorded as external input the user accepted, the Reviewer still sees its diff, and the producer republishes its hand-back checkpoint with correct trailers. That costs one user decision, in a case that needs a skipped step to arise. A pushed malformed **log** commit stays unrecoverable without repairing history. Accept that as a residual risk, because the Orchestrator's own `attempt` step prevents it.

### R6 · Hand-backs and push outcomes: three states, kept separate

**GPT-6 is right, and O10 and O26 are clarified rather than reversed.**
1. **The guest produced an authentic return.** The launcher always keeps it, including after a nonzero CLI exit (O26).
2. **The return passes workflow validation.** Diagnostics go back to the guest in the same turn.
3. **Its checkpoints were delivered.** This is not implied by 1 or 2. Workspace validation already refuses to record an artifact hand-back whose checkpoint is not on the remote tip.

So O10 means: keep the return and do not discard or block the turn over the push. The Orchestrator then follows the existing delivery recovery and records the return once delivery is established. My resume argument covers an ordinary failed push on the same branch. A diverged remote or an unknown outcome is reported as `uncertain` by `inspect_delivery`. For a diverged remote it rightly asks for direction instead of force-pushing; that is not presented as delivered. Whether an ordinary failed push should need a user decision before a retry is a shared-runtime question, so it belongs in the R4 audit and not in this commit.

### R7 · Models and attribution: minimal but real

**GPT-6 is right to separate three cases:**
- **An accepted fallback.** Fable's automatic fallback is already an acknowledged limitation. Record the served model and continue.
- **A naming or metadata difference.** Note it and continue.
- **An unapproved substitution on an Architect or Reviewer assignment.** That review does not satisfy the accepted independent review. Keep it as evidence, and rerun the review on the accepted model, or ask the user to accept the substitute.

S3 is refined accordingly: never abort mid-turn, and never let an unapproved model satisfy an independent-review gate.

**Attribution comes from the channel, not from hashes.** The `handback` tool is served by the launcher's MCP server to the one guest process it launched for one invocation. A return arriving there comes from that turn, and the launcher rejects a return whose invocation fields differ from those it launched with. That is enough to tell that a return belongs to the active invocation.

**Resume handles** store the session ID with the feature and the trigger/role. Resume only when those match; otherwise start fresh from the log and checkpoints (O9). A changed setting or a moved checkout does not refuse resume.

### R8 · Best-effort stop: an honest residual risk

**GPT-6 is right that my stop text overclaimed.** A surviving descendant could write after the working-tree check. Replace the sentence "any unexpected change is handed to the replacement writer or reverted through Git" with:

> After ending the guest CLI, compare the working tree with the last delivered checkpoint, and give any unexpected change to the replacement writer or revert it through Git. Do not start a replacement writer while the launched process is still reported running. A rare descendant that survives the stop and writes later is an accepted residual risk. Later checkpoint diffs and the Reviewer can still show it, but nothing guarantees that.

The "still running" check is the launcher's own process handle (`poll` after `kill`), the same on every platform. No containment framework is added.

### R9 · Tests: keep the harness, adapted

**GPT-6 is right; O37 is partly reversed.**
- Delete only the tests that pin removed gates.
- Keep `tests/native_codex_guest.py` as an opt-in regression harness, adapted to the thin launcher without `write_paths` and `checks`. It is test infrastructure that has already exercised real guests.
- Add the real Orchestrator-driven run from [Testing-only](#testing-only), on Windows and macOS where available. Not having both platforms at once does not block the change.
- Bounded waits for startup diagnostics, such as a version probe, are fine. Limits on work are not.

### R10 · Remaining blockers to the thin launcher

There are none. The design decisions are the permission configuration in R2, the attribution by channel in R7 and the stop text in R8. None needs new runtime machinery.

### Severity changes

| Item | Before | Now |
| --- | --- | --- |
| S1 permissions | `dontAsk` with "role-appropriate allowed tools" | The explicit allow lists in R2; read-only roles stay read-only by contract |
| Protection of Orchestrator files | Contract only | Existing Git-level checks plus one contract sentence; the Claude deny rule is an optional accident guard |
| O27 | "Outside the repository" | It lacks native shell autonomy; required-check reporting is unchanged |
| O34 | Soften | Plain writer with no preconditions, delivered with the next log checkpoint |
| O35 | Remove | **Keep** |
| O37 | Replace the harness | Keep it, adapted, plus the real run |
| Stop rule | Implied detection of later writes | Honest residual risk; no replacement writer while the process is known to be running |
| Malformed trailers | Treat as ordinary commits | Caught before the push today; add a contract sentence to amend. Pushed non-log cases go to a roadmap item using the existing exact-commit grant |
| Gate audit | Outcome-blocking stops only | Also keep every check that protects authoritative state, replay and resume |

## Follow-up reviews of the simplification (`7f7cc13`, `f9d5779`)

**Status: resolved, with one open native check.** On Windows, the full suite passed on both commits: 201 tests on `7f7cc13` and 202 on `f9d5779`.

### `7f7cc13`: simplified launcher

The custom workspace layer, the Windows process containment, the predeclared Coder files and checks, the work timeouts and the `.exe` checks are gone. What remains is a native `claude -p --agent flow-<role>` launch, a validated `handback` channel and the Codex helper relay.

The following were all done as recommended:
- valid hand-backs are kept, including after a CLI error;
- the launcher rejects a return whose role, trigger or attempt differs from what it launched;
- a saved session is resumed only for the same feature, role and trigger;
- the stop is best effort, and the Orchestrator waits for the launched CLI to end before another writer starts;
- a mismatched review model is flagged;
- O35 is kept;
- the contract sentences for amending trailers and restoring a damaged log are in;
- the roadmap has the malformed-trailer and safeguard-audit items;
- the Windows interpreter path is fixed.

Two findings remained:
- Architect and Reviewer were limited to one exact diff command, and their runner helpers inherited that limit. The explorer had no Bash.
- The Codex helper's working folder was implicit, and the launch included `--skip-git-repo-check`.

O34's preconditions were kept. The upgrade event now shares the next normal log checkpoint. GPT-6 and I agree to leave the preconditions until a real run shows friction.

### `f9d5779`: both findings fixed

- **Bash restored.** Architect, Reviewer and explorer have plain `Bash`, as their native agents do, and their edit tools stay blocked. The three workarounds are gone:
  - the single allowed command;
  - reading specs with Read instead of the workflow's reader;
  - the Orchestrator running checks for the Reviewer.
- **Codex helper folder explicit.** The helper runs with `-C <workspace>`, and `--skip-git-repo-check` is gone.

The tests cover both fixes. Codex's native runs showed three things:
- the Reviewer's own runner ran a check;
- Architect and Reviewer used the workflow's scripts and inspected Git;
- a real Codex Orchestrator held back a hand-back flagged `review_model_mismatch: true` and recorded nothing.

The mismatch case used a simulated hand-back, which is enough to verify how the host reacts.

### Open check: resolved (`123203b`, `4c06666`)

The Windows failure came from the launch context, not from the local installation or the launcher's design. Codex Desktop sets `CODEX_WINDOWS_REGISTERED_CORE=1` for its packaged runtime, and the nested helper inherited it. The standalone CLI cannot run in registered-Core mode, so it failed before starting a command. The same binary ran normally with the variable unset. A later "Access is denied" result came from the test fixture: Python 3.13 creates private Windows temporary folders that the sandbox account cannot open.

The launcher now keeps the variable only when the helper is the program named in `CODEX_APP_RUNTIME_CLI_PATH`, and omits it otherwise. The rule has no install path or Windows-only check. A real Codex Desktop → Claude Architect → Codex helper run verified the boundaries:
- the explorer read its file and could not write;
- the runner wrote inside the workspace and was denied outside it;
- an intentional `exit 7` came back as 7.

## Final disposition

- **Accepted.** The simplified native-agent architecture at `f9d5779` is accepted with no blocking findings left. The GPT-6 review and this review agree.
- **Read-only roles.** Architect, Reviewer and explorer have their normal native Bash again. Reviewer runs its own check helper with no Orchestrator in between.
- **Codex helpers.** They run through Codex App Server with the consumer checkout as the thread's working folder, a read-only or workspace-write sandbox, approvals `never` and network off.
- **Model mismatch.** A real Codex Orchestrator held back a simulated wrong-model review and recorded no invalid approval.
- **Tests.** The full Windows suite passed: 202 of 202 at `f9d5779` and 207 of 207 at `f636836`. At `4c06666`, the 15 delegation tests pass here; Codex reported the full suite at 208 on `123203b`.
- **Direct Codex helper verified.** It works from Codex Desktop on Windows as of `4c06666`, which passes the Desktop sandbox variable to the helper only when the helper is the Desktop's own runtime. Recovery handling from `f636836` is accepted. macOS remains part of the planned Orchestrator-driven run.
- **O34.** The version-advancement preconditions are deliberately kept for now. They are not an unresolved defect.

## Follow-up review: final corrections (`85701d1`)

**Status: resolved.** This review checks the Codex-hosted corrections that followed the overall Codex review of v2.2.0.

- **Helper changes apply to the next dispatch.** The `helper` tool now replays the authoritative log on each call and uses the current assignment. This matches the Claude-hosted launcher. A call whose current assignment selects Claude is refused, with the revised settings and a pointer to native Agent or the Orchestrator-coordinated fallback. `claude-guest.md` tells the Orchestrator to pass an accepted helper change to the continuing lead at the next coherent boundary. No tool registration, permission change or forced restart was added. The tool is still offered only when a Codex helper route existed at launch. A later switch to Codex for a lead that started without one goes through the Orchestrator-coordinated fallback, as documented.
- **Warnings are forwarded.** `helper_turn()` handles `warning` and `guardianWarning` before the thread-and-turn filter: server-wide warnings and warnings for this thread are kept, and warnings for other threads are dropped. Command evidence, final answers and completion still need the exact thread and turn.

The delegation tests (35, including the new override and warning regressions) and the parity test pass in this review, and `git diff --check` is clean. The Claude-hosted session reports 228 of 228 for the full suite on top of this commit.

## Follow-up review: consistency alignment (`95a02cf`)

**Status: accepted.** The user asked for both directions to behave the same way. This commit makes the Codex host enforce the review-substitution rule the way the Claude host does, and clarifies when a helper change takes effect for a native Claude helper.

- **Recording a guest's return.** `guest.py record` replaces the old step of passing `handoff.wrapper` to `record-handoff`. It reads the complete `handoff` event from stdin.
  - An Architect or Reviewer event flagged `review_model_mismatch` is refused before the log is touched, unless `--accept-substitution` is passed.
  - Otherwise it gives the original wrapper, unchanged, to the shared `record_handoff`.
  - The user's acceptance uses the same `/capability` override and `acknowledged_limitations` mechanism as the Claude host, and the flag carries no authority.
  - There is still one recording step, with no new wrapper format, schema field, event type or file.
  - Native Codex returns keep `record-handoff`.
  - `SKILL.md`, `orchestrator.md`, `workflow-protocol.md`, `workflow-recovery.md` and `claude-guest.md` all point Claude guest returns at the new command.
- **Helper change timing.** If an accepted helper change must govern the very next native Claude helper, the Orchestrator sends it before that helper starts, or arranges a coherent yield to do so. Helpers already running can finish. This is instruction only.
- **Tests.** The new regressions check: a byte-identical log after refusal for both review roles; the exact wrapper preserved after acceptance; and ordinary Planner and Coder recording. The delegation tests (37) and parity tests pass in this review, and `git diff --check` is clean. The implementing session reports 230 of 230 for the full suite.

Nit, no action: the `record` subcommand reads `event["review_model_mismatch"]` directly. A handoff event from before this release would fail with a key error, which the launcher's error handler reports, instead of being treated as unflagged. This release's launcher always emits the field, so it has no practical effect.

Both directions now refuse a review that ran on a different model, and both record the user's acceptance the same way. A Claude-native reviewer (not a guest) still gets only the capability note, as in v2.1.x.

## Follow-up: post-release macOS validation

**Status: resolved.** This review's earlier recommendation was to run one real Codex-Orchestrator-driven feature on Windows and once on macOS. That run is now done on macOS, against the released integration at tag `v2.2.0` with no integration code changed. The evidence is in the [Codex-hosted macOS validation](codex-hosted-validation.md#macos-validation).

- **Real feature.** A Codex Orchestrator drove a multi-file feature through final acceptance at event 34. All four leads were Claude guests, and Codex helpers ran a 210-second check. The final log validates with `--workspace`, and the local and bare-remote refs match.
- **Native stop.** Stopping a Claude Coder guest during an active Bash check ended Claude and the check, which ran in its own process group, with no survivors. That run had no nested App Server, so the Claude-hosted macOS stop covers that shape instead.
- **Sandboxed launch.** Inside the Codex sandbox, `claude` reported `oauth_token` instead of the first-party sign-in, so `guest.py` ended `blocked` in under a second. The identical command passed after approval to run outside the sandbox, as on Windows Desktop. `claude-guest.md` now says this for both platforms.
- **Read-only `.git`.** The sandbox kept `.git` read-only, so each Git write in the consumer needed its own approval. This is ordinary Codex sandbox behavior, not a launcher defect.
- **Helper CLI selection.** The Orchestrator first passed the desktop-bundled alpha CLI from `CODEX_APP_RUNTIME_CLI_PATH` as `--codex-bin`. The launcher itself defaults to `codex` on PATH, so the Orchestrator made this choice, not the launcher. `claude-guest.md` now says to pass that runtime only when it is the intended helper CLI.
- **Missed handback, recovered.** One Planner turn printed its wrapper as final text instead of calling the handback tool. The launcher refused it, and a short same-session resume recorded the unchanged wrapper. This is the documented recovery path.

### Harness note, nonblocking

The full native harness requires the Architect to return `accepted: "true"`. Because Planner writes the reviewed spec fresh on each run, a correct conditional verdict fails the harness, as it did here over a Red step that expected a bare `assert` to print the received value. `--from-authorized-spec` covered the later roles. Relaxing the assertion to accept any validated verdict is a possible test-only change, but it is not needed for the release.

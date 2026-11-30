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

## Verdict

**The workflow core is right. The guest layer should be reduced to a thin, platform-neutral launcher for a guest that keeps its native tools. Do that before the Claude-hosted direction, so the second implementation does not copy the current shape.**

- **Approval structure: preserved.** I found no path that weakens it.
- **Shared runtime: good, keep it.** This covers the optional provider field, the version-update event, replay checks, atomic log writes and intermediate-Reviewer provider matching. It is small, matches the contract and is tested.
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
5. **Are any safeguards disproportionately brittle?** Yes. These are the hard timeouts, predeclared scope, the `.exe` tests, Windows-only containment, the hash, HEAD and log-equality gates, the stops for delivery reconciliation, environment refusal, the exact tool-inventory match and the mid-turn model abort.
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

`--permission-mode dontAsk` with role-appropriate allowed tools keeps "no borrowed authority": the guest cannot get approvals from the user.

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

### Components

| Component | Recommendation |
| --- | --- |
| Shared runtime changes: provider, version event, `advance-version`, `write_verified_log`, replay version checks, intermediate-Reviewer provider | **Keep as is** |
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
  - providers require 2.2.0 or later;
  - advancement waits for a quiet point.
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
| Shared runtime and version update | Accept | No |
| Shared-runtime gate audit (no hash checks, outcome-only stops) | Roadmap follow-up | No |
| Seven Windows test failures | Testing-only; not a regression. Fix the venv path before Claude-hosted Windows tests | No |
| One real Codex-Orchestrator-driven run on Windows and macOS | Testing-only | After the fixes |

# Review: Codex-hosted delegation implementation (Claude Code perspective)

Independent review of commit `9d9826b` ("feat: add Codex-hosted Claude Code delegation") on `v2.2.0-heterogeneous-agent-delegation`. The commit was checked against the [shared contract](shared-heterogeneous-delegation-contract.md), the [Codex-hosted proposal](proposal-v2.2.0-codex-hosted-delegation.md), the [Claude-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md), the [PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) and the [validation handoff](codex-hosted-validation.md). I read the actual code: the four `codex-hosted/` modules, the shared runtime and schema diffs, the native instruction changes, the tests and the opt-in native harness. I also ran the Windows suite and checked the local Claude Code 2.1.332 CLI help for the native flags the design depends on.

**The bar for this review.** The bar is the one the user set: maximum autonomous work with minimal user time. The review and approval structure stays out of scope as a complexity target. User approvals of requirements, design and tasks, independent Architect review, explicit coding authorization, independent Reviewer evaluation, finding handling and final acceptance are the product, not overhead. Everything else had to justify itself on four counts: what concrete failure it prevents, how likely that failure is, how bad it would be, and whether normal agents or recovery would catch it anyway.

## Verdict

**The workflow core is right. The guest execution layer is over-built and currently stalls ordinary work. Fix it before starting the Claude-hosted direction, so the second implementation does not copy it.**

- **The shared runtime is good and should stay as it is.** This covers the optional provider field, the version-update event, replay checks, atomic log writes and intermediate-Reviewer provider matching. It is small, matches the contract and is well tested.
- **The approval structure is preserved.** I found no path that weakens it.
- **Agent autonomy is not preserved.** A Claude guest Coder cannot choose its own files or checks, cannot search the codebase, and is killed after 15 minutes. A slow test run also kills the whole Coder turn. These are new restrictions that native Codex and Claude Coders do not have. The small fixture did not hit them, but a real feature would hit them early.
- **About half of the new production code is a custom replacement for Claude Code's own tools and permission system.** Native flags available in the installed CLI (`--agent`, `--tools`, `--allowedTools`, `--permission-mode dontAsk`, `--restricted`) can enforce the same role boundaries with far less code. They also restore the capabilities that the custom layer removed.
- **The guest route refuses to run on macOS.** The cause is that verified termination is implemented only with Windows Job Objects. I recommend a precise contract amendment that keeps the firm rule where the platform can verify termination, and otherwise uses best-effort termination with honest reporting.

## Answers to the required questions

1. **Does it preserve the core review and approval process?** Yes. Guest launch requires a current coding authorization for the current scope (`guest.py:142-146`). Planner can only draft an artifact once the upstream artifacts are approved (`guest.py:83-84`). Every return passes the existing `prepare_handoff` and workspace validation before the Orchestrator records it (`guest_workspace.py:217-220`, `guest.py:470-472`). Architect and Reviewer have no write tools. The guest runs under `dontAsk` with no prompts (`guest_native.py:79-80`), so it cannot approve anything on the user's behalf.
2. **Does it preserve normal agent autonomy?** No, for Coder, and partly for Planner and the helpers. See findings M1–M3.
3. **Is the runtime unnecessarily complicated?** Yes, in the guest workspace layer (S1). The launcher, return attribution, the `handback` tool, cross-provider helper invocation and Windows termination are justified.
4. **What should remain, be simplified or be removed?** See the [component table](#components).
5. **Are any safeguards disproportionately brittle?** Yes: the hard timeouts (M1), predeclared paths and checks (M2), the `.exe`-only check commands (M2), refusing launch when environment overrides are present (S2), the exact tool-inventory match and the mid-turn model abort (S3), and the Windows-only launch (M4).
6. **Should the contract or the Claude-hosted proposal change?** Yes: one stop amendment, one scope sentence and one requestor exception in the contract. The Claude-hosted proposal needs a short paragraph of engineering direction (see [Contract and proposal changes](#contract-and-proposal-changes)).
7. **What must be corrected before the next implementation?** M1–M4 and the S1 design decision. Nothing in the shared runtime blocks the next implementation.

## Must fix

### M1 · Hard timeouts kill legitimate work

**Evidence.**
- The lead turn defaults to `--timeout 900`, 15 minutes (`guest.py:488`). `claude-guest.md` does not mention the flag, so the Orchestrator will use the default.
- Each `run_check` has a 180-second limit. On timeout it touches the stop file, which **stops the entire guest turn, lead included** (`guest_workspace.py:228-234`).
- The Claude helper turn is limited to 220 seconds (`guest.py:348`) and the Codex helper to 230 seconds (`guest_native.py:227-229`).

**Consequence.** An ordinary Coder Green step over several tasks routinely runs longer than 15 minutes. Many real test suites and builds take longer than 3 minutes. On timeout the turn ends as `stopped`, unpublished edits are left in the worktree, and the Orchestrator has to reconcile and re-dispatch. Each retry hits the same limit again. This failure is near-certain on non-trivial features, and the fixture (one `label.py`) could not reveal it.

**Smallest fix.**
- Remove the lead turn timeout, or make it very large; the host can stop the turn.
- Give checks a generous per-check limit that the lead or runner can raise for a known slow suite.
- **A check timeout must fail that check only, never the whole turn.** Reap the timed-out command's own process tree, which is possible because it ran inside the job, and return a timeout result.
- Helper limits should follow the same rule.

No new friction.

### M2 · The metadata-only Orchestrator must predeclare Coder files and exact commands

**Evidence.**
- The Orchestrator must supply `write_paths` and `checks` before dispatch (`claude-guest.md`, "Dispatch and permissions"). Validation happens at `guest.py:127-146`.
- The guest can write only within `write_paths` (`guest_workspace.py:97-99`) and can run only the predeclared check IDs (`guest.py:305-308`, `guest_workspace.py:222-224`).
- Commands must resolve to a `.exe` (`guest.py:169-174`). That rejects `npm`/`npx` (`.cmd`), `gradlew.bat`, `mvn.cmd`, PowerShell scripts and many Windows tool shims.

**Why it matters.**
- The Orchestrator "never reads product patches, source/tests or spec/research bodies" (both `orchestrator.md`). The files a task touches and the project's test commands are in the design, the tasks and the code. The Orchestrator therefore has to guess, using broad subtrees and generic commands, or break its own boundary by reading bodies.
- Under the existing contract, the Coder gives the runner "the exact command/selection" (Claude `coder.md:26`). The decision belongs to the Coder.
- Every miss blocks the Coder with "outside the approved Coder scope" or "check is outside the accepted scope". That forces a yield, a new dispatch and a round trip, even though coding authorization already covers the approved tasks.
- The Coder also cannot add a dependency, update a lockfile, run a code generator or run a formatter, because none of those is a "check".

**The safeguard buys almost nothing.**
- Under the authorized tasks the Coder writes test and source code, and the approved runner then executes that code with the user's OS permissions. An executable allowlist does not contain what the executable runs (see B below).
- What really needs protecting is already protected separately by `write_allowed`. That covers the task log, `known-issues.md`, `.orchestrator-flow.json` and Planner documents (`guest_workspace.py:90-103`), plus checkbox-only edits to `tasks.md` (`:156-157`).
- Independent Review of the cumulative diff from the baseline is the real outcome check.

**Smallest fix.**
- Drop `write_paths` for Coder. Write scope becomes the workspace minus the protected files above.
- Let the Coder pass the command to its runner at run time, as native Coders already do.
- Resolve executables through `PATHEXT`, or run them through the platform shell for the runner, instead of requiring `.exe`.

This removes friction and adds none. S1 achieves the same result more simply.

### M3 · Guest roles lost core native capabilities

**Evidence.**
- Lead and explorer tools are `read`, `files`, `spec`, `diff` and `status` (`guest.py:212-221`). There is **no content search**.
- `files` returns one listing clipped at 12,000 characters with no pagination (`guest_workspace.py:108-114`), so a medium repository is truncated.
- Check output is the **first** 12,000 characters (`guest_workspace.py:235-237`). Test runners print failures and summaries at the end.
- The runner evidence passed back to the lead is only `{check_id, exit_code}` (`guest.py:380-383`).
- The guest has no web access, so `flow-explorer`'s "external documentation" and Planner research are unavailable.
- The Codex helper runs with its shell disabled and only these MCP read tools (`guest_native.py:218-222`).

**Consequence.** Every role does worse work, more slowly. It reads files in 12-KB pages to find a symbol, misses failure output, and cannot research. The cost is lower deliverable quality, not a stall, but it applies to every feature.

**Smallest fix.** Use S1. If the MCP layer is kept, add a search tool and a paginated file listing, return the tail of the output, and include it in the runner evidence.

### M4 · No macOS route

**Evidence.**
- `run()` refuses to start off Windows (`guest.py:396`).
- `Job` raises an error on POSIX (`guest_process.py:16-17`).
- `subprocess.CREATE_NO_WINDOW` is used unconditionally (`guest.py:345`, `guest_native.py:50,229`); that attribute does not exist on POSIX.
- The binaries must be `.exe` (`guest.py:66`).

**Consequence.** The user also works on macOS, and there every Claude guest assignment is "unavailable" and needs direction. That is a whole configuration the feature cannot use.

**Smallest fix.**
- Keep the Job Object on Windows; it is about 120 lines, works and is tested.
- Add a POSIX path in about 20 lines: launch with `start_new_session=True`, stop with `os.killpg(SIGTERM → SIGKILL)` and confirm with `os.killpg(pgid, 0)`.
- Make the creation flags and the `.exe` checks conditional on the platform.
- Do **not** build a macOS containment subsystem.
- This needs the contract amendment below, because a process group cannot catch children that deliberately call `setsid` themselves.

## Simplify

### S1 · Replace the custom workspace tools with native Claude Code tools and permission rules

**What exists.** Claude runs with `--tools ""`, `--restricted`, `--strict-mcp-config` and an MCP server (`guest.py serve` plus `guest_workspace.py`). The server reimplements read, list, spec-read, diff, status, single-substring write, remove, commit/push, check execution and helper calls, with per-call validation of path, role and ownership.

That is roughly 240 lines in `guest_workspace.py` plus the tool specs and dispatch in `guest.py`. It is also the source of M2 and M3: write is text-only with a single exact-substring replace, there is no binary file or executable bit, no directory removal, no search and no shell.

**What the installed CLI already provides** (`claude --help`, 2.1.332):
- `--agent <agent>` runs the real `flow-*` agent as the session. The agents' own docs already use it (Claude `coder.md:48`).
- `--tools` names exactly the built-in tools available.
- `--allowedTools` and `--disallowedTools` take permission rules, including path patterns for `Read`/`Edit` and command patterns for `Bash`.
- `--permission-mode dontAsk` denies anything not pre-allowed, with no automatic approval. That is the contract's "no borrowed authority".
- `--restricted` ignores user and project settings, so the consumer's settings cannot widen what the guest can do.

**Proposed shape.**

| Role | Native tools | Enforcement |
| --- | --- | --- |
| Architect, Reviewer | `Read`, `Grep`, `Glob`, native `Agent` for `flow-explorer` and `flow-runner` | No edit tools and no `Bash`, so read-only is enforced by tool availability, not prompt text |
| Planner | Read tools, plus `Edit`/`Write` allowed only on the feature's spec files and `research/` | Path permission rules |
| Coder | Read tools, `Edit`, `Write`, `Bash` | Deny rules for the task log, `known-issues.md`, `.orchestrator-flow.json` and the Planner documents. This is the authority a Claude-hosted native `flow-coder` already has |
| Explorer helper | Read tools plus `WebFetch`/`WebSearch` | Read-only tool set |

Keep a small MCP server for just three things native tools cannot do:
- `handback`/`coordinate`, the schema-validated in-turn return. It is valuable, because the guest gets validator diagnostics and fixes them in the same turn.
- `helper`, only for a **cross-provider** helper (a Claude lead starting a Codex helper). Same-provider Claude helpers use the native `Agent` tool, as in the Claude-native flow.
- `question`/`progress`, if passive stream reading is not enough.

The Coder publishes with `git` and `checkpoint_state.py attempt`, exactly as Claude `coder.md:34` already specifies.

**Tradeoff.** The guest Coder gets `Bash`, so prompt-level discipline replaces per-call path checks for edits made through shell commands. That is the same posture the user already accepts for Claude-native Coders, and Independent Review still checks the result.

**Net effect.** Most of `guest_workspace.py` and the tool plumbing go away. M2 and M3 disappear without special fixes, and the guest becomes the same agent the Claude-native flow uses.

### S2 · Strip conflicting environment variables instead of refusing to launch

`authentic_environment` blocks launch if variables such as `ANTHROPIC_API_KEY`, `CLAUDE_CODE_EFFORT_LEVEL`, `ANTHROPIC_MODEL` or `OPENAI_API_KEY` are set (`guest_native.py:28-43`). Users commonly keep an API key in their environment for other tools. That would block every guest launch.

The goal, no silent paid-API route and no overridden model or effort, is met better by **removing those variables from the child environment**. The init check that `apiKeySource == "none"` (`guest_native.py:146`) then proves the plan sign-in was used. This makes the check stronger and removes a stop.

### S3 · Relax the brittle startup and mid-turn checks

- **Tool inventory.** The init event must advertise exactly the expected tools (`guest_native.py:153-156`). Any Claude Code update that adds a default tool would block every launch. Require that the expected tools are present and that no unexpected *write- or exec-capable* tool is present; ignore the rest. Under S1 this becomes "the tools I named are present".
- **Model.** Every assistant event's model is checked, and a mismatch aborts the turn mid-work (`guest_native.py:160-164`). The Claude protocol lists Fable's automatic fallback as an *acknowledged limitation* the user can accept. The bridge ignores that acceptance and kills the turn anyway. Check the model at init. Treat a later mismatch as a reported warning when a matching acknowledged limitation exists, and as an end-of-turn blocker otherwise, without discarding the turn's work.

### Components

| Component | Recommendation |
| --- | --- |
| Shared runtime changes (provider, version event, `advance-version`, `write_verified_log`, replay version checks, intermediate-Reviewer provider) | **Keep as is** |
| `guest.py` launcher: eligibility re-check through the reducer, prompt and context, session and turn binding, resume handle, `handback` capture, final validation | **Keep, slimmed.** Remove the workspace tool specs and the `checks`/`write_paths` plumbing |
| `guest.py` cross-provider `helper` tool | **Keep** for Claude-lead → Codex-helper only |
| `guest_native.py`: CLI flags, sign-in check, stream parsing, Codex helper | **Keep, with S2/S3.** Let the Codex helper use its native sandbox (`-s read-only` for an explorer, `workspace-write` for a runner) with its shell enabled. That is real, cross-platform filesystem enforcement and needs less code than MCP-only tools |
| `guest_process.py` Windows Job Object | **Keep, and add a POSIX process-group path** (M4) |
| `guest_workspace.py` | **Mostly remove** (S1). Keep `validate_return`, moved into `guest.py` |
| `claude-guest.md` | **Rewrite to match.** It should drop the request fields `write_paths`, `checks` and the `.exe` guidance |

## Accept as-is

### A · Coder autonomy (preliminary concern)

**Confirmed and upgraded to Must fix.** See M2.

### B · Helper commands run with normal OS permissions

**Downgraded to accept.**

Native Claude `flow-runner` and the Claude-native Coder run commands with the user's OS permissions today. The approved checks are the project's own tests and builds, which the authorized Coder is writing anyway. A filesystem or network sandbox is not an existing Orchestrator Flow guarantee for Claude-executed work, so this is not new authorization risk. The Job Object is honestly described as lifetime control only (`claude-guest.md`).

The narrow difference is that Codex-native runners get Codex's sandbox and Claude-guest runners do not. The S1 table keeps that difference where it exists natively: a Codex helper uses its own sandbox.

### C · `workflow-version-advanced` records requestor = Orchestrator

**A legitimate exception; needs a one-line documentation fix.**

The schema fixes actor and requestor to `Orchestrator` (`task_log_schema.json:2290-2291`), and replay enforces that pair (`workflow_protocol.py:494-495`). Three places say "Requestor is never Orchestrator": Codex `workflow-protocol.md:126`, Claude `workflow-protocol.md:153` and Claude `orchestrator.md:11`.

The true cause of the event is the installation upgrade, not a user request or a role return. Writing `User` would falsely attribute the event to the user, so `Orchestrator` is the honest value. Add "except `workflow-version-advanced`" to those three sentences. It is not a correctness problem: the code is consistent with itself.

### Other things checked and accepted

- **Version update.** It is implemented as agreed:
  - one event plus the top-level update (`validate_orchestrator_artifacts.py:201-216`);
  - replay derives the effective version and requires the field to match (`workflow_protocol.py:54-60`, `:1008-1010`, the final check);
  - committed checkpoints are checked against the version at their own position;
  - providers require 2.2.0 or later (`validate_configuration`, `:261`);
  - advancement waits for delivered checkpoints and a quiescent or not-started role (`resume_action`, `:1073-1081`).

  The atomic `os.replace` write (`:264`) is a quiet improvement.
- **Return attribution.** The wrapper comes from the validated `handback` tool input and must carry `context_id` equal to the Claude session (`guest.py:463-464`, `guest_native.py:188-191`). The result must name the exact submitted turn (`guest_native.py:200-201`). A runner's check evidence is written by the tool server, not reported by the model (`guest.py:380-383`, `:355-359`). This covers the PoC's false-success case with little code.
- **The launcher re-checks eligibility through the existing reducer** (`guest.py:107-119`): correct role and trigger, attempt number, recovery gate, delivered checkpoints. This is cheap reuse rather than new state, so it is fine.
- **The log must not change during a guest turn** (`guest.py:465`). This is consistent with single-writer ownership. If the Orchestrator records a user decision mid-turn, the return needs reconciliation. That is rare and recoverable.
- **The Orchestrator relays the wrapper JSON to `record-handoff`.** This matches how native Codex returns are handled. The bridge already validated it, so a relay error would fail recording visibly.
- **Same-provider behaviour.** `Replay.assignment` returns the resolved provider as `platform` and strips `provider` from the settings (`workflow_protocol.py:255-259`). With no `provider` set, existing configurations resolve exactly as before, and the existing suite passes.

## Testing-only

**What the native evidence establishes.**
- On Windows, a real Claude Code CLI guest can run each lead role through this bridge.
- It can publish real checkpoints and return wrappers that the shared recorder accepts.
- It can call a real Codex explorer, with the provider coming from the host-relative default.
- The Job Object stops a nested check's child process.

That is solid evidence for the transport, attribution, recording and termination.

**What it does not establish.**
- **That a real Codex Orchestrator can follow `claude-guest.md`.** `tests/native_codex_guest.py` is a Python harness acting as the Orchestrator. It writes each request itself, including `write_paths=("label.py", "test_label.py")` and a hand-chosen `checks` command (`:238-246`). It never shows an Orchestrator choosing those from metadata alone, which is exactly the question in M2.
- **Anything about scale.** A single-function fixture cannot reach the timeouts, list truncation or missing search behind M1 and M3.

**The seven Windows failures.** I reproduced them. All are in `test_claude_runtime.ClaudeStartupCheckTests`, and this commit changes neither `tests/test_claude_runtime.py` nor `check_claude_code.py`. They are therefore independently established as **not regressions from this commit**. The causes differ:
- Most come from POSIX shell-script fake binaries (`[WinError 193] %1 is not a valid Win32 application`).
- One reflects a **real Windows gap** in production code: `check_claude_code.py:73` hard-codes `.venv/bin/python`, but a Windows venv uses `Scripts\python.exe`. The Claude skill's documented commands use `bin/python` throughout.

That gap does not matter for this direction. It **does matter for the Claude-hosted direction on Windows**, where the Claude startup check and recording commands must work.

**Recommended additional tests.** Only two, both to resolve real uncertainty:
1. After M1–M3 or S1, **one real Codex-Orchestrator-driven run** of a small but realistic feature. The repository should have more than one module, a test command that is a `.cmd` or a script on Windows, and a check that takes longer than 3 minutes. Run it once on Windows and once on macOS. This tests the instructions and the autonomy fixes together. Do not add more fixture permutations.
2. A unit test that a timed-out check reports a check failure and leaves the lead running (M1).

## Contract and proposal changes

### Shared contract

**1. Stop rule, amended for proportion.** The current text says "verify that all relevant guest processes, commands and helpers have ceased executing". The proposed replacement:

> Before declaring a guest stopped, releasing conflicting ownership or starting a replacement writer, terminate the guest's process tree with the platform's native mechanism and confirm termination where the platform can report it. Where it cannot fully confirm, report the uncertainty, and check the working tree against the last delivered checkpoint before the replacement writer starts. An interrupted turn alone still establishes nothing.

What this trades:
- **Kept:** the firm part, that an interrupted turn is not a stop. The PoC proved that hazard, and the Windows path still verifies termination fully.
- **Relaxed:** on platforms without job accounting, a child that deliberately calls `setsid` could survive and write later. That is rare in practice, because it requires daemonizing test or build tooling. It would also show up as an unexpected working-tree change at the next checkpoint or in the Reviewer's diff.
- **Gained:** macOS works with about 20 lines of code instead of a second containment subsystem.

Manual cancellation of an active guest is itself rare, so this relaxation is proportionate.

**2. Scope sentence.** Add to "Role authority and Git ownership":

> Coding authorization covers the approved tasks. The guest Coder chooses its files, checks and ordinary implementation commands within them, as a native Coder does. Enforce read-only roles through tool availability and protect Orchestrator- and Planner-owned files. Do not require the Orchestrator to predeclare implementation paths or commands.

Without this sentence, "the Orchestrator's authorized scope" reads as though path and command allowlists were required, which is how M2 arose.

**3. Requestor exception.** In both protocols, and in the contract's version paragraph if it repeats the rule, add one clause: `workflow-version-advanced` has requestor `Orchestrator`.

### Claude-hosted proposal

Add a short "Engineering direction from the first implementation" paragraph:
- **Native permissions.** Use the Codex guest's native sandbox and approval controls for role boundaries: `read-only` for Architect, Reviewer and explorers, `workspace-write` for Planner and Coder, with no approval auto-reviewer. Do not port the Codex-hosted MCP workspace layer. The Codex sandbox is real and cross-platform, which no custom tool layer can match.
- **No predeclared scope.** No predeclared Coder paths or commands.
- **No hard turn timeouts.** A check timeout fails only that check.
- **Stop.** Use an isolated `app-server` per delegation, terminated through the same Windows Job Object or POSIX process group, under the amended stop rule. The Claude integration keeps its own copy of the small process module, since integrations do not share runtime files by reference.
- **Return.** Keep the shared recorder path. Capture the wrapper from the schema-constrained turn result, or from a single `handback`-style tool if in-turn validation feedback proves valuable.
- **Windows prerequisite.** Fix the Claude startup check and the documented `.venv/bin/python` commands for the Windows venv layout before Windows native tests of this direction.

## Severity summary

| Item | Class | Blocks next implementation? |
| --- | --- | --- |
| M1 hard timeouts, a check timeout kills the lead | Must fix | Yes |
| M2 predeclared Coder paths and commands, `.exe`-only checks | Must fix | Yes, as a design decision |
| M3 no search, truncated listings, head-only check output, no web | Must fix (S1 resolves it) | Yes, as a design decision |
| M4 Windows-only guest launch | Must fix, with the contract amendment | Yes, for the contract amendment |
| S1 native tools instead of the custom MCP workspace | Simplify | Decide before the Claude-hosted work |
| S2 strip environment overrides instead of refusing | Simplify | No |
| S3 exact tool inventory, mid-turn model abort | Simplify | No |
| A Coder autonomy | Confirmed (M2) | — |
| B helper OS permissions | Accept | No |
| C version-event requestor | Accept, with a one-line documentation fix | No |
| Shared runtime and version update | Accept, good | No |
| Seven Windows test failures | Testing-only, not a regression; one exposes a real Windows venv-path gap relevant to the Claude-hosted direction | No |
| Real Codex-Orchestrator-driven run on Windows and macOS | Testing-only | After the fixes |

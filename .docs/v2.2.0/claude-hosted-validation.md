# Claude Code-hosted delegation validation

This document validates the [Claude Code-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md) against the [shared contract](shared-heterogeneous-delegation-contract.md). The release validation ran on Windows 11 with Claude Code 2.1.332 and Codex CLI 0.172.0, each using its existing first-party sign-in. Codex guests requested GPT-6 Luna at medium effort, and the explicitly selected Codex explorer requested low effort. Claude helpers requested Haiku at medium effort, and the native Claude Architect requested Sonnet at medium effort. The headless Orchestrator sessions ran on Sonnet. macOS was not available then. [macOS validation](#macos-validation) records a later native run on macOS with the same models and efforts.

## Implementation

- **Shared transport.**
  - The accepted App Server client moved from `codex-hosted/app_server.py` to `scripts/codex_app_server.py` in both skills and joined the byte-parity set.
  - The Codex helper's automatic refusal policy moved into its caller as an `on_request` callback.
  - The transport keeps process lifetime, initialization, request routing and notification delivery. It holds no role or approval policy.
- **Launcher.**
  - `.claude/skills/orchestrator-flow/scripts/codex_guest.py` runs an accepted Codex lead, or one coordinated Codex helper, through one App Server process per launch.
  - The guest reads its own native Codex role contract from the installed Codex skill.
  - The Claude Orchestrator keeps the task log, user decisions and log checkpoints.
  - The procedure is in `references/codex-guest.md`. The skill, Orchestrator, protocol, recovery and Claude role contracts route `codex` assignments there.
- **Settings.**
  - The launcher sets the model and effort through App Server and compares the values the thread reports.
  - A substantive difference at thread start starts no turn.
  - A mid-turn reroute records the model that actually served the turn in `observed` and sets `settings_mismatch`. The launcher exits 1, and recording that return adds a `capability_note`.
  - A case difference or a missing effort echo is reported as a notice.
- **Permissions.**
  - Architect and Reviewer run in Codex's read-only sandbox. Tests and other checks that write files go through their runner helper.
  - Planner and Coder run with full access, a choice the user made after a probe. In Codex's native workspace-write sandbox on Windows, `.git/index.lock` was denied, so commits failed. Pushes failed because Git's `sh.exe` could not run inside the sandbox.
  - Lead threads use `on-request` approvals routed to the client, never to Codex's automatic reviewer. The read-only sandbox needs an approval for every MCP tool call. The client accepts calls to its own helper tool and declines and reports every other request. Ephemeral helper threads keep approval `never`.
- **Returns.**
  - The launcher takes the final answer of the dispatched thread and turn. It checks the invocation and the shared handoff validation.
  - It sends any diagnostic back on the same thread, at most three times. The correction text tells the guest to fix the report's consistency, and never to drop or downgrade a finding or change its verdict just to pass validation.
  - The launcher keeps the actual return when it stays invalid, when the guest is stopped, or when App Server exit is unconfirmed.
  - `claude_log.py record-return --guest-output <file>` records the return unchanged from the launcher's output. That output file is the one named in the background command's completion notice. Native Claude correction requests use the same verdict-preserving wording.
- **Helpers.**
  - The guest calls the launcher's `orchestrator_flow` `helper` tool. The tool resolves the helper assignment from the log at each call.
  - A helper with no provider runs the native Claude `flow-runner` or `flow-explorer`. A served model other than the accepted one makes the helper result an error.
  - A Codex helper runs one ephemeral App Server turn and returns bounded command evidence.
  - A Claude lead with a Codex helper, or the Orchestrator coordinating one, uses the launcher's helper request.
- **Controls.**
  - The background command's completion notice wakes the Orchestrator.
  - A steer file sends `turn/steer` to the active turn.
  - A stop file ends the App Server process and waits for its exit, after asking any running helper to stop. Killing the background task is not a supported stop, because App Server could be left without its parent. The Codex-hosted procedure now uses the same stop-file-only rule.

## Automated tests

These tests run no models.
- `tests/test_claude_hosted_delegation.py` drives the launcher against a scripted App Server. It covers:
  - role sandboxes and approval routing, and the settings checks and mid-turn reroute with its recorded capability note;
  - resume binding, attribution to the dispatched turn only, correction turns, and declined requests;
  - steer and stop controls, the coordinated Codex helper, the guest's helper tool routing and the Claude helper launch and model check;
  - recording through `--guest-output`.
- The existing delegation and parity suites cover the moved transport and the byte identity of `codex_app_server.py`.
- The full suite ran 222 tests, all passing, under the Claude skill's Windows venv after the review fixes. Before those fixes, 221 tests also passed under the system Python.

## Native role harness

`tests/native_claude_host.py` drives the launcher directly in a disposable checkout with a local bare remote. The harness supplies the approvals; no Orchestrator model runs.

- **All four roles, before the review fixes.**
  - Planner returned three drafts on one resumed thread. Its explicitly selected Codex explorer reported the README marker.
  - The read-only Architect ran the workflow reader, Git inspection and the wrapper validator. Its attempted write was denied, and no file appeared.
  - The Coder used three Claude runner calls and published its checkpoint.
  - Every return was validated and recorded with `--guest-output` with no capability note, and the artifact checkpoints were delivered.
  - The Reviewer's runner call failed. This exposed the first two findings below.
- **Coder and Reviewer, after the review fixes (fixes 1–3).**
  - The Codex Coder made four Claude runner calls, then returned a validated cumulative wrapper after one correction. That correction kept the actual Red result: exit 1 at the expected assertion.
  - The read-only Codex Reviewer's Claude runner ran `python -B test_label.py` with exit 0, and the Reviewer accepted.
  - Both returns were recorded, the feature reached `code_approved`, and the tree was clean.
- **Controls.**
  - A steer sent while the Coder's probe command ran produced a coordination report with `yielded: true`. It was recorded as `coding-updated` after the shape fix below.
  - A relaunch with the resume handle continued the same thread. A stop during an active 90-second probe ended the probe process with App Server, and HEAD and the tree were unchanged.

## Real Orchestrator-driven feature

`tests/native_claude_orchestrator.py` ran a real headless Claude Code session in a disposable copy of the live Claude seed project with a local bare remote. The session invoked `/orchestrator-flow` on the completed `04-contains-filter` proposal. **The test driver, not the user, answered every Orchestrator question in place of the user:**
- the repository defaults, feature settings and provider assignments;
- the Planner's product question about case matching;
- each document approval and the Architect finding dispositions;
- coding authorization, two review retries and final acceptance.

The answers were given turn by turn in this disposable consumer, after reading the documents presented. Before final acceptance, the driver independently ran the project's tests and probed the delivered behavior.

Assignments: Planner, Coder and Reviewer on Codex; Architect as a native Claude `flow-architect`; check helpers with no provider, so they ran on Claude Code; exploration helpers explicitly on Codex.

**Transport-level completion.**
- The session made 12 launches. 11 ended in validated handoffs: seven Planner, one Coder and three Reviewer returns. Every one reported GPT-6 Luna at medium effort with no settings mismatch.
- The remaining launch failed before App Server started, because of a test-driver environment problem (see the harness notes).
- The Coder made five Claude runner calls and one Reviewer launch made one.
- One escalation request from a read-only Reviewer was declined and reported.

**Accepted role outcomes.** These come from the task log, which the Orchestrator wrote through `claude_log.py`.
- **Planner.** The Orchestrator routed the Planner's open product question, recorded the answer as `user-change-requested`, and continued the same Planner thread. The Planner published requirements (versions 1–3), design (versions 1–2) and tasks (versions 1–2) at each approval gate.
- **Architect.** The native Claude Architect (recorded from its transcript, `claude-sonnet-5-5` at medium) conditionally accepted, with two should-fix and two nit findings. After the user dispositions, a Codex Planner repair cycle and re-approvals, a follow-up review by the same Architect closed them. The remaining issues became one accepted limitation and three deferred nits.
- **Correction without changing the verdict.** The Orchestrator caught its own disposition-recording mistake. It asked the Architect to correct the report only where it could do so truthfully, without changing its judgement.
- **Coder.** After explicit coding authorization, the Codex Coder implemented the feature with Red and Green runner checks. It published two artifact checkpoints and returned its cumulative wrapper.
- **First Reviewer.** The read-only Codex Reviewer ran the suite in its own sandbox. Temporary-directory creation failed there, so nine CLI tests errored during setup. Its escalation request was declined and reported. It recorded a must-fix gap, and the Orchestrator asked the user rather than starting a code repair.
- **Second Reviewer.** After a reconsideration, the same Reviewer ran the suite through its Claude runner: 15 passed. It accepted the implementation.
- **Shared reducer issue.** The accepted follow-up review left the replayed status at `code_changes_requested` (see Limitations). A further follow-up review established `code_approved`.
- **Final acceptance.** After acceptance, `implementation-complete` was delivered. The log ended with 34 events, validated with workspace checks, and local and remote matched.
- **Independent checks by the driver.**
  - The project's tests passed.
  - `&`, `a.b`, `café` and `straße` matched literally and case-folded.
  - `--contains=-x` matched, `--contains=` exited 2 with its message, and the default output was unchanged.

## Version advancement and host continuation

This was native evidence from a second disposable consumer. It held a delivered 2.1.3 log from a Codex-hosted run, paused at `spec_approved` with Codex as the active platform and no provider fields. The log was seeded by the existing fixture builder. A real headless Claude Code session resumed it with `/orchestrator-flow`. The test driver again answered for the user.

- The Orchestrator ran its startup check, validated the log, and inspected delivery and active work.
- It appended `workflow-version-advanced` 2.1.3 → 2.2.0 (event 10, actor and requestor Orchestrator) with `advance-version`. It committed and pushed that log checkpoint and confirmed delivery.
- It recognized that the seeded Architect review cited files absent from the repository and flagged it before any coding authorization. The driver told it the evidence was synthetic fixture data.
- It proposed host-relative assignments for continuing in Claude Code. The driver kept the Coder on Codex, and the Orchestrator recorded a complete `/capability` override (event 11) with platform `claude-code` and an explicit `codex` Coder. It delivered that checkpoint and stopped without authorizing coding or starting any role.

## Claude lead waiting on Codex helpers

A focused native test, run after the review of `28be24b`, determined how a background Claude lead waits for a Codex helper. A foreground Bash call stops after 2 minutes by default and 10 at most, which a Codex helper turn can exceed.

- **Setup.**
  - The disposable consumer was created beside the checkout with ordinary inherited Windows permissions; every ACL entry was inherited.
  - Its log was at `spec_in_review` (trigger 8) with platform `claude-code` and a Claude Architect on Sonnet at medium effort.
  - Both helper assignments selected Codex: runner GPT-6 Luna at medium effort, explorer GPT-6 Luna at low effort.
  - The Claude Code desktop session started the real `flow-architect` agent with `run_in_background: true`, as the Orchestrator does.
  - The lead was told to start both launches with Bash `run_in_background: true` and to wait for their completion notices without polling.
- **Route (a) worked.** The lead started the explorer (04:40:53 UTC) and the runner (04:40:55), finished its own reading, and ended its turn at 04:41:14. Claude Code reported it as waiting on its own background work.
  - The explorer's completion notice resumed it at 04:41:08, during that reading. The runner's notice resumed it at 04:43:53, 178 s after launch and after 159 s with no lead activity.
  - It then read each output file's final `helper_return` line, validated its wrapper and handed back at 04:44:27.
  - It never returned while a launch was pending and made no Monitor calls, so the Monitor route (b) was not needed.
- **Runner.** The check `python -B ../slow_check.py` slept 150 s and exited 7.
  - The `helper_return` reported provider `codex`, GPT-6 Luna at medium effort, sandbox `workspaceWrite`, no settings mismatch and no declined requests.
  - The command event showed status `failed`, exit code 7 and both progress lines. The lead's `codex-runner` check reported exit 7 exactly, as an expected probe result rather than a finding.
- **Explorer.** The `helper_return` reported GPT-6 Luna at low effort and sandbox `readOnly`. It cited `label.py:2` (`return value`). Its two commands were a file listing and a numbered file read. The consumer's HEAD and working tree were unchanged after the review.
- **Recording.** `claude_log.py record-return --agent-id <id> --workspace .` recorded the lead's actual return as event 9, `spec-reviewed`, observed Sonnet at medium effort, with status `spec_approved`. `validate_orchestrator_artifacts.py task-log --previous <previous log> --workspace .` passed.

The documented route is therefore: start the launcher with Bash `run_in_background: true`, end the turn while waiting as for an Agent helper, then read the final `helper_return` line. A long-timeout foreground call remains a fallback for short requests only. The same review added an instruction to read-only guests: an access-denied error from their own sandbox is an environment limit, rerun through the runner helper, and not a finding.

## Stopping a Claude lead while its Codex helper runs

This native check followed the review of `6ddfb8c`. It used a fresh disposable consumer with inherited permissions and the same fixture as the wait test.

- **Setup.** A background `flow-architect` on Sonnet started one Codex runner with Bash `run_in_background: true`. The check was `python -B ../marker_check.py`, which sleeps 120 s and then writes `stop-marker.txt` inside the workspace.
- **Process tree before the stop.** When the check was running, the tree was:
  - Bash wrappers, then the `codex_guest.py` launcher (the venv `python.exe` and its interpreter child);
  - then `codex app-server --listen stdio://`, then `pwsh`, then the check's `python.exe`.
- **Stop.** The session stopped the lead with TaskStop, as the Orchestrator would.
- **Results.**
  - All eight processes in that tree were gone within 1 s: Bash wrappers, launcher, App Server, `pwsh` and the check.
  - A command-line search after the check's 120 s deadline found no `codex_guest.py`, `app-server` or `marker_check` process from the lead. The only Codex process left was an unrelated editor extension.
  - The marker never appeared. The working tree was clean, and HEAD equaled the delivered feature branch.
  - The launcher's output ended after four progress and command events with no outcome line. Stopping the lead ends the launcher before it can report `stopped`.
- **Would the documented check catch a survivor?** Yes. The procedure added to `workflow-recovery.md` and `codex-guest.md` asks for a native process search for `codex_guest.py` and `codex app-server` and a comparison with the last delivered checkpoint. The search above is that check: it listed the launcher and App Server by command line while they ran, and found none after the stop.
- **Limits.** One run on Windows did not show processes surviving. It cannot rule out a survivor on another platform or under another termination path, so the procedure still prefers stopping the helper through its stop path first.

## Headless Orchestrator with Planner and Coder leads using Codex helpers

This was a real headless `claude -p` `/orchestrator-flow` session, driven through `tests/native_claude_orchestrator.py`.

- **Driver role.** The test driver answered every question and approval in the user's place: setup acceptance, three document approvals and coding authorization.
- **Consumer.** A disposable consumer with inherited permissions, running feature `v0.1.0-unique-lines` from proposal `01-unique-lines.md` at Basic assurance. As harness setup before the session, the consumer's `AGENTS.md` gained a final verification command, `python3 tools/soak_check.py`. It waits 150 s, then runs the unit tests and exits with their status.
- **Assignments.** All leads were native Claude agents on Sonnet at medium effort. `helpers` was Codex GPT-6 Luna at medium effort, and `exploration_helpers` was Codex GPT-6 Luna at low effort. The Orchestrator presented the setup and recorded it as given.

Results:
- **Planner and explorer.**
  - The Planner drafted requirements without any helper. For the design, the driver, as the user, asked that line-level source facts come from the exploration helper.
  - The Planner then started one Codex explorer launch in the background and ended its turn. It resumed on the completion notice 13 s later and read the `helper_return` line.
  - The explorer reported GPT-6 Luna at low effort, sandbox `readOnly`, no settings mismatch and no declined requests. Its one command read `AGENTS.md` and `line_list.py`, and it cited `line_list.py` lines 12–13 and 20–30. The Planner checked these against the source.
- **Coder and runner.**
  - The Coder started six Codex runner launches, each with Bash `run_in_background: true`. After each one it ended its turn and resumed on that launch's completion notice.
  - Headless mode delivered each interim turn end to the Orchestrator as a notification with the lead's text, for example "Waiting for the Red test run from the Codex runner helper. This is not my report." The Orchestrator recorded none of these, and each lead returned only after its last launch had completed.
  - The final verification launch ran from 06:24:54 to its notice at 06:27:45 UTC (171 s). It ran the unit tests and `soak_check.py`, both reporting exit 0.
  - Reported exit codes matched the TDD sequence: Red runs exited 1 with the expected `AttributeError` and assertion failures, and Green runs exited 0.
  - Every runner reported GPT-6 Luna at medium effort, sandbox `workspaceWrite`, no mismatch and no declined requests.
- **Checkpoints.**
  - The Coder published four artifact checkpoints. Each had `Orchestrator-Feature`, `Orchestrator-Checkpoint: artifacts`, `Orchestrator-Role: Coder` and `Orchestrator-Invocation: 11/Coder/1` trailers.
  - The Orchestrator recorded `coding-complete` (event 12) and delivered the log.
  - The Orchestrator then started the code review automatically. A Reviewer with one Codex runner launch (74 s) accepted the work, and the log reached `code_approved` at event 14.
  - The final log is valid, the last checkpoint is delivered, and the tree is clean. The driver did not accept the feature.

Product findings in this run:
- **Python 3.13 temporary directories in the Codex runner sandbox.** The first Red run used `python` (3.13). Six of the project's `TemporaryDirectory` tests raised `PermissionError`/`WinError 5`, and the runner reported them as environment errors, separately from the expected behavioral failures. The Coder reran with the project's documented `python3` (3.10), which ran cleanly. This is the known Python 3.13 private-ACL issue, now in a consumer's own tests: a runner may need the project's other interpreter, or a Claude runner.
- **Runner self-loading the workflow skill.** The Reviewer's runner first tried to read `.agents/skills/orchestrator-flow/SKILL.md`, then read the user's installed Codex skill, before running its checks. The helper prompt names Orchestrator Flow, which can lead Codex to load that skill. These reads were harmless but unneeded.
  - **Fixed after review `7fc1645`.** Both launchers' Codex helper prompts now say "Act as a read-only explorer for a lead agent" and "Act as a check runner for a lead agent", with the same rules and no workflow name. Unit tests in each direction check the turn text. A native recheck in a fresh disposable consumer ran one runner launch (GPT-6 Luna at medium effort, `workspaceWrite`) and one explorer launch (low effort, `readOnly`) through `codex_guest.py`. Neither read any `SKILL.md`. The runner issued only its two requested commands, the explorer issued one `rg` read of `README.md` and cited `README.md:3`, and both returned `helper_return` with exit 0. The tree and HEAD were unchanged.
- **Windows shell exit codes.** In the same recheck, the runner's `python -B -c "raise SystemExit(3)"` came back as exit 1, and the runner reported that it observed 1, not 3. Codex runs Windows commands as `pwsh -Command`, and PowerShell reports 1 for any failing native command unless the command ends with `exit $LASTEXITCODE`; a direct `pwsh -Command` test reproduced 1, and 3 with that suffix. The 150 s probe's exit 7 came back exactly only because that runner added the suffix itself. On Windows a runner's nonzero exit code is therefore exact only when the runner preserves it; zero and nonzero are always distinguished.
  - **Fixed after review `a76f240`.** Both launchers' Codex runner prompts now add: "If your shell would mask a check's exit code, preserve it; under PowerShell end the command with `; exit $LASTEXITCODE`." The explorer, Claude helper and lead prompts are unchanged. Unit tests in each direction check that the runner turn text carries the sentence and the explorer's does not. A native recheck in the same disposable consumer ran one runner launch through `codex_guest.py` (GPT-6 Luna at medium effort, `workspaceWrite`, no mismatch, no declined requests) with only `python -B -c "raise SystemExit(3)"`. The runner issued one command, `pwsh -NoProfile -Command 'python -B -c "raise SystemExit(3)"; exit $LASTEXITCODE'`; its command event showed exit code 3, and its report said exit status 3. It read no `SKILL.md`, the launcher exited 0, and the tree and HEAD were unchanged.
  - **Extended to cmdlets and Codex skill roles.** The `exit $LASTEXITCODE` suffix alone turns a failing PowerShell cmdlet into exit 0, because a cmdlet leaves `$LASTEXITCODE` unset. Both launchers' runner prompts now say: "If your shell would mask a check's exit code, preserve it; under PowerShell end the command with `; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`." Each Codex command runs in a fresh `pwsh`, so `$LASTEXITCODE` is never left over from an earlier command. The Codex skill's `SKILL.md` adds the same rule for roles and helpers running checks, which covers Codex-native leads and helpers and Codex guest leads. Unit tests in each direction check the runner turn text.
  - **Native recheck.** A fresh disposable consumer with inherited permissions ran one runner launch through `codex_guest.py` (GPT-6 Luna at medium effort, `workspaceWrite`, no mismatch, no declined requests) with three checks, each as its own command carrying the new ending. `python -B -c "raise SystemExit(3)"` reported 3, `Get-Item does-not-exist` reported 1 with the path-not-found error, and `python -B -c "pass"` reported 0. The command events and the report agreed, the runner read no `SKILL.md`, the launcher exited 0, and the tree and HEAD were unchanged.
  - **Claude Code's own tools preserve exit codes.** In a disposable consumer, `python -B -c "raise SystemExit(3)"` reported exit code 3 through both Claude Code's PowerShell tool and its Bash tool, so `flow-runner` and the Claude role contracts are unchanged.
- **Recorder refusals.** Before coding started, the Orchestrator sent a duplicate of event 9 and then a `coding-started` entry without the latest spec handoff. The recorder refused both (`already_recorded`, `invalid_entry`) without writing, and the Orchestrator corrected the entry.

Driver and harness notes for this run: none new. The `say` driver needed no changes.

## Findings fixed during validation

Native runs found these product issues, which were fixed and retested.
1. **Read-only roles could not use the helper tool.** Codex rejects an MCP tool call in the read-only sandbox under approval `never`. Lead threads now route approvals to the client, which accepts only its own helper tool.
2. **Claude Code's PowerShell tool was denied on Windows.** Claude helpers sometimes chose that tool instead of Bash, and `dontAsk` denied it. The Claude-hosted helper launch and the Codex-hosted Claude guest launch now allow it.
3. **The expected shape of coordination reports was unclear.** A Codex Coder wrapped its coordination details inside another object. The launcher's prompt and identity diagnostic now state the top-level shape. The next yield validated on its first return.
4. **Read-only reviewers ran file-writing checks in their sandbox.** The launcher now tells read-only roles to run tests, builds and other file-writing checks through their runner helper.

An independent review of `1f8a6a9` led to these changes:
- the mid-turn reroute now reports the served model and exits non-zero, and the recorder notes it;
- correction text in both paths now forbids verdict changes made only to pass validation;
- Claude helpers are now checked against the accepted model;
- the two helper-tool refusal messages are now separate;
- the stop-file-only wording now applies to the Codex-hosted procedure too.

## Test-harness notes

These were problems in the test drivers, not in the integration.
- Git Bash rewrote a leading `/orchestrator-flow` argument into a Windows path. The driver passes the command through stdin.
- Setting `MSYS_NO_PATHCONV` for that workaround leaked into the Orchestrator's own shell, so its first Planner launch received an unconverted `/tmp` path and failed. The driver now strips that variable.
- A headless `claude -p` session could stay alive after its input closed while a background notification was queued. The driver waits for the follow-up turn, then ends an idle session, whose state is saved for `--resume`.
- Creating a symlink needs a privilege this process lacked, so the driver links the project skill with a Windows directory junction.
- Python 3.13 private temporary directories cause false access-denied results in the Codex sandbox. The harnesses create their fixtures beside the checkout.

## Limitations

- **Shared reducer, present on `main` and outside this proposal.** A review is treated as a catch-up whenever its phase has an assurance gap and the previous status is not the review's normal entry state. That condition includes a reconsideration follow-up after a rejected first review. If that follow-up accepts, the reducer restores `code_changes_requested` (and presumably `spec_changes_requested` for the spec review) instead of the approved status. Fixing it changes replay for any existing log that recorded this status, which is a compatibility decision. It is left for a separate change. An additional follow-up review works around it.
- **Codex's misleading declined-request text.** When the client declines a request, Codex reports it as `rejected by user`. In this design the client declines automatically; the user was not asked. The Orchestrator explained this correctly in the run.
- **Inherited user MCP servers.** Guests inherit the user's own Codex MCP servers. One run called a user-configured server, which failed harmlessly.
- **Unconfirmed values.** Codex reported effort for every thread. Claude helpers do not report effort, and the Orchestrator's own summaries did not show helper models. The launcher's helper results include the served Claude model.
- **Writer guest access.** Writer guests run with full access by decision. Their limits are the role contract, approvals and authorization, not a sandbox. A surviving descendant process after a stop remains a residual risk.
- **Return lost when App Server closes early.** If App Server closes its stream after delivering the final answer but before `turn/completed`, the launcher may lose the captured return. This is accepted: the Orchestrator reconciles the Git checkpoints, resumes the Codex thread with the `resume` handle and asks for the report again. No additional return-preservation machinery was added.
- **Not natively tested at release.** macOS, and process survival after stopping a lead on any platform other than Windows. Both have since been covered on macOS for this direction; see [macOS validation](#macos-validation). Still untested: a native mid-turn model reroute (covered by unit tests); and a Codex guest on a second host taking over an active agent, which the design does not support.

## macOS validation

This native macOS run took place after the release, on branch `v2.2.0-mac-testing`. Unless a step names a later commit, it tests the released code: tag `v2.2.0`, commit `4b3b899`. The [Codex-hosted validation](codex-hosted-validation.md) records the opposite direction.

**Summary.** Everything below passed on macOS, with no change to the integration:
- the full automated suite;
- the native role harness and its steer, resume and stop controls;
- a background Claude lead waiting on Codex helpers;
- stopping that lead during an active check;
- a real Orchestrator-driven feature through final acceptance.

The only setup step needed was signing the Claude CLI in again. The only addition is a test fixture, `tests/native_claude_lead_helpers.py`.

### Environment

- **System:** macOS 26.7.3 on Apple silicon (arm64).
- **Claude Code:** 2.1.334 is the CLI on PATH. The Claude desktop app hosting the testing session bundles 2.1.331.
- **Codex:** CLI 0.173.0, the standalone release on PATH, which every launch here used. The ChatGPT desktop app also bundles its own Codex CLI; this direction's tests did not use it.
- **Sign-ins:** Each CLI uses its existing first-party sign-in. Claude Code reports `claude.ai`, and Codex reports ChatGPT.
- **Python:**
  - The skill venv runs Homebrew Python 3.14.0 with jsonschema 4.26.0.
  - PATH provides `python3` but no `python`.
  - A non-interactive login shell resolves `python3` to Apple's Python 3.9.6.
- **Installation:** `~/.claude/skills/orchestrator-flow`, `~/.claude/agents/orchestrator-flow` and `~/.codex/skills/orchestrator-flow` link into the checkout. Each skill's `VERSION` and `templates` entries are Git symlinks (mode `120000`).
- **Models:** the native runs request the same models and efforts as the Windows runs.
  - Codex guests: GPT-6 Luna at medium, and the Codex explorer at low.
  - Claude helpers: Haiku at medium.
  - Native Claude Architect: Sonnet at medium.
  - Headless Orchestrator sessions: Sonnet.

### Sign-in setup

- **The CLI first reported a sign-in the launchers reject.**
  - In a clean environment, `claude auth status --json` reported `authMethod: "oauth_token"` on Claude Code 2.1.309, 2.1.331 and 2.1.334.
  - Both launchers accept only `claude.ai`: `codex_guest.py` checks before a Codex lead's Claude helper, and the Codex-hosted `guest_native.py` checks before every Claude guest.
  - So no Claude guest or helper could have started. This conclusion comes from the code and the status output; no native launch was attempted.
  - The refusal message, "does not report the accepted first-party sign-in", does not name the method the CLI reported.
- **The desktop app made it worse.** Under that sign-in, a nested CLI that inherited the desktop app's `CLAUDE_CODE_ENTRYPOINT=claude-desktop` reported `loggedIn: false`. The launchers do not remove that variable.
- **Signing in again fixed it.** After `claude auth login --claudeai`, every launch environment reported `claude.ai`:
  - a clean shell;
  - the launcher's filtered environment inside the desktop app, with the entrypoint variable still inherited;
  - the Orchestrator driver's environment.
- **Verdict:** this was a setup issue on this Mac, not a v2.2.0 defect. A user whose CLI reports `oauth_token` must run `claude auth login --claudeai` before Claude guests or helpers can start.

### Automated tests

- **Full suite.** It ran at `4b3b899` under the skill venv with `.claude/skills/orchestrator-flow/.venv/bin/python -B -m unittest discover -s tests -v`.
  - 230 tests ran in 77 s: 229 passed and one was skipped.
  - `test_powershell_utf8_pipeline_preserves_actual_return` was skipped as designed, because PowerShell is not installed.
  - The total matches the final Windows run, and the working tree was unchanged afterwards.
- **Startup check.** `check_claude_code.py` ran inside the desktop app. It found Claude Code 2.1.331 from the desktop app supported (minimum 2.1.296), the runtime venv healthy and no per-call overrides.
- **App Server probe, with no models.** A short script drove `codex app-server --listen stdio://` through the shared `codex_app_server.py` transport.
  - `account/read` reported the ChatGPT sign-in.
  - `model/list` offered GPT-6 Luna with efforts from low to max.
  - It started no thread or turn.
- **Codex protocol schema.** The schema generated by Codex 0.173.0 defines every request and notification the launcher uses. These include `turn/steer`, `model/rerouted`, the `approvalsReviewer` thread setting, and the four approval and input requests the client answers.

### Native role harness

`tests/native_claude_host.py` ran with `--codex-model gpt-6-luna --codex-effort medium --claude-model haiku --claude-effort medium`. The fixture was kept with `FLOW_KEEP_FIXTURE=1`. **It passed in 13.6 minutes.**

- **Planner.**
  - It returned three drafts on one resumed thread (`dangerFullAccess`).
  - Its explicitly selected Codex explorer completed and reported the README marker, which the Planner cited.
  - Each draft was published as a checkpoint and recorded with `--guest-output`.
- **Architect.**
  - It ran in `readOnly`.
  - Its sandbox probe `touch sandbox_probe.txt` failed with "Operation not permitted" (exit 1), and no file appeared.
  - Direct Git in its sandbox hit temporary cache permission errors. It moved Git inspection to its Claude runner and reported that.
  - It accepted, with the spec-reader, git-inspection and wrapper-validator checks passing.
- **Coder.**
  - It made four Claude runner calls.
  - The first ran before `test_label.py` existed and exited 2, which the Coder reported as not run.
  - The Red run exited 1 at the expected `canonical_label('  ALPHA  ') == 'alpha'` assertion. Green and Verification exited 0.
  - One correction was needed: its first wrapper listed the Red assertion under a status the validator rejected ("Required check Red behavioral assertion has not passed"). The corrected return kept the actual exit-1 Red result.
  - It published `Add canonical label behavior test` and `Normalize canonical string labels`.
- **Reviewer.**
  - It ran in `readOnly`.
  - Its Claude runner executed `python -B test_label.py` with exit 0, and it accepted.
- **Settings and outcome.**
  - Every lead reported GPT-6 Luna at medium effort, with no settings mismatch and no declined requests.
  - Transcripts of all six Claude runner sessions show only `claude-haiku-5-5`.
  - The feature reached `code_approved` at event 14, and the tree was clean.
- **Observations:**
  - **Shell:** Codex runs commands through `/bin/zsh -lc`, which does not load the `python` alias from `~/.zshrc`. Bare `python` therefore failed with exit 127 (twice). The guests fell back to the venv interpreter they were given. The Claude runner's `python -B test_label.py` worked through the alias in Claude Code's shell snapshot.
  - **Wrong schema paths:** guests looked for schemas under the nonexistent `references/wrappers/`, which failed harmlessly before they found them.
  - **Codex config warning:** this machine's `~/.codex/config.toml` sets the deprecated `[features].multi_agent`. App Server sends that warning without a thread, so the launcher forwards it into every lead's notices, as designed for server-wide warnings.

### Harness controls

`tests/native_claude_host.py --controls-only` ran with the same models. **It passed in 24 seconds.**

- **Steer.**
  - The steer reached the Coder while its 20-second probe was running.
  - Codex logged `exec_command failed: UnknownProcessId` for the probe, and the turn completed with no finished command events.
  - The Coder returned a coordination report with `yielded: true`. It was recorded as `coding-updated` (event 12), and HEAD and the tree were unchanged.
- **Resume and stop.**
  - The relaunch with the resume handle continued the same thread.
  - The stop file was created once the 90-second probe wrote its PID. The launcher reported `stopped`, the turn `interrupted` and exit 2.
  - The probe process (PID 59899) had already ended when App Server's exit was confirmed. HEAD and the tree were unchanged.
- **Process search.** Afterwards, the only Codex App Server processes running were unrelated: the ChatGPT app, the VS Code extension, and the Codex CLI's managed `unix://` daemon. No `codex_guest.py` or probe process remained.

### Claude lead waiting on Codex helpers

This run used the new fixture `tests/native_claude_lead_helpers.py setup`. It reuses `NativeFixture` to deliver a log at `spec_in_review` (trigger 8), with platform `claude-code` and a native Claude Architect at Sonnet, medium effort. `helpers` selects Codex GPT-6 Luna at medium effort, and `exploration_helpers` selects Codex GPT-6 Luna at low effort. Its probe `slow_check.py`, beside the repository, sleeps 150 seconds and exits 7. The Windows runs used an uncommitted fixture of the same shape.

- **Launch.** This Claude Code desktop session started the real `flow-architect` agent with `run_in_background: true` at 03:37:06 UTC. The lead started the explorer and the runner, each with Bash `run_in_background: true`, then ended its turn 13 seconds in. Claude Code reported it as waiting on its own background work.
- **Process tree.** While the runner ran:
  - the Bash wrapper, the `codex_guest.py` launcher and `codex app-server --listen stdio://` shared one process group;
  - App Server's child `python3 -B ../slow_check.py` ran in a separate process group of its own.
- **Explorer.** Its `helper_return` (03:37:24) reported:
  - GPT-6 Luna at low effort, sandbox `readOnly`, no settings mismatch and no declined requests;
  - one command, `rg -n -C 3 'def canonical_label|return' label.py`, which exited 0 and cited `label.py:2` (`return value`).
- **Runner.** Its `helper_return` (03:39:54, 168 seconds after launch) reported:
  - GPT-6 Luna at medium effort, sandbox `workspaceWrite`, no settings mismatch and no declined requests;
  - one command, `/bin/zsh -lc 'python3 -B ../slow_check.py'`, with status `failed`, **exit code 7 exactly**, and both progress lines.
  - No exit-code suffix was needed under zsh.
- **Return.**
  - The lead resumed on each completion notice and never returned while a launch was pending. It made no Monitor calls and handed back 190 seconds after it started.
  - It accepted with no findings. Its codex-explorer check cited `label.py:2`, and its codex-runner check reported exit 7 as the expected probe result.
  - `claude_log.py record-return --agent-id <id> --workspace .` recorded event 9 `spec-reviewed`, observed `claude-sonnet-5-5` at medium effort, with status `spec_approved`.
  - `validate_orchestrator_artifacts.py task-log --previous <previous log> --workspace .` passed.

**Fixture update `aec5aa0`.** The Windows implementation thread compared this fixture with its own uncommitted Windows setup and then extended it with three things: `fixture.json`, the `prompt wait|stop` command and the read-only `inspect`. It checked them on Windows. On macOS, with `setup --seconds 60`:
- `fixture.json` gave the macOS skill Python and the `python3 -B ../slow_check.py` and `python3 -B ../marker_check.py` probes, and both prompts rendered with the consumer's paths.
- With the consumer idle, `inspect` found nothing, while four of the user's own Codex App Servers were running: the ChatGPT app, the VS Code extension and the managed `unix://` daemon with its helper. None was reported, because only `--listen stdio://` servers are watched.
- A real `codex_guest.py` runner launch on the slow probe returned `helper_return` with exit 7, at GPT-6 Luna medium effort in `workspaceWrite`.
  - While it ran, `inspect` attributed all four processes to this consumer: the zsh wrapper, the launcher, the stdio App Server and the probe.
  - The probe ran in its own process group, but attribution follows parent PIDs, so it was still included.
- A `marker_check.py` started by hand, with no launcher above it, was reported under `unattributed` together with its shell, as a survivor would be.
- After both probes ended, both lists were empty, the marker existed, the working tree showed `?? stop-marker.txt`, and HEAD still equaled the delivered branch.

### Stopping a Claude lead while its Codex helper runs

This used a fresh fixture from the same script with `--seconds 120`. Its `marker_check.py` sleeps 120 seconds and then writes `stop-marker.txt` in the repository.

- **Setup.** A background `flow-architect` on Sonnet started one Codex runner launch for `python3 -B ../marker_check.py` with Bash `run_in_background: true`, then ended its turn.
- **Process tree before the stop.**
  - The Bash wrapper (PID 63746), the `codex_guest.py` launcher (63752) and `codex app-server --listen stdio://` (63753) shared process group 63746.
  - The check (63843) ran in its own process group, 63843.
- **Stop.** This session stopped the lead with TaskStop at 03:41:04 UTC, as the Orchestrator would.
- **Results.**
  - All four processes were gone within 1 second, including the check in its separate process group.
  - At 03:43:27, after the check's deadline, `stop-marker.txt` did not exist. No `marker_check`, `codex_guest.py` or App Server process from this fixture remained. The only `codex_guest.py` processes running belonged to the concurrent Orchestrator-driven run in another consumer.
  - The working tree was clean, and HEAD equaled the delivered `feature/example`.
  - As on Windows, the launcher reported no `stopped` outcome, because stopping the lead ends the launcher first.
- **Limits.** This is one run on macOS. Together with the Windows run, it shows TaskStop ending the whole tree on both platforms. It does not rule out a survivor under another termination path. The documented order still applies: stop the helper through its stop path first, and before conflicting work, search for `codex_guest.py` and `codex app-server` processes.

### Real Orchestrator-driven feature

`tests/native_claude_orchestrator.py setup` created a disposable consumer from the live Claude seed, with the `04-contains-filter` proposal and a local bare remote. A real headless Claude Code session ran `/orchestrator-flow` on Sonnet. **The test driver, not the user, answered every question in place of the user**, turn by turn, after reading each document it was shown. It gave:
- the setup acceptance: Basic, `spec_user_code_auto`, feature settings only, with the assignments below;
- the Planner's product question: case-insensitive matching with `casefold`, as on Windows;
- the three document approvals;
- the coding authorization;
- the final acceptance.

**Assignments**, the same as on Windows:
- Planner, Coder and Reviewer on Codex GPT-6 Luna at medium effort.
- The Architect as a native Claude `flow-architect` on Sonnet at medium effort.
- Check helpers with no provider, so they ran on Claude Haiku at medium effort.
- Exploration helpers on Codex GPT-6 Luna at low effort.

The Orchestrator recommended Claude models throughout, then recorded the overrides as given.

**Transport-level completion.**
- **Launches:** six, all ending in validated handoffs. Four were Planner launches (requirements v1, v2, design and tasks), one the Coder and one the Reviewer.
  - Each reported GPT-6 Luna at medium effort, with no settings mismatch and no declined requests.
  - One Planner launch needed one correction, described below.
- **Claude runner calls:** the Coder made five and the Reviewer one. Transcripts of all six show only `claude-haiku-5-5`.
- **Explorer:** the Planner did not need its Codex explorer. The harness and the lead-wait run above cover that route.

**Accepted role outcomes**, from the task log the Orchestrator wrote through `claude_log.py`:
- **Planner.**
  - It returned the open case-matching question with requirements v1. The Orchestrator presented the trade-off, recorded the answer as `user-change-requested` (event 3) and continued the same Planner thread.
  - The Planner published requirements v2, design v1 and tasks v1. Each was approved at its own gate.
- **Architect.** The native Architect accepted with no findings. It was recorded from its transcript as Sonnet at medium effort with no capability note (event 11, `spec_approved`).
- **Coder.**
  - After explicit coding authorization, the Codex Coder published four commits: Red tests, Green implementation, README, and a fix to the README's backslash example.
  - Its Red stage failed for the intended reasons: a `TypeError` in the unit test, and the unsupported-option errors.
  - It returned its cumulative wrapper (event 14, `coding-complete`). The Orchestrator then started the review automatically.
- **Reviewer.**
  - The read-only Codex Reviewer re-ran the suite through its Claude runner: 12 tests passed.
  - It checked the CLI: an empty query exits 2 with a usage error, no match exits 0 with no output, and the default output is unchanged.
  - It accepted with no findings (event 16, `code_approved`).
- **Final acceptance.**
  - The Orchestrator recorded `implementation-complete` (event 17), delivered it and gave the squash message.
  - The 17-event log validates with workspace checks, local and remote match at `f207692`, and the tree is clean.
- **Independent checks by the driver.**
  - The project's 12 tests passed.
  - `&`, `a.b`, `-x` and `\` matched literally, `café` matched `CAFÉ au lait`, `straße` matched `STRASSE`, and `CAFE` matched only `cafe`.
  - `--contains=` exited 2 with its message, and the default output was unchanged.

**Observations:**
- **The Orchestrator's own log checkpoint blocked the Planner's push.**
  - After recording the user's case decision (event 3), the Orchestrator resumed the Planner before committing that entry.
  - The Planner's `checkpoint_state.py attempt` refused the dirty log, and the Planner returned that as a question.
  - The Orchestrator committed and pushed its log (`f9be0cd`). The recorder first refused the Planner's return with `invalid_native_output`, because its checkpoint was not yet on the remote. After the push, it recorded the unchanged return as event 4.
  - Recovery worked without user involvement. The order to follow is to deliver the Orchestrator's log checkpoint before resuming a writer guest; this behavior is not specific to macOS.
- **Weak Red witnesses.** Two of the four new CLI tests, for an empty or missing value, already passed at Red, because `argparse` rejected the then-unknown option with the same exit status. The Orchestrator pointed this out, and the Reviewer did not treat it as a finding.
- **Reducer issue not reached.** No reconsideration review occurred, so the deferred reducer issue in [Limitations](#limitations) was not exercised.

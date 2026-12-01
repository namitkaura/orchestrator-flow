# Claude Code-hosted delegation validation

This document validates the [Claude Code-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md) against the [shared contract](shared-heterogeneous-delegation-contract.md). The environment was Windows 11 with Claude Code 2.1.332 and Codex CLI 0.172.0, each using its existing first-party sign-in. Codex guests requested GPT-6 Luna at medium effort, and the explicitly selected Codex explorer requested low effort. Claude helpers requested Haiku at medium effort, and the native Claude Architect requested Sonnet at medium effort. The headless Orchestrator sessions ran on Sonnet. macOS was not available.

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
- **Not natively tested.** macOS; process survival after stopping a lead on any platform other than Windows; a native mid-turn model reroute (covered by unit tests); and a Codex guest on a second host taking over an active agent, which the design does not support.

# Review: Claude Code-Hosted Delegation to Codex (v2.2.0)

This is an independent review of the Claude Code → Codex direction from the [Claude Code-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md). It covers commits `1f8a6a9` and `c50a40a` on `v2.2.0-heterogeneous-agent-delegation`, checked against the [shared contract](shared-heterogeneous-delegation-contract.md) and the lessons from the [Codex-hosted review](review-codex-hosted-implementation-claude.md). The evidence is in [claude-hosted-validation.md](claude-hosted-validation.md).

**Status: accepted, with no blocking findings.**

## What was reviewed

- `.claude/skills/orchestrator-flow/scripts/codex_guest.py`, the launcher. It runs an accepted Codex lead or one Codex helper through Codex App Server and serves the lead's `helper` tool over MCP.
- `scripts/codex_app_server.py`, the shared App Server transport. It is now byte-identical in both skills and listed in the parity test.
- `claude_log.py record-return --guest-output`, which records the guest's actual final message from the launcher output.
- The Claude procedure `references/codex-guest.md`, and the updated skill, Orchestrator, protocol, recovery and role contracts.
- The matching Codex-hosted changes in `guest.py`, `guest_native.py` and `claude-guest.md`.

## Findings on `1f8a6a9`, all fixed in `c50a40a`

1. **A mid-turn model switch was recorded as the accepted model (medium).** The launcher marked `settings_mismatch` but exited 0. The recorder took the thread-start model, so a review served by a substituted model entered the log looking correct. Now the launcher records the model that actually served the turn and exits 1. The recorder writes its normal capability note, and the procedure says a mismatched Architect or Reviewer return cannot satisfy the gate. A unit test covers the path from the launcher output to the recorded note.
2. **Correction turns could push a Reviewer to drop findings (low).** Correction text now says to fix the report's consistency and never drop or downgrade a finding or change a verdict just to pass validation. The same wording is in the Codex guest's correction turns, the native Claude correction instructions and the Codex-hosted handback diagnostic.
3. **Claude helpers of a Codex lead were not checked against their accepted model (low).** They are now. An alias such as `haiku` matches any `claude-haiku-…` model, a case difference is a notice, and another model makes the helper result an error. Claude does not report effort, which the validation record states.
4. **One refusal message covered two cases (nit).** A wrong tool name and a stopping launch now report separately.
5. **The stop wording differed between directions.** Both procedures now stop only through the stop file. Killing the background task can leave App Server or a nested CLI running without its parent.
6. **The validation write-up had to say who decided.** It now states that the test driver answered every question and gave every approval in place of the user, in disposable consumers. It separates transport completion from accepted role outcomes, and automated tests from native runs.

## Accepted decisions

- **Planner and Coder run in Codex with full access.** The user chose this. It matches the Codex-hosted direction, where Claude writer guests have unrestricted Bash. Codex's workspace-write sandbox cannot write `.git` and, on Windows, cannot run Git's shell, so it cannot publish authorized checkpoints. Authority still comes from the approved scope and explicit coding authorization.
- **Lead threads use `on-request` approvals routed to the launcher.** The launcher accepts only calls to its own helper tool and declines and reports everything else. Helper threads keep `never`. Read-only roles stay read-only through Codex's sandbox.
- **Read-only Codex leads run file-writing checks through their runner helper.** Tests create temporary files, which the read-only sandbox blocks. The runner is the documented path for checks.
- **Shared transport and recording.** The transport is shared without role policy; the helper refusal policy moved to its caller. Recording reads the guest's actual return and never a copied wrapper.
- **Stop and liveness.** The captured return is kept on stop, and `exit_unconfirmed` and `helper_stop_warning` hold back the next writer. The recovery issue from the Codex-hosted review is not reintroduced.
- **Other native fixes.** The helper assignment is read from the log at each call. The steer path is in. Claude Code's PowerShell tool is allowed for Claude roles and helpers in both directions.

## Native evidence

The [validation record](claude-hosted-validation.md) describes the runs on Windows: all four Codex lead roles through the launcher, steer, yield, resume and stop controls, a real headless `/orchestrator-flow` feature through to final acceptance, and a delivered 2.1.3 Codex-hosted log resumed by a Claude Orchestrator. That last run advanced the log to 2.2.0 and continued on the Claude host with the Coder on Codex. The test driver stood in for the user in each run.

Tests: the 29 delegation tests and the parity test pass in this review, and `git diff --check` is clean. The implementing session reports 222 of 222 for the full suite under the skill's Python environment.

## Deferred: reconsideration status bug (pre-existing)

In the shared reducer (`workflow_protocol.py`, the review-start branch), a review counts as a catch-up whenever its phase has an assurance gap and the previous status is not the normal one. The condition ignores reconsideration. A follow-up review started after the user sends a rejected review back for reconsideration is therefore treated as a catch-up, and when it is accepted the status returns to `code_changes_requested`. `main` has the same logic.

A fix changes how existing logs replay. The disposable run's log, which recorded an extra review as a workaround, would no longer replay. The user has deferred this fix to a later release and kept it out of v2.2.0. The trigger is rare: a reconsideration of a review that has an assurance gap.

## Residual risks and recommended checks

These do not block acceptance.

- **No native run of a Claude lead using a Codex helper.** Only unit tests cover it. In the Orchestrator-driven run the native Claude Architect had Codex exploration helpers but did not use one. The procedure does not say how a Claude lead should run the launcher. A foreground Bash call is subject to the Bash tool's time limit, two minutes by default, which a Codex helper turn can exceed. The procedure should tell Claude leads to run the helper request in the background and read its `helper_return`, or set a long Bash timeout. Then run it once natively.
- **macOS** has not been run in either direction.
- **The read-only check rule depends on the guest following its prompt.** If a read-only Codex lead still runs a check in its own sandbox, the resulting access-denied error can look like a product failure, as one Reviewer reported before the rule was added. One more sentence would help: an access-denied error from its own sandbox is an environment limit to rerun through the runner, not a finding.
- **A descendant process that outlives a stop** remains an accepted risk in both directions.

## Follow-up review (`0a9df78`)

**Status: resolved.** The helper-wait and sandbox-denial gaps listed above are fixed and natively verified. ChatGPT's assessment agreed with this review's residual list and added the two-helper, over-limit test design used here.

- **Waiting on a Codex helper.** `codex-guest.md` and all four Claude role contracts now say to start the launcher's helper request with Bash `run_in_background: true`, end the turn while waiting, and read the final `helper_return` line when the completion notice arrives. A foreground call with a long timeout is only a fallback for short requests.
- **Sandbox denials.** The read-only guest prompt and the procedure say an access-denied error from the guest's own sandbox is an environment limit to rerun through the runner, not a finding. A unit test checks that the sentence reaches the guest.
- **Native test.** A real background `flow-architect` on Sonnet, in a disposable consumer with inherited Windows permissions, used both helpers on Codex:
  - The explorer ran in `readOnly`, cited file and line evidence and changed nothing.
  - The runner check slept 150 seconds and exited 7. The exit code came back exactly from `workspaceWrite`.
  - The lead was idle for 159 seconds, resumed on the completion notice 178 seconds after launch, and returned after 224 seconds. It never returned while a launch was pending.
  - Its return was recorded from its transcript and the log validated as an append-only update.

The delegation tests pass in this review. The implementing session reports 222 of 222 for the full suite and a clean `git diff --check`.

### Remaining, nonblocking

- **Stopping a Claude lead while its Codex helper runs.** The lead chooses the helper's stop path, so the Orchestrator cannot use it. Stopping the lead may end or orphan the launcher, and a Codex runner has workspace-write access. Before starting a conflicting writer after such a stop, confirm no launcher or `codex app-server` process from that lead remains. One sentence in `workflow-recovery.md` would cover this.
- **Headless wake-up for a subagent.** The test started the lead from a desktop session. Headless `claude -p` already woke the Orchestrator itself on background completion, so a subagent is likely to behave the same, but that is unverified.
- The Planner and Coder leads use the same helper path and were not run natively. macOS and a real mid-turn model switch remain untested natively.

## Follow-up review (`7ccc454`)

**Status: resolved.** Two items from the remaining list above are covered: stopping a lead while its helper runs, and headless wake-up with Planner and Coder leads. No new blocking findings.

- **Stop procedure.** `workflow-recovery.md` and `codex-guest.md` now say the same thing. Before stopping a lead, prefer asking it to stop its pending Codex helper through the helper's stop path. After stopping a lead, and before a conflicting writer starts, check with native process tools that no `codex_guest.py` launcher or `codex app-server` process from that lead remains, and compare the working tree with the last delivered checkpoint. No new machinery was added.
- **Native stop check.** A background `flow-architect` started a Codex runner that would sleep 120 s and then write a marker. TaskStop on the lead ended the whole process tree within a second: the Bash wrappers, launcher, App Server, `pwsh` and the check. No marker appeared, and the tree matched the delivered branch. The launcher left no outcome line. The recovery procedure already treats a missing outcome as unfinished work, so this is consistent. This was one run on Windows, so the stop-path preference stays.
- **Headless run.** In a real `claude -p` `/orchestrator-flow` session, the Claude Planner used a Codex explorer and the Claude Coder used six Codex runner launches. The longest launch ran 171 s, past the Bash tool's two-minute default. Both leads ended their turns while waiting and resumed on each completion notice. The Orchestrator saw the interim turn ends and recorded none of them. Exit codes came back exactly. Four checkpoints were published with their trailers, and the log validated, delivered, at `code_approved`. The test driver answered in the user's place. The Planner used the explorer only after the driver asked. That is acceptable, because helpers are the lead's choice.

The delegation and parity tests pass in this review, and `git diff --check` is clean for the commit. The implementing session reports 222 of 222 for the full suite.

### New observations, nonblocking

- **Codex helpers load the Orchestrator Flow skill.** Both launchers start a Codex helper turn with "Act as an Orchestrator Flow runner" (or explorer). The same text is in `codex_guest.py` and in the Codex-hosted `guest_native.py`. Codex matches skills by description, so the runner read the Orchestrator's `SKILL.md` before running its checks. The Codex skill has no helper contract, so that file only gives a helper Orchestrator instructions. This time the reads were harmless. The cost is wasted time and tokens, plus a small risk that a helper follows Orchestrator steps. A cheap fix: drop the workflow name from the Codex helper prompt text in both launchers, because the prompt already holds all of the helper's rules. Claude helpers are unaffected, since they run as their own `flow-*` agents.
- **Python 3.13 temporary directories in the runner sandbox.** A consumer's own `TemporaryDirectory` tests hit `WinError 5` in Codex's workspace-write sandbox, which is the known private-ACL issue. The runner reported these as environment errors, and the Coder switched to the project's documented interpreter. Nothing to change. It belongs in user-facing notes for Windows.

### Still unverified

macOS, process survival after a stop outside this Windows run, and a real mid-turn model switch. The reducer reconsideration bug remains deferred.

## Follow-up review (`aa4bf90`)

**Status: resolved.** Both launchers now start a Codex helper with "Act as a read-only explorer for a lead agent" or "Act as a check runner for a lead agent". The rules are unchanged and the workflow is no longer named. A unit test in each direction checks the turn text. In the native recheck, neither helper read a `SKILL.md`. The delegation and parity tests pass in this review, and `git diff --check` is clean.

### New observation: Windows exit codes from Codex runners (nonblocking)

Codex runs Windows commands with `pwsh -Command`. PowerShell then reports 1 for any failing native command, unless the command ends with `exit $LASTEXITCODE`. Pass and fail are always told apart correctly, but the specific nonzero code is lost. This matters when the code carries meaning. For example, pytest's exit 5 ("no tests collected") would be reported as 1, and a Red step could take it for the expected test failure. The runner prompt already asks for actual exit statuses, so the runner should keep them intact. Recommended: add one sentence to both launchers' Codex runner prompt telling the runner to keep each check's exit code intact when its shell would mask it (with `; exit $LASTEXITCODE` under PowerShell as the example), plus a unit test. Codex leads that run their own checks on Windows behave the same way. That case is not specific to delegation and is outside this release's scope.

## Follow-up review (`74e8b5b`)

**Status: resolved.** Both launchers' Codex runner prompts now say: "If your shell would mask a check's exit code, preserve it; under PowerShell end the command with `; exit $LASTEXITCODE`." The explorer, Claude helper and lead prompts are unchanged. The unit test in each direction checks that the runner text contains the sentence and the explorer text does not. In the native recheck, a Codex runner ran `python -B -c "raise SystemExit(3)"` with the suffix and reported exit 3. It read no `SKILL.md` and left the consumer unchanged. The delegation and parity tests pass in this review, and `git diff --check` is clean.

Nit, no action: the suffix covers native commands such as Python, test runners and builds, which are what runners execute. If a check's last command were a PowerShell cmdlet, `$LASTEXITCODE` could be stale. The runner's own report and its command event still show the failure.

Nothing new is open in the Claude-hosted direction. The remaining items are unchanged: macOS, process survival after a stop outside the one Windows run, a real mid-turn model switch, the deferred reducer bug, and Codex leads' own Windows exit codes outside delegation.

## Follow-up review (`5339a26`, `c9686ef`)

**Status: resolved.** The user chose to fix the PowerShell exit-code gap in v2.2.0 rather than defer it.

- **Runner prompts.** Both launchers now give this ending: `; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`. A success exits 0. A failing native command keeps its own code. A failing cmdlet exits 1. Each Codex command runs in a fresh `pwsh`, so no earlier command's code can carry over.
- **Correction to the previous follow-up's nit.** I said the old `; exit $LASTEXITCODE` ending could leave a stale code after a failing cmdlet. In fact `$LASTEXITCODE` is unset in a fresh `pwsh`, so the old ending turned a failing cmdlet into **exit 0**, a false pass. This review reproduced it directly: `Get-Item does-not-exist; exit $LASTEXITCODE` exits 0, and the new ending exits 1. It also confirmed that a native `SystemExit(5)` exits 5 under the new ending. The fix was therefore worth making.
- **Codex skill.** `SKILL.md` now says that roles and helpers running checks report each check's actual exit code and keep it when their shell would mask it, with the same PowerShell ending. This covers Codex-native leads and helpers, and Codex guest leads, which load the same skill. It is one sentence, with no platform detection, and no shared runtime file changed.
- **Claude side.** Claude Code's PowerShell and Bash tools both reported exit 3 for `raise SystemExit(3)`, so the Claude contracts correctly stay unchanged.
- **Native recheck.** A Codex runner through `codex_guest.py` reported 3, 1 and 0 for a native exit 3, a failing `Get-Item` and a success. Its command events and its report agreed.
- **Roadmap.** Item #13 was added in `5339a26` and then removed in `c9686ef`, because the gap is now fixed. #12, the reducer bug, stays deferred. Both counts now say "twelve".

The delegation and parity tests pass in this review, and `git diff --check` is clean. The implementing session reports 224 of 224 for the full suite. The checkout is clean, and no stray launcher output was committed.

Nothing new is open. What remains untested is unchanged: macOS, process survival after a stop outside the one Windows run, and a real mid-turn model switch. The reducer bug stays deferred under roadmap #12.

## Follow-up review: final corrections (`a041a1a`)

**Status: resolved.** This review checks the Claude-hosted corrections that followed the overall Codex review of v2.2.0. Of that review's four findings, the user and this review agreed to fix three (two of them in this direction) and to document the fourth.

- **A flagged review cannot pass the gate.** `record-return --guest-output` now refuses an Architect or Reviewer return whose launcher outcome has `settings_mismatch`, before it writes anything. The refusal names the model and effort that actually served the turn and tells the Orchestrator what to do next. `--accept-substitution` records the same output only after the user's acceptance has been recorded as a `user-override` of `/capability` that adds the substitution to `acknowledged_limitations`. That uses the existing schema, with no new event or field. The flag carries no authority of its own. Planner and Coder mismatches record as before. `codex-guest.md` and `workflow-recovery.md` now agree, which removes the earlier contradiction where the procedure said to record the flagged return but also said it could not satisfy the gate. The test goes from refusal (log bytes unchanged) to recorded acceptance to `spec_approved`.
- **Warnings are forwarded.** `run_turn()` now handles `warning` and `guardianWarning` before the thread-and-turn filter. A warning with no thread is server-wide and is forwarded. A warning that names this thread is forwarded, and one that names another thread is dropped. Returns, command evidence and turn completion still need the exact thread and turn. This matches the Codex-hosted change in `85701d1`.
- **Documented limitation.** A return can be lost if App Server closes after the final answer but before `turn/completed`. Recovery uses the existing checkpoints and a resume of the thread. No machinery was added.

The delegation tests (35), parity (5) and Claude runtime (25) tests pass in this review, and `git diff --check` is clean. The implementing session reports 228 of 228 for the full suite. No native rerun was needed: one change affects only recording, and the other only which warning lines the launcher forwards.

### Remaining, nonblocking

- **Only Codex guest returns are refused.** A Claude-native Architect or Reviewer whose transcript shows a different model still gets only the capability note, as in v2.1.x. The Codex-hosted launcher flags `review_model_mismatch` and leaves the hold to the Codex Orchestrator's procedure (`claude-guest.md`). That is acceptable there because the Codex Orchestrator records the wrapper as a separate, deliberate step, and its procedure has no contradictory instruction.

## Follow-up: post-release macOS validation

**Status: resolved.** Both directions were tested natively on macOS after release on `v2.2.0-mac-testing`, against the released integration at tag `v2.2.0`. No integration code changed. The evidence is in the macOS sections of the [Claude-hosted](claude-hosted-validation.md#macos-validation) and [Codex-hosted](codex-hosted-validation.md#macos-validation) validation records.

- **macOS, closed.** In this direction the full suite, the native role harness and its controls passed. A real Claude Orchestrator then drove a multi-file feature through final acceptance with Codex Planner, Coder and Reviewer guests and a native Claude Architect. The Codex-hosted direction also passed, including its own real feature through final acceptance.
- **Process survival after a stop, closed for macOS.** Stopping a background Claude lead while its Codex runner helper ran a check in its own process group removed the launcher, the App Server and the check within one second. The check never wrote its marker. The Codex-hosted stop ended a guest's Bash check in its own process group with no survivors. A surviving descendant stays an accepted risk on other platforms and in other process shapes.
- **Background-lead waits.** On macOS a lead that started its Codex helpers with `run_in_background` ended its turn, woke on each completion and used the real results, including a runner's exit 7.
- **Fixture.** `tests/native_claude_lead_helpers.py` now holds the lead-wait and lead-stop tests, with their prompts and a read-only `inspect` command. The Windows thread added those commands, and they were checked on macOS.

### Still open

A real mid-turn model switch is still untested on any platform. The reducer bug stays deferred under roadmap #12.

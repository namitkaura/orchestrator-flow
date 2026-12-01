# Claude Code guest delegation

Use `codex-hosted/guest.py` when the accepted role resolves to Claude Code. Install the native Claude skill and `flow-*` agents, or use the consumer's installed project agents. Keep the existing consumer checkout and its native settings. The launcher finds the signed-in CLI on PATH or takes an explicit `--claude-bin`. It uses the existing first-party sign-in and the accepted model and effort.

## Launch

Pass the logical `invocation` (`role`, `trigger_event_id`, `attempt`) and `context` containing the goal, governing decisions and prior output references as UTF-8 request JSON. Include `resume` when the launcher returned a handle for this feature and trigger/role. A lost session can be replaced using the same approved assignment, log and Git context. For the coordinated Claude-helper path, set `helper` to `helpers` (runner) or `exploration_helpers` (explorer).

```text
python <skill-dir>/codex-hosted/guest.py run --workspace <consumer-root> --log <task-log-ref> --request <request.json>
```

Use a background command session to stay available. `--request -` takes the request on stdin. Use `--claude-skill` and `--claude-python` if installation paths need explicit selection. An installed Claude runtime uses `.venv/Scripts/python.exe` on Windows or `.venv/bin/python` on macOS. `--codex-bin` can select the installed CLI used by a Codex helper.

On Windows the tested Codex Desktop route uses an approved outside-sandbox launch of `guest.py`. A helper inherits `CODEX_WINDOWS_REGISTERED_CORE` only when its executable resolves to the runtime identified by `CODEX_APP_RUNTIME_CLI_PATH`. For a different executable or an absent runtime path, the launcher omits that selector from the helper's child environment.

Claude runs in noninteractive `dontAsk` mode with native Bash, and on Windows also its PowerShell tool. Architect, Reviewer and explorer use it for read-only work under their role contracts. Architect and Reviewer run the workflow reader and validator scripts and inspect Git from the consumer checkout. Native permission denials remain in force. A permission allow rule cannot supply new user authority. Planner owns the approved drafting sequence. Coder discovers its files and chooses the checks in its approved scope. Producers publish with native Git and the existing checkpoint helpers.

The guest uses Claude's native Agent tool for Claude helpers, including the Reviewer's own runner for approved checks. The launcher's `helper` tool starts one ephemeral Codex App Server thread and turn in the consumer Git checkout. It checks the ChatGPT account, accepted settings, read-only explorer or workspace-write runner sandbox, and noninteractive approvals. Unexpected server requests are refused. The returned JSON carries a bounded report and observed command events with status, exit code, and output excerpts. Use those events to distinguish a completed turn from a successful or failed check. Absence of a command event leaves execution unverified. If the accepted route is unavailable, use the existing Orchestrator-coordinated helper path. Refer consequential decisions to the existing approval process.

The helper reports effective model and effort as observed. Case and spacing differences or an omitted effort echo are noted. A substantive mismatch at thread start blocks the turn. If the server reports a different model during the turn, the helper returns the captured evidence with `settings_mismatch`, and that result cannot satisfy the accepted assignment.

When an accepted override changes a helper assignment, tell the continuing lead the affected category, provider, model and effort at the next coherent boundary. Apply the update to subsequent helper work. The Codex helper tool resolves each dispatch from the authoritative log. For a Claude assignment, use native Agent with the revised settings. If the launch-time tool permissions cannot support the revised route, the Orchestrator coordinates the accepted helper and returns its evidence to the same lead.

## Handoff and stop

The `handback` tool captures the actual wrapper or Coder coordination report and gives validation diagnostics in the turn. A matching submission can be captured even if invalid, the CLI exits abnormally, or checkpoint delivery is uncertain. Treat capture, workflow validation and Git delivery as distinct results. After an applicable validated handback and confirmed delivery, pass the exact `handoff.wrapper` to `validate_orchestrator_artifacts.py record-handoff - --log <log> --workspace <consumer-root>`. Use existing recovery for undelivered work. A provider status or prose response alone supplies no lead handback.

Review the served models when exposed. A reported mismatch on an Architect or Reviewer assignment requires checking whether the model was an accepted fallback or a naming difference. Preserve the evidence and rerun on the accepted model or obtain the user's acceptance of a substantive substitution before satisfying the review gate.

Supply a fresh `--stop-file` path at launch and touch that file to request a stop. Do not stop the command session instead: that can leave a nested App Server or Claude CLI running without its parent. The launcher signals an active Codex helper to stop its App Server process before closing Claude. Wait for the launcher's stop report before conflicting work. If the App Server exit is unconfirmed, preserve any emitted handback carrying `helper_stop_warning` and reconcile liveness before conflicting work. Compare the working tree with the last delivered checkpoint and account for unexpected changes before continuing. A surviving descendant remains possible. Recover damaged log state from the last valid checkpoint after preserving available uncommitted evidence. Reconstruct later entries only from actual decisions and evidence.

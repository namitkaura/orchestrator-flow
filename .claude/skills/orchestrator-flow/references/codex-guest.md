# Codex guest delegation

Use `scripts/codex_guest.py` when an accepted lead assignment resolves to the `codex` provider. The role runs as a real Codex guest through the signed-in Codex App Server and executes its own native Codex role contract. This conversation remains Orchestrator: it owns user interaction, approvals, the task log and log checkpoints. Never perform the role here or fabricate a `flow-*` return for it.

## Requirements

- The Codex CLI on PATH, or `--codex-bin`, signed in with ChatGPT. The launcher removes OpenAI and Codex API-key variables from the child environment and stops if App Server reports another account type. It never substitutes a paid API, another model or another provider.
- The Codex Orchestrator Flow skill installed at `$CODEX_HOME/skills/orchestrator-flow` (default `~/.codex/skills/orchestrator-flow`), or `--codex-skill`. Both skills come from the same checkout, so no version negotiation is needed.
- For a Claude helper of a Codex lead, the signed-in Claude CLI (`--claude-bin` if it is outside PATH) and the installed `flow-runner` and `flow-explorer` agents.

## Launch

Record the role's start event and deliver the log checkpoint as for any lead. Then pass UTF-8 request JSON with the logical `invocation` (`role`, `trigger_event_id`, `attempt`) and `context`: the goal, governing decisions, artifact and output references, and bounded evidence the role needs. For a continuing assignment, pass the launcher's returned `resume` object unchanged. If the handle is missing, confirm the native thread before using a role-reported `context_id` to reconstruct it.

```text
<skill-python> <skill-dir>/scripts/codex_guest.py run --workspace <consumer-root> --log <task-log-ref> --request <request.json|-> --stop-file <unused-path> --steer-file <unused-path>
```

Run it with Bash and `run_in_background: true`, so you stay available and the completion notice wakes you. Choose fresh stop and steer paths outside the consumer checkout, for example in your scratch directory. The launcher prints one JSON event per line: `started` (thread, served model, effort and sandbox), concise `command`, `files`, `tool`, `progress` and `warning` events, `request_declined`, `turn_completed` and `correction_requested`. The last line is the outcome: `handoff`, `blocked` or `stopped`. Exit status 0 means a validated return served with the accepted settings. Read the output file only for that outcome, or when the user asks about progress.

The launcher sets the accepted model and effort through App Server and compares the served settings. A case or spacing difference, or an effort that Codex does not echo, is reported as a notice. If a different model or effort is served at thread start, the launcher starts no turn. If the model is rerouted during the turn, the outcome's `observed` names the model that actually served it, `settings_mismatch` is set and the launcher exits 1. Recording that return adds a `capability_note`; show it to the user. An Architect or Reviewer return with a mismatch cannot satisfy the review gate, so `record-return` refuses it with `settings_mismatch` and writes nothing. Keep the launch output as evidence, then rerun the review on the accepted model, or ask the user whether to accept the substitution. Only after the user accepts it and you have recorded that decision as a `user-override` of `/capability` that adds the substitution to `acknowledged_limitations`, record the same output with `--accept-substitution`. The flag is a recording control and carries no user authority. Planner and Coder returns with a mismatch record as before, with the note. A Claude helper serving a different model is reported to the guest as a failed helper result. Treat a missing observation as a limitation to report, not a failure.

## Permissions

- Architect and Reviewer run in Codex's read-only sandbox. Their shell can read, inspect Git and run the workflow reader and validator, but cannot write, so their tests and other file-writing checks run through the runner helper. An access-denied error from the guest's own sandbox is an environment limit: the guest reruns that check through its runner helper, and it is not a finding.
- Planner and Coder run with full access, so authorized edits, checks, commits and pushes need no approvals. Their authority is the role contract, the approved scope, the recorded document approvals and the explicit coding authorization. Codex's native workspace-write sandbox blocks `.git` writes and, on Windows, Git's shell, so it cannot publish authorized checkpoints.
- Lead threads use approval policy `on-request`, with approvals routed to this client, never to Codex's automatic reviewer. The read-only sandbox needs an approval for every MCP tool call, so the launcher accepts calls to its own `orchestrator_flow` helper tool. It declines every other approval, permission or user-input request and reports it as `request_declined`. Helper threads use `never`. A guest approval, a permission setting or this prompt never creates user authority. When work needs a user decision or new authority, the guest returns it as a Planner question or a Coder blocker. Ask the user and record the answer as usual.

## Helpers

The guest starts its helpers through the launcher's `orchestrator_flow` `helper` tool. At each call the tool resolves `helpers` or `exploration_helpers` from the log, so a recorded helper-only override applies to the next helper without relaunching the lead. It then starts the accepted provider. A helper with no provider defaults to this host, Claude Code, even though its lead is Codex. That runs the native `flow-explorer` or `flow-runner` with the accepted model and effort. A Codex helper runs one ephemeral App Server turn: an explorer in the read-only sandbox, or a runner in the workspace-write sandbox without network. The helper returns its report, the served model, and for Codex the observed command events with exit codes. A completed turn without a command event leaves execution unverified. If the guest cannot use the tool, coordinate the same helper assignment yourself and pass the evidence back to the guest for synthesis.

A Claude lead whose helper assignment selects Codex, or this conversation coordinating that helper, runs the same launcher with `{"helper": "helpers" | "exploration_helpers", "context": "<exact checks or bounded question>"}` as the request. Start it with Bash and `run_in_background: true`, with fresh request, stop and steer paths outside the consumer checkout. A Codex helper turn can outlast a foreground Bash call, which stops after 2 minutes by default and 10 at most. A background `flow-*` lead then ends its turn while it waits, exactly as for an Agent helper. Claude Code resumes it when the command's completion notice arrives, and it never returns its report while a launch is pending. Then read the last line of the command's output file: the final `helper_return` event carries the provider, served model, effort, sandbox, report and observed command events with exit codes. Use a foreground Bash call with a long timeout only as a fallback for a short request, such as a bounded explorer question.

## Returns and recording

The guest's final message is its role JSON alone. The launcher takes the final answer of the dispatched thread and turn, then checks it. The return must name the dispatched role, trigger and attempt, and it must pass the shared handoff validation against the current log. When it does not, the launcher sends the diagnostic back on the same thread, up to three times. The guest corrects its return in the same assignment without redoing completed work. A completed turn, an exit status or prose is never a handoff. The launcher keeps the actual return even when it is still invalid, when the CLI fails, or when the guest is stopped.

When the notice arrives, record the actual return from the launcher's output:

```text
<skill-python> <skill-dir>/scripts/claude_log.py record-return --log <task_log> --guest-output <notice-output-file> --workspace <consumer-root>
```

The recorder reads the last outcome event's `wrapper` unchanged. A Coder coordination report records as `coding-updated`. Workspace validation refuses an artifact return whose checkpoint is not delivered. Captured, validated and delivered are three separate facts. Recover undelivered work through `workflow-recovery.md`, then record the same return. Never copy the wrapper from the output by hand.

The thread ID is the guest's `context_id`. Continue Planner after an applicable Guided approval or a needed decision, Coder for repairs, and Architect or Reviewer for follow-up reviews by launching again with the `resume` handle and the next context. The same thread keeps its context; the launcher applies the current accepted model and effort. Native Codex thread handles are temporary execution handles, never workflow state.

## Interaction and stop

Write text to the steer path to send it to the active turn, for example a coherent-yield request before you take Git while Coder is working: "Finish your current coherent step, publish it, and return Coder coordination details with yielded: true." The guest's answer arrives at the turn boundary. Questions and redirects that matter go through the user and the existing events.

To stop, create the stop path and wait for the completion notice. Do not kill the background task instead: that can leave App Server running. The launcher asks a running helper to stop, ends the App Server process with ordinary process controls and waits for its exit, then reports `stopped` with any captured return. `exit_unconfirmed` or `helper_stop_warning` means a process may still run. Do not start a conflicting writer until liveness is reconciled. After a stop, compare the working tree with the last delivered checkpoint and account for unexpected changes. A rare descendant that survives and writes later remains a residual risk that checkpoint diffs and review may expose.

A Claude lead's own Codex helper launch uses a stop path the lead chose. Before stopping such a lead, prefer asking it to stop its pending helper by creating that path. After stopping a lead, and before a conflicting writer starts, confirm with native process checks that no `codex_guest.py` launcher or `codex app-server` process started for that lead is still running, and compare the working tree with the last delivered checkpoint ([recovery](workflow-recovery.md)).

If the thread is lost, rebuild the assignment from the task log, the actual Git checkpoints, the approvals and the accepted scope, not from conversation memory. Reconcile uncertain writes and pushes before any retry. A failed guest does not change its provider or spend more resources on its own; use the existing failure and direction paths.

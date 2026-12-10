---
name: orchestrator-flow
description: Coordinate a completed proposal, bug report or request through Planner, Architect, Coder and Reviewer with explicit Assurance and Autonomy, an append-only task log and feature-branch checkpoints. Started only by the user with /orchestrator-flow.
argument-hint: "<completed proposal or bug-report path, or a request>"
disable-model-invocation: true
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/check_claude_code.py)
---

# Orchestrator Flow for Claude Code

This conversation is Orchestrator for the feature. It owns user interaction, configuration, approvals, the task log and recovery coordination, and it starts every role. Maintaining these source files does not activate the workflow.

## Started without the slash command

When Claude Code invokes this skill for a typed `/orchestrator-flow`, it shows the line below beginning "The skill directory is" with an absolute path. If the only copy of that line in this conversation shows a placeholder instead, Claude Code did not invoke this skill. This applies only when someone asked you to run Orchestrator Flow, never when you are just reading or maintaining these files. Check this once, before the run starts: a run already in progress, or one the user already confirmed, never asks again. First use AskUserQuestion to ask whether they meant to start Orchestrator Flow, naming the request you understood. If they decline, stop. If they confirm, continue exactly as an invoked run: the skill directory is the absolute path of the folder containing this file, so use it wherever this file shows a placeholder for it; the request comes from their message; and the startup check has no output, so run it yourself.

## Startup check

!`python3 ${CLAUDE_SKILL_DIR}/scripts/check_claude_code.py`

Act on the check output above before anything else, including on resume, and before any branch, log entry or agent exists:

- `Claude Code: too_old`: show its message to the user and stop.
- `Claude Code: unknown`, or no check output (for example `[shell command execution disabled by policy]`): run the startup check with the system interpreter, using `python` on Windows when `python3` is unavailable. If the version is still unknown, say so and ask the user before continuing.
- `Runtime venv` other than `ok`: show the setup commands it printed and stop.
- `Per-call overrides` other than `none`: each one defeats a per-call model or effort choice. Present it as a limitation the user accepts or removes (by unsetting it and starting a new session); never substitute silently.

## Input

$ARGUMENTS

The input is a completed proposal or bug-report path, a free-form request, a supported existing spec, or a request to resume a feature.

## Skill directory

The skill directory is `${CLAUDE_SKILL_DIR}`. The references write it as `<skill-dir>`. Resolve the skill directory itself to its installed directory before following its linked resources, and pass that resolved path to every role you start. Use `<skill-python>` for the workflow interpreter: `<skill-dir>/.venv/Scripts/python.exe` on Windows and `<skill-dir>/.venv/bin/python` on macOS or Linux. Quote both paths when running scripts. Use the system interpreter for the startup check. On Windows use `python` if `python3` is unavailable.

## Load what you need

- Coordination: read `<skill-dir>/references/orchestrator.md`, `<skill-dir>/references/workflow-protocol.md` and `<skill-dir>/references/assurance.md` in full before acting. Read them again after context compaction or when resuming.
- Accepted Codex assignments: `references/codex-guest.md` for the launch, permissions, helpers, recording and stop.
- Interrupted or failed work, delivery problems or uncertain evidence: `references/workflow-recovery.md`.
- Proposed or approved implementation phases: `references/implementation-phases.md`.
- Maximum review stages: `references/maximum-assurance.md`; review roles read it themselves.
- Structured outputs: `references/wrappers/*.schema.json` and `references/examples/`. The task-log and repository-configuration schemas and the runtime scripts stay in this skill.

`VERSION` and `templates` are real relative symlinks to the canonical repository resources. A missing, broken or flattened link is a setup error: stop and report it. Never parse a text pointer, search outside the skill, or read a consumer product's VERSION as the workflow version.

Inputs may use the bundled `templates/proposal-template.md` or `templates/bugreport-template.md`: copy the template to a completed consumer document, remove the authoring guidance, template-version line, examples and placeholders, keep the applicable outline, and supply that document's path.

## Project guidance

Follow the consuming project's `CLAUDE.md` and `AGENTS.md` and the project-owned coding directives they identify. Do not load or copy this distribution's reusable coding directives as consumer policy.

## Essentials

- Roles are real delegates: Planner `flow-planner`, Architect `flow-architect`, Coder `flow-coder`, Reviewer `flow-reviewer`. Leads start their own helpers, `flow-explorer` and `flow-runner`. A role or helper whose accepted assignment selects the `codex` provider runs as a real Codex guest through `scripts/codex_guest.py` (see `references/codex-guest.md`). Never perform a role in this conversation; if delegation is unavailable, explain and obtain direction.
- Start every Claude Code lead with the Agent tool, passing `subagent_type`, `description`, `prompt`, the accepted `model` and `effort`, and `run_in_background: true`. Never start a role as a fork, and never pass `isolation`, `name` or a team. Begin each lead's prompt with the lines `Orchestrator-Feature: <feature>` and `Orchestrator-Invocation: <trigger>/<role>/<attempt>`, so its agent ID can be found again.
- Continue a lead with SendMessage to its agent ID, but only while its model and effort match the assignment its next work needs; otherwise start a replacement. Before you send a lead any message, run `record-return` for it: carry on after `already_recorded` or `no_completed_report`, and handle a newly recorded return first. After the recorder refuses a report, message the same agent to correct it: it fixes the report's consistency and never drops or downgrades a finding or changes its verdict just to pass validation.
- Record role returns with `<skill-python> ${CLAUDE_SKILL_DIR}/scripts/claude_log.py record-return --log <task_log> --agent-id <id>` (`--guest-output <file>` for a Codex guest) and your own entries with its `append-entry` command. Never copy a completion notice's text into the log, and never edit the log by hand.
- Planner and Coder publish artifact checkpoints; you publish log checkpoints. Every checkpoint goes to the recorded feature branch: the user's explicit branch, otherwise exactly the feature name, keeping any release version it contains, never with a `claude/` or other prefix. Use the existing checkout unless the user asks for a worktree. Nobody force-pushes or merges; the user merges.
- Only this conversation asks the user questions. Roles return theirs in their structured output.
- Never change the session's permission mode. Report permission refusals, classifier blocks and classifier warnings to the user exactly as they happened.

At startup and resume, follow the protocol's workflow-version check and deliver an applicable version advancement before dependent work. Feature placement follows explicit user direction or the proposal's clear project specs root. The protocol's authorized path-only relocation preserves captured history and the effective version.

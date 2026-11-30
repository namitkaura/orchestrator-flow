# Repository Guidance

## Purpose

This repository is the source of truth for the Orchestrator Flow workflow and its platform-specific agent and skill artifacts. Integrations run from this checkout through symbolic links; it is not itself a product repository that consumes the workflow.

Maintaining agent or skill artifacts does not by itself activate the workflow they describe. Treat their runtime role restrictions, approval gates, and task-log procedures as contracts being maintained, not as instructions to run that process for repository maintenance. Run the workflow here only when the user explicitly requests it.

The repository contains these native integrations:

- GitHub Copilot: `.github/agents/`
- Claude Code: `.claude/skills/orchestrator-flow/` and `.claude/agents/orchestrator-flow/`
- Codex: `.codex/skills/orchestrator-flow/`
- Cursor: `.cursor/agents/`, `.cursor/commands/`, and `.cursor/rules/`

Codex and Claude Code implement v2. Preserve `.github/` and `.cursor/` at their committed versions; their v2 updates are deferred. Each platform retains its substantive native instructions, and no integration loads another's implementation through adapters.

This repository's own `.claude/` folder also configures Claude Code sessions run in this checkout. The Orchestrator Flow skill starts only on an explicit `/orchestrator-flow` invocation and the `flow-*` agents' descriptions restrict them to workflow delegation, so maintenance sessions do not start the workflow. Where a user-level installation links to this checkout, edits under `.claude/` take effect for that user immediately.

## Repository Layout

- `Directives/codingAgentDirectives.md` is reusable coding guidance for projects using any of the four platforms: Codex, Claude Code, GitHub Copilot, and Cursor. Users copy and customize it per consuming project. Keep this source document in `Directives/`, outside all platform-specific integration directories. The deferred integrations' existing Directives references remain unchanged until their updates.
- `.docs/` contains repository-level incident reports, proposals, and design notes. These documents do not need to be placed under a feature directory.
- `.docs/v2.0.0/` contains the workflow proposal, corrections proposal, and test-kit proposal. Retain the concise actual release validation summary here before eventual user-directed disposal of closed live runs.
- `.docs/v2.1.0/` contains the Claude Code integration proposal, its handoff and the native-test summary (`native-test-summary.md`).
- `.docs/future-improvements/roadmap.md` is the **cross-release source of truth** for the current improvement backlog, intended future behavior, priorities, dependencies, open decisions and prospective release sequencing. Other files in `.docs/future-improvements/` hold specific unselected research candidates.
- `.docs/handoffs/orchestrator-flow-planning.md` is the **release-independent conversation continuity handoff**, preserving the released v2/v2.1.x baseline, motivation, historical evidence, native test/platform notes and reading instructions. When resuming planning after context loss, **read both it and the roadmap completely**. Update existing sections as decisions change rather than appending disconnected historical updates or duplicating approved proposals.
- `.docs/v2.2.0/` contains v2.2.0-specific planning; its `poc-multi-provider-delegation/` subdirectory retains the original feasibility proposal and findings as **reference evidence**, not production specifications. Focused release proposals belong directly under `.docs/v2.2.0/` on their development branches. The retired `handoff-orchestrator-flow-v2.2.0.md` is not active. Later `.docs/v2.x.y/` directories serve their respective releases. A real incompatible schema or workflow-semantics change may warrant a v3.0.0 release after explicit design review; do not choose a major version simply because many improvements were identified.
- `tests/live/` holds the live test kits. `tests/live/codex/` is the authoritative reusable Codex kit: its runbook, scenarios and six prompts, with the completed proposals shared in `tests/live/common/proposals/`, are inputs for a separate user-invoked run of twelve features, including initial application creation. `tests/live/claude/` is a short Claude Code native test that the user runs and answers, with its own runbook and seed project. Maintenance does not authorize launching chats, initializing downstream repositories, running the consumer workflow, or cleaning up existing runs.
- `.docs/archived/` preserves historical proposals, notes, and incident evidence. Archived recommendations may be superseded; consult them as optional background rather than additional requirements when a current proposal consolidates them.
- `.docs/specs/{feature}/` is the runtime spec convention documented for downstream repositories that adopt this workflow; it is not required for this repository's own notes.
- `templates/` contains the canonical reusable proposal and bug-report templates for all four platforms, with their own authoring guidance and integer template versions. Keep reusable templates distinct from completed input documents.
- `.codex/skills/orchestrator-flow/references/` contains the role contracts, schemas, wrapper examples, and supporting references required by the Codex skill.
- `.codex/skills/orchestrator-flow/scripts/` contains the required runtime validation, replay, spec-reader, and checkpoint utilities, with their declared dependencies. These are part of the installed skill, not development test scripts.
- `.codex/skills/orchestrator-flow/codex-hosted/` contains the Codex-specific native Claude launcher, handback channel and cross-provider helper dispatch. It is outside the shared parity set. The opt-in `tests/native_codex_guest.py` exercises it in a temporary consumer checkout with a local bare remote. See `tests/README.md` for invocation and sign-in/model inputs.
- `tests/` contains repository development tests and fixtures, outside all platform-specific integration directories.
- `.claude/skills/orchestrator-flow/` is the Claude Code skill: `SKILL.md`, Claude-native references, the shared schemas and runtime scripts, the Claude-only `check_claude_code.py` startup check and `claude_log.py` task-log writer, `requirements.txt`, and `VERSION`/`templates` real relative symlinks. Its `.venv/` is a git-ignored local runtime environment, never committed. `.claude/agents/orchestrator-flow/` holds the six `flow-*` subagents. Installation links both folders as subfolders of the user's Claude Code folders.
- `tests/fixtures/claude/` holds sanitized record skeletons of real Claude Code subagent transcripts for the Claude runtime tests; keep them free of personal paths and content.
- `.codex/skills/orchestrator-flow/` keeps its instructions, UI metadata, references, and runtime scripts together. Its `VERSION` and `templates` entries are real relative symlinks to the canonical root resources. Installation links the entire skill directory into the user's Codex skills directory; the checkout remains the source. There is no copy/export installation or separate shared runtime.

## Change Guidelines

- When implementing a user-selected proposal, treat its agreed changes as the target behavior and inspect current contracts to preserve unaffected behavior. Existing contracts do not veto intentional changes specified by that proposal. Raise genuine contradictions or unresolved user-visible decisions rather than silently substituting another policy. Proposed runtime behavior does not automatically govern the repository maintenance session implementing it.
- Keep this phase's changes within Codex, Claude Code and the related repository documentation/tests. Do not modify the deferred `.github/` and `.cursor/` directories to satisfy stale tests or synchronize them with v2. Future platform changes require their own plan using their native mechanisms and substantive role instructions.
- For all four platforms, coding directives are project-owned guidance, separate from the workflow installation. Each integration follows the consuming project's own instructions and any project-owned coding directives they identify. Keep the reusable `Directives/codingAgentDirectives.md` focused on general and language-specific coding guidance; do not add Orchestrator Flow policy or bundle the reusable source as mandatory runtime guidance. Workflow policy belongs in each platform's workflow contracts. Codex and Claude Code follow this policy; preserve the deferred Copilot and Cursor references until their updates, then align them with it.
- For Codex and Claude Code changes, keep each skill's `SKILL.md`, role references, JSON schemas, wrapper examples and scripts consistent whenever a change affects more than one of them.
- The shared runtime files listed in `tests/test_runtime_parity.py` (the JSON schemas, `validate_orchestrator_artifacts.py`, `workflow_artifacts.py`, `workflow_protocol.py`, `read_spec_body.py`, `checkpoint_state.py` and `requirements.txt`) stay byte-identical in every v2 integration and are written platform-neutrally. Any change to one of them, and any workflow VERSION bump, updates every v2 integration in the same change. Contracts, examples and Claude's `check_claude_code.py` and `claude_log.py` are platform-specific and stay outside that set.
- Keep paths embedded in distributed agent instructions workspace-relative and POSIX-style unless a setup instruction explicitly requires a machine-local path.
- For every platform, keep workflow resource access inside that integration's own directory. Expose required canonical VERSION and template resources through real relative symlinks recorded by Git as mode `120000`; do not parse text placeholders, search outside the integration, or add copy/export fallbacks. This common installation policy does not authorize changing the deferred integrations in this phase or sharing runtime files between integrations by reference. A checkout with broken or flattened links needs its setup repaired. Consumer project files remain the workflow's normal inputs.
- Keep JSON valid and preserve the contract between schemas and their example wrappers.
- Keep repository notes in `.docs/` organized by clear filenames. Use a subdirectory only when the volume or category of notes justifies it; do not move repository notes into `.docs/specs/` merely to make them look like consumer feature specs.
- Do not modify downstream projects or machine-local installation paths from this repository unless the user explicitly requests that setup work.

## Validation

There is no package build or general application test suite in this repository. Codex v2 has a focused Python protocol, schema, document-reader, checkpoint, and linked-resource test suite. Retain `scripts/requirements.txt`: install its declared dependencies once in the Python environment used for the workflow helpers with `python -m pip install -r .codex/skills/orchestrator-flow/scripts/requirements.txt`, revisiting setup when those requirements change. This does not add dependencies to each consuming project. On a macOS maintenance checkout, use the Claude skill's git-ignored venv for this: `python3 -m venv .claude/skills/orchestrator-flow/.venv`, install the requirements with its `bin/python -m pip install -r`, and run the suite as `.claude/skills/orchestrator-flow/.venv/bin/python -B -m unittest discover -s tests -v`. Run targeted checks appropriate to the files changed:

- `git diff --check`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py task-log <path-to-task_log.json>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py spec-change-wrapper <path>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py spec-review-wrapper <path>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py change-wrapper <path>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py review-wrapper <path>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py repository-config <path>`
- `python3 .codex/skills/orchestrator-flow/scripts/validate_orchestrator_artifacts.py resume-action <path-to-task_log.json> [--observations <path>]`
- `python3 .codex/skills/orchestrator-flow/scripts/read_spec_body.py <path> --offset 0 --max-chars 8000`
- `python3 .codex/skills/orchestrator-flow/scripts/checkpoint_state.py inspect <path-to-task_log.json> --repo <consumer-root>`
- `python3 .codex/skills/orchestrator-flow/scripts/checkpoint_state.py recent <path-to-task_log.json> --repo <consumer-root> [--limit 20] [--cursor <cursor>]`
- `python3 .claude/skills/orchestrator-flow/scripts/check_claude_code.py`
- `.claude/skills/orchestrator-flow/.venv/bin/python .claude/skills/orchestrator-flow/scripts/claude_log.py record-return --log <path-to-task_log.json> (--agent-id <id> | --transcript <path> | --stdin) [--workspace <consumer-root>]`
- `.claude/skills/orchestrator-flow/.venv/bin/python .claude/skills/orchestrator-flow/scripts/claude_log.py find-agent --feature <feature> --invocation <trigger>/<role>/<attempt>` (read-only)
- `.claude/skills/orchestrator-flow/.venv/bin/python .claude/skills/orchestrator-flow/scripts/claude_log.py append-entry --log <path-to-task_log.json> [--workspace <consumer-root>]` (entry JSON on stdin)
- `python3 -B -m unittest discover -s tests -v`

Use `task-log --previous <previous-log>` to check append-only updates and `--workspace <consumer-root>` to verify current document metadata and consolidated task completion. `resume-action` and `checkpoint_state.py inspect` are read-only. `resume-action` takes delivery and liveness observations plus actual unrecorded outputs or approvals, validates those entries before recommending recording, and asks for reconciliation when evidence is missing. The checkpoint helper's `attempt` and `failure` operations only record local Git-metadata evidence and never commit, push, or retry. Exercise Git recovery tests only in their temporary repositories/local bare remotes; these tests do not authorize Git workflow operations in this maintenance checkout.

Primary validator inputs accept `-` for stdin; candidate logs can use `task-log - --previous <authoritative-log>` without scratch snapshots. Observations accept stdin only when the primary log comes from a file. Workspace validation mechanically checks published artifact provenance, actual task-content preservation and scoped completion without returning document bodies. `checkpoint_state.py recent` returns paginated metadata and changed-file names/statuses only. Retain focused phase-workflow tests alongside the existing suite. Like `record-handoff`, both `claude_log.py` commands are explicit writers of the authoritative log only; the startup check, transcript reading and `find-agent` are read-only. Exercise them against temporary logs and transcript fixtures, never a real session's transcripts. The corrections proposal governs Codex artifact/log checkpoint ownership, cumulative Coder handoffs, helper execution, evidence applicability and exceptional phases; its selected changes supersede the original proposal. Repository maintenance still does not activate those consumer operations.

Resource tests verify, for every v2 integration, the actual checkout's real relative links, local version/schema access from a foreign working directory, and setup errors for missing or flattened VERSION resources. These resource checks must pass. Check resource entries with `git ls-files --stage` when staging them; each must have mode `120000`. Windows clones require symlink privileges and `git clone --config core.symlinks=true`.

On Windows, use the equivalent `python` command when `python3` is unavailable, and use `.venv/Scripts/python.exe` in place of `.venv/bin/python` for Claude's skill environment. For JSON-only changes without a relevant workflow artifact, also verify parsing with the available JSON tooling.

The artifact-validator commands above check individual inputs; passing them alone does not demonstrate that a changed workflow behaves correctly. For validator or schema changes, exercise relevant valid and invalid examples. For workflow-semantic changes, verify affected transition, approval, interruption, and resume scenarios, including failure handling where applicable. Keep checks proportionate to the change, and update this guidance when new validation commands or test suites are introduced.

The runtime uses prospective accepted capability and logical assignment identity; no dispatch-provenance ledger. Test continuation, helper overrides, real failure accounting and artifact lineage through the existing suite. `validate_orchestrator_artifacts.py record-handoff - --log <AUTHORITATIVE_LOG> [--workspace <CONSUMER_ROOT>]` is an explicit writer: its input is the actual native wrapper JSON once. It derives event/state metadata, validates candidate history, preserves the decoded return and checks readback before publication. UTF-8 stdin is required; PowerShell pipelines carrying literal Unicode must set `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)`. Small reporting corrections stay in the same assignment without a failure record; recording errors do not consume producer attempts. Do not add routine wrapper files or snapshots. Preserve the separate live kit and its disclosed phase-coverage gaps; maintenance does not authorize running features or rewriting past run evidence.

The normal path records the consolidated Planner return with the final tasks draft before approval; unchanged tasks approval enables Architect without another return. Keep nit-only acceptance and known-issue derivation nonblocking at every assurance, while retaining required work/checks and consequential finding gates. Roles read their own contract and applicable assurance guidance. Detailed recovery, exceptional phases and Maximum checklists are on-demand references within the same skill. The revised part-2 corrections proposal governs these changes over conflicting earlier implementation directions; do not preserve obsolete prerelease shapes through migration machinery.

## Git Workflow

- Keep changes focused and review the complete diff before finalizing.
- Do not create commits, branches, pull requests, or push to a remote unless the user explicitly asks.
- Implementing a consumer workflow that creates branches or checkpoints does not itself authorize those Git operations in this repository's maintenance session.
- Before handing work back, report validation performed and leave unrelated existing changes untouched.

# Proposal: v2.2.0 — Codex-Hosted Delegation to Claude Code

## Problem Statement

The released Codex Orchestrator already owns feature configuration, user decisions, Planner/Architect/Coder/Reviewer assignments, the task log, checkpoints, reviews and recovery. It currently delegates its lead roles through Codex-native agents, even when another provider could carry out an accepted assignment. Obtaining a Claude Code perspective therefore requires the user to manage a second session and manually ferry context and results between them.

The [bidirectional PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) established that a Codex host can invoke a genuine signed-in Claude Code CLI guest, receive structured results, observe progress, answer questions, interrupt a turn and resume a session. **External agent invocation is proven feasible.** The remaining work is mainly connecting that route to the existing role instructions, provider configuration, authentic returns, checkpoints and recovery—not designing an orchestration system from scratch. Full native role/checkpoint operation and reliable cleanup of active children were not established by the PoC.

This is a personal system installed by symlinks into one checkout. The priority is useful autonomous work with little extra machinery, while preventing silent authorization errors and conflicting writers.

## Proposed Solution

Enable a **Codex-hosted Orchestrator** to delegate any accepted Planner, Architect, Coder, Reviewer or existing lead-owned helper assignment to a **Claude Code guest** without giving up control of user interaction, workflow state, the branch or the task-log/checkpoint process.

The [accepted shared contract](shared-heterogeneous-delegation-contract.md) governs both native integrations. This proposal covers only the **Codex-host → Claude-guest** path; the [companion Claude-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md) handles the reverse direction. Together they form **one v2.2.0 release**, not separate releases.

### 1. Dispatch the accepted role to a real Claude Code guest

Resolve the role through the existing accepted feature configuration and reducer. Keep `capability.platform` as the Codex host and use the assignment's optional provider to select Claude Code; omission preserves current native Codex delegation. Apply the accepted guest model/effort, supported effort limitations, role/helper settings, phased intermediate-Reviewer rules and prospective user overrides. Only the user selects the top-level Codex model/effort through the UI.

Pass the same authoritative role context as for native agents: invocation identity, role-specific contract and assurance guidance, consumer project instructions, accepted scope, branch/baseline, artifact versions, source/approval basis, user decisions, prior handoffs and helper assignments. The **Claude guest** executes the corresponding real role using its own Claude Code skill and `flow-*` instructions. The Codex Orchestrator does not impersonate that role, import Claude implementation logic into itself or read product bodies contrary to its metadata-only boundary.

All **four lead roles** are in scope for v2.2.0. Architect and Reviewer remain read-only and independent. Planner owns specification drafting/publication and its existing approval sequence. Coder performs edits only after separate coding authorization and retains the existing single-writer Git/checkpoint discipline. An initial read-only implementation/test slice is fine, but is not a narrower release commitment.

### 2. Use the proven Claude CLI interface with authentic, compact returns

Build only the narrow Codex-native call path needed for the local signed-in Claude CLI. The PoC exercised `claude -p`, structured/streamed JSON and schema-constrained replies, session IDs and `--resume`. Confirm supported CLI switches and permitted sign-in in the implementation environment without treating a PoC binary version as a permanent pin. Never copy credentials or silently switch to a paid API, alternate account or unaccepted model.

Associate the real Claude session and turn with the existing logical role invocation; retain native handles only as execution/recovery context. Capture the **actual guest role wrapper** and hand it unchanged to existing `record-handoff` and workspace checks. Provider `completed`, process exit, an invented JSON reconstruction, or a status message is not a handoff. Preserve existing Planner incremental outputs, Coder coordination and cumulative completion, review findings, scope, approval and published-checkpoint validation. No universal proof-of-work audit or parallel return registry is needed.

Keep the Codex host available for user interaction and stop requests. Forward concise attributable progress, questions, outcomes, approval requests and warnings rather than the full guest event stream. Support continuation/follow-up at coherent boundaries, including Planner approvals and Coder repairs, where guest settings and session permit. Use optional steering where supported; the PoC found a Claude status request could queue until the next turn, so instantaneous same-turn answers must not be a requirement. Consequential user directions use existing task-log events, not a new progress ledger.

### 3. Preserve authority, writer ownership and helper delegation

Enforce the guest's actual native permissions rather than trusting prompt wording: read-only Architect/Reviewer, scoped Planner specification edits, and separately authorized Coder work. Choose permission/approval routing explicitly; the guest's own auto-approval or inherited settings cannot turn a host-authored prompt into user authorization. Elevate consequential decisions through the Orchestrator while letting routine authorized work proceed. Surface real permission denials and safety warnings.

Apply the shared optional provider selection to `helpers` and optional `exploration_helpers`. A Claude lead must be able to launch a permitted helper with **the helper assignment's resolved provider, model and effort**. Under a Codex host, a helper with no explicit provider defaults to **Codex even when the lead is Claude**. The PoC proved one nested cross-provider route, not this exact lead/helper combination; exercise it for real. Retain Orchestrator-coordinated helper work only as the existing fallback when direct invocation cannot honor the assignment, not as a mandatory hop. Do not implement future Orchestrator-owned helper category #4 or per-lead helper profiles.

An external Planner/Coder still owns its scoped artifact publication and ordinary checkpoints. Obtain a coherent producer yield before the Codex Orchestrator takes conflicting Git/log ownership. Verify actual publishing role, branch ancestry and delivery with the current tools; do not introduce a second publisher or worktree.

### 4. Stop and recover actual guest work safely

A Claude turn reporting interrupted or exited does **not** by itself prove that every child command/helper has stopped. Before declaring the guest stopped, replacing a writer, or releasing Git ownership, **verify that all relevant guest processes, commands and helpers have ceased executing**. The PoC demonstrated a forceful process-tree cleanup and session resumption, but not complete graceful cleanup of active tool children. Select a small supported native stop/cleanup method, verify its real effect and treat uncertainty as potentially running work. Do not kill unrelated sessions.

On loss of a Claude session, recover from the existing authoritative task log, approved artifacts, actual checkpoint delivery and original assignment context. Reconcile unrecorded output or prior uncertain pushes before repeating any write-owning operation. Provider/model/usage/permission failures use existing blocker and bounded recovery rules, with no silent fallback.

### 5. Apply the shared foundation once and verify end-to-end behavior

As the planned first native implementation workstream, implement the **common contract changes once, for both v2 integrations**: optional provider on lead/helper assignments and resolution, same-provider intermediate-Reviewer validation, and the startup/resume check that advances a compatible-major log's `workflow_version` with one auditable version-transition event and normal log checkpoint. Preserve old event meanings, accepted approvals, history and single-host behavior. Change byte-identical shared schemas/scripts in both integrations together; update both native protocols to describe version advancement and coherent-boundary whole-host continuation. Do not create a per-launch version negotiation protocol. The other proposal supplies the separate **Claude-hosted** execution transport, not a second common runtime.

Use existing unit/parity tests and targeted **real native integration checks in disposable consumer fixtures**, including:

- Same-provider Codex roles unchanged; accepted Claude provider/model/effort actually used, with honest reporting of unobservable settings and missing provider/model.
- Actual external Planner drafts/approvals, independent read-only Architect and Reviewer, and authorized Coder implementation, coherent yield, cumulative return and artifact checkpoint delivery.
- Claude lead with default-to-Codex and explicitly selected helpers; actual nested helper scope and fallback behavior.
- Real wrapper attribution, questions/progress, approval refusal and warning handling, guest session continuation, partial and false-success results.
- Interrupted guest with an active child: verified termination before another writer or Git action; safe reconciliation of uncertain work.
- Shared configuration/replay/version event, old-reader refusal, historical logs, common runtime parity and coherent-boundary host continuation.

Do not run `/orchestrator-flow` in this maintenance repository or use live consumer work as an unauthorized test. No new wrapper dialect, durable provider ledger, broad transport framework, blanket duplicate reviews, quota monitor or silent paid-API route.

## Questions

The product scope is settled: **all four primary roles and existing lead-owned helpers in this direction are required in v2.2.0**. Native CLI invocation/permission details and provider-field/event encoding are engineering choices, not additional user scope questions. Raise only a concrete unresolved safety, compatibility or authority conflict; otherwise implement the minimum sufficient behavior.

## References

- [Accepted shared contract](shared-heterogeneous-delegation-contract.md) — authoritative cross-provider behavior and version rules.
- [Bidirectional PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — Claude CLI, question/progress/session and interruption evidence.
- [Companion Claude-hosted proposal](proposal-v2.2.0-claude-code-hosted-delegation.md) — reverse direction within the same release.
- [Codex skill](../../.codex/skills/orchestrator-flow/SKILL.md), [Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [protocol](../../.codex/skills/orchestrator-flow/references/workflow-protocol.md) — host roles, recording, approval and Git ownership.
- [Claude skill](../../.claude/skills/orchestrator-flow/SKILL.md) and [guest role definitions](../../.claude/agents/orchestrator-flow) — guest native role context.
- [Shared schema](../../.codex/skills/orchestrator-flow/references/common.schema.json), [parity tests](../../tests/test_runtime_parity.py), [repository guidance](../../AGENTS.md) and [proposal template](../../templates/proposal-template.md) — compatibility and authoring boundaries.

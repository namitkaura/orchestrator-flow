# Proposal: v2.2.0 — Shared Contract for Heterogeneous Agent Delegation

## Problem Statement

Orchestrator Flow v2.1.3 already has a common workflow contract across Codex and Claude Code: role assignments, model/effort settings, role-specific returns, accepted artifacts, user decisions, the authoritative task log, approvals, checkpoints and recovery. The shared log can preserve the state for an entire workflow continued in another host at a coherent role boundary, although current native documentation is inconsistent about this. What v2.1.3 **cannot** do is keep its Orchestrator in one host while delegating an individual role assignment to the other provider.

The [completed bidirectional PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) demonstrated genuine Codex → Claude Code and Claude Code → Codex invocations, structured results, progress, session continuity, concurrency and a nested Claude-host → Codex-guest → Claude-helper call. **External-agent invocation is already proven feasible.** The remaining work should primarily adapt assignment/configuration, invocation, return recording and native role instructions to use those calls consistently—not create a new orchestration architecture or repeat feasibility research. Full role/checkpoint and cancellation behavior still needs integration validation. The PoC exposed practical hazards: a Codex turn marked `interrupted` can leave a command running, a schema-valid `completed` turn may not reflect actual work, and native approval routing is not identical.

**Why define a common contract first?** These are two independently maintained native integrations acting on **one workflow**. If they interpret provider settings, authorization, accepted results, cancellation or recovery differently, one Orchestrator could advance a stage that the other considers incomplete—or trust an external agent more than the user authorized. A clear, shared understanding prevents those mismatches and gives both environments the same behavioral target, while allowing them to use their own supported transports.

**Equally important: do not redesign what already works.** This is a personal, locally installed workflow, not a commercial or enterprise orchestration service. The goal is more correct autonomous work with less user attention—not protection against every hypothetical failure. Prioritize preventing silent, consequential or hard-to-reverse errors; let existing agents and recovery paths handle ordinary, visible hiccups. Most workflow contracts may already suffice. Identify **what actually needs to change**, explain why, and leave everything else alone. A short contract with few or even no substantive changes is a valid result if supported by the code and PoC evidence.

## Proposed Solution

Inspect the **existing Codex and Claude Code implementations** and write the smallest justified, platform-neutral contract for heterogeneous role delegation:

`.docs/v2.2.0/shared-heterogeneous-delegation-contract.md`

This document describes **common behavior and invariants**, not a replacement for canonical schemas, a new workflow-state engine or an implementation of either provider's transport. The contract must be sufficiently clear that both native integrations can conform to it **without being forced into identical technical mechanisms**.

**User-settled operating context and directions:** These are the target behavior for this feature, not speculative reviewer suggestions.

- **All four primary roles in v2.2.0.** Support externally executed Planner, Architect, Coder and Reviewer in **both** Codex → Claude Code and Claude Code → Codex directions. Read-only-first can be a convenient implementation/test sequence, **not a restriction of release scope**. Keep the existing role contracts, Planner's specification-writing permissions, Coder's separate coding authorization, normal checkpoints and single-writer ownership. Verify their cross-provider execution rather than presuming it needs a new state machine.
- **Provider-aware helpers, using the same assignment mechanism.** Existing lead-owned `helpers` and optional `exploration_helpers` should support the same optional execution-provider selection as lead roles. The PoC already demonstrated an external guest invoking a helper from the other provider; build on that capability rather than treating nested calls as intrinsically unavailable. Keep helper scope and user-authorized model/effort intact. The existing Orchestrator-coordinated helper fallback remains an option when needed, **not a mandatory routing hop**. Do not add per-lead helper profiles or require a universal nested-helper service. [Roadmap improvement #4](../future-improvements/roadmap.md#4-independently-configured-orchestrator-helpers) proposes a *different*, Orchestrator-owned helper category; its future assignment can reuse this provider mechanism without implementing #4 here.
- **One installation, coordinated changes.** The Codex and Claude Code integrations are symlinked into the same local checkout and use the same root workflow `VERSION`. Keep mandated shared runtime/schema files byte-identical and native contracts behaviorally aligned for each release. Do not build routine per-delegation version negotiation, split-installation management or extra launch gates for a deployment arrangement the user does not have. Report genuine unexpected incompatibility rather than concealing it.
- **Simple, auditable version advancement on startup/resume.** Compare the task log's `workflow_version` with the installed workflow version. If equal, continue normally. If the installed version is newer and compatible within the **same major version**, validate the existing log, append one auditable version-transition event recording old/new versions, update the top-level `workflow_version`, validate and checkpoint the change, then continue. An older/incompatible reader must still stop before mutation. Preserve prior history; do not add a migration framework or automatic cross-major upgrades. This is an agreed feature requirement, with only the exact schema/event implementation left to engineering.
- **Real delegation and authentic results.** An accepted guest role is a real external agent, not the Orchestrator performing that role virtually. Correlate its actual return to the corresponding assignment and guest execution and pass it unmodified to existing validation/recording. A provider's `completed` status is not a role handoff. Rely on applicable existing role/checkpoint/evidence checks; no universal proof-of-work or exhaustive transcript-auditing layer.
- **User decisions and responsiveness.** The user works through the Orchestrator, which already records consequential decisions and redirects in the task log. The host remains available for user interaction and can stop guest work; use available passive progress and optional steering without requiring unsupported same-turn capabilities, extra events or a parallel progress-state system.
- **Two firm safety boundaries.** An `interrupted` turn is **not** a stopped agent: before conflicting ownership or Git activity, verify that relevant guest processes/commands/helpers have stopped or are safely contained. An external guest's approval, inherited tool permissions or host-authored prompt must **never** substitute for actual user authorization. Use native permission/approval controls matched to the role and host authority, while allowing already-authorized routine work without repetitive user gates.

Keep provider-native transport, process management and approval API details in each native integration unless they expose a genuinely shared behavioral requirement.

### 1. Establish the existing baseline and the actual gaps

Examine the relevant real files for both hosts, including common configuration schemas, role/model settings, role instructions, wrapper/return contracts, workflow protocol, user approvals, task-log/checkpoint ownership and recovery. Check the PoC results against those contracts rather than reasoning from the PoC's success claims alone.

For each important concern, decide:

- **Already specified:** cite the current contract and explain why its existing meaning still applies when the agent is external.
- **Genuinely missing or ambiguous:** identify the precise gap, the failure it could cause, and the **minimum** additional common behavior that would address it.
- **Specific to one native host:** leave the protocol, process and API mechanics to that host; do not impose them on the shared contract.
- **Requires a user decision:** explain the competing choices and consequences rather than treating a recommendation as approved.

This distinction matters because adding redundant fields, approval gates, result wrappers or session records can introduce more ambiguity than it resolves. **Reuse before extending.**

### 2. Draft only the necessary cross-harness guarantees

Assess these concerns as **coverage questions**, not a mandate to add a separate field, rule or section for each:

- **Assignment and settings:** Extend the existing assignment shape only as needed to identify the execution provider alongside model/effort for all four lead roles and existing helper categories; an absent selection defaults to the active platform. Preserve defaults, accepted overrides, intermediate Reviewer constraints and same-host behavior. The **user** chooses the top-level host/model/effort in its UI; the agent cannot change those choices.
- **Role context and acceptance:** Make a real external agent satisfy existing delegation/role boundaries. Give it the authoritative role instructions, approved context and relevant artifacts, and bind the actual guest return to that assignment/turn for the existing recorder. Do not infer a valid handoff from a completed provider turn, reconstruct its JSON in the host or introduce a universal new verification gate.
- **Approval and authority:** Enforce no more than the role's and user's authority across guest tools, approvals and permitted nested helpers. Read-only roles remain read-only; Planner may draft approved-scope specifications under existing document gates, whereas Coder needs separate coding authorization. Preserve serialized Git/checkpoint ownership. Explicitly avoid guest-side automatic approvals becoming user authorization; don't add prompts for routine in-scope work.
- **Progress, stop and continuation:** Preserve a reachable Orchestrator, available progress visibility and optional steering where supported. An interrupted provider turn does **not** count as a stopped operation or a safely paused invocation while child work may remain alive. Require verified stop or containment before conflicting work or ownership transfer, using existing liveness/recovery semantics; leave cleanup mechanisms native.
- **Failures and recovery:** How should a missing provider, unsupported model, denied permission, incomplete/false-success return, lost guest session or uncertain background operation affect the **existing authoritative workflow state**? Do not invent successful agent returns, new approval records or automatic paid-API fallbacks to hide uncertainty.
- **Compatibility:** Specify the simple compatible-major startup/resume version-transition event and top-level update above; verify it against existing schema, replay and immutable-history rules. Coordinate byte-identical shared changes across both native integrations, not through split-installation machinery. Preserve same-provider execution. Reconcile contradictory documentation on whole-workflow host continuation: a coherent role boundary is not an in-flight native agent takeover.

For **every proposed new requirement**, briefly explain its purpose: what mismatch, error or unsafe behavior it prevents and why an existing rule is insufficient. Cite the relevant source or PoC observation. Keep the distinction between observed facts, judgments and unresolved decisions explicit.

The shared contract describes **what must be consistent**. Claude's structured streaming, Codex App Server, process management, experimental APIs, approval transports and local permission controls may differ. Those mechanics do not belong in this common document unless their differences expose a genuinely shared behavioral issue.

### 3. Boundaries and completion criteria

The work is complete when the draft makes it clear **what existing behavior is reused, what small additions are needed (if any), and why**, without confusing platform-neutral requirements with native implementation details. It must be suitable for scrutiny from both Codex and Claude Code perspectives and make real unresolved decisions visible.

- **Do not implement** runtime code, schemas, adapters, native role changes, tests, installation changes or a workflow `VERSION` bump in this task.
- Do not invoke Orchestrator Flow against its own maintenance repository.
- Preserve required byte-identical shared runtime files; inspect them but do not change them.
- Do not add parallel task logs, provider-state ledgers, routine cross-provider duplicate reviews, speculative recovery frameworks, per-lead helper configuration or unnecessary new gates.
- Do not put private account tiers, personal usage percentages, credentials or billing information into repository documents.
- Preserve native single-provider behavior and whole-workflow host continuation at coherent role boundaries; do not promise transfer of an active native agent.

## Questions

Drafting the shared contract does **not** require new decisions on the agreed scope: **all four primary roles, provider-aware existing helpers, compatible-major version advancement, real guest delegation, user approval authority and verified cancellation are in scope**. Read-only-first is an optional engineering sequence, not an unresolved release split. Leave native transport choices and minor implementation mechanics to the separate native integrations. Flag only a concrete, evidence-backed blocker or material decision the existing contracts cannot resolve; don't turn hypothetical edge cases into mandatory new machinery.

The output of this task is a **shared-contract draft**, not authorization to implement anything.

## References

- [PoC findings and Codex CLI 0.172.0 retests](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — actual bidirectional behavior, interruption, approval, continuation and result-validation limitations.
- [PoC proposal](poc-multi-provider-delegation/proposal-poc-multi-provider-delegation.md) — initial feasibility boundaries.
- [Future improvement #11](../future-improvements/roadmap.md#11-heterogeneous-multi-provider-role-delegation), [distinct Orchestrator-owned helpers #4](../future-improvements/roadmap.md#4-independently-configured-orchestrator-helpers) and [planning continuity](../handoffs/orchestrator-flow-planning.md) — scope, neighboring future work and released baseline.
- [Repository guidance](../../AGENTS.md) and [proposal template](../../templates/proposal-template.md) — maintenance constraints and authoring expectations.
- [Codex shared schema](../../.codex/skills/orchestrator-flow/references/common.schema.json), [Claude shared schema](../../.claude/skills/orchestrator-flow/references/common.schema.json) and [runtime parity tests](../../tests/test_runtime_parity.py) — actual shared config and parity rules.
- [Codex Orchestrator contract](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude Orchestrator contract](../../.claude/skills/orchestrator-flow/references/orchestrator.md) — native role context, stage authority and return handling.

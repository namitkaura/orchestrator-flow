# Proposal: v2.2.0 — Shared Contract for Heterogeneous Agent Delegation

## Problem Statement

Orchestrator Flow v2.1.3 already has a common workflow contract across Codex and Claude Code: role assignments, model/effort settings, role-specific returns, accepted artifacts, user decisions, the authoritative task log, approvals, checkpoints and recovery. An entire workflow can change hosts while preserving this state. What it **cannot** do yet is keep its Orchestrator in one host while delegating an individual role assignment to an agent from the other provider.

The [completed bidirectional PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) demonstrated genuine Codex → Claude Code and Claude Code → Codex invocations, structured results, progress, session continuity, concurrency and a nested call. It also exposed differences that matter beyond the basic round trip: a Codex turn marked `interrupted` can leave a command running, an agent may return a schema-valid `completed` result without doing the task, and native approval routing and in-flight controls are not identical.

**Why define a common contract first?** These are two independently maintained native integrations acting on **one workflow**. If they interpret provider settings, authorization, accepted results, cancellation or recovery differently, one Orchestrator could advance a stage that the other considers incomplete—or trust an external agent more than the user authorized. A clear, shared understanding prevents those mismatches and gives both environments the same behavioral target, while allowing them to use their own supported transports.

**Equally important: do not redesign what already works.** This is a personal, locally installed workflow, not a commercial or enterprise orchestration service. The goal is more correct autonomous work with less user attention—not protection against every hypothetical failure. Prioritize preventing silent, consequential or hard-to-reverse errors; let existing agents and recovery paths handle ordinary, visible hiccups. Most workflow contracts may already suffice. Identify **what actually needs to change**, explain why, and leave everything else alone. A short contract with few or even no substantive changes is a valid result if supported by the code and PoC evidence.

## Proposed Solution

Inspect the **existing Codex and Claude Code implementations** and write the smallest justified, platform-neutral contract for heterogeneous role delegation:

`.docs/v2.2.0/shared-heterogeneous-delegation-contract.md`

This document describes **common behavior and invariants**, not a replacement for canonical schemas, a new workflow-state engine or an implementation of either provider's transport. The contract must be sufficiently clear that both native integrations can conform to it **without being forced into identical technical mechanisms**.

**User-settled operating context and directions:** Apply these as the design baseline, distinct from another reviewer's recommendations about *how* to implement them:

- **One installation, coordinated changes.** The Codex and Claude Code integrations are symlinked into the same local checkout and use the same root workflow `VERSION`. Keep the mandated shared runtime/schema files byte-identical and native contracts behaviorally aligned for each release. Don't design routine per-delegation version negotiation, split-installation management or extra launch gates for a deployment arrangement the user does not have. A genuine unexpected incompatibility must still be reported truthfully.
- **Truthful version on upgrade.** When an existing feature resumes under a newer Orchestrator Flow release, its top-level task-log `workflow_version` should advance to the release actually running, **within the supported major version**, with an auditable history of the change. This is an agreed feature requirement, not merely a reviewer suggestion. Inspect current immutability/replay/version checks and determine the smallest coherent implementation; **the exact event shape and migration mechanics have not been approved**. Don't silently rewrite historical entries or assume compatibility without evidence.
- **User decisions already flow through the Orchestrator.** Consequential user redirections and authorizations are handled by the Orchestrator through existing task-log events. Preserve host responsiveness and meaningful progress where supported, but do not add parallel progress/steering state or require unsupported same-turn messaging. Routine status and stop requests need no new workflow event.
- **Two firm safety boundaries.** A provider's `interrupted` status does **not** release assignment/Git ownership until relevant guest commands and helpers are verified stopped or safely contained. An external guest's native approval, inherited tool permissions or host-written prompt can **never** substitute for the user's actual authorization. Use scoped permissions without turning already-authorized routine work into repeated user gates.

These directions describe **desired behavior**; don't mistake an agent's proposed technical mechanism or a first-pass review severity rating for a user decision.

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

- **Assignment and settings:** Can the existing role configuration represent which provider executes a particular role and its requested model/effort while preserving defaults, override authority and normal same-host behavior? The **user** selects the top-level host and its model/effort; the host agent cannot set those UI choices itself.
- **Role context and acceptance:** Can an external agent receive the same authoritative role instructions, relevant artifacts and accepted decisions as a native agent, and return something the existing workflow can validate? A valid JSON response or completed provider turn must **not** by itself mean the actual role work was completed.
- **Approval and authority:** Can the existing gates ensure an external agent or nested helper has **no more authority** than the role and user allowed? Read-only roles must remain read-only; Planner's authorized specification drafting/edits follow existing document approval gates, while Coder's implementation requires separate coding authorization. Preserve the existing single-writer Git/checkpoint discipline. A guest must not silently turn its own approval into user authorization.
- **Progress, stop and continuation:** What does it mean for an assignment to be running, answered, blocked, interrupted, safely stopped or resumable irrespective of provider? **A turn-level interrupt is not proof that underlying commands have stopped**, as the PoC demonstrated. Define the observable safety outcome without mandating a particular provider's cleanup API.
- **Failures and recovery:** How should a missing provider, unsupported model, denied permission, incomplete/false-success return, lost guest session or uncertain background operation affect the **existing authoritative workflow state**? Do not invent successful agent returns, new approval records or automatic paid-API fallbacks to hide uncertainty.
- **Compatibility:** Can the required changes, including the **user-approved workflow-version advancement on resume**, be supported under the actual v2 configuration, event/replay and return semantics? Inspect the schemas, tests and real behavior before concluding that v2.2.0 is compatible. Preserve same-provider execution; reconcile the existing cross-host continuation documentation against actual supported coherent-boundary behavior, without promising takeover of a still-running agent.

For **every proposed new requirement**, briefly explain its purpose: what mismatch, error or unsafe behavior it prevents and why an existing rule is insufficient. Cite the relevant source or PoC observation. Keep the distinction between observed facts, judgments and unresolved decisions explicit.

The shared contract describes **what must be consistent**. Claude's structured streaming, Codex App Server, process management, experimental APIs, approval transports and local permission controls may differ. Those mechanics do not belong in this common document unless their differences expose a genuinely shared behavioral issue.

### 3. Boundaries and completion criteria

The work is complete when the draft makes it clear **what existing behavior is reused, what small additions are needed (if any), and why**, without confusing platform-neutral requirements with native implementation details. It must be suitable for scrutiny from both Codex and Claude Code perspectives and make real unresolved decisions visible.

- **Do not implement** runtime code, schemas, adapters, native role changes, tests, installation changes or a workflow `VERSION` bump in this task.
- Do not invoke Orchestrator Flow against its own maintenance repository.
- Preserve required byte-identical shared runtime files; inspect them but do not change them.
- Do not add parallel task logs, provider-state ledgers, routine cross-provider duplicate reviews, speculative recovery frameworks or unnecessary new gates.
- Do not put private account tiers, personal usage percentages, credentials or billing information into repository documents.
- Keep native single-provider behavior and existing whole-workflow host continuation as explicit preservation boundaries.

## Questions

Drafting the shared contract does **not** require a new product decision up front. **Version advancement on resume and the safety/authority directions above are already user decisions**; don't reopen them as though they were merely review suggestions. Record genuine remaining choices rather than silently selecting them. In particular, **which roles will ship first** (read-only Architect/Reviewer versus also write-owning Planner/Coder), the specific auditable/version-compatible implementation mechanics, and unsupported native lifecycle guarantees remain open until there is evidence and user direction.

The output of this task is a **shared-contract draft**, not authorization to implement anything.

## References

- [PoC findings and Codex CLI 0.172.0 retests](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — actual bidirectional behavior, interruption, approval, continuation and result-validation limitations.
- [PoC proposal](poc-multi-provider-delegation/proposal-poc-multi-provider-delegation.md) — initial feasibility boundaries.
- [Future improvement #11](../future-improvements/roadmap.md#11-heterogeneous-multi-provider-role-delegation) and [planning continuity](../handoffs/orchestrator-flow-planning.md) — motivating needs and released baseline.
- [Repository guidance](../../AGENTS.md) and [proposal template](../../templates/proposal-template.md) — maintenance constraints and authoring expectations.
- [Codex shared schema](../../.codex/skills/orchestrator-flow/references/common.schema.json), [Claude shared schema](../../.claude/skills/orchestrator-flow/references/common.schema.json) and [runtime parity tests](../../tests/test_runtime_parity.py) — actual shared config and parity rules.
- [Codex Orchestrator contract](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude Orchestrator contract](../../.claude/skills/orchestrator-flow/references/orchestrator.md) — native role context, stage authority and return handling.

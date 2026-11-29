# Proposal: v2.2.0 — Heterogeneous Agent Delegation

## Problem Statement

Orchestrator Flow v2.1.3 has native Codex and Claude Code integrations. A complete workflow can continue in either host because the common task log, accepted artifacts, decisions, and checkpoint machinery survive a host transition. **What it cannot do is keep one Orchestrator in control while delegating an individual Planner, Architect, Coder, Reviewer, or bounded helper to an agent running under the other provider.** All ordinary assignments currently inherit the active host's platform and model family. As a result, obtaining independent reasoning from another provider requires manually starting another session, transferring instructions and findings, and reconciling the result.

The intended improvement is **per-assignment cross-provider delegation within one workflow**, not moving the entire workflow from Codex to Claude Code, changing the user's top-level host, or running two independent state machines. Users should be able to choose an appropriate provider/model for a role and have the original Orchestrator send the existing role context, monitor that real agent, retrieve its authentic result, and advance the same authoritative workflow according to the normal approvals and evidence.

The [completed feasibility PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) demonstrated local **Codex → Claude Code** and **Claude Code → Codex** structured round trips, streaming progress, follow-up session continuity, two concurrent Codex guests, and one nested Claude → Codex → Claude chain. It did **not** test full native Planner/Architect/Coder/Reviewer contracts or safe production checkpoint publication. It also revealed meaningful constraints: a Codex `turn/interrupt` can report interruption while an already-running command continues; some command-cleanup and guest-to-host interaction APIs are experimental; approval events must be forwarded and explicit; a completed turn may still misrepresent the task performed. These observations should shape the solution, not be confused with production readiness.

## Proposed Solution

Enable the existing Codex or Claude Code Orchestrator to delegate **one ordinary workflow role assignment** to a native, authorized agent of the other provider, receiving a bounded, verifiable result under the **same** workflow's stage, approval, artifact and checkpoint contracts. Use a small provider-specific transport boundary rather than designing a universal agent platform.

**Scope to confirm before implementation:** The intended long-term capability covers Planner, Architect, Coder, Reviewer and applicable helpers. A prudent first implementation order is **read-only Architect/Reviewer**, followed by **write-owning Planner/Coder** only after safe repository and checkpoint ownership have been demonstrated. The release boundary—read-only roles as the complete v2.2.0 slice versus all four principal roles in one release—remains an explicit decision in Questions below. Neither this proposal nor the PoC authorizes implementation yet.

### 1. Cross-provider role dispatch without changing the host

An Orchestrator running in **Codex** can assign a selected role to a **Claude Code** guest and consume the return. An Orchestrator running in **Claude Code** can likewise assign a selected role to a **Codex** guest. In both cases the **original Orchestrator remains authoritative**: it owns the stage and task-log state, interprets the real guest's wrapper/result, applies ordinary acceptance and revision gates, and handles failure or resumption.

Use the **existing role-specific instructions, approved artifacts, relevant paths, user decisions and handoff context** already assembled for native agents. The remote provider does not receive an improvised one-line prompt that merely asks it to “act as Reviewer”; its task must retain the relevant native role contract, allowed operations, artifact targets, and return expectations. Both providers may work against the same repository checkout, but **shared file access is not authorization to edit**.

A second guest may be spawned only where the existing role/helper policy grants that delegation; the PoC's successful nested chain does not authorize unbounded recursion. Host selection and a full-workflow host transition remain **separate** behaviors, both preserved.

### 2. Explicit role/provider/model/effort assignments

Allow an accepted workflow configuration to select **provider/execution surface, model and reasoning effort by role**, using a minimal, understandable representation consistent with the current `capability.platform` and role settings. Preserve the existing single-provider experience when no external provider is selected. Honor accepted repository defaults and prospective per-feature overrides according to the present configuration authority and precedence rules, without silently changing published meanings.

The **user alone chooses the top-level Codex or Claude Code host and its model/effort in that application's UI**. The Orchestrator must not claim that it can change its own host. It may request the configured guest's actual model/effort through the external interface; verify the provider's effective settings where exposed, and report discrepancies instead of inferring success from prompt text.

Unavailable binaries, unsupported models/effort, login incompatibility, denied permission and usage limits must produce an **accurate, actionable blocked result**. Do not silently choose a more expensive model, paid API route, different provider or weaker assurance. A user-authorized fallback policy may be considered later; the existing single-provider route must remain functional and not be disrupted by an unused external configuration.

**Compatibility check:** Prefer additive optional assignments if they truly preserve v2.1.3 semantics and active logs. Do not force compatibility through misleading old fields or a parallel state engine. If real schema or authority changes are breaking, present the evidence and consider renaming the release to v3.0.0 before implementation.

### 3. Narrow structured transports with context-efficient returns

Use the [PoC evidence](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) as the initial implementation reference, while checking supported documentation, installed versions and account terms again for production work:

- **Claude Code guest:** signed-in native CLI with structured JSON/streaming JSON, genuine session IDs and `--resume`; consider a supported Agent SDK only when its integration/authentication route is explicitly permitted. Programmatically consume raw events and deliver concise role results and necessary interim updates.
- **Codex guest:** App Server's structured stdio JSON-RPC threads, turns and events, with an explicitly validated binary/model/authentication path. The PoC successfully retested the ordinary PATH Codex CLI 0.172.0. Treat the specific version as evidence, not a permanent pinned requirement. Favor per-delegation process isolation if lifecycle safety makes it worthwhile.
- Preserve an authentic guest output/role wrapper and supporting evidence for downstream checks; **do not fabricate a return**, accept a raw shell exit as an agent result, or make the Orchestrator repeatedly read verbose transcripts. Forward short, attributable status/questions/approvals/warnings and keep detailed diagnostics available on demand.

Build the smallest maintained boundary per provider, not generalized adapters for every possible agent system. Keep host-context transfer, guest-model usage and any external-account charges conceptually separate; structured output alone does not prove lower total consumption. **No automated quota monitor** is required in this release.

Use officially permitted authentication on existing local accounts. **Never** copy OAuth credentials, fall back silently to separately billed APIs, bypass provider terms or assume that permissions for local first-party experiments authorize hosted or commercial integrations. If acceptable authorization cannot be established, block that execution path and report why.

### 4. Permission boundaries and writer/checkpoint ownership

An external role gets **no additional authority** merely because it runs under a different provider. Bind it to the role's actual read/write constraints and the user's accepted workflow scope. Architect and Reviewer remain genuinely read-only and independently inspect the relevant files. A write-owning Planner or Coder may change the authorized files only under the established stage and user gate; **only one active writer may own a given repository/checkpoint boundary**.

Determine permission controls through actual platform settings and tested execution restrictions, not just instructions inside prompts. The PoC observed user-level MCP configuration being inherited and one nested-tool approval being auto-reviewed. A production transport must explicitly select an approval routing policy, surface **every permission/approval request and safety warning** to the responsible authority, and prevent guest or helper approval decisions from silently exceeding the Orchestrator's granted authority. Do not automatically approve a request because the Orchestrator's prompt claims the user authorized it.

Reuse the existing task log and checkpoint publisher as the **single source of truth** for accepted work and user approvals. A guest's temporary process or thread ID is a handle, not a substitute workflow ledger.

### 5. In-flight progress, steering, cancellation and failure

While a guest runs, the host should remain usable for bounded progress queries, questions, direction changes and an intentional stop. Preserve distinct lifecycle concepts: **thread, active turn, underlying command/process, persisted session, completed task and accepted workflow result**. Where native steering only queues work or requires interrupt-and-redirect, report that limitation accurately rather than implying instantaneous in-flight control.

**Cancellation is not complete merely because a turn reports `interrupted`.** The PoC repeatedly saw Codex child commands continue after `turn/interrupt`, including with CLI 0.172.0. The eventual solution must stop or isolate active tool commands, verify cleanup, avoid leaving an unauthorized writer operating in the background, and record any uncertain state honestly. Experimental background-terminal APIs may be used only behind a documented capability/version check and a demonstrated safe fallback (such as ending an isolated process and verifying children are gone); do not assume the experimental path is stable.

Similarly, a guest may return a valid schema and a `completed` turn while failing to perform the requested work. Validate actual artifacts, command outcomes and role-specific evidence before accepting its result or advancing the workflow. Missing, inconsistent, interrupted, rejected or unverifiable returns are failures or blockers, not fictional successful handoffs.

Retain and reuse guest sessions for revisions/follow-up where supported; on lost sessions, recover using **existing durable workflow context** and the authoritative task log rather than a new transcript reconstruction system. Do not retry expensive or write-owning work automatically without a justified, already authorized policy.

### 6. Scope, sequencing and verification

Start by implementing and natively validating **one read-only role end-to-end in both directions** before expanding dispatch. Then extend to the agreed role coverage, keeping provider-specific native contracts intact and the shared schemas/runtime byte-identical wherever they are already required to be. Do not activate Orchestrator Flow against its own maintenance repository; run targeted checks in disposable consumer fixtures or explicitly authorized test workspaces.

Acceptance evidence should cover:

1. Correct role/provider/model/effort assignment; native role-context delivery; genuine structured return; **single-provider behavior unchanged**.
2. Actual independent read-only Architect/Reviewer inspection with no unauthorized edits; correct result/wrapper and approval semantics in the common stage/task log.
3. Correct handling of guest question/progress/steering, process/session identity, session follow-up and bounded host context.
4. Denied approval, unavailable provider/model, failed or false-success completion, session loss and interrupted guest with still-running child commands; **verified cleanup before claiming stopped**.
5. If Planner/Coder are included in this release, an authorized write-owning handoff, enforced single-writer ownership, checkpoint publication, conflict/failure handling, and proper user coding/approval gates.
6. Native Codex-hosted and Claude-hosted integration checks, active-feature resumption where relevant, and preservation of existing whole-workflow provider transition.

Use existing unit/contract/parity tests plus targeted native smoke tests; **a mock-only result or a PoC round trip is not evidence of the complete workflow behavior**. Keep failure handling proportional to realistic risk. Detailed task order, exact wire fields and implementation modules belong in Requirements/Design/Tasks after the proposal's open decisions are resolved.

### 7. Non-goals

This release is not a general marketplace for arbitrary providers or a universal multi-agent control plane. **Antigravity, Grok Build, legacy Cursor and additional providers** remain later candidates. Do not add routine duplicate review across models, quality benchmarking, global quota prediction, automatic provider switching, live workflow migration between host apps, new user-originated stage re-entry (#2), full Autonomy-mode redesign (#7), or a separate durable state/provenance subsystem merely because agents can now invoke one another. Orchestrator-owned helpers (#4) and broader review standards (#10) are related but remain separately scoped unless a concrete dependency is approved. The existing helper features and single-provider workflows must continue working.

## Questions

1. **Initial v2.2.0 role coverage:** Should this release deliver bidirectional **Architect/Reviewer** first (recommended smaller safety surface) and defer external **Planner/Coder** writing, or should v2.2.0 include all four principal roles after the required writer/checkpoint tests? The transport should support the later extension either way. This is a scope decision, not an automatic implication of the PoC.
2. **Compatibility:** Can role/provider configuration and accepted-return semantics be added without breaking active v2 logs and wrappers? Requirements/Design should inspect the real schema/runtime before concluding v2.2.0 is compatible; a demonstrated breaking design merits an explicit version decision rather than a cosmetic compatibility shim.
3. **Experimental controls in the first delivery:** Is the minimal supported behavior (structured result, progress, interrupt/stop with verified process cleanup, and turn-based question/response) sufficient initially, with experimental same-turn guest questions and background-terminal APIs guarded or deferred? Prefer the stable supported subset wherever it satisfies actual orchestration needs.

These questions need deliberate selection before the proposal is treated as an approved implementation target. The PoC establishes transport feasibility; it does not settle release scope or user authority.

## References

- [Completed bidirectional delegation PoC findings](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — authentic tests, Windows CLI 0.172.0 retests, interruption/approval limitations and minimal wire examples.
- [Original plumbing PoC proposal](poc-multi-provider-delegation/proposal-poc-multi-provider-delegation.md) — intentionally narrower research goals and exclusions; **reference evidence**, not release requirements.
- [Future Improvements Roadmap, #11](../future-improvements/roadmap.md#11-heterogeneous-multi-provider-role-delegation) — the intended long-term capability and adjacent scope.
- [Planning Continuity Handoff](../handoffs/orchestrator-flow-planning.md) — released baseline, project rationale and workflow safety decisions.
- [Repository guidance](../../AGENTS.md) and [README](../../README.md) — native contracts, source layout and preservation boundaries.
- [Codex native Orchestrator contract](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude native Orchestrator contract](../../.claude/skills/orchestrator-flow/references/orchestrator.md) — existing role/return and stage expectations.
- [Codex App Server documentation](https://learn.chatgpt.com/docs/app-server), [Claude Code programmatic usage](https://code.claude.com/docs/en/headless), [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview) and [Claude authentication/integration guidance](https://code.claude.com/docs/en/legal-and-compliance) — recheck official support and allowed usage before production implementation.

# Proposal: Multi-Provider Agent Invocation — Plumbing Proof of Concept

## Problem Statement

Orchestrator Flow v2.1.3 supports Codex and Claude Code and can resume an **entire workflow** in the other host using its existing durable artifacts and task log. It cannot yet keep a host agent running while invoking an **individual agent in another provider's environment** and receiving that agent's result.

Before designing role assignments, configuration schemas, wrappers or recovery machinery, we need to answer two practical questions: **(1) Can a Codex agent invoke a Claude Code agent, and vice versa, with the original caller automatically receiving its result? (2) Can the caller observe, steer, stop and subsequently resume the external agent as it can with its native agents?** These are two distinct PoC test groups, not permission to build the production workflow.

This proof of concept (PoC) is about **cross-provider invocation, communication and basic agent lifecycle control**. It is not an evaluation of model intelligence, software-review quality, scientific discovery or the full production workflow. Because using independent provider allowances is one motivation, the actual authentication and billing path matter too.

**Reuse what already exists:** Both Codex and Claude Code will operate in the **same repository checkout**. Orchestrator Flow already supplies its native subagents with role instructions, relevant artifact paths and versions, accepted settings and prior handoff/decision context. This PoC does **not** need to invent context selection, duplicate files, synchronize repositories or demonstrate the effectiveness of the existing context-delivery contract. The missing capability is invoking the *other provider's agent* and bringing its result back. Future production work can apply the existing context package at that new transport boundary.

## Proposed Solution

Run a small, disposable experiment on `poc-multi-provider-delegation`. First try **Codex → Claude Code**, then **Claude Code → Codex**. Run the PoC **in phases**: prove the one-shot round trip, then live control and context-preserving continuation, then **as a final test** verify two overlapping agents and a minimal nested delegation chain where supported. Each phase has independently reported outcomes; failure of a later feature does not erase an earlier success. Use the simplest interface that meets these needs, escalating from a one-shot CLI to an officially supported streaming/session interface only when necessary. If a provider supports only some capabilities, record that as a useful partial finding rather than building an elaborate framework.

**Economical model policy:** Use the cheapest tool-capable models available on the actual hosts, with **Medium reasoning effort** initially where supported. Likely candidates are **GPT-6 Luna** and **Claude Haiku**; verify the actual model/effort identifiers rather than assuming “Luna Lite” or “Haiku Lite” exist. Medium should reduce the chance that a weak coordinating agent creates a false-negative plumbing result. Optionally try Low after success; escalate only for a clearly demonstrated model/tool-use limitation. No premium reasoning or review-quality comparison is needed.

### 1. Verify one permitted invocation mechanism per direction

Check current official documentation and installed native CLI behavior sufficiently to determine:

- How a host agent can invoke the other provider's agent non-interactively (prefer the simplest supported CLI method).
- Whether that specific use is permitted and uses the intended signed-in product allowance instead of separately billed API credentials; do not assume SDK/API use is subscription-backed.
- How to select/verify the guest model and effort, start it from the **same checkout**, and capture its output. A quick working-directory/permission smoke check is enough if the guest unexpectedly cannot see ordinary files; elaborate context or filesystem-access verification is not a PoC requirement.

**No paid-API fallback, new subscription, credential copying or permission bypass is authorized.** If a subscription-backed path is not demonstrably supported or permitted, record that blocker. Do not create an integration workaround that hides a billing or terms problem.

### 2. Execute a simple agent-to-agent round trip

For each direction:

1. Begin with an ordinary host agent in Codex or Claude Code, in the shared repository checkout.
2. Have the **host agent itself** invoke an agent in the other provider through a supported interface; a human manually copying the prompt into a second app does not count.
3. Ask the guest for a distinctive, short structured response (a simple JSON object with a requested marker is enough). Capture the **actual external invocation and guest output** so the host cannot merely supply the expected response itself.
4. Verify that the original host **receives and interprets** the guest's result without switching providers or requiring manual transfer.

**That successful round trip is the core pass criterion.** Optionally check that the guest can see its working directory or read one existing file if this is not already apparent; there is **no need to revalidate the established subagent-context mechanism or shared checkout**. No sophisticated fixtures, hidden bugs, code review, Architect/Reviewer role contract, review wrappers, full Flow execution, task-log events, approval transitions or scientific-quality assessment are required.

If trivially easy, repeat the call with a different marker to confirm reproducibility. Do not turn that into a broad test suite.

### 3. Exercise in-flight progress, steering and cancellation

After the basic round trip succeeds, deliberately start a **harmless, bounded guest task that stays active long enough for the host to interact with it**. Run it in the same checkout, with no meaningful edits or spending. For each supported direction, check independently:

1. **Nonblocking host:** After launching the guest, can the host receive and act on a new instruction **while the guest is still running**, without waiting inside a blocking terminal call for its completion? This is the foundation for meaningful steering and stopping.
2. **Observe progress:** While the guest is still active, can the host receive its progress/status/tool events without waiting for the final answer? Do not mistake a final buffered transcript for live progress.
3. **Ask for an update:** Can the host explicitly solicit a concise status from the *running* guest, then receive it while the task is still in progress? If the interface only queues input until the next turn, record that distinction.
4. **Send changed instructions:** Can the host redirect the currently running guest, or must it first interrupt the active turn and then send a new instruction? Either is worth recording, but they are not the same capability.
5. **Stop before completion:** Can the host request graceful interruption and observe that execution actually stops? If the documented interface also supports terminating the process, verify that **forceful termination** is possible as a fallback, that child commands do not remain running, and that no cancelled task is falsely treated as a successful final result. Do not kill a real agent working on user code; use only the bounded disposable task.

6. **Guest-initiated intermediate handoff:** Can the guest send a progress update, question or blocker back to the host, and receive a host response that allows it to continue? If the interface requires ending one turn and resuming another, record that as the supported pattern; don't require spontaneous bidirectional messaging from an API that doesn't provide it.

A stream of status messages is useful even when arbitrary in-flight requests are unsupported. A command that cancels a *turn* is different from killing an *agent process* or deleting its future session. **Report these outcomes separately.** No automatic stuck-agent classifier, timer/supervisor, elaborate cancellation controller or retry subsystem is required for the PoC.

### 4. Resume the same guest context on a later instruction

Native Orchestrator Flow currently **reuses existing subagent contexts where supported**, including follow-up review requests and Coder repair instructions; this is verified in the repository's Codex and Claude Orchestrator contracts. The cross-provider transport must be evaluated for comparable continuation, but **this PoC must not decide that persistent agents are always preferable to freshly started agents supplied with the complete established context**.

After a guest successfully completes a short turn:

1. Retain the authentic provider session/conversation identifier.
2. Ask the **same** guest session a follow-up, without resending a harmless detail established only in its earlier turn (such as a prior marker). Verify the follow-up reaches the intended session and that it can use its retained conversational context.
3. Optionally check whether a gracefully interrupted guest session can receive a new instruction; distinguish this from reviving or restarting a force-killed process. Only do this if the earlier stop test makes it straightforward.

This is a **two-turn session continuity smoke test**, not proof that indefinite session reuse is reliable, cheap or desirable. Do not build transcript reconstruction, context compaction, persistent session registries, workflow log integration, fresh-agent comparison benchmarks or recovery infrastructure. The choice between *continuing an existing external agent* and *starting a fresh agent with Orchestrator Flow's already-available handoff context* remains for production design.

### 5. Final phase: concurrent agent isolation and one nested delegation

This final test comes **after** basic round trips, in-flight control and session continuation; it is important to future helper orchestration but should remain a **tiny transport experiment**, not a complete nested Orchestrator Flow implementation.

**Two overlapping external agents:** From one host, launch **two independently identified guest sessions** with simple distinct markers. Verify that both run with at least some overlap, the host can observe both and attribute each result to its correct agent/session, and neither agent's progress, follow-up messages or returned marker is confused with the other's. If a supported stop/cancel operation is available, stop **one** guest while the other keeps running and returns normally. Record any inability to overlap calls or keep sessions separate. Do not build a concurrency framework or put multiple agents in competition for Git/file writes.

**One lightweight nested call:** Where the proven native interfaces allow it, also try a three-agent chain, for example **Claude host → Codex guest → Claude helper**. The middle agent invokes its own bounded helper (using an officially supported mechanism), receives that helper's distinctive response, and returns an attributed result to the outer host. The outer host must be able to distinguish its guest's response from the nested helper's contribution. No real Coder implementation, helper-specific role configuration or deep/recursive agent hierarchy is required. If the selected invocation surface cannot delegate onward, record that **specific limitation** rather than inventing another layer or circumventing permissions. One successful chain is enough; a matrix of provider combinations is not required.

**These are separate findings:** Two independent concurrent sessions demonstrate **isolation**; a three-agent chain demonstrates **nested invocation and return propagation**. Neither is a substitute for the other. Reuse the economical models, existing shared checkout and previously verified invocation controls. Do not expand to Grok or Antigravity merely to run this final test.

### 6. Record findings and stop

Produce a short report stating **worked / partially worked / blocked for each direction and each capability**: initial round trip, **nonblocking host**, live progress, solicited progress, **guest-initiated interim handoff**, in-flight steering or interrupt-and-redirect, early graceful stop / process termination, follow-up to the same guest session, and **final-phase concurrent-session isolation and nested delegation**. Mark concurrency and nested invocation separately. Include actual invocation/control commands or protocol events, actual provider/model/effort when verifiable, permitted authentication/billing method, genuine guest outputs, evidence the host consumed them, and the relevant session/process identifiers **without credentials**. Distinguish tested behavior from documented-but-untested interfaces. Recommend the smallest next step toward production heterogeneous delegation, **reusing Orchestrator Flow's existing context-provisioning contracts** rather than designing new ones.

A returned CLI error is not a successful agent response. Basic failure observations and a genuine intentional interruption are useful, but **do not build** retries, automatic timeout supervision, durable session-resume infrastructure, exhaustive failure matrices, cost benchmarks or generalized provider adapters for this PoC.

### 7. Boundaries

Keep any temporary scripts/fixtures on the PoC branch or in disposable local directories. Do not alter `main`, `VERSION`, published v2.1.3 contracts, active consuming projects or released workflows. Do not run Orchestrator Flow against its own repository.

**Out of scope:** reimplementing or re-testing Orchestrator Flow's native agent context selection and shared-file layout; actual Planner/Architect/Coder/Reviewer delegation; production configuration or event-schema changes; durable session orchestration, agent health monitoring and automated stuck-task policies; Git writer coordination; full workflow continuation and recovery testing; reasoning/review-quality evaluation; other provider integrations; provider failover; and quota monitoring. **Minimal live-control, two-agent concurrency and one nested-call smoke tests are in scope; production session management and arbitrary recursive delegation are not.** Antigravity and Grok Build remain future candidates in the [roadmap](future-improvements/roadmap.md), not initial PoC requirements.

After this plumbing result, **separately decide** whether to design production support, which roles/providers to include, and whether to reuse or discard experimental code. A successful PoC is not permission to merge it into `main` or to assign it to v2.2.0.

## Questions

The objective is defined. In phases, the experiment should determine whether **Codex can invoke Claude, Claude can invoke Codex, and the original host can consume responses, remain responsive, exchange progress and questions, steer/stop a running guest, and resume its prior session for a later turn**. The **last phase** checks whether two guest sessions stay isolated and whether one guest can make a further supported helper call and propagate its result to the original host. Report each independently; a successful round trip is not a claim of full lifecycle or nested-delegation support.

If a direction is blocked by provider policy, account usage, available tooling or basic invocation behavior, report it. Do not silently substitute paid API access or broaden the experiment. Live model calls, software installation, paid services and production changes remain subject to the applicable user authorization.

## References

- [Future Improvements Roadmap](future-improvements/roadmap.md) — improvement #11 and longer-term heterogeneous delegation.
- [Planning Continuity Handoff](handoffs/orchestrator-flow-planning.md) — released baseline and planning rationale.
- [AGENTS.md](../AGENTS.md) and [README.md](../README.md) — repository boundaries and existing native integrations.
- [Proposal template](../templates/proposal-template.md) — repository proposal structure.
- [Codex native Orchestrator contract](../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude native Orchestrator contract](../.claude/skills/orchestrator-flow/references/orchestrator.md) — current host behavior, not new PoC scope.
- [Codex App Server](https://learn.chatgpt.com/docs/app-server) — documented thread/turn progress events, mid-turn steering, interruption and session resumption; assess against the locally available native account path.
- [Claude Code programmatic execution](https://code.claude.com/docs/en/headless) and [CLI reference](https://code.claude.com/docs/en/cli-reference) — documented streaming results, session resumption, SIGINT/SIGTERM interruption and streaming-input options; actual live steering under a signed-in local CLI remains to be tested.
- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) — simpler one-shot invocation candidate, which may not provide the necessary in-flight lifecycle controls.

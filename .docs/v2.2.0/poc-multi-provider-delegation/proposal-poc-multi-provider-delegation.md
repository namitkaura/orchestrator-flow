# Proposal: Multi-Provider Agent Invocation — Plumbing Proof of Concept

## Problem Statement

Orchestrator Flow v2.1.3 supports Codex and Claude Code and can resume an **entire workflow** in the other host using its existing durable artifacts and task log. It cannot yet keep a host agent running while invoking an **individual agent in another provider's environment** and receiving that agent's result.

Before designing role assignments, configuration schemas, wrappers or recovery machinery, we need to answer two practical questions: **(1) Can a Codex agent invoke a Claude Code agent, and can an independently running Claude Code agent invoke a Codex agent, with the original caller automatically receiving its result? (2) Can each host observe, steer, stop and subsequently resume its external guest as it can with native agents?** These are distinct PoC test groups, not permission to build the production workflow. **Claude running as a guest that Codex launched, then invoking Codex, is a nested chain—not an independent Claude-hosted reverse-direction test.**

This proof of concept (PoC) is about **cross-provider invocation, context-efficient communication and basic agent lifecycle control**. It is not an evaluation of model intelligence, software-review quality, scientific discovery or the full production workflow. Because using independent provider allowances is one motivation, the actual authentication and billing path matter too. **A terminal call that works only by repeatedly sending lengthy human-readable output back into the host model's context is not the intended integration.**

**Reuse what already exists:** Both Codex and Claude Code will operate in the **same repository checkout**. Orchestrator Flow already supplies its native subagents with role instructions, relevant artifact paths and versions, accepted settings and prior handoff/decision context. This PoC does **not** need to invent context selection, duplicate files, synchronize repositories or demonstrate the effectiveness of the existing context-delivery contract. The missing capability is invoking the *other provider's agent* and bringing its result back. Future production work can apply the existing context package at that new transport boundary.

## Proposed Solution

Run a small, disposable experiment on `poc-multi-provider-delegation` **in two independent native host sessions**, followed by a small final concurrency/nesting test. **Test A:** start in a normal top-level **Codex** session and verify **Codex → Claude Code**. **Test B:** start in a normal top-level **Claude Code** session in the same checkout and verify **Claude Code → Codex**. Research supported context-efficient agent interfaces first; then in each direction prove the one-shot round trip, live control and context-preserving continuation. Finally verify two overlapping agents and a minimal nested chain where supported. Each result stands independently. **Do not default to raw terminal execution and investigate structured protocols only afterward.**

**Cross-host handoff:** After Test A's feasible phases, Codex prepares concise findings and the exact Claude-host kickoff instructions and **stops instead of running Test B inside the Claude guest it spawned**. By default the user **opens a native Claude Code session once** in the same checkout and gives Claude those instructions. Claude reads the shared PoC findings and runs Test B and the final phase autonomously, without the user manually transporting individual requests and responses. If research establishes a supported way to start a truly independent top-level Claude host automatically, that may be tried, but **automatic host launching is optional, not a PoC prerequisite**. If Codex initiates Claude as its guest and that Claude invokes Codex, report it only as the **nested test** in the last phase. No automatic workflow-host transition is assumed or required.

**Model and effort roles — host selected by the user, guest requested by the invoking agent.** The user—not Codex, Claude Code, the PoC proposal or a guest—**selects the top-level host model and reasoning effort when starting the native session**. The user's intended choices are recorded solely as experiment context, **not instructions for an agent to configure its own host model**:

| Phase | Top-level host — manually selected by user | Guest — requested through supported invocation |
| --- | --- | --- |
| **Test A — Codex → Claude** | User starts Codex with **GPT-6 Sol · Medium** | Codex requests economical **Claude Haiku · Medium**, if available |
| **Test B — Claude → Codex** | User starts independent Claude Code with **Claude Sonnet · Medium** | Claude requests economical **GPT-6 Luna · Medium**, if available |
| **Final concurrency / nested tests** | Continue the existing host session as configured by the user | Economical supported guest/helper models |

**Host authority:** The host agent **cannot select or change its own model/effort**. It must not attempt to override, downgrade or upgrade those user-controlled settings, or claim that it did so. If the active host has a consequential capability limitation, report it to the user; **only the user can change the host model or effort**. The cost-minimization instructions apply to the **guest/helper agent invocations**, where the supported external interface actually allows model/effort assignment.

**Guest feasibility:** Confirm available guest model identifiers and efforts locally; Haiku/Luna Medium are proposed targets, not guaranteed IDs or supported effort settings. Request the least expensive tool-capable guest in an authorized account mode, without silent model substitution or paid-API routing. An optional lower-effort guest comparison may follow success. Escalate a guest only to resolve a demonstrated tool-use limitation within existing authorization; **review quality is not being tested**.

### 1. Research and select supported, context-efficient agent interfaces

**Research before experimenting.** Check current official documentation and the actual installed tooling for both provider directions. Evaluate realistically available mechanisms for **structured request/response, bounded returns, streaming events, live steering/cancellation, session continuation, nonblocking control, model selection, permissions and intended account authentication/billing**.

Use the following **preference order**, subject to what the providers actually support:

1. **Native programmatic agent/session interfaces:** investigate Codex **SDK and App Server** (including their local JSON-RPC/event transports), and Claude Code **Agent SDK or other officially supported structured interfaces** where permitted and usable with the intended account. They are candidates, not an assumption that SDK invocation consumes subscription capacity.
2. **Supported structured CLI protocols:** where the above are infeasible, unnecessarily costly or incompatible with intended authentication, consider official JSON/streaming-JSON modes. A **small local client** can consume/parse the underlying stream and forward **only concise typed results, relevant progress and session/control identifiers** to the host. Using a CLI *process* is not inherently inefficient; having the host *language model read raw terminal output repeatedly* is.
3. **Unstructured terminal output and manual parsing** are a **last-resort fallback or diagnostic**, not the first-choice design. A plain one-shot call may prove basic feasibility but does not establish that the chosen integration is suitable for ongoing orchestration.

For each serious candidate, establish the **officially permitted use, native sign-in versus separately billed API path**, and what controls it can actually provide. Anthropic's guidance distinguishes ordinary Claude Code account use from third-party application/Agent SDK integrations; do not assume access to the latter under the same allowance. Prefer a supported, authorized path over a superficially more elegant SDK. Confirm the guest's effective model/effort and ability to run in the **same checkout**; don't rebuild Orchestrator Flow's existing context selection.

**Context-efficiency requirement:** Keep verbose progress/event streams, tool outputs, thinking deltas and stderr **outside the Orchestrator model's context** unless the host explicitly needs a particular diagnostic. Forward a **bounded, faithful result and relevant status updates** with references to detailed data if necessary. Preserve original output for genuine verification where needed; don't fabricate summaries or discard consequential findings. Report host-context-transfer cost separately from the guest model's own token/usage cost; structured transport does not automatically reduce total consumption.

**Decision from this phase:** Choose a promising, **permitted and context-efficient** invocation mechanism per direction, documenting why. The directions need not use the same transport. Distinguish **guest invocation** from **launching a separate native host**: successfully spawning a Claude guest from Codex does not prove the standalone Claude-host environment's permissions, session identity or ability to invoke Codex. Do not create a universal adapter, large benchmark or infrastructure layer for the PoC.

**No paid-API fallback, new subscription, credential copying or permission bypass is authorized.** If subscription-backed paths cannot be established as supported and permitted, report the blocker instead of silently choosing an API-billed or undocumented workaround.

### 2. Execute independent native-host round trips

**Test A — Codex host → Claude guest:** In a normal top-level Codex session, invoke a genuine Claude Code guest through the selected supported interface. Codex must receive the guest's actual bounded response and remain the host. Complete the applicable live-control and same-guest continuation tests in §§3–4 before handing off.

**Test B — Claude host → Codex guest:** In a separate **top-level Claude Code session**, started directly by the user in the same checkout by default, invoke a genuine Codex guest. Claude—not a nested Claude guest controlled by Codex—must receive the Codex response and remain the host. The user need only start Claude once; its host session should follow the instructions and results that Codex prepared.

For **each host**:

1. The host itself invokes a guest of the other provider; manual copying of an individual request into a second application **does not count** as agent delegation. Manually opening the independent Claude **host session** for Test B **is** permitted and is not manual message shuttling.
2. Ask the guest for a distinctive short structured response (a JSON object with a requested marker is enough). Capture the **authentic external invocation and guest result** through the selected interface so the host cannot merely supply the answer itself.
3. Verify that the host **receives and interprets a bounded structured result**, without switching its own provider, manually transferring that guest's response, or ingesting verbose terminal transcripts.

**That successful round trip is the core pass criterion.** Optionally check that the guest can see its working directory or read one existing file if this is not already apparent; there is **no need to revalidate the established subagent-context mechanism or shared checkout**. No sophisticated fixtures, hidden bugs, code review, Architect/Reviewer role contract, review wrappers, full Flow execution, task-log events, approval transitions or scientific-quality assessment are required.

If trivially easy, repeat the call with a different marker to confirm reproducibility. Do not turn that into a broad test suite.

### 3. Exercise in-flight progress, steering and cancellation

After each **independently hosted** round trip succeeds, deliberately start a **harmless, bounded guest task that stays active long enough for that host to interact with it**. Run it in the shared checkout, with no meaningful edits or spending. Carry out these checks first from the Codex host against Claude, then from the standalone Claude host against Codex. For each supported direction, check independently:

1. **Nonblocking host:** After launching the guest, can the host receive and act on a new instruction **while the guest is still running**, without waiting inside a blocking terminal call or ingesting raw progress for its completion? This is the foundation for meaningful steering and stopping.
2. **Observe progress:** While the guest is still active, can the host receive its progress/status/tool events without waiting for the final answer? Do not mistake a final buffered transcript for live progress.
3. **Ask for an update:** Can the host explicitly solicit a concise status from the *running* guest, then receive it while the task is still in progress? If the interface only queues input until the next turn, record that distinction.
4. **Send changed instructions:** Can the host redirect the currently running guest, or must it first interrupt the active turn and then send a new instruction? Either is worth recording, but they are not the same capability.
5. **Stop before completion:** Can the host request graceful interruption and observe that execution actually stops? If the documented interface also supports terminating the process, verify that **forceful termination** is possible as a fallback, that child commands do not remain running, and that no cancelled task is falsely treated as a successful final result. Do not kill a real agent working on user code; use only the bounded disposable task.

6. **Guest-initiated intermediate handoff:** Can the guest send a progress update, question or blocker back to the host, and receive a host response that allows it to continue? If the interface requires ending one turn and resuming another, record that as the supported pattern; don't require spontaneous bidirectional messaging from an API that doesn't provide it.

A stream of status messages is useful even when arbitrary in-flight requests are unsupported. A command that cancels a *turn* is different from killing an *agent process* or deleting its future session. **Report these outcomes separately.** No automatic stuck-agent classifier, timer/supervisor, elaborate cancellation controller or retry subsystem is required for the PoC.

### 4. Resume the same guest context on a later instruction

Native Orchestrator Flow currently **reuses existing subagent contexts where supported**, including follow-up review requests and Coder repair instructions; this is verified in the repository's Codex and Claude Orchestrator contracts. The cross-provider transport must be evaluated for comparable continuation, but **this PoC must not decide that persistent agents are always preferable to freshly started agents supplied with the complete established context**.

After a guest successfully completes a short turn **under its respective independent native host**:

1. Retain the authentic provider session/conversation identifier.
2. Ask the **same** guest session a follow-up, without resending a harmless detail established only in its earlier turn (such as a prior marker). Verify the follow-up reaches the intended session and that it can use its retained conversational context.
3. Optionally check whether a gracefully interrupted guest session can receive a new instruction; distinguish this from reviving or restarting a force-killed process. Only do this if the earlier stop test makes it straightforward.

This is a **two-turn session continuity smoke test**, not proof that indefinite session reuse is reliable, cheap or desirable. Do not build transcript reconstruction, context compaction, persistent session registries, workflow log integration, fresh-agent comparison benchmarks or recovery infrastructure. The choice between *continuing an existing external agent* and *starting a fresh agent with Orchestrator Flow's already-available handoff context* remains for production design.

### 5. Final phase: concurrent agent isolation and one nested delegation

This final test comes **after both independent native-host direction tests** and their in-flight control/session continuation checks; it is important to future helper orchestration but should remain a **tiny transport experiment**, not a complete nested Orchestrator Flow implementation. Run it from whichever established host has the appropriate verified interface—**Claude after Test B is a natural choice**, avoiding another manual host switch.

**Two overlapping external agents:** From one host, launch **two independently identified guest sessions** with simple distinct markers. Verify that both run with at least some overlap, the host can observe both and attribute each result to its correct agent/session, and neither agent's progress, follow-up messages or returned marker is confused with the other's. If a supported stop/cancel operation is available, stop **one** guest while the other keeps running and returns normally. Record any inability to overlap calls or keep sessions separate. Do not build a concurrency framework or put multiple agents in competition for Git/file writes.

**One lightweight nested call:** Where the proven native interfaces allow it, also try a three-agent chain, for example **Claude host → Codex guest → Claude helper** (or **Codex host → Claude guest → Codex helper**). **This is intentionally a separate test from independent Claude → Codex**. The middle agent invokes its own bounded helper (using an officially supported mechanism), receives that helper's distinctive response, and returns an attributed result to the outer host. The outer host must be able to distinguish its guest's response from the nested helper's contribution. No real Coder implementation, helper-specific role configuration or deep/recursive agent hierarchy is required. If the selected invocation surface cannot delegate onward, record that **specific limitation** rather than inventing another layer or circumventing permissions. One successful chain is enough; a matrix of provider combinations is not required.

**These are separate findings:** Two independent concurrent sessions demonstrate **isolation**; a three-agent chain demonstrates **nested invocation and return propagation**. Neither is a substitute for the other. The host continues with its **user-selected model/effort**; only guest/helper model assignments can be chosen through supported external invocation controls. Reuse the existing shared checkout and previously verified invocation controls. Do not expand to Grok or Antigravity merely to run this final test.

### 6. Record findings and stop

Produce a short report stating **worked / partially worked / blocked for each independently hosted direction and each capability**: structured interface selected and tested, initial round trip, **nonblocking host**, live progress, solicited progress, **guest-initiated interim handoff**, in-flight steering or interrupt-and-redirect, early graceful stop / process termination, follow-up to the same guest session, and **final-phase concurrent-session isolation and nested delegation**. Mark concurrency and nested invocation separately. Include actual invocation/control commands or protocol events, actual provider/model/effort when verifiable, permitted authentication/billing method, genuine guest outputs, evidence the host consumed a **bounded result instead of raw transcripts**, and relevant session/process identifiers **without credentials**. Summarize serious structured candidates considered and why the selected one won. Distinguish tested behavior from documented-but-untested interfaces. Recommend the smallest next step toward production heterogeneous delegation, **reusing Orchestrator Flow's existing context-provisioning contracts** rather than designing new ones.

**Handoff between Test A and B:** Codex leaves **one concise PoC results/handoff note** on the PoC branch (or another clearly identified existing PoC evidence file), containing its verified mechanisms, working commands/protocol, limitations and reverse-phase instructions—plus a ready-to-use short Claude-host kickoff prompt for the user. The independent Claude host reads that note, updates the **same** report with Test B and final-phase evidence, and keeps actual host identities distinct. Avoid separate progress ledgers or commits for every tiny observation; make coherent PoC evidence updates only. **Codex must not assert that it completed Test B just because a Claude guest subsequently called Codex.**

A returned CLI error is not a successful agent response. Basic failure observations and a genuine intentional interruption are useful, but **do not build** retries, automatic timeout supervision, durable session-resume infrastructure, exhaustive failure matrices, cost benchmarks or generalized provider adapters for this PoC.

### 7. Boundaries

Keep any temporary scripts/fixtures on the PoC branch or in disposable local directories. Do not alter `main`, `VERSION`, published v2.1.3 contracts, active consuming projects or released workflows. Do not run Orchestrator Flow against its own repository.

**Out of scope:** reimplementing or re-testing Orchestrator Flow's native agent context selection and shared-file layout; actual Planner/Architect/Coder/Reviewer delegation; production configuration or event-schema changes; durable session orchestration, agent health monitoring and automated stuck-task policies; Git writer coordination; full workflow continuation and recovery testing; reasoning/review-quality evaluation; other provider integrations; provider failover; and quota monitoring. **Minimal live-control, two-agent concurrency and one nested-call smoke tests are in scope; production session management and arbitrary recursive delegation are not.** Antigravity and Grok Build remain future candidates in the [roadmap](../../future-improvements/roadmap.md), not initial PoC requirements.

After this plumbing result, **separately decide** whether to design production support, which roles/providers to include, and whether to reuse or discard experimental code. A successful PoC is not permission to merge it into `main` or to assign it to v2.2.0.

## Questions

The objective is defined. **First research and try context-efficient structured interfaces.** Then run **Test A under a top-level Codex host**, have Codex record the result and prepare a concise **Claude-host handoff**, and run **Test B under a separate native Claude Code host** (opened manually by the user once unless a genuinely independent automated host launch is demonstrated). Test whether each host can consume bounded guest responses, remain responsive, exchange progress and questions, steer/stop a running guest, and continue its guest's session for a later turn. **Only the last phase** tests two isolated guest sessions and a guest that invokes a further helper. A Codex → Claude → Codex chain must not be misreported as an independently hosted Claude → Codex result. Report each independently; a successful round trip is not a claim of full lifecycle or nested-delegation support.

If a direction is blocked by provider policy, account usage, available tooling or basic invocation behavior, report it. Do not silently substitute paid API access or broaden the experiment. Live model calls, software installation, paid services and production changes remain subject to the applicable user authorization.

## References

- [Future Improvements Roadmap](../../future-improvements/roadmap.md) — improvement #11 and longer-term heterogeneous delegation.
- [Planning Continuity Handoff](../../handoffs/orchestrator-flow-planning.md) — released baseline and planning rationale.
- [AGENTS.md](../../../AGENTS.md) and [README.md](../../../README.md) — repository boundaries and existing native integrations.
- [Proposal template](../../../templates/proposal-template.md) — repository proposal structure.
- [Codex native Orchestrator contract](../../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude native Orchestrator contract](../../../.claude/skills/orchestrator-flow/references/orchestrator.md) — current host behavior, not new PoC scope.
- [Codex SDK](https://learn.chatgpt.com/docs/codex-sdk) and [App Server](https://learn.chatgpt.com/docs/app-server) — programmatic threads and structured JSON-RPC/event streams with session lifecycle controls; prioritize evaluation before raw terminal handling.
- [Claude Code programmatic execution](https://code.claude.com/docs/en/headless), [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview), [CLI reference](https://code.claude.com/docs/en/cli-reference) and [legal/authentication guidance](https://code.claude.com/docs/en/legal-and-compliance) — structured/session candidates; check authorization, subscription-vs-API billing and available features.
- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) — possible fallback if parsed structured output remains bounded; raw terminal transcripts are last resort.

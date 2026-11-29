# Proposal: Multi-Provider Agent Invocation — Plumbing Proof of Concept

## Problem Statement

Orchestrator Flow v2.1.3 supports Codex and Claude Code and can resume an **entire workflow** in the other host using its existing durable artifacts and task log. It cannot yet keep a host agent running while invoking an **individual agent in another provider's environment** and receiving that agent's result.

Before designing role assignments, configuration schemas, wrappers or recovery machinery, we need to answer one practical question: **Can a Codex agent invoke a Claude Code agent, and can a Claude Code agent invoke a Codex agent, through supported interfaces, with the original caller automatically receiving a usable result?**

This proof of concept (PoC) is solely about **cross-provider invocation and communication**. It is not an evaluation of model intelligence, software-review quality, scientific discovery or the full production workflow. Because using independent provider allowances is one motivation, the actual authentication and billing path matter too.

## Proposed Solution

Run a small, disposable experiment on `poc-multi-provider-delegation`. First try **Codex → Claude Code**, then **Claude Code → Codex**. Use the simplest officially supported interface that works. If only one direction works, record that as a useful partial finding rather than building an elaborate framework.

**Economical model policy:** Use the cheapest tool-capable models available on the actual hosts, with **Medium reasoning effort** initially where supported. Likely candidates are **GPT-6 Luna** and **Claude Haiku**; verify the actual model/effort identifiers rather than assuming “Luna Lite” or “Haiku Lite” exist. Medium should reduce the chance that a weak coordinating agent creates a false-negative plumbing result. Optionally try Low after success; escalate only for a clearly demonstrated model/tool-use limitation. No premium reasoning or review-quality comparison is needed.

### 1. Verify one permitted invocation mechanism per direction

Check current official documentation and installed native CLI behavior sufficiently to determine:

- How a host agent can invoke the other provider's agent non-interactively (prefer the simplest supported CLI method).
- Whether that specific use is permitted and uses the intended signed-in product allowance instead of separately billed API credentials; do not assume SDK/API use is subscription-backed.
- How to select/verify the guest model and effort, set its working directory, obtain its output and keep fixture access read-only.

**No paid-API fallback, new subscription, credential copying or permission bypass is authorized.** If a subscription-backed path is not demonstrably supported or permitted, record that blocker. Do not create an integration workaround that hides a billing or terms problem.

### 2. Execute a simple agent-to-agent round trip

Create a tiny disposable local text fixture containing a recognizable marker **not included in the host's request**. For each direction:

1. Begin with an ordinary host agent in Codex or Claude Code.
2. Have the **host agent itself** invoke an agent in the other environment through the supported interface; a human manually copying a prompt into a second app does not count.
3. Ask the guest to read the fixture and return its marker as a short machine-readable result (simple JSON is sufficient).
4. Verify that the original host **receives and interprets** the result without switching providers or requiring manual transfer.
5. Check that the guest did not edit the fixture or make unexpected Git changes; use read-only tooling where available.

**That successful round trip is the core pass criterion.** There is no need for a sophisticated fixture, hidden bugs, code review, an Architect/Reviewer role contract, review wrappers, full Orchestrator Flow execution, task-log events, approval states or a scientific-quality assessment. The guest only needs to read a file and return an observable response.

If trivially easy, repeat the call once with a different marker to confirm reproducibility. Do not turn that into a broad test suite.

### 3. Record findings and stop

Produce a short report stating for each direction **worked / partially worked / blocked**, with the invocation command or interface, actual provider/model/effort when verifiable, permitted authentication/billing method, example request and result, and evidence that the host consumed it. Note any immediately encountered limitation and recommend the smallest next step toward production heterogeneous role delegation.

A returned CLI error is not a successful agent response. Basic error observations are useful, but **do not build** retries, timeout supervision, session-resume infrastructure, exhaustive failure tests, cost benchmarks or generalized provider adapters for this PoC.

### 4. Boundaries

Keep any temporary scripts/fixtures on the PoC branch or in disposable local directories. Do not alter `main`, `VERSION`, published v2.1.3 contracts, active consuming projects or released workflows. Do not run Orchestrator Flow against its own repository.

**Out of scope:** actual Planner/Architect/Coder/Reviewer delegation; production configuration or event-schema changes; durable session orchestration; Git writer coordination; full workflow continuation and recovery testing; reasoning/review-quality evaluation; other provider integrations; provider failover; and quota monitoring. Antigravity and Grok Build remain future candidates in the [roadmap](future-improvements/roadmap.md), not initial PoC requirements.

After this plumbing result, **separately decide** whether to design production support, which roles/providers to include, and whether to reuse or discard experimental code. A successful PoC is not permission to merge it into `main` or to assign it to v2.2.0.

## Questions

The objective is defined. The experiment should determine whether **Codex can invoke Claude, Claude can invoke Codex, and the original host can automatically consume the response**, using a supported, appropriately authenticated interface and minimal permissions.

If a direction is blocked by provider policy, account usage, available tooling or basic invocation behavior, report it. Do not silently substitute paid API access or broaden the experiment. Live model calls, software installation, paid services and production changes remain subject to the applicable user authorization.

## References

- [Future Improvements Roadmap](future-improvements/roadmap.md) — improvement #11 and longer-term heterogeneous delegation.
- [Planning Continuity Handoff](handoffs/orchestrator-flow-planning.md) — released baseline and planning rationale.
- [AGENTS.md](../AGENTS.md) and [README.md](../README.md) — repository boundaries and existing native integrations.
- [Proposal template](../templates/proposal-template.md) — repository proposal structure.
- [Codex native Orchestrator contract](../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude native Orchestrator contract](../.claude/skills/orchestrator-flow/references/orchestrator.md) — current host behavior, not new PoC scope.
- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) and [Claude Code programmatic execution](https://code.claude.com/docs/en/headless) — candidate supported invocation documentation, subject to current verification.

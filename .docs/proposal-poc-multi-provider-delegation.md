# Proposal: Heterogeneous Multi-Provider Agent Delegation — Proof of Concept

## Problem Statement

Orchestrator Flow v2.1.3 already operates natively in Codex and Claude Code. Its shared protocol, approved specification artifacts and durable `task_log.json` support **resuming an entire workflow under the other host**, with the Orchestrator and its agents moving together. That is valuable and must be preserved. It is **not** yet possible for a single active Orchestrator to delegate an individual Planner, Architect, Coder, Reviewer or helper to a different provider's execution environment and receive an authentic role return without switching the entire workflow.

This limitation makes independent model-family review and resource allocation more manual than necessary. An individual currently has to initiate investigations in another application, move findings between environments, ask the originating agent to reconcile them and manage follow-ups personally. For substantial scientific and engineering work, those coordination costs can be considerable. Different model families have also supplied valuable complementary discoveries in Music Analyzer F01, although this is not controlled evidence that cross-provider review is always superior.

Publicly announced changes to usage accounting increase the practical value of using **separate provider resources proactively** rather than consuming one provider's allowance to exhaustion. The PoC must nevertheless establish what authentication and charging actually occur; the existence of a programmable CLI does not establish that an invocation uses an intended subscription entitlement, is permitted under applicable provider terms or will have the right filesystem permissions.

The existing shared capability contract has one active `capability.platform`; role assignments supply model and reasoning effort within that platform. Native dispatch, permissions and session identities differ across hosts. We need **direct evidence of a small, safe cross-provider role invocation** before committing to a production architecture, a large schema migration or a particular release number.

## Proposed Solution

Build a **bounded, disposable, instrumented PoC on the existing `poc-multi-provider-delegation` branch**, using the released v2.1.3 implementation as its baseline. Its primary objective is to demonstrate that a *single active native Orchestrator* can delegate a genuine **read-only Architect or Reviewer role** to a different supported native execution environment, receive a valid structured result, and continue safely. Test **Codex → Claude Code** and **Claude Code → Codex** as the primary provider pair. Do not choose a universal provider abstraction, production configuration schema or permanent role-dispatch protocol merely to get the experiment running.

The work should proceed in short evidence-driven stages. Record supported behaviors, unsupported paths and actual failure modes. A technically possible invocation that uses unauthorized credentials, unexpected paid API access, weakened permissions or fabricated role provenance does **not** count as success. No PoC result automatically authorizes incorporation into v2.2.0 or any other release.

**Economical model/effort policy for this PoC:** Use the **least expensive supported, reliably tool-capable model in each environment**, initially with **Medium reasoning effort** for both the host Orchestrator and delegated guest where that effort is supported. Likely choices to verify on the installed native hosts are **GPT-6 Luna · Medium** and **Claude Haiku · Medium**; do not assume “Luna Lite” or “Haiku Lite” are actual model IDs or effort names. The Orchestrator still needs enough reasoning to dispatch, inspect a tool/permission outcome, parse a role return and coordinate recovery; a too-weak configuration would create misleading false negatives. Prefer Medium over High/Extra High for the initial integration test. Once the path works, optionally run a **Low-effort smoke comparison** to discover whether a cheaper effective setting remains reliable. Escalate to a stronger model/effort **only if a demonstrated model/tool-use limitation prevents a meaningful transport test**, and report why. Keep model choice and effort actual, accepted and independently verifiable; no silent substitutions.

**Success is integration fidelity, not substantive intelligence.** The guest should be able to follow a short role task, read an authorized fixture, return a valid attributable structured wrapper, and allow the host to validate/continue. **Do not use review quality, sophistication of findings or discovery of a deliberately hidden defect as a PoC pass criterion.** Those are separate future Assurance Fidelity (#10) evaluations.

### 1. Verify supported invocation, authentication and cost boundaries

Before executing external model calls, inspect the applicable **current official documentation**, installed native CLI capabilities and the local provider-supported authentication/permission mechanisms. Establish an evidence-backed feasibility matrix for **Codex as host and guest** and **Claude Code as host and guest**, including:

- The permitted invocation surface: native subagent where appropriate, unmodified headless CLI, supported application/session protocol, or another officially supported mechanism. Prefer the least complex usable interface; compare alternatives only when the simple route fails or produces material limits.
- Authentication method and the product allowance or billing mechanism **actually used**. Distinguish locally signed-in CLI sessions from separately charged API/SDK calls. Treat provider policy for automated cross-agent calls as its own feasibility question; *an existing login or working CLI command is not blanket authorization*.
- Actual role model/effort selection and verifiable effective settings; never infer these from text in an agent's prompt or silently substitute a model/provider.
- Local working-directory access, filesystem and command permissions, hooks/plugins/MCP startup behavior, process termination, structured results and session resumption.
- Whether a **read-only** role can be constrained in practice without unconditional auto-approval or write-capable tools.

**Default financial/authority boundary:** Use supported existing native account access only where permitted and demonstrably charged as intended. **Do not invoke paid APIs, switch authentication to API keys, buy credits, upgrade plans, copy/intermediate authentication tokens, or turn on permissive modes** to make a test pass. An unresolved legal/permission/billing question blocks the relevant live invocation and is recorded as such; it does not block documenting other feasible approaches. A future paid-API alternative is a separate user decision, not the PoC default.

A particular caution applies to Claude Code: `claude -p` is documented, but Anthropic's guidance distinguishes ordinary subscription-authenticated use from products/SDK integrations that may require API-key authentication. The `--bare` flag deliberately bypasses subscription OAuth credentials. Do not treat `--bare` or SDK use as a subscription-backed shortcut; establish the applicability of the documented terms and actual authentication flow before running cross-agent tests.

### 2. Demonstrate genuine cross-provider, read-only role work

Use a **small disposable Git fixture**, not real Music Analyzer data or an active consumer feature. Supply a short proposal, specification and source/test files in a controlled repository. Keep the review task intentionally simple (for example, identify a named function and accurately report a distinctive fixture marker) so there is a verifiable witness of actual file access without requiring challenging reasoning or sophisticated defect discovery. The PoC's claim is **cross-provider invocation, tool access, authentic output and safe workflow continuation**, not that a particular model is an effective independent reviewer.

For each supported direction:

1. Start the ordinary Orchestrator in the **host environment** and assign a bounded independent **Architect or Reviewer** task to the *other provider*, with role-specific read-only instructions and a real permitted native mechanism.
2. Let the external role inspect the **actual fixture files and relevant spec**, rather than just summarize the Orchestrator's prior explanation. Verify actual access through a simple known file marker or similarly deterministic observation; do not test whether the agent discovers an unprompted scientific or integration defect.
3. Obtain a bounded **authentic return** compatible with the existing `spec_review_wrapper` or `review_wrapper` semantics (actual role identity, reviewed scope/reference, evidence, findings, checks and confidence limits). Validate the return; do not fabricate a native agent output or mark acceptance based on mere CLI exit code.
4. Show how the host Orchestrator can **consume that result and continue the normal workflow decision path**, with true producer identity, without switching its own platform. If recording in a workflow log is tested, use only a disposable fixture log and the existing authentic validation/recording machinery. The current released workflow's stage/approval semantics remain authoritative; PoC output confers no user approval.
5. Demonstrate that the external role made **no intentional edits, commits, pushes or task-log writes**, using both provider/tool permission evidence and before/after workspace checks. Do not rely exclusively on a prompt saying “read-only.”

A working CLI called directly by a person, without a host Orchestrator delegating and consuming its real result, is **feasibility evidence only**, not full proof of the desired behavior. If only one direction works, report that explicitly as a partial result with reasons and potential incremental-release implications.

### 3. Test bounded continuation, interruptions and honest recovery

At minimum, test one follow-up to an external Reviewer/Architect finding and a deliberate interruption or non-success outcome. Preserve the existing role and workflow history, and distinguish:

- Successful structured completion from an incomplete, malformed, rejected or permission-blocked return.
- Resuming an external **session** for a follow-up from resuming the **workflow** after session loss. A disappeared external session must not destroy authoritative fixture workflow state.
- Cancellation, timeout, missing executable, authentication failure and provider usage exhaustion (simulate safely where a real failure is expensive).
- What happens if the original external process might still be running: no automatic duplicate work or concurrent writer, and no pretend acceptance.
- Provider-specific errors and effective assignments recorded truthfully without introducing a speculative general provider ledger.

Use bounded outputs and references instead of sending entire external terminal transcripts into the host's context. Measure approximate invocation overhead, context transfer, actual usage information *when available and safe to inspect*, and useful investigation results. Do **not** equate shorter transcripts with automatically lower total token consumption.

### 4. Preserve existing workflow and assess the minimum production delta

Inspect the current `common.schema.json`, host-specific Orchestrator/role instructions, native output recorders and `workflow_protocol.py`/recovery boundaries. Prepare an **architecture comparison based on the PoC results**, not a preselected general-purpose adapter.

Evaluate specifically:

- Whether an optional **provider/host override per role** with same-host defaults could support future feature assignments without invalidating existing v2.1.3 logs, or whether breaking configuration/authority semantics require a later major release.
- Whether the same *verified* invocation mechanism can handle the other direction, or a small host-specific launcher is clearer and safer.
- How a genuine external role return and process/session identity can be mapped to existing invocation/return and resumption contracts without pretending the originating host performed the external review.
- How later **write-owning** Planner/Coder delegation would serialize artifact and Git checkpoint ownership, avoid simultaneous writers and preserve publication recovery. This is an **analysis output**, not authorization to implement writer-role support in this PoC.
- The independence of Provider, Capability (model/effort), Assurance and planned Autonomy (#7), and how the outcome could complement rather than replace Assurance Fidelity (#10), native user re-entry (#2) and Orchestrator helpers (#4).

**Preservation acceptance:** Do not modify released `main`, change `VERSION`, migrate old logs, run the Flow workflow against its own repository, modify deferred Copilot/Cursor integrations, weaken native read-only role boundaries, or change existing whole-workflow Codex/Claude continuation. Temporary PoC code/tests may exist **only in the PoC branch and disposable fixtures** and have no automatic production adoption.

### 5. Deliverables, acceptance evidence and decision point

Provide a compact, reproducible record of:

- Confirmed official provider invocation/terms and **permitted** authentication/charging behavior, with unsupported/unknown facts labeled rather than inferred.
- Actual host→guest invocation steps, fixture inputs, native structured return examples and the role/permission evidence for **both directions** or explicit partial/blocked findings.
- Validated fixture-level state/return/continuation evidence, real failures and recovery outcomes, and proof that read-only reviews didn't mutate controlled files.
- Observed limitations, successful/failed tool use and structured returns, actual model and effort assignments, approximate invocation and context/usage cost where measurable, and any differences among supported CLI/SDK/protocol alternatives. **Do not score reasoning quality or require detection of hidden defects.**
- A **minimal viable production recommendation** (or a justified no-go): selected provider pair/direction/role scope, necessary configuration/contract changes, compatibility concerns, and which follow-up work should remain for later releases.
- Clear **GO / PARTIAL / NO-GO** criteria grounded in results: GO for safe and reproducible authentic cross-provider read-only delegation with a supported account/permission model and host continuation; PARTIAL for useful but bounded directions/capabilities; NO-GO where terms, unwanted API billing, permission integrity or reliable state cannot be satisfied.

Review evidence should establish the PoC really exercised provider-native agents, not just validated synthetic JSON. Prefer a few concise end-to-end plumbing checks over a large new harness, hidden-defect benchmark or exhaustive test matrix. Report **what was actually verified**, not what the architecture seems capable of doing. At conclusion, discuss whether to promote, selectively reuse or discard PoC code. Do not automatically merge it into `main` or designate it the v2.2.0 release branch.

### 6. Non-goals and exclusions

This PoC does **not** aim to implement complete heterogeneous production orchestration; support every provider, role or platform; create a universal provider API; introduce a second task log or background supervisor; provide paid API routing; automatically switch providers on usage exhaustion; monitor account quotas; implement write-owning Planner/Coder deployment; mandate a second model for each review; redesign Autonomy, Assurance or approval gates; restart F02/expensive scientific experiments; or expand into speculative observability/provenance infrastructure.

Antigravity's documented headless/ACP modes and Grok Build's headless/ACP interface are **candidate future integrations**. A narrow *documentation-only feasibility check* is reasonable where it helps select the next provider, but neither requires installation, paid invocation or full adapter work for this initial Codex–Claude PoC. Applicable terms for inbound agent invocation and account entitlements must be established before any such live experiment.

## Questions

**No additional user decision is required to define this bounded PoC proposal.** Its working scope is **Codex ↔ Claude Code, read-only Architect/Reviewer, cheapest reliable supported models (prefer GPT-6 Luna and Claude Haiku at Medium effort initially), subscription-preserving where supported, with no paid-API fallback or writer-role implementation by default**. The proposal intentionally does **not** settle which invocation transport or production schema wins. Any live external invocation or provider installation still requires the applicable explicit authority.

The investigation must answer: (1) are both provider directions permitted and technically viable under the intended native authentication? (2) what enforceable permission mode works with independent source inspection? (3) how does host continuation and interrupted external-session recovery work without fabricated returns? (4) what smallest v2.2.0 release, if any, follows the evidence? (5) which remaining limitations matter to the user's practical goal rather than hypothetical future platforms?

**User authorization is still required before** installing/using additional providers, performing live external invocations, incurring fees, widening scope to paid API or writer roles, adopting a production design, or merging/releasing PoC code. If no viable subscription-backed and policy-compliant direction exists, report this as a blocker and ask whether to consider separately approved API billing rather than silently taking that path.

## References

- [Future Improvements Roadmap](future-improvements/roadmap.md) — improvement #11, interactions with #2/#4/#7/#9/#10, feasibility and release-scope questions.
- [Planning Continuity Handoff](handoffs/orchestrator-flow-planning.md) — released contracts, recovery semantics, previous discussions and bounded PoC rationale.
- [AGENTS.md](../AGENTS.md) — repository maintenance boundaries, current Codex/Claude integrations and validation.
- [README.md](../README.md) — released workflow, setup and user-facing behavior.
- [Proposal template](../templates/proposal-template.md) — established proposal organization and authoring conventions.
- [Codex workflow protocol](../.codex/skills/orchestrator-flow/references/workflow-protocol.md), [Codex Orchestrator contract](../.codex/skills/orchestrator-flow/references/orchestrator.md) and [shared role/configuration schema](../.codex/skills/orchestrator-flow/references/common.schema.json) — actual single-provider feature configuration, invocation and checkpoint contracts.
- [Claude workflow protocol](../.claude/skills/orchestrator-flow/references/workflow-protocol.md) and [Claude Orchestrator contract](../.claude/skills/orchestrator-flow/references/orchestrator.md) — current Claude-native dispatch/returns and continuation constraints.
- [Codex non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode), [developer commands](https://learn.chatgpt.com/docs/developer-commands) and [authentication](https://learn.chatgpt.com/docs/auth) — structured execution, session resumption and different account/API billing paths.
- [Claude Code programmatic execution](https://code.claude.com/docs/en/headless) and [legal/authentication guidance](https://code.claude.com/docs/en/legal-and-compliance) — headless role candidate and its subscription-versus-application authentication boundary.
- [Antigravity headless mode](https://antigravity.google/docs/cli/headless/) and [Grok Build headless/ACP](https://docs.x.ai/build/cli/headless-scripting) — optional later provider research, not selected live PoC requirements.

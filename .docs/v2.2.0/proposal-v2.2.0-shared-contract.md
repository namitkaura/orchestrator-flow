# Proposal: v2.2.0 — Establish the Shared Heterogeneous Delegation Contract

## Problem Statement

Orchestrator Flow v2.1.3 already has a **common workflow contract** across its native Codex and Claude Code integrations: role assignments, model/effort configuration, role-specific returns, accepted documents, user decisions, the authoritative task log, checkpoints, and recovery. The whole workflow can move between hosts while preserving that state. The missing capability is letting an Orchestrator **remain in its chosen host** while sending an individual assignment to the other provider.

The [completed bidirectional PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) established that both providers can invoke external agents, obtain structured results, continue sessions, and exercise basic lifecycle controls. It did **not** establish a production role configuration, result/approval contract, or reliable safe-stop semantics. In particular, a Codex turn can report `interrupted` while a child command continues, and a completed, schema-valid turn may still fail the actual task.

We intend to develop **two native implementations in sequence**: Codex-hosted delegation to Claude Code, then Claude Code-hosted delegation to Codex. Without a shared understanding first, their separate implementations could drift on configuration, user authority, accepted results, cancellation, or workflow-state ownership. Conversely, inventing a large new common architecture would duplicate mature v2 machinery and make the work harder than necessary.

**The objective of this proposal is to define and independently review only the common contract needed for both implementations.** A successful outcome may require **very few changes** to existing shared schemas or workflow semantics. The exercise must not presume that every concern warrants a new field, event, wrapper, ledger, or process.

## Proposed Solution

Have **Codex draft one concise, platform-neutral shared contract**, using the existing v2.1.3 implementation and the PoC as primary evidence. Have **Claude Code and ChatGPT independently review** that draft before Codex reconciles their findings and the user decides whether to approve it.

The deliverable is:

`.docs/v2.2.0/shared-heterogeneous-delegation-contract.md`

This is a **reviewed planning/design baseline**, not an immediately executable runtime contract or a substitute for the existing canonical schemas. Once approved, two later implementation proposals—one per host—will reference it and address their separate native transports, contracts, tests, and changes. The existing [combined v2.2.0 proposal](proposal-v2.2.0-heterogeneous-agent-delegation.md) remains **reference material** while those follow-up proposals are prepared; do not delete or silently treat its unresolved recommendations as approved decisions.

### 1. Audit the existing common contract before proposing additions

Codex should inspect the **actual** relevant files in both integrations, not merely the roadmap or a high-level description. Compare the common schema, role configuration/defaults, wrapper and return requirements, stage/task-log protocol, approvals, checkpoint ownership, recovery behavior, and the pertinent native Orchestrator/role contracts.

For each behavior that heterogeneous delegation needs, distinguish:

- **Already covered:** identify the existing authority and reuse it unchanged, including the reason it applies across providers.
- **Requires clarification or a small extension:** state the precise observable gap, the minimum proposed behavior, and compatibility implications.
- **Native-harness implementation detail:** leave it to the subsequent Codex or Claude Code implementation proposal, not the common contract.
- **Unresolved product or compatibility decision:** document the alternatives and why user judgment is needed; do not choose silently.

Ground any proposed difference in a real v2.1.3 contract limitation or observed PoC failure. Avoid writing a replacement workflow specification when existing wording already establishes the right behavior. Preserve shared-runtime byte parity where mandated by `tests/test_runtime_parity.py`; **no code/schema edits occur in this phase**.

### 2. Produce the minimal common behavioral contract

The resulting shared document should be concise and authoritative **only for genuinely new or clarified cross-harness behavior**, with direct references to existing canonical contracts for unchanged behavior. Address the following **as needed**, not as a mandatory list of new artifacts or schema fields:

- **Assignment and configuration:** which provider executes an individual role; how a guest's actual model/effort is requested and verified; what existing defaults and per-feature override authority mean; and how ordinary same-host workflows remain unchanged. **The user selects the top-level host/model/effort in that host's UI**—the agent cannot reconfigure its own host.
- **Role context and genuine returns:** reuse existing role instructions, approved artifacts, decisions, input paths, wrapper expectations and acceptance rules; distinguish returned agent text from verified completion of its task. Define only additional attribution needed to tell a real external result from a native one.
- **Authority, approval and writing:** the original Orchestrator and user gates remain authoritative; an external agent or helper receives no greater privileges; read-only roles stay read-only; write-owning roles cannot bypass coding approval or concurrent Git/checkpoint ownership.
- **Lifecycle and interruption:** common meanings of running, progress/question, completed, failed, stopped, resumable and **verified underlying child-command termination**. An interrupted turn alone is not proof of safe stop. If a host cannot support a capability, report a truthful limitation rather than synthesizing success.
- **Failure and recovery:** genuine provider unavailability, incompatible authentication/model, rejected permission, unfinished or false-success return, lost session, uncertain command activity, and preservation of the **existing authoritative task log**. Do not create a second state engine or silently fall back to separately billed APIs.
- **Compatibility and scope:** determine, using the actual v2 schemas and workflow semantics, whether additive optional configuration is adequate or a real breaking change exists; preserve active single-provider behavior and whole-workflow host transitions. Mark questions about which roles ship in v2.2.0 as **unresolved** until the user decides.

The shared contract should describe **what must be equivalent**, not force identical implementation techniques. Codex-hosted Claude streaming and Claude-hosted Codex App Server processing may differ substantially; their transport, subprocess, permissions API and cleanup mechanics belong in the two native implementation proposals. Similarly, PoC observations about experimental APIs are inputs to the contract's safety outcomes, **not a mandate to depend on those APIs**.

### 3. Independent cross-model review and reconciliation

Carry out the drafting and review in this sequence:

1. **Codex authors the initial shared contract** and a short accompanying explanation of the minimum changes it believes necessary. The user chooses the native Codex host/model/effort; Codex does not select its own host configuration.
2. **Claude Code and ChatGPT review independently**, each receiving the same draft and access to the relevant repository sources/PoC. Neither review should be seeded with the other's conclusions. Require actual code-versus-contract inspection and independent scrutiny of omissions, contradictions, failure cases, compatibility, approval authority and needless complexity—not approval based on the author's intent.
3. **Codex reconciles both reviews** against the source evidence, accepts supported corrections, rejects unsupported objections with reasons, and preserves genuine unresolved decisions. A strong review can conclude that an alleged new contract element is already adequately specified and should be removed.
4. **User approval gate:** present the reconciled shared document and material disagreements/choices to the user. The document is not considered approved until the user accepts it.

This sequence may use separate normal Codex, Claude Code and ChatGPT sessions; **do not invoke Orchestrator Flow against its own repository**. The user controls the top-level host selections. Keep reviews and reconciliation proportionate to a likely small common delta—do not create a formal independent approval bureaucracy or a new document for every comment.

### 4. Handoff to two later implementation proposals

**After the shared contract is reviewed and approved**, prepare:

- `proposal-v2.2.0-codex-delegation.md`: Codex Orchestrator invoking Claude Code guests, using the approved contract and the PoC's Codex → Claude results. Intended implementation environment: native Codex.
- `proposal-v2.2.0-claude-delegation.md`: Claude Code Orchestrator invoking Codex guests, using the same approved contract and the PoC's Claude → Codex / CLI retest results. Intended implementation environment: native Claude Code.

The user plans to use stronger host models for each implementation and chooses them in the respective application. Those choices do not establish runtime user defaults for delegated agents.

Each follow-up proposal will own **its native integration details and acceptance tests**. Shared schema/runtime adjustments, if any, must be made consistently in both v2 integrations and verified for parity. Neither proposal may quietly redefine the approved cross-harness contract; genuine gaps found later should be brought back for a focused correction, not patched over with divergent interpretations.

The later planning must resolve initial role coverage (read-only Architect/Reviewer versus also write-owning Planner/Coder), compatibility/version implications, and any justified reliance on experimental controls **before implementing affected behavior**. This shared-contract phase must not preempt those decisions.

### 5. Deliverable checks and boundaries

Before asking for approval, confirm that the shared contract:

- States the **smallest justified cross-harness differences** from v2.1.3, with exact source references for reused rules.
- Does not contradict native authority, established user gates, role returns, task-log/checkpoint ownership or common-runtime parity.
- Accounts for the PoC's important factual limitations, especially child commands surviving `turn/interrupt`, approval routing and incorrect claims of task completion.
- Can be implemented by **both** native hosts without assuming that one provider exposes another's API.
- Identifies unresolved compatibility and role-coverage questions without treating recommendations as authorization.
- Contains no personal account tiers, remaining allowance percentages, private usage data or credentials.

No runtime code, schema, workflow VERSION, consumer project or installation configuration is changed by this proposal. Do not build a transport adapter, launch production role assignments, create new roles/events as a precaution, perform unrelated roadmap work, or create the two implementation proposals before the common design is approved.

## Questions

No additional product decision is needed to **start the contract audit and draft**. The author must not turn open design choices into settled requirements. In particular:

1. **Release role coverage** is not yet approved: read-only Architect/Reviewer first versus all four principal roles in v2.2.0. Record what the common contract must support without silently committing implementation scope.
2. **Actual v2 compatibility** cannot be declared solely from intent. Inspect current schemas, defaults and active-workflow semantics; show the specific breaking or additive implications, if any, for the user's approval.
3. **Common guarantees versus provider limitations:** specify truthful minimum behavior (including safe cancellation and approvals), while leaving unsupported or experimental in-turn controls for later, evidence-based host-specific decisions.

The next approval is **for the reviewed shared contract**, not for production coding or for a particular sequence of released implementations.

## References

- [Current combined v2.2.0 delegation proposal](proposal-v2.2.0-heterogeneous-agent-delegation.md) — working cross-provider goals and unresolved role-coverage choices; **reference only until replaced by two implementation proposals**.
- [PoC findings and Codex CLI 0.172.0 retests](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — actual bidirectional results, approval observations, session behavior, interruptions and limitations.
- [PoC experimental proposal](poc-multi-provider-delegation/proposal-poc-multi-provider-delegation.md) — original plumbing-only objectives.
- [Future improvement #11](../future-improvements/roadmap.md#11-heterogeneous-multi-provider-role-delegation) and [planning continuity](../handoffs/orchestrator-flow-planning.md) — established aims, adjacent work and existing baseline.
- [Repository guidance](../../AGENTS.md) and [proposal template](../../templates/proposal-template.md) — repository boundaries, parity requirements and authoring rules.
- [Codex shared schema](../../.codex/skills/orchestrator-flow/references/common.schema.json), [Claude shared schema](../../.claude/skills/orchestrator-flow/references/common.schema.json), and [runtime parity tests](../../tests/test_runtime_parity.py) — actual shared-config source and equality requirements.
- [Codex Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [Claude Orchestrator](../../.claude/skills/orchestrator-flow/references/orchestrator.md) — native authority, role context, return and checkpoint contracts.

# Proposal: v2.2.0 — Claude Code-Hosted Delegation to Codex

## Problem Statement

The released Claude Code Orchestrator Flow integration already coordinates real `flow-*` agents, user decisions, role handoffs, the shared task log and feature checkpoints. It cannot yet keep the **Claude Code Orchestrator in charge while executing an individual role in Codex**. This forces the user to initiate a separate Codex session and manually reconcile role instructions and results.

The [bidirectional PoC](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) proved that a Claude Code host can call a genuine Codex guest through **App Server over stdio JSON-RPC**, receive structured results and progress, steer a turn, resume a thread, run separate guest sessions and make a nested **Claude host → Codex guest → Claude helper** call. It also exposed important gaps: Codex `turn/interrupt` can report interruption while a child command keeps running, guest `auto_review` can silently approve a tool call using the host's prompt as apparent authority, and not all safety warnings reached the PoC host. A successful round trip was not a full Orchestrator Flow role/checkpoint test.

This is a personal, local, same-checkout system. The job is to connect the proven transport to existing role/configuration and recovery machinery, while keeping user approvals and writer safety intact—not to create a second orchestration architecture.

## Proposed Solution

Enable a **Claude Code-hosted Orchestrator** to delegate an accepted Planner, Architect, Coder, Reviewer or existing lead-owned helper assignment to a **Codex guest**, while retaining the Claude host's control of user interaction, accepted feature configuration, task log, workflow stages and log checkpoints.

The [accepted shared heterogeneous delegation contract](shared-heterogeneous-delegation-contract.md) defines common behavior. This proposal defines the **Claude host → Codex guest** native path. The [companion Codex-hosted proposal](proposal-v2.2.0-codex-hosted-delegation.md) is now **implemented and independently accepted**, including its [native validation and Windows findings](codex-hosted-validation.md) and [final review disposition](review-codex-hosted-implementation-claude.md). Reuse that work rather than rebuilding its shared pieces. Both directions remain in **one coordinated v2.2.0 release**; neither is released on `main` yet.

Use the engineering direction settled in the first implementation. Retain native tools and user/project configuration, leave file and check discovery to the assigned agent, and use a small platform-neutral launcher without work deadlines. Keep one authentic validated handback and resolve ordinary diagnostics in the turn. Use the skill runtime interpreter for the platform. Preserve authoritative replay and the existing checkpoint validations.

### 1. Dispatch a real Codex role while preserving the Claude host

The user chooses the top-level Claude model/effort through Claude Code. Keep `capability.platform` as `claude-code`; an assignment's optional provider selects Codex, while omission preserves the existing Claude `Agent`/`flow-*` route. Resolve the accepted Codex model and reasoning effort with native controls, including existing limitations, prospective overrides and intermediate-Reviewer constraints.

Provide the Codex guest with the existing logical invocation identity, branch/baseline, relevant source and artifact versions, approved decisions, role-specific wrapper/schema and applicable assurance/project instructions. **The guest executes its own native Codex role contract** and examines the actual files required for that role. It is a real external delegate; neither the Claude Orchestrator nor a fabricated `flow-*` return may perform the role in its place. Preserve the Claude Orchestrator's metadata-only boundary and central user decision path.

All **four lead roles** are required for v2.2.0. Architect/Reviewer stay read-only. Planner drafts approved-scope specifications under existing document gates. Coder edits only under explicit coding authorization and owns scoped checkpoints. Follow-up reviews, repairs and phased assignments retain their normal identities, approval bases and evidence.

### 2. Integrate the native Codex App Server with bounded, authentic returns

**Reuse the now-working App Server transport** in [Codex's hosted implementation](../../.codex/skills/orchestrator-flow/scripts/codex_app_server.py) (link updated to the released transport location), rather than writing a second JSON-RPC client. As part of this implementation, move and rename its portable transport portion to `scripts/codex_app_server.py` under **both** `.codex/skills/orchestrator-flow/` and `.claude/skills/orchestrator-flow/`; each installed skill imports its **own** copy. Add `scripts/codex_app_server.py` to `SHARED_RUNTIME_FILES` in [the existing parity test](../../tests/test_runtime_parity.py), maintaining byte identity. Do not use cross-integration imports, root-level runtime dependencies, a third shared library, or another synchronization mechanism. Keep host-specific role, approval and session policy out of that shared transport module; move the existing helper-only automatic refusal policy into its caller, with a small callback or comparable minimal hook where needed.

Use the PoC-tested `codex app-server` stdio JSON-RPC route: initialize, inspect authorized account and offered models, start/resume threads, start turns with the required schema, and correlate events, replies and completions to **the specific thread, turn and workflow assignment**. Choose a working binary and actual requested model/effort; the PoC's usable PATH CLI is evidence, not a permanent version pin. Do not export copied credentials or silently choose a paid API, substitute model or different provider.

Share **transport mechanics**, not the short-lived helper's role policy. The accepted helper uses one ephemeral thread/turn, returns bounded command evidence and declines unexpected approval requests; full Planner/Architect/Coder/Reviewer assignments need their own authorized permission routing, coherent incremental handbacks and continuation across approvals/repairs. Do not impose the helper's default-deny handling on already-authorized lead work, or let an external tool approval silently create new user authority.

Pass the native Codex role context and schema-constrained output expectations. Capture the **actual Codex role wrapper**, not a host-authored reconstruction or an exit status. Record it through the existing Claude return writer and shared validator. Because a Codex guest has no Claude subagent transcript, the current `claude_log.py record-return --stdin` path is a plausible minimal recording entrypoint; preserve authentic result attribution and all normal workspace/role validation. Avoid routine on-disk duplicate wrappers, new per-provider histories and universal tool auditing.

Keep Planner incremental return/approval boundaries and Coder coordination reports distinct from completed cumulative results. A provider `completed` turn with no genuine applicable wrapper does not advance the workflow. Feed concise progress, warnings, approval requests, guest questions and final outcomes back to the main Claude Orchestrator, rather than raw transcripts. The PoC demonstrated passive progress and `turn/steer`, and used an **experimental** guest question tool. Keep same-turn intervention optional; a supported turn-boundary question/answer route is sufficient. Consequential user instructions continue through existing task-log events.

The host must remain reachable while Codex executes. Use a bounded native background-command completion notice or another small mechanism so completed turns wake the host without repeated blocking or excessive polling.

### 3. Enforce native permissions, helper providers and writer ownership

Set the Codex guest's effective sandbox, approval policy and **approval reviewer** deliberately. The PoC found `auto_review` approving a tool call without the host; its later `approvalsReviewer: "user"` retest routed a denial to the client, but did **not** test acceptance. Route real permission decisions and warnings to the Orchestrator and ultimately the user when authority is needed. Guest approvals, host prompts and inherited settings never create user authorization. Keep already-authorized routine work frictionless. Read-only roles must be restricted by actual tools/permissions, not merely told not to write. Treat a cosmetic model/effort echo or missing observability as a reportable limitation, not an unnecessary fatal gate; retain evidence and never accept an unapproved substantive model/effort substitution as satisfying the assignment.

Apply the same optional provider assignment to `helpers` and `exploration_helpers`. A Codex guest can use a permitted helper with the **helper assignment's resolved provider, model and effort**. Under a Claude host, an unspecified helper provider defaults to **Claude Code even if its lead is Codex**. The PoC proved this one nested route at fixture scale; validate it with the actual helper contract and scopes. Keep Orchestrator-coordinated helper work as an existing fallback, not a mandatory hop, and do not introduce per-lead helper profiles or roadmap #4's separate Orchestrator-owned helper category.

Guest Planner/Coder continue to publish artifacts through the ordinary scoped Git checkpoints. Before the Claude Orchestrator takes log/Git ownership, obtain a coherent yield and reconcile real delivery. Native Codex thread/process IDs are temporary execution handles, never the authoritative workflow log.

### 4. Stop the launched process and recover from recorded state

The PoC and retests found that a turn can report interrupted while a child still runs. End the launched CLI or App Server with ordinary process controls and wait for its exit before a conflicting writer starts. Compare the working tree with the last delivered checkpoint. A rare surviving descendant that writes later remains an accepted risk.

Use the existing recovery and Git evidence if work or delivery is uncertain. Captured output, validated output and a delivered checkpoint are three separate facts. Preserve the actual guest return on abnormal exit **or unconfirmed process termination** when available, while withholding conflicting writer dispatch until liveness is reconciled. This recovery issue was identified and corrected in the [Codex-hosted review](review-codex-hosted-implementation-claude.md); do not reintroduce it in the new host.

Keep an existing Codex thread for coherent follow-up turns when supported. If it disappears, reconstruct the assignment from the **task log, actual Git checkpoints, approvals and accepted scope**, not remembered conversation text. Reconcile uncertain writes/pushes before retries. Do not silently change the provider or spend additional account/API resources because a guest failed.

### 5. Preserve Claude-native behavior and test the integrated direction

Extend Claude's existing dispatch instructions and return handling so a Codex guest is selected only for an accepted Codex assignment. Preserve the native `Agent`, `flow-*`, `SendMessage`, permission mode, transcript-based recording and recovery behavior for native Claude assignments. Consume the **same shared provider-field schema, reducer, and compatible-major version-transition event** implemented once across both integrations by the coordinated workstreams: at startup/resume a newer compatible release updates the log's `workflow_version` with one audited event and normal checkpoint, while an older/incompatible reader refuses mutation. Update Claude's protocol wording for that behavior and for whole-workflow host continuation at coherent role boundaries. No extra version handshake or second log.

Use existing tests and targeted **real native checks in disposable consumer workspaces**, covering:

- Accepted Codex model/effort and matching native role return; ordinary Claude `flow-*` work remains unchanged.
- Actual external read-only Architect/Reviewer, Planner specification checkpoints and approvals, and authorized Coder edits, coherent yields, cumulative handoffs and artifact deliveries.
- A Codex lead invoking a **default-to-Claude helper** and explicitly selected helpers, within accepted helper/model/permission boundaries.
- Correct output attribution including false-success/missing returns, progress and turn continuation, queued versus optional steering, approval refusals, warning forwarding and genuine user escalation. Verify actual command outcomes independently of `turn/completed`, not merely successful JSON-RPC transport.
- Interrupted Codex command still running: wait for the launched process to end before conflicting writer work; honest recovery from uncertainty or lost session.
- Coordinated version advancement, shared runtime parity (including the newly duplicated `codex_app_server.py`), historical log replay and coherent-boundary host continuation without taking over an active agent on the other host.

**Include an actual Claude Orchestrator-driven disposable feature**, not only a harness supplying all dispatch decisions. Exercise real Codex lead roles, native tools and checkpoints under the existing user gates; separate transport-level completion from accepted role outcomes. For Windows, create test checkouts with ordinary inherited filesystem permissions: Python 3.13 private temporary directories produced false access-denied findings in the [accepted Codex-hosted validation](codex-hosted-validation.md). Do not import Codex Desktop's launch/escalation workaround into a normal Claude-hosted process unless the actual environment requires it; preserve the appropriate native sandbox and effective authorization. Test macOS when available without making lack of a second OS an automatic implementation blocker.

Do not run `/orchestrator-flow` in this maintenance repository or use consumer features as unapproved tests. Avoid a generalized provider bus, duplicate provider state/provenance, mandatory duplicate review, automatic account switching, new Orchestrator-owned helper configuration or platform-wide hardening for hypothetical deployments.

## Questions

The intended scope is settled by the shared contract: **all four primary roles and existing helper categories in this direction, within v2.2.0**. App Server protocol details, approved permission handling and best-effort process stop are implementation/design choices, not new product-scope decisions. Surface only a concrete safety, compatibility or authority blocker rather than mandating speculative infrastructure.

## References

- [Accepted shared contract](shared-heterogeneous-delegation-contract.md) — shared provider semantics, authority, version updates and best-effort stop.
- [Bidirectional PoC findings and Codex CLI retest](poc-multi-provider-delegation/poc-multi-provider-delegation-findings.md) — native App Server events, helper nesting, approvals and interrupt evidence.
- [Accepted Codex-hosted implementation's App Server transport (now relocated)](../../.codex/skills/orchestrator-flow/scripts/codex_app_server.py), [validation evidence](codex-hosted-validation.md), and [independent final review](review-codex-hosted-implementation-claude.md) — reuse and known Windows execution/fixture lessons.
- [Companion Codex-hosted proposal](proposal-v2.2.0-codex-hosted-delegation.md) — opposite direction and shared-runtime coordination.
- [Claude skill](../../.claude/skills/orchestrator-flow/SKILL.md), [Orchestrator](../../.claude/skills/orchestrator-flow/references/orchestrator.md) and [protocol](../../.claude/skills/orchestrator-flow/references/workflow-protocol.md) — host Agent/return/permission rules.
- [Claude return writer](../../.claude/skills/orchestrator-flow/scripts/claude_log.py) — normal transcript attribution and available `--stdin` route.
- [Codex role/skill contracts](../../.codex/skills/orchestrator-flow/SKILL.md), [Codex Orchestrator](../../.codex/skills/orchestrator-flow/references/orchestrator.md) and [shared schema](../../.codex/skills/orchestrator-flow/references/common.schema.json) — guest instructions and existing validation.
- [Runtime parity tests](../../tests/test_runtime_parity.py), [repository guidance](../../AGENTS.md) and [proposal template](../../templates/proposal-template.md) — co-release and maintenance constraints.

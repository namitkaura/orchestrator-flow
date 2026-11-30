# Codex-hosted delegation validation

## Nested Codex App Server transport

- The single Windows CLI 0.172.0 diagnostic accepted `codex exec -c features.unified_exec=false` and started a turn. The trace still reported unified exec and the same missing package-identity failure before PowerShell ran. The CLI did not expose the effective flag value.
- A native Claude Architect called both helper kinds through the MCP tool in a disposable repository. App Server echoed ChatGPT auth, GPT-6 Luna at medium effort, approval policy `never`, reviewer `user`, and the expected read-only explorer and workspace-write runner sandboxes. Both turns completed. The explorer's command and the runner's two commands all failed before launch with the same Windows package-identity diagnostic. Neither direct source access nor check execution was observed. The nested results retained the actual failed command events and their diagnostics.
- The native in-app Codex fallback read the separate fixture's source marker at line 1 and verified the passing and intentionally failing checks at actual process exit codes 0 and 7. Scripted protocol tests covered refusal and failed-turn handling.
- Claude received 1,062 UTF-8 bytes for the nested explorer and 1,706 for the nested runner. For comparison, a separately instrumented one-command App Server explorer consumed 38,145 raw bytes. The helper returns the bounded event summary rather than the stream.

The stdlib `app_server.py` client provides process lifetime, initialization, request/reply routing and notification delivery. The Claude-hosted implementation can reuse that client for its own role lifecycle and approval handling.

## Simplified launcher

- The launcher uses the native Claude CLI and `flow-*` agents. It retains a small handback channel and Codex helper relay. The production launcher fell from about 1,110 lines across four modules to about 380 across two modules.
- Windows automated validation passed all 201 tests. The original POSIX-only startup fixtures now exercise the platform-specific paths with portable subprocess stubs. The five shared runtime parity checks passed. The Git version test delivered a transition and an accepted provider override in one checkpoint and rejected inconsistent historical version metadata.
- Native Windows runs proved Coder discovery, native edits, actual helper checks and artifact delivery without a host file or command list. The read-only Reviewer executed the exact baseline diff. A native runner started by that Reviewer inherited the narrower shell permissions. The disposable harness then used the existing Orchestrator-coordinated native runner for a fresh check and reached Reviewer approval. An active-check stop test verified the launched Claude CLI ended.
- A separate native Codex agent drove a disposable multi-file inventory CLI feature through final acceptance with the real Claude roles and a local bare remote. It recorded the three initial document approvals, routed a missing CLI help witness through Planner repair and approval of tasks v2, and separately recorded coding authorization. Coder chose its own files and checks, completed nine tasks, used native runner agents, and delivered four artifact checkpoints. Reviewer inspected the actual diff and files, assessed the applicable check evidence, and accepted with one nit. The Codex driver independently reran the discovery wrapper (19 passed), probed default sorting, threshold edges and invalid input, and validated the final 21-event log. The local and bare-remote refs matched and the fixture tree was clean.
- The signed-in Codex CLI resolved GPT-6 Luna at requested medium effort. Its standalone native shell on this Windows host reported that the registered Core process had no package identity, including with the read-only profile. Direct Codex helper shell work remains unverified here. macOS was unavailable for native execution in this test environment.
- The version writer retains its existing readiness checks. Automatic approval review rejected removing the delivery and liveness preconditions. The event can share the next normal log checkpoint with an accepted provider override.

## Initial implementation evidence

The Windows integration was exercised with Claude Code 2.1.332 and Codex CLI 0.172.0. The disposable tests used Claude Haiku 5.5 and GPT-6 Luna, both requested at medium effort through the installed CLIs and their existing native sign-ins. Claude reported the effective model, and its stream did not report effective effort. The Codex helper supplied native command flags and a real thread result.

## Evidence

- A full disposable feature reached `code_approved` through three Planner draft approvals, Architect acceptance, explicit coding authorization, and independent Reviewer approval. The fixture verified the implemented behavior and delivered Git checkpoints.
- Planner published three actual drafts to a disposable feature branch and resumed the same Claude session at successive approval gates. A nested Codex explorer used the host-relative provider default and independently returned a source observation.
- Architect read current artifacts and returned an attributable review. Real adverse findings kept the coding gate closed in fixture iterations. An unapproved helper command was refused and surfaced to the host.
- From a fixed authorized fixture, Coder ran a failing Red and passing Green through the explicitly selected Claude runner, published its source, test and checkbox progress, and returned the validated cumulative wrapper. Reviewer inspected the actual implementation and independently reran the check. The fixture verified the changed behavior and real Git checkpoints.
- A separate live stop test interrupted a Coder whose nested Claude runner had an active check child. The supervisor reported zero active processes and the fixture verified the observed child PID had exited before inspecting Git ownership and delivery.
- The Windows automated run executed 203 tests and reported seven failures from the existing Claude startup fixtures that use POSIX shell executables and a POSIX virtualenv layout. The focused delegation and shared runtime parity suites passed. The version scenario advanced a delivered 2.1.3 log through its own 2.2.0 checkpoint in a disposable local Git fixture.

The initial guest launch used Windows process containment and predeclared check commands. Whole-host continuation was exercised in shared replay through an accepted complete capability override. Live takeover across hosts remains an integration check for the companion direction.

## Handoff to the Claude-hosted workstream

Use the same optional assignment `provider`, resolved `Replay.assignment` output, `workflow-version-advanced` event, and `advance-version` writer. The runtime files stay byte-identical under both skills. Old-reader refusal and preservation of the preceding history are already covered. The shared `record-handoff` writer accepts the actual lead wrapper or existing Coder coordination details. Claude's native writer retains its transcript and stdin entry points.

The reverse launch and native permission configuration belong to the Claude-hosted integration. Use the same user gates and checkpoint ownership, the native Codex tools, one attributable handback, and ordinary best-effort process stop. Preserve captured reports independently of process and Git delivery outcomes. Wait for the launched process to end before conflicting writer work. A surviving descendant remains an accepted residual risk.

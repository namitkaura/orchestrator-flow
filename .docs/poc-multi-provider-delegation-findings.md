# Multi-provider delegation PoC findings and handoff

## Test A · Codex → Claude Code · 2026-11-29

Independent top-level Codex host, Windows checkout of `namitkaura/orchestrator-flow` on `poc-multi-provider-delegation` at `d6d6e64`. The checkout was clean before testing. Claude Code `2.1.332` ran in that checkout. Its native sign-in reported `claude.ai`, first-party, Claude Pro. Guest inference used `claude-haiku-5-5` as confirmed by the initialization event, with `--effort medium` requested and accepted. The event did not echo effective effort. No fallback model was configured.

### Interface and account choice

- **Claude Code CLI.** The unmodified native binary supports `-p`, streamed JSON output, streamed input, JSON-schema results and `--resume`. Anthropic confirms that `claude -p` under native plan sign-in draws from the subscription limits. The client supplied no provider keys, external provider overrides or copied credentials. The restricted launch emitted `system/init` and timed out without a result after 55 seconds. A scoped host execution approval let the same bounded request complete under the existing login. Billing attribution follows the reported auth mode and Anthropic’s guidance. An account usage ledger was outside this check. [Programmatic execution](https://code.claude.com/docs/en/headless) · [Plan usage](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) · [Model and effort](https://code.claude.com/docs/en/model-config)
- **Claude Agent SDK.** Its public APIs expose streaming input, priority, interruption, session continuation and a callback for guest questions. The plan guidance also covers SDK use while signed in with a Claude plan. Anthropic requires API-key or supported cloud auth for third-party products absent approval for another route. The Python SDK was absent locally, so the experiment used the installed CLI and exercised two SDK subprocess controls directly. Those control frames are implementation-level evidence for this CLI version. Prefer the public SDK interface if later product work requires those controls and has a permitted account path. [SDK input](https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode) · [Question callback](https://code.claude.com/docs/en/agent-sdk/user-input) · [Auth terms](https://code.claude.com/docs/en/legal-and-compliance)
- **Codex reverse-direction candidates.** App Server over stdio JSON-RPC is the first choice for Test B. It exposes managed ChatGPT auth, thread IDs, event notifications, `turn/steer` and `turn/interrupt`. The Codex SDK offers typed streaming and resume, while `codex exec --json` is a simpler structured fallback for a bounded run. With no inference, App Server `account/read` reported `chatgpt`. The PATH CLI `0.144.1` did not list Luna and reported a model cache format error. The desktop-bundled `0.171.0-alpha.13.2` listed `gpt-6-luna` with `medium` both supported and default. Verify actual inference access in Test B. [App Server](https://learn.chatgpt.com/docs/app-server) · [Codex SDK](https://learn.chatgpt.com/docs/codex-sdk) · [Codex exec](https://learn.chatgpt.com/docs/non-interactive-mode)

### Observed capabilities

| Capability | Status | Evidence |
| --- | --- | --- |
| Structured round trip | Working | PID `33356` exited 0. `result/success` carried `structured_output={"marker":"lime-orbit-621"}` for session `aea6b5c8-f3b2-43c9-885b-32390364345b`. |
| Nonblocking host | Working | Codex launched a persistent client, read its output and sent a new control instruction in a separate tool call while session `ccad9732-7f4c-4fc7-9735-e643f710e5c4` was active. This exercised live host control through tools. No separate user chat message was needed. |
| Live progress | Working | In that session, `stream_event/message_start` arrived at client time 16.41 s and a `content_block_delta` at 16.61 s. The interrupted result arrived at 24.76 s. Only event metadata and short selected text reached the host. |
| Solicited progress during an active turn | Partially working | `priority:"next"` sent at 3.77 s during text generation. The first result completed at 30.32 s. A different input UUID received `STATUS-LIST: complete…` at 31.99 s. The status request queued until the next turn in this fixture. |
| Guest-initiated question | Working | With only `AskUserQuestion` exposed, session `5e0970ed-6362-49f2-9cd5-9c98f39105f7` asked “Which fruit do you want to choose?” via `can_use_tool`. The client answered `Pear` and the same turn completed with `FRUIT=pear`. A plain-text question followed by a new user turn also worked. |
| Revised instructions | Working via interrupt and redirect | A `priority:"now"` user frame during text generation caused `error_during_execution` for the original UUID. A new UUID returned `REDIRECT-OK` in session `6b3c8952-17d3-458e-9857-1238a01f1525`. The original completion marker was absent. Same-turn steering while a tool continues in the background was not tested. |
| Graceful turn interruption | Working | The `interrupt` frame received a matching control acknowledgment and the original turn returned `error_during_execution` with `is_error:true`. The same PID `32868` and session `10d783be-a9d1-41f7-925f-26f1d55dc8cd` accepted a new turn and returned `REDIRECT-OK`. A separate manual host call reproduced the interrupted result. Graceful cleanup of an active tool child was not tested. |
| Forceful process termination and child cleanup | Working | `taskkill /PID 34444 /T /F` reported six terminated processes. The disposable Bash-launched Python listener accepted a connection on loopback before termination and was unreachable immediately afterward, ahead of its 20-second self-exit. Claude PID `34444` exited 1 and emitted no result for session `96618e68-3605-47b8-b099-dceae311af5f`. An earlier standalone `sleep 25` was blocked by Claude Code before execution. |
| Follow-up after process exit | Working | Direct `--resume` on the original session ID, using a new PID `53152`, returned `lime-orbit-621` when asked for the earlier marker. The follow-up omitted its value and the returned session ID matched. |
| Independent Test B | Not tested | Reserved for the top-level Claude Code host. App Server probes stopped after account and model discovery. |
| Two-session overlap and isolation | Not tested | Reserved for the final phase after Test B. |
| Nested delegation | Not tested | Reserved for the final phase after Test B. |

The core result was 27 bytes of compact JSON from a 9,071-byte local stream. The parser forwarded selected metadata, bounded text and outcomes. For example, it processed 377 stream events during the update fixture without forwarding the underlying deltas. The core turn’s provider usage reported 77 output tokens, 6 uncached input tokens, 28,598 cache-creation input tokens and 19,693 cache-read input tokens. Those are guest usage counters. Host token consumption was not metered. Temporary clients and fixtures were disposable. Claude Code’s ordinary persisted sessions enabled the resume check.

### Minimal reproduction details

From the shared checkout in PowerShell, use the existing signed-in Claude Code executable. The CLI may be installed without a PATH entry.

```powershell
$claude = "$env:USERPROFILE\.local\bin\claude.exe"
$schema = '{"type":"object","properties":{"marker":{"type":"string"}},"required":["marker"],"additionalProperties":false}'
& $claude -p 'Return marker lime-orbit-621 and remember it for a later turn. Use no tools.' --safe-mode --strict-mcp-config --permission-mode dontAsk --model claude-haiku-5-5 --effort medium --max-turns 2 --output-format stream-json --verbose --json-schema $schema
```

Run the command through a small UTF-8 line parser and retain `system/init` and the validated `result`. For a live process add `--input-format stream-json --include-partial-messages`, keep stdin open, and send newline-delimited user frames. Add `--resume=<session-id>` for continuation after exit. Correlate the UUID with `result.user_message_uuids`.

```json
{"type":"user","uuid":"<uuid>","message":{"role":"user","content":"<prompt>"},"parent_tool_use_id":null,"priority":"next"}
{"type":"control_request","request_id":"<request-id>","request":{"subtype":"interrupt"}}
```

For immediate redirect the test used `priority:"now"`. For explicit interruption, wait for an active progress event before sending the request, then require the interrupted result in addition to the ACK. The question check used `--permission-mode default --tools AskUserQuestion --permission-prompt-tool stdio`, matched the specific two-choice fixture, and returned `control_response.response` with `subtype:"success"`, the matching `request_id` and `response:{"behavior":"allow","updatedInput":…}` containing the original input plus `answers:{"<question>":"Pear"}`. The client denied any other tool request. These two direct controls mirror the official SDK subprocess implementation. On Windows `taskkill /T /F` is a forceful process-tree stop, distinct from a turn interruption. [SDK message priorities](https://code.claude.com/docs/en/agent-sdk/typescript#sdkusermessage) · [SDK wire implementation](https://github.com/anthropics/claude-agent-sdk-python/blob/main/src/claude_agent_sdk/_internal/query.py)

## Independent Claude Code host setup

Open a fresh native Claude Code session in this checkout using the existing Claude sign-in. Select Sonnet and Medium for the top-level host if available. In PowerShell, the local CLI can be opened with `& "$env:USERPROFILE\.local\bin\claude.exe" --model sonnet --effort medium`. Paste the kickoff below. The documented `claude --desktop` command can also open a fresh native Desktop session for the current directory on Windows x64 with a Claude subscription. That launch path was not exercised. [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference)

The Claude host needs permission to run the local Codex binary with stdio pipes, the native ChatGPT login available to that process, and network access to its configured first-party service. Approve only the needed local process operation if prompted. Use a read-only Codex guest sandbox for the marker test. Identify the newer desktop binary with `Get-Command codex -All` and verify its version and account mode. If a sandbox prevents starting it or reaching the service, use the native approval flow or report the blocker. No account tokens need to be read or moved.

## Paste into the independent Claude Code host

```text
You are the independent top-level Claude Code host for Orchestrator Flow PoC Test B, Claude Code → Codex. Use the existing namitkaura/orchestrator-flow checkout on poc-multi-provider-delegation. Verify the branch and current changes, then read AGENTS.md, .docs/proposal-poc-multi-provider-delegation.md in full, and .docs/poc-multi-provider-delegation-findings.md. Do not invoke /orchestrator-flow, change branches, create a worktree, or modify released contracts, VERSION, consuming projects, or production code. Preserve the Test A evidence and my selected host model and effort.

Research and use a supported structured interface. Start with local Codex App Server over stdio. On Windows, Get-Command codex -All can find both binaries. Test A preflight found Luna and Medium on the desktop-bundled 0.171.0-alpha.13.2 and verified native ChatGPT auth with account/read. Verify your available version, managed ChatGPT account and model catalog without exposing credentials. Use gpt-6-luna with effort medium if available and keep the guest read-only for a harmless marker request. Start with initialize/initialized, then thread/start and turn/start with an outputSchema. Forward bounded typed results, useful event summaries and IDs from a small local parser. Consider the Codex SDK or codex exec --json if App Server is blocked. Use only existing plan access and authorized scoped permissions. Stop on a billing or credential blocker.

Execute the independent round trip and the proposal’s live-control and continuity phases. Verify nonblocking host execution, progress before completion, a solicited status and guest question if feasible, revised instructions via turn/steer or interrupt and redirect, interruption via turn/interrupt, forceful termination separately if supported, and a new turn in the same thread that recalls a marker omitted from the follow-up. Correlate notifications and results by thread and turn ID. Require a completed turn for success. Use harmless bounded fixtures and verify actual outcomes and cleanup.

After the independent Test B phases, exercise overlapping and separately identified guest sessions and one minimal Claude host → Codex guest → Claude helper chain where supported. Try stopping one of the overlapping guests while the other finishes. Verify nested return attribution separately. Reuse the supported interfaces and check account and permissions again at each boundary. Record a specific blocker if either experiment cannot run within scope. Do not substitute the nested chain for Test B.

Update the same findings document with each capability marked working, partially working, blocked or not tested. Preserve commands or protocol identifiers, bounded genuine results, effective model evidence, and the distinction between guest usage and host context transfer. Keep temporary fixtures disposable. Do not create a commit or push. Finish by reporting the results and remaining blockers.
```

After both directions are measured, the smallest production design step is to pass one existing Orchestrator Flow context package through the verified transports and compare its typed result and cancellation semantics. Keep that work separate from this PoC.

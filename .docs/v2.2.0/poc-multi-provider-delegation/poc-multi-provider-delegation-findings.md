# Multi-provider delegation PoC findings and handoff

**Location note:** The PoC proposal and this evidence are now retained together under `.docs/v2.2.0/poc-multi-provider-delegation/`. The original kickoff prompt below is preserved as historical evidence and contains its pre-move `.docs/` file paths; use the relocated paths for any future reproduction.

**Status:** Test A, Test B and the final concurrency and nesting phase have been run. Test B results follow Test A's record and handoff below.

## Test A · Codex → Claude Code · 2026-11-29

Independent top-level Codex host, Windows checkout of `namitkaura/orchestrator-flow` on `poc-multi-provider-delegation` at `d6d6e64`. The checkout was clean before testing. Claude Code `2.1.332` ran in that checkout. Its native sign-in reported `claude.ai`, first-party, signed-in Claude plan. Guest inference used `claude-haiku-5-5` as confirmed by the initialization event, with `--effort medium` requested and accepted. The event did not echo effective effort. No fallback model was configured.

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

---

# Test B · Claude Code → Codex · 2026-11-29

Everything above is Test A's record and handoff as Codex wrote it. The "Not tested" rows in its table show the state at handoff. The results below supersede those rows.

## Host, tooling and interface

- **Host.** A top-level Claude Code session in the Desktop app's Code tab, opened by the user in the same checkout on `poc-multi-provider-delegation` at `980c33b`, clean at the start. The session reports `claude-sonnet-5-5`. The user selects its model and effort. The host did not change either.
- **Codex binaries.** In this host, `Get-Command codex -All` returned only the PATH CLI, `0.144.1`. `Get-AppxPackage *Codex*` located the desktop-bundled `app\resources\codex.exe`, which reported `0.171.0-alpha.13.2`, the version Test A found. That binary ran all tests. Its `WindowsApps` path includes the app package version, so expect it to change when the app updates. Other copies exist on the machine at other versions. The PATH CLI's catalog problem was not retested.
- **Account.** App Server `account/read` returned type `chatgpt`. The host environment had no variable names containing `OPENAI` or `CODEX`. The host did not open credential or Codex config files. No API key was supplied and no billing ledger was checked.
- **Model and effort.** `model/list` offered `gpt-6-luna` with `medium` as a supported and default effort. Every `thread/start` and `thread/resume` response echoed `model=gpt-6-luna`, `reasoningEffort=medium`, provider `openai` and sandbox `{"type":"readOnly","networkAccess":false}`. The nested call's MCP request metadata also showed that model and effort for the running turn. `turn/start` requested `effort:"medium"`.
- **Interface.** `codex app-server` over stdio JSON-RPC, driven by a disposable Python bridge. It kept the raw stream in a local file and wrote clipped, typed events tagged with agent, thread ID and turn ID. The Codex SDK and `codex exec --json` were **not tested** because App Server covered the requirements.
- **Schema and docs.** `app-server generate-json-schema` includes `thread/start`, `thread/resume`, `turn/start`, `turn/steer`, `turn/interrupt`, `thread/turns/list` and `item/tool/call` without `--experimental`. The `dynamicTools` field and `thread/backgroundTerminals/{list,clean,terminate}` appeared only with `--experimental`. The bridge initialized with `capabilities.experimentalApi=true`. The [App Server docs](https://learn.chatgpt.com/docs/app-server) were checked through a fetch helper that read parts of the page verbatim and summarized the middle. In a part it read verbatim, they state: "App-server authentication has never been permitted for commercial or hosted services." They point to Sign in with ChatGPT for those uses. This PoC was local use of the user's own sign-in. Check the current terms on the page before any product integration.

## Capability results

Times are measured by the bridge.

| Capability | Status | Evidence |
| --- | --- | --- |
| Structured round trip | Working | Thread `01a22840-3187-7bb3-8641-f6729f38d15c`, turn `01a22840-3e17-7d50-9759-0e8fa82d1106`: `turn/completed` status `completed`, final text `{"marker":"cobalt-heron-847"}` under `outputSchema`. |
| Nonblocking host | Working | The bridge ran as a background process. The host sent controls and read events in separate short calls during active turns, and ran an unrelated `git status` while a guest command ran. The host collected results with bounded `read --wait` calls. Automatic notification to the host when a turn completes was not tested. No new user chat message was injected. |
| Live progress | Working | `turn/started`, `item/started` and `item/completed` (commentary, command, tool call) and first-delta events arrived before `turn/completed`. |
| Solicited progress, same turn | Working | Lifecycle thread `01a22840-6c64-79c0-90c0-b5dc358f4312`, turn `01a22840-6edb-7e80-b72a-20ad6e9272a0`. A `turn/steer` sent at 40.08 s asked for status. At 42.75 s the guest called `ask_host`: "No STEP numbers have finished yet; STEP-1 is still running." The STEP-1 command had not yet reported completion. The structured reply used the experimental tool. The guest also sent a commentary status 1.4 to 2.1 s after the steer. One sample. |
| Guest-initiated question | Working, experimental interface | In the same turn, the dynamic tool `ask_host` arrived as server request `item/tool/call`: "Which fruit should I use?" The host replied "Use mango." and the turn continued. The prompt told the guest to ask, so unprompted questions were not tested. Codex's native `requestUserInput` was not tested. |
| Revised instructions (`turn/steer`) | Working | Steer sent during STEP-2 of 6: run no further steps and reply `REDIRECT-OK fruit=<fruit>`. STEP-2 finished, no STEP-3 started, and the same turn completed with `REDIRECT-OK fruit=mango`. Steering did not cancel the running command. A later steer carrying the old `expectedTurnId` was rejected with error `-32600`. |
| Graceful turn interruption (`turn/interrupt`) | **Partially working** | Turn `01a22841-140e-74b1-a117-e75ce3f90a05`: acknowledgment and status `interrupted` within 0.8 s. **The guest's `Start-Sleep -Seconds 61` child kept running** (OS PID `54112`, still alive at age 18 s), and `thread/backgroundTerminals/list` showed it as `processId` `79484`. |
| Command cleanup after interrupt | Working, experimental interface | `thread/backgroundTerminals/terminate` returned `{"terminated":true}`. PID `54112` was gone well before its natural exit, and the command item completed as `failed`, exit `-1`. In the concurrency run, `.../clean` ended the interrupted thread's command the same way. |
| Interrupt, then redirect with a new turn | Working | The next turn on the same thread completed: "mango; the last sleep command did not finish normally—it was interrupted." |
| Forced process termination and child cleanup | Working, one sample | During a 62 s command, `taskkill /PID 49584 /F` without `/T` killed only App Server. Its recorded children and grandchildren, including the sleeping `pwsh` (PID `29840`), were gone at the 1.5 s check. The mechanism was not examined. No `turn/completed` was emitted for turn `01a22841-d2fb-7fe3-8d3f-6b808cae267c`. After restart, `thread/turns/list` showed it as `interrupted`. `/T` was avoided because an earlier parent-PID walk also listed an unrelated OneDrive process, possibly through PID reuse (not verified). Killing the bridge was not tested. |
| Same-thread recall | Working | The round-trip thread returned `cobalt-heron-847` in turn `01a22841-a84b-7fe2-9cd2-b58dbb0fc57d`. The follow-up prompt omitted the marker. |
| Resume after process exit | Working | A new App Server (PID `4644`) ran `thread/resume` on the lifecycle thread. Turn `01a22842-4a61-75c2-85bb-59bccc85cae6` returned `mango; SLEEP62-DONE`, and neither value was in the prompt. The second is the text the killed command *intended* to print, not evidence that it ran. `ask_host` still worked after resume although `thread/resume` did not resend `dynamicTools` (the reply `PONG-5521` came back verbatim). |
| Two overlapping sessions, isolation | Working | See below. |
| Stop one session while the other finishes | Working | See below. Cleanup used the experimental `clean` call. |
| Nested Claude Code → Codex → Claude Code | Working | See below. |
| Codex SDK, `codex exec --json` | Not tested | Not needed. |

## Final phase: concurrent sessions

Two threads ran on one App Server process. Separate server processes were not tested for overlap.

| Guest | Thread | Turn under test |
| --- | --- | --- |
| C1, `amber-ibis-112` | `01a22842-a714-7de3-be91-dd03033b5a6f` | `01a22842-a994-7153-b38b-d2db8f4a513d` |
| C2, `violet-otter-933` | `01a22842-a714-7de3-be91-dcd60fd9a30d` | `01a22842-e48d-7601-9ffb-62bb9f86a057` |

- **First C2 attempt failed as a task.** In turn `01a22842-a994-7153-b38b-d2e15e0a4012`, C2 ran no command, said the read-only sandbox and `never` approval policy prevented it, and returned `steps:0` with turn status **`completed`**. The same kind of command ran under the same settings in other threads, so the claim was wrong. A second turn with a corrected prompt succeeded while C1 was still running. A `completed` turn with schema-valid output does not show that the task was done.
- With both guests running commands, the host sent one `turn/steer` to C2 (set `note` to `ZETA-ONLY-C2`) and `turn/interrupt` to C1 in the same batch.
- C1 ended `interrupted`. Its STEP-3 command was still listed as a background terminal until `clean`.
- C2 continued through STEP-4 and completed with `{"marker":"violet-otter-933","steps":4,"note":"ZETA-ONLY-C2"}`.
- A C1 follow-up answered `amber-ibis-112; NONE`. In the observed events and results, each thread's identifiers carried only its own marker.

## Final phase: nested delegation

Chain: Claude Code host → Codex guest → Claude Code helper. This is separate from the independent Test B above.

- **Mechanism.** A disposable stdio MCP server was added through the new thread's `config` (`mcp_servers.poc_helper.*`). Its single tool takes no arguments, allows one call, removes `ANTHROPIC*` and `CLAUDE*` environment variables and requires `claude auth status` to report `claude.ai` and `firstParty`. It then runs Claude Code `2.1.332` in this checkout with `-p --safe-mode --strict-mcp-config --tools "" --permission-mode dontAsk --model claude-haiku-5-5 --effort medium --max-turns 2 --output-format stream-json --verbose --json-schema ...`. The helper reported `apiKeySource: none` and model `claude-haiku-5-5`. Effort was requested but not echoed.
- **Attribution.** Guest thread `01a22843-f7c4-7793-b9bf-d11447f9cfd9`, turn `01a22843-f993-7172-89eb-ff234152ba61`. The tool generated token `helper-8e06128f` at call time. Helper session `5a456c0f-c67f-47bb-bfa1-526d3ba10e85` returned it. The tool's own log, which the guest did not write, matched the `mcpToolCall` result and the guest's final JSON: `guest_marker=codex-guest-lynx-274` plus the helper token, session ID and model. The MCP server's parent PID was App Server `4644`. Its request metadata carried the guest's thread and turn IDs.
- **Permissions.** The thread used `approvalPolicy:"on-request"` with the read-only sandbox. The response echoed `approvalsReviewer:"auto_review"`. The bridge did not set that field, so it came from a Codex default or the user's configuration. Codex's automatic reviewer approved this one MCP call (risk `low`) in about 7 s. The host bridge received no approval request. The reviewer's rationale treated the host-written prompt as user authorization. A production caller should account for that and set the reviewer deliberately. The MCP server's child reached its service although the guest's command sandbox had no network access.
- **Limits.** One chain, one helper, no helper-side lifecycle controls. An MCP call under `never` approval, approval routed to the client, and a shell-launched helper were not tested.

## Other limitations and observations

- The guest inherited some user-level Codex setup: other MCP server processes started under App Server. Isolation from user configuration was not tested.
- The bridge forwarded only selected events. The automatic-review events and `guardianWarning` stayed in the raw file until the host searched it. A production client must forward approval and warning events. This bridge was set to decline `*requestApproval` requests; none arrived.
- Sandboxed read-only commands ran on Windows with the desktop-bundled binary. `thread/backgroundTerminals/list` returned `osPid: null`, so OS-level checks used process inspection.
- The status, steer, interrupt and termination results come from single harmless fixtures. They do not establish timing or reliability.

## Host context transfer and guest usage

| Run | Raw log | Events the bridge forwarded |
| --- | --- | --- |
| First App Server | 119,808 bytes, 292 lines | 21,444 bytes, 86 events |
| Second App Server | 147,562 bytes, 380 lines | 24,448 bytes, 91 events |

The core round-trip turn had 7,432 bytes in 20 raw messages that referenced it, about 1,280 characters of forwarded events, and a 29-byte final answer. The host usually filtered the forwarded events further. The raw logs include sent messages and the event files include bridge-added lines, so treat the comparison as approximate. Forwarded events still repeated long IDs and command strings, so there is room to shrink them. Host token use was not metered. Codex sends per-thread `thread/tokenUsage/updated` notifications, which measure guest usage separately from host context. Their values and account limits are left out of this document.

## Minimal reproduction

Start the desktop-bundled binary as `codex.exe app-server`, with UTF-8 newline-delimited JSON on stdin and stdout.

```json
{"id":1,"method":"initialize","params":{"clientInfo":{"name":"poc_bridge","version":"0.0.1"},"capabilities":{"experimentalApi":true}}}
{"method":"initialized"}
{"id":2,"method":"account/read","params":{"refreshToken":false}}
{"id":3,"method":"model/list","params":{"limit":50}}
{"id":4,"method":"thread/start","params":{"model":"gpt-6-luna","sandbox":"read-only","approvalPolicy":"never","cwd":"<checkout>","config":{"model_reasoning_effort":"medium"},"dynamicTools":[{"type":"function","name":"ask_host","description":"Send a short question or interim report to the orchestrating host and wait for its reply.","inputSchema":{"type":"object","properties":{"message":{"type":"string"}},"required":["message"],"additionalProperties":false}}]}}
{"id":5,"method":"turn/start","params":{"threadId":"<thread>","effort":"medium","input":[{"type":"text","text":"<prompt>"}],"outputSchema":{"type":"object","properties":{"marker":{"type":"string"}},"required":["marker"],"additionalProperties":false}}}
{"id":6,"method":"turn/steer","params":{"threadId":"<thread>","expectedTurnId":"<turn>","input":[{"type":"text","text":"<revision>"}]}}
{"id":7,"method":"turn/interrupt","params":{"threadId":"<thread>","turnId":"<turn>"}}
{"id":8,"method":"thread/backgroundTerminals/list","params":{"threadId":"<thread>"}}
{"id":9,"method":"thread/backgroundTerminals/terminate","params":{"threadId":"<thread>","processId":"<processId>"}}
{"id":10,"method":"thread/resume","params":{"threadId":"<thread>","excludeTurns":true}}
```

`ask_host` was set only on the lifecycle thread. Answer an `item/tool/call` server request using its `id`: `{"id":<id>,"result":{"success":true,"contentItems":[{"type":"inputText","text":"<reply>"}]}}`. Match results on `threadId` and `turnId`. Read the answer from the `item/completed` `agentMessage` whose `phase` is `final_answer`, and require `turn/completed` with status `completed` for that turn. The bridge, MCP server and logs were disposable session-scratchpad files and are not committed.

## Recommendation

Both directions now have a measured round trip with live control and continuation, at fixture scale. The smallest practical production step for Claude Code → Codex is a small local client over App Server stdio that:

1. Takes an explicit binary path, checks its version, `account/read` and `model/list`, and stops if any check fails. It never falls back to another model or account.
2. Sets model, effort, sandbox, approval policy and approval reviewer explicitly for each thread.
3. Sends one existing Orchestrator Flow context package in `turn/start` with an `outputSchema`, keeps the thread ID, and returns only the final result, coarse status, questions, approvals and warnings.
4. Accepts a result only from the matching turn with status `completed`, then **validates the content against the task**.
5. Stops a guest with `turn/interrupt`, then background-terminal cleanup, then verification. Killing App Server is the tested fallback. It would end every thread on that process, so consider one process per delegation. Overlapping server processes still need testing.
6. Runs the completion wait as a Claude Code background command so the host is notified. Test this first.

Start, steer, interrupt and resume are in the non-experimental schema. `dynamicTools` (used for `ask_host`) and background-terminal cleanup are experimental, so pin and re-verify the Codex version. Without `ask_host`, a likely alternative is to end a turn with a question and answer it in a new turn; that pattern was not tested here. Keep nested delegation out of the first integration. Before building either direction for product use, resolve the permitted-authentication terms noted here and in Test A.

## Retest on Codex CLI 0.172.0

Run later on 2026-11-29, in the same host session, after the user updated the CLI. It covers the failed and awkward cases and two untested gaps. It was not a rerun of all of Test B. The results above describe `0.171.0-alpha.13.2`. Where they differ, this section is newer.

- **Binary.** The PATH CLI now reports `0.172.0`. The desktop-bundled copy still reports `0.171.0-alpha.13.2`. All retests used the PATH CLI. `account/read` returned `chatgpt`, and `model/list` offered `gpt-6-luna` with `medium`, so the PATH binary now serves the model it did not list in Test A's preflight at `0.144.1`. A new thread echoed `gpt-6-luna`, `medium` and read-only without network. The round trip returned `{"marker":"saffron-wren-172"}` in turn `01a22875-cef1-7573-9fd5-0ffc435c6441`, status `completed`.
- **Schema.** The checked methods and `dynamicTools` have the same stable or experimental split. `turn/interrupt` still takes only `threadId` and `turnId`. A comparison of `thread/*` and `turn/*` client method names with the earlier experimental schema showed no difference.

| Case | 0.172.0 result | Evidence |
| --- | --- | --- |
| `turn/interrupt` stops the running command | **Still no**, in three trials | Each turn ended `interrupted` in about 1 s, while its command was still alive about 11 s later and still listed as a background terminal. In the first two trials, left alone, the command **ran to completion after the interrupt**, with item status `completed`, exit `0` and its output (`SLEEP71-DONE`, `SLEEP73-DONE`). |
| Workaround: thread config `features.unified_exec=false` | Did not help | Same behavior. The command still appeared as a background terminal. Whether the override took effect was not verified. |
| Workaround: thread config `features.interrupt_on_cancel=true` (listed as under development) | Did not help, one trial | Same behavior. Effect of the override was not verified. |
| Experimental `backgroundTerminals/terminate` | Still working | Third trial: `terminated:true`, process gone, command item `failed`, exit `-1`. `clean` was not retested. |
| Original prompt that led to the false "cannot run commands" result | Not reproduced in 3 of 3 | Three fresh concurrent threads each ran 4 of 4 commands, checked from command output and exit codes. No marker crossed threads. This is a small sample of model behavior and **does not show the update fixed it**. Content validation is still required. |
| Two separate App Server processes, one force-killed | Working, one trial | Both had commands running. `taskkill /F` without `/T` on the second server ended its command (gone at the 1.5 s check). The first server's guest ran 3 of 3 commands and completed `Y-COMPLETE`, turn `01a2287a-2779-7d90-b98c-61fb329e053e`. The killed turn emitted no completion. Resume after kill was not retested. |
| Automatic completion notice to the host | Working, one trial | A Claude Code background command waited for that turn's `turn/completed`. The host ended its response, and the command's exit notification woke it. The result then came from the command's output. This relies on a small waiter process, not a push from Codex. |
| Tool approval routed to the client | Working (decline only) | With `approvalsReviewer:"user"`, echoed by `thread/start`, the MCP call arrived as `mcpServer/elicitation/request` with `codex_approval_kind: mcp_tool_call`. The host replied `{"action":"decline"}`. The tool call failed, the helper log gained no lines, and the guest answered `HELPER-NOT-RUN`. Accepting was not tested. The offered `persist` options (`session`, `always`) were not used. |

Not retested: steer, `ask_host`, same-thread recall, resume, nested success and isolation from user-level Codex configuration.

**Updated recommendation.** The PATH CLI is now a usable pinned binary, with a path that does not include a desktop package version. Keep the version check. One App Server per delegation and a background waiter for completion now each have one successful trial. Set `approvalsReviewer` explicitly; `user` routes MCP tool approval to the client, which then needs a rule for answering it. For stopping a guest, **do not treat `interrupted` as stopped**. Either use the experimental cleanup and verify it, or end that delegation's App Server process. Process termination was tested with a forced kill of App Server only, so confirm the child processes are gone each time.

"""Native CLI boundaries for a Claude lead and its bounded helper calls."""
from __future__ import annotations

import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
from threading import Thread
import time
from uuid import uuid4

from guest_workspace import ValidationError, clipped, require

HERE = Path(__file__).resolve().parent
CLAUDE_EFFORTS = {"low", "medium", "high", "xhigh", "max", "platform_default", "not_supported"}
CODEX_EFFORTS = {"none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra", "platform_default", "not_supported"}
HELPER_SCHEMA = {"type": "object", "properties": {"report": {"type": "string"}},
                 "required": ["report"], "additionalProperties": False}


def json_text(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def authentic_environment(provider):
    env = os.environ.copy()
    overrides = {
        "claude-code": {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                        "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                        "CLAUDE_CODE_USE_FOUNDRY", "CLAUDE_CODE_API_KEY_HELPER_TTL_MS",
                        "CLAUDE_CODE_SKIP_OAUTH_LOGIN", "CLAUDE_CODE_USE_CCR_PROXY",
                        "CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_SUBPROCESS", "CLAUDE_CODE_EFFORT_LEVEL",
                        "CLAUDE_CODE_SUBAGENT_MODEL_FORCE", "ANTHROPIC_MODEL", "CLAUDE_EFFORT"},
        "codex": {"OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_API_KEY", "CODEX_OPENAI_BASE_URL",
                  "CODEX_ACCESS_TOKEN"},
    }[provider]
    found = sorted(name for name, value in env.items() if value and name.upper() in overrides)
    require(not found, f"{provider} has environment overrides ({', '.join(found)}); confirm the accepted sign-in route")
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    return env


def verify_sign_in(provider, binary, cwd, env):
    args = ["auth", "status", "--json"] if provider == "claude-code" else ["login", "status"]
    status = subprocess.run([binary, *args], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            encoding="utf-8", errors="replace", timeout=20, check=False,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    require(status.returncode == 0, f"{provider} native sign-in is unavailable")
    if provider == "claude-code":
        account = json.loads(status.stdout)
        require(account.get("loggedIn") is True and account.get("authMethod") == "claude.ai"
                and account.get("apiProvider") == "firstParty" and account.get("storedClaudeAiLogin") is True,
                "Claude CLI must use the existing first-party Claude plan sign-in")
    else:
        require("Logged in using ChatGPT" in (status.stdout + status.stderr).splitlines(),
                "Codex CLI must use the existing ChatGPT sign-in")


def settings_for(provider, assignment):
    model = assignment["model"]
    effort = assignment["reasoning_effort"]
    efforts = CLAUDE_EFFORTS if provider == "claude-code" else CODEX_EFFORTS
    require(effort in efforts and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model),
            f"Unsupported {provider} model/effort spelling; obtain direction")
    return model, effort


def mcp_command(manifest_path, kind):
    return [sys.executable, "-EPB", str(HERE / "guest.py"), "_tools", str(manifest_path), kind]


def claude_command(manifest, manifest_path, kind, assignment, session, tools, resume=False):
    model, effort = settings_for("claude-code", assignment)
    exe, *args = mcp_command(manifest_path, kind)
    names = ["mcp__flow__" + name for name in tools]
    command = [manifest["claude_bin"], "-p", "--restricted", "--strict-mcp-config", "--tools", "",
               "--disable-slash-commands", "--permission-mode", "dontAsk", "--permission-prompts", "none",
               "--settings", json_text({"disableAllHooks": True, "disableClaudeAiConnectors": True}),
               "--mcp-config", json_text({"mcpServers": {"flow": {"command": exe, "args": args}}}),
               "--allowedTools", ",".join(names), "--input-format", "stream-json", "--output-format", "stream-json",
               "--verbose", "--system-prompt-snapshot", "off",
               "--resume" if resume else "--session-id", session]
    if kind != "lead":
        command.extend(("--json-schema", json_text(HELPER_SCHEMA)))
    if model != "platform_default":
        command.extend(("--model", model))
    if effort not in {"platform_default", "not_supported"}:
        command.extend(("--effort", effort))
    return command, set(names)


def claude_model_matches(requested, observed):
    return (isinstance(observed, str) and observed and
            (requested == observed or requested == "platform_default"
             or requested in {"haiku", "sonnet", "opus", "fable"} and observed.startswith(f"claude-{requested}-")))


def pipe_events(process):
    events = Queue(maxsize=512)

    def drain(name, stream):
        try:
            for line in iter(stream.readline, b""):
                events.put((name, line))
        finally:
            events.put((name, None))

    for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
        Thread(target=drain, args=(name, stream), daemon=True).start()
    return events


def claude_turn(process, prompt, session, assignment, tools, ready_path, stopped, report, timeout, expect_handback=False):
    turn = str(uuid4())
    events = pipe_events(process)
    request = {"type": "user", "uuid": turn, "message": {"role": "user", "content": prompt},
               "parent_tool_use_id": None}
    # Use buffered writes for arbitrarily sized context over Windows pipes.
    process.stdin.write((json_text(request) + "\n").encode("utf-8"))
    process.stdin.close()
    init, result, handback = None, None, None
    pending_tools = {}
    pending_streams = 2
    deadline = time.monotonic() + timeout
    while pending_streams:
        if stopped():
            raise InterruptedError("Guest stop requested")
        if time.monotonic() >= deadline:
            raise TimeoutError("Guest turn timed out")
        try:
            stream, line = events.get(timeout=0.2)
        except Empty:
            continue
        if line is None:
            pending_streams -= 1
            continue
        if stream == "stderr":
            report("diagnostic", message=clipped(line.decode("utf-8", errors="replace").strip(), 600))
            continue
        event = json.loads(line)
        if event["type"] == "system" and event.get("subtype") == "init":
            require(init is None and event["session_id"] == session, "Unexpected Claude session initialization")
            require(event.get("apiKeySource") == "none" and event.get("permissionMode") == "dontAsk",
                    "Claude startup shows an unexpected authentication or permission mode")
            model = event.get("model")
            require(claude_model_matches(assignment["model"], model),
                    f"Claude initialized with {model!r}, expected {assignment['model']!r}")
            if event.get("effort") and assignment["reasoning_effort"] not in {"platform_default", "not_supported"}:
                require(event["effort"] == assignment["reasoning_effort"], "Claude reported an unexpected effective effort")
            advertised = set(event.get("tools", []))
            require(tools <= advertised and advertised <= tools | {"StructuredOutput"},
                    f"Claude advertised unexpected or missing tools, MCP status {event.get('mcp_servers')}: "
                    f"{sorted((advertised ^ tools) - {'StructuredOutput'})}")
            init = {"model": model, "requested_effort": assignment["reasoning_effort"], "effective_effort": event.get("effort")}
            ready_path.touch(exist_ok=False)
            report("started", turn=turn, **init)
        elif event["type"] == "assistant" and event.get("session_id") == session:
            message = event.get("message") or {}
            model = message.get("model")
            if model and model != "<synthetic>":
                require(claude_model_matches(assignment["model"], model), f"Claude assistant event used unexpected model {model!r}")
            for block in message.get("content", []):
                if block.get("type") != "tool_use":
                    continue
                name = block.get("name", "")
                if name in {"mcp__flow__question", "mcp__flow__progress"}:
                    report(name.removeprefix("mcp__flow__"), message=clipped(str(block.get("input", {}).get("message", "")), 800))
                elif name in tools:
                    pending_tools[block["id"]] = (name.removeprefix("mcp__flow__"), block.get("input", {}))
                    report("tool", name=name.removeprefix("mcp__flow__"))
        elif event["type"] == "user" and event.get("session_id") == session:
            message = event.get("message") or {}
            content = message.get("content")
            for block in content if isinstance(content, list) else []:
                call = pending_tools.pop(block.get("tool_use_id"), None)
                if not call:
                    continue
                name, inputs = call
                items = block.get("content", [])
                detail = items if isinstance(items, str) else next(
                    (item.get("text", "") for item in items if item.get("type") == "text"), "")
                if block.get("is_error"):
                    diagnostic = detail.partition("\nYou sent (")[0]
                    report("tool_blocked", tool=name, message=clipped(diagnostic, 650))
                elif name in {"handback", "coordinate"}:
                    require(handback is None and json.loads(detail).get("valid") is True,
                            "Expected one validated native handback")
                    handback = inputs["wrapper"]
                elif name == "helper":
                    evidence = json.loads(detail)
                    report("helper_completed", **{key: evidence[key] for key in
                           ("provider", "session", "model", "requested_model", "requested_effort", "effective_effort", "checks")
                           if key in evidence})
        elif event["type"] == "system" and event.get("subtype") in {"warning", "error", "api_retry"}:
            report("warning", message=clipped(str(event.get("message") or event.get("subtype")), 600))
        elif event["type"] == "result":
            require(result is None and event.get("session_id") == session and event.get("user_message_uuids") == [turn],
                    "Claude result does not identify this exact session and user turn")
            result = event
    require(init is not None and result is not None, "Claude exited without an attributable result")
    for denied in result.get("permission_denials", []):
        report("permission_denied", tool=clipped(str(denied.get("tool_name", "unknown")), 100))
    if process.wait(timeout=5) != 0 or result["subtype"] != "success" or result.get("is_error"):
        reason = result.get("errors") or result.get("result") or result["subtype"]
        raise ValidationError(f"Claude turn failed: {clipped(str(reason), 600)}")
    value = handback if expect_handback else result.get("structured_output")
    require(isinstance(value, dict), "Claude finished without a structured role return")
    return value, turn, init


def codex_helper(manifest, manifest_path, kind, assignment, prompt, cwd, env):
    model, effort = settings_for("codex", assignment)
    verify_sign_in("codex", manifest["codex_bin"], cwd, env)
    exe, *args = mcp_command(manifest_path, kind)
    argv = [manifest["codex_bin"], "-a", "never", "-s", "read-only", "--disable", "shell_tool",
            "--disable", "unified_exec", "--disable", "hooks", "-c", 'approvals_reviewer="user"',
            "-c", 'model_provider="openai"', "-c", "mcp_servers.flow.command=" + json_text(exe),
            "-c", "mcp_servers.flow.args=" + json_text(args), "exec", "--json", "--ephemeral",
            "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "-"]
    if model != "platform_default":
        argv[1:1] = ["-m", model]
    if effort not in {"platform_default", "not_supported"}:
        argv[1:1] = ["-c", "model_reasoning_effort=" + json_text(effort)]
    process = subprocess.run(argv, input=prompt, encoding="utf-8", cwd=cwd, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=230, check=False,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    events = [json.loads(line) for line in process.stdout.splitlines() if line.strip()]
    failures = [e for e in events if e["type"] in {"error", "turn.failed"}]
    threads = [e["thread_id"] for e in events if e["type"] == "thread.started"]
    turns = [e["type"] for e in events if e["type"] in {"turn.started", "turn.completed"}]
    messages = [e["item"]["text"] for e in events if e["type"] == "item.completed" and e["item"]["type"] == "agent_message"]
    require(process.returncode == 0 and not failures and len(threads) == 1 and
            turns == ["turn.started", "turn.completed"] and messages,
            "Codex helper did not complete: " + clipped(str(failures or process.stderr), 700))
    require(not any((e.get("item") or {}).get("type") == "command_execution" for e in events),
            "Codex helper exposed an unexpected command tool")
    return {"provider": "codex", "session": threads[0], "requested_model": model, "requested_effort": effort,
            "report": clipped(messages[-1], 6000)}

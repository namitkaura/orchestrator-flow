"""Native CLI settings and process control for Codex-hosted delegation."""
from __future__ import annotations

import json
import os
from itertools import chain
from pathlib import Path
import shutil
import subprocess
import time

from codex_app_server import AppServer, stop


class Refusals:
    """Decline every server request the short-lived helper did not expect, keeping a bounded record."""

    def __init__(self):
        self.methods = []
        self.count = 0

    def __call__(self, server, message):
        method = message["method"]
        self.count += 1
        if len(self.methods) < 6:
            self.methods.append(method[:120])
        if method == "mcpServer/elicitation/request":
            server.send(id=message["id"], result={"action": "decline"})
        elif method == "item/permissions/requestApproval":
            server.send(id=message["id"], result={"permissions": {}, "scope": "turn"})
        elif method in {"item/commandExecution/requestApproval", "item/fileChange/requestApproval"}:
            server.send(id=message["id"], result={"decision": "decline"})
        else:
            server.send(id=message["id"], error={"code": -32601, "message": "Unexpected request refused by helper client."})


def emit(**event):
    print(json.dumps(event, ensure_ascii=True), flush=True)


def native_cli(provider, explicit):
    binary = explicit or shutil.which(provider)
    if not binary:
        raise ValueError(f"{provider} CLI is unavailable on PATH.")
    if provider == "claude":
        conflicting = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL",
                       "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                       "CLAUDE_CODE_USE_FOUNDRY", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE",
                       "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_EFFORT", "CLAUDECODE"}
    else:
        conflicting = {"OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_API_KEY", "CODEX_OPENAI_BASE_URL", "CODEX_ACCESS_TOKEN"}
    env = {key: value for key, value in os.environ.items() if key.upper() not in conflicting}
    return binary, env


def signed_in(provider, explicit, cwd):
    binary, env = native_cli(provider, explicit)
    argv = ["auth", "status", "--json"] if provider == "claude" else ["login", "status"]
    try:
        result = subprocess.run([binary, *argv], cwd=cwd, env=env, capture_output=True,
                                encoding="utf-8", errors="replace", timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{provider} did not complete its sign-in status probe.") from exc
    if provider == "claude":
        status = json.loads(result.stdout or "{}")
        accepted = status.get("loggedIn") and status.get("authMethod") == "claude.ai"
    else:
        accepted = "chatgpt" in (result.stdout + result.stderr).lower()
    if result.returncode or not accepted:
        raise ValueError(f"{provider} does not report the accepted first-party sign-in.")
    return binary, env


def claude_command(binary, role, settings, session, resume, routes, mcp):
    writable = role in {"planner", "coder"}
    # Native read-only roles use Bash for inspection and approved checks under
    # their existing role contracts. Their file-edit tools remain denied.
    # Claude Code on Windows can run shell commands through its PowerShell tool as well as Bash.
    allowed = ["Read", "Glob", "Grep", "Bash", "PowerShell", "WebFetch", "WebSearch"]
    denied = ["EnterWorktree", "ExitWorktree", "ExitPlanMode"]
    (allowed if writable else denied).extend(("Edit", "Write", "NotebookEdit"))
    allowed.extend(f"Agent(flow-{kind})" for kind, route in routes.items() if route["platform"] == "claude-code")
    if mcp:
        allowed.append("mcp__orchestrator_flow__handback")
        if any(route["platform"] == "codex" for route in routes.values()):
            allowed.append("mcp__orchestrator_flow__helper")
    argv = [binary, "-p", "--agent", f"flow-{role}", "--permission-mode", "dontAsk", "--permission-prompts", "none",
            "--output-format", "stream-json", "--verbose", "--allowedTools", ",".join(allowed),
            "--disallowedTools", ",".join(denied), "--resume" if resume else "--session-id", session]
    if mcp:
        argv += ["--mcp-config", json.dumps(mcp)]
    if settings["model"] != "platform_default":
        argv += ["--model", settings["model"]]
    if settings["reasoning_effort"] not in {"platform_default", "not_supported"}:
        argv += ["--effort", settings["reasoning_effort"]]
    return argv


def models_differ(requested, observed):
    expected = requested.split("[", 1)[0].lower()
    return expected != "platform_default" and any(
        model.split("[", 1)[0].lower() != expected
        and not (expected in {"haiku", "sonnet", "opus", "fable"} and model.lower().startswith(f"claude-{expected}-"))
        for model in observed
    )


def native_turn(argv, env, cwd, prompt, scratch, stop_file, before_stop=None):
    observed = {"models": []}
    input_path, output_path = scratch / "prompt", scratch / "stream"
    input_path.write_text(prompt, encoding="utf-8")
    stopped = False
    with input_path.open("rb") as source, output_path.open("wb") as out, output_path.open("rb") as stream:
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=source, stdout=out)
        try:
            while True:
                if stop_file and stop_file.exists():
                    stopped = True
                    break
                offset = stream.tell()
                line = stream.readline()
                ended = process.poll() is not None
                if line and (line.endswith(b"\n") or ended):
                    observe(line, observed)
                elif ended:
                    break
                else:
                    stream.seek(offset)
                    time.sleep(0.1)
        except KeyboardInterrupt:
            stopped = True
        finally:
            try:
                if before_stop:
                    before_stop()
            finally:
                stop(process)
    return process.returncode, stopped, observed


def observe(line, observed):
    try:
        event = json.loads(line)
    except ValueError:
        return
    if not isinstance(event, dict):
        return
    kind = event.get("type")
    if kind == "system" and event.get("subtype") == "init":
        observed["session"] = event.get("session_id")
        emit(event="started", session=observed["session"], model=event.get("model"),
             api_key_source=event.get("apiKeySource"), mode=event.get("permissionMode"))
    elif kind == "assistant" and not event.get("parent_tool_use_id"):
        message = event.get("message")
        if not isinstance(message, dict):
            return
        model = message.get("model")
        if isinstance(model, str) and model and not model.startswith("<") and model not in observed["models"]:
            observed["models"].append(model)
        content = message.get("content")
        for item in content if isinstance(content, list) else []:
            if isinstance(item, dict) and item.get("type") == "tool_use":
                inputs = item.get("input")
                emit(event="tool", name=item.get("name"),
                     agent=inputs.get("subagent_type") if isinstance(inputs, dict) else None)
    elif kind == "result":
        observed.update(result=event.get("result"), error=event.get("result") if event.get("is_error") else None)
        denials = event.get("permission_denials")
        for denied in denials if isinstance(denials, list) else []:
            if isinstance(denied, dict):
                emit(event="permission_denied", tool=denied.get("tool_name"))
    elif kind == "warning" or kind == "system" and event.get("subtype") in {"warning", "api_retry"}:
        emit(event="warning", message=event.get("message") or event.get("subtype"))


def helper_thread(server, kind, settings, workspace):
    account = server.request("account/read", {"refreshToken": False}).get("account") or {}
    if account.get("type") != "chatgpt":
        raise ValueError("Codex App Server does not report the accepted ChatGPT sign-in.")
    explorer = kind == "explorer"
    model = settings["model"]
    effort = settings["reasoning_effort"]
    params = {"cwd": str(workspace), "ephemeral": True, "modelProvider": "openai",
              "sandbox": "read-only" if explorer else "workspace-write", "approvalPolicy": "never",
              "approvalsReviewer": "user",
              "config": {"sandbox_workspace_write": {"network_access": False, "writable_roots": []}}}
    if model != "platform_default":
        params["model"] = model
    if effort not in {"platform_default", "not_supported"}:
        params["config"]["model_reasoning_effort"] = effort
    thread = server.request("thread/start", params)
    sandbox = thread["sandbox"]
    if (thread["approvalPolicy"] != "never" or thread["approvalsReviewer"] != "user"
            or sandbox["type"] != ("readOnly" if explorer else "workspaceWrite")
            or sandbox.get("networkAccess") or sandbox.get("writableRoots")):
        raise ValueError("Codex App Server did not apply the requested helper sandbox and approval settings.")
    if Path(thread["cwd"]).resolve() != workspace.resolve() or thread["modelProvider"] != "openai":
        raise ValueError("Codex App Server did not select the intended checkout and first-party provider.")
    return thread


def same_setting(requested, reported):
    return isinstance(reported, str) and requested.strip().casefold() == reported.strip().casefold()


def helper_settings(settings, thread):
    mismatch = False
    notices = []
    for name, requested, reported in (("model", settings["model"], thread["model"]),
                                      ("effort", settings["reasoning_effort"], thread.get("reasoningEffort"))):
        if requested in {"platform_default", "not_supported"} or requested == reported:
            continue
        if same_setting(requested, reported):
            notices.append(f"Codex reported {name} {reported!r} for {requested!r} (case or spacing difference).")
        elif name == "effort" and reported is None:
            notices.append(f"Codex did not report effective effort for the requested {requested!r}.")
        else:
            mismatch = True
            notices.append(f"Codex reported {name} {reported!r} instead of the accepted {requested!r}.")
    return mismatch, notices


def clip(text, limit):
    return text[:limit] + "…" if len(text) > limit else text


def helper_turn(server, thread, prompt):
    thread_id = thread["thread"]["id"]
    commands, notices = [], []
    command_count = 0
    answer = ""
    final_answer = False
    rerouted_model = None
    status = "unconfirmed"
    early = []
    relevant = {"item/completed", "turn/completed", "error", "warning", "guardianWarning", "model/rerouted"}
    try:
        turn = server.request("turn/start", {"threadId": thread_id, "input": [{"type": "text", "text": prompt}]},
                              lambda message: early.append(message) if message["method"] in relevant else None)
        turn_id = turn["turn"]["id"]
        for message in chain(early, server.messages()):
            method, params = message.get("method"), message.get("params", {})
            if method in {"warning", "guardianWarning"}:
                target = params.get("threadId")
                if (target == thread_id or (method == "warning" and target is None)) and len(notices) < 5:
                    notices.append(clip(params["message"], 300))
                continue
            target_turn = params.get("turn", {}).get("id") if method == "turn/completed" else params.get("turnId")
            if params.get("threadId") != thread_id or target_turn != turn_id:
                continue
            if method == "turn/completed":
                status = params["turn"]["status"]
                error = params["turn"].get("error")
                if error:
                    notices.append(clip(error["message"], 300))
                break
            if method == "item/completed":
                item = params["item"]
                if item["type"] == "commandExecution":
                    command_count += 1
                    if len(commands) < 8:
                        commands.append({"command": clip(item["command"], 240), "status": item["status"],
                                         "exit_code": item.get("exitCode"), "output": clip(item.get("aggregatedOutput") or "", 400)})
                elif item["type"] == "agentMessage":
                    phase = item.get("phase")
                    if phase == "final_answer" or phase is None and not final_answer:
                        answer = clip(item["text"], 1800)
                        final_answer = phase == "final_answer"
            elif method == "model/rerouted":
                if not same_setting(thread["model"], params["toModel"]):
                    rerouted_model = clip(params["toModel"], 120)
            elif method == "error" and len(notices) < 5:
                notices.append(clip(params.get("message") or (params.get("error") or {}).get("message", method), 300))
    except InterruptedError as exc:
        status = "interrupted"
        notices.append(str(exc))
    except (ValueError, OSError) as exc:
        notices.append(clip(str(exc), 300))
    if rerouted_model:
        notices.append(f"Model rerouted to {rerouted_model}. This turn does not satisfy the accepted model assignment.")
    return {"turn_status": status, "report": answer, "commands": commands, "command_event_count": command_count,
            "notices": notices, "settings_mismatch": rerouted_model is not None}


def codex_helper(explicit, kind, settings, prompt, workspace, cancelled=lambda: False):
    binary, env = native_cli("codex", explicit)
    if "CODEX_WINDOWS_REGISTERED_CORE" in env:
        binary = shutil.which(binary) or binary
        desktop_cli = env.get("CODEX_APP_RUNTIME_CLI_PATH")
        if not desktop_cli or Path(binary).resolve() != Path(desktop_cli).resolve():
            env.pop("CODEX_WINDOWS_REGISTERED_CORE")
    context = ("Act as a read-only explorer for a lead agent. Inspect the actual sources and cite file and line evidence."
               if kind == "explorer" else
               "Act as a check runner for a lead agent. Run the lead's exact checks. Report actual exit statuses and results. "
               "If your shell would mask a check's exit code, preserve it; under PowerShell end the command with "
               "`; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`.")
    context += (" Do not intentionally edit project files or publish. Use native tools and report any limitations. "
                "Keep the final report concise.")
    refusals = Refusals()
    with AppServer(binary, workspace, env, cancelled, refusals) as server:
        server.initialize()
        thread = helper_thread(server, kind, settings, workspace)
        mismatch, notices = helper_settings(settings, thread)
        if mismatch:
            result = {"turn_status": "blocked", "report": "", "commands": [], "command_event_count": 0,
                      "notices": notices, "settings_mismatch": True}
        else:
            result = helper_turn(server, thread, context + "\n" + prompt)
            result["notices"][:0] = notices
    return {"account": "chatgpt", "model": thread["model"], "effort": thread.get("reasoningEffort"),
            "sandbox": thread["sandbox"]["type"], "approval_policy": "never", "approval_reviewer": "user", **result,
            "refusals": refusals.methods, "refusal_count": refusals.count}

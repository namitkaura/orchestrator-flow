"""Native CLI settings and process control for Codex-hosted delegation."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time


def emit(**event):
    print(json.dumps(event, ensure_ascii=True), flush=True)


def signed_in(provider, explicit, cwd):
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
    allowed = ["Read", "Glob", "Grep", "Bash", "WebFetch", "WebSearch"]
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


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def native_turn(argv, env, cwd, prompt, scratch, stop_file):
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
                    stop(process)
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


def codex_helper(explicit, kind, settings, prompt, workspace):
    binary, env = signed_in("codex", explicit, workspace)
    argv = [binary, "exec", "-C", str(workspace), "-s", "read-only" if kind == "explorer" else "workspace-write",
            "-c", 'approval_policy="never"', "-c", 'approvals_reviewer="user"',
            "-c", 'model_provider="openai"', "--ephemeral"]
    if settings["model"] != "platform_default":
        argv += ["-m", settings["model"]]
    if settings["reasoning_effort"] not in {"platform_default", "not_supported"}:
        argv += ["-c", "model_reasoning_effort=" + json.dumps(settings["reasoning_effort"])]
    context = ("Act as a read-only Orchestrator Flow exploration helper. Report evidence and gaps."
               if kind == "explorer" else
               "Act as an Orchestrator Flow check runner. Run the lead's exact checks. Report commands, actual "
               "exit status, results and limitations. Do not intentionally edit project files or publish.")
    result = subprocess.run([*argv, "-"], input=context + "\n" + prompt, env=env,
                            capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode or not result.stdout.strip():
        raise ValueError(f"Codex helper could not complete: {result.stderr.strip() or result.returncode}")
    return result.stdout.strip()

#!/usr/bin/env python3
"""Run an accepted Orchestrator Flow role or helper in Codex from a Claude Code Orchestrator.

run     Start or resume the Codex lead, or one coordinated Codex helper, through the signed-in
        Codex App Server. Print one concise JSON event per line, ending with the outcome.
_tools  The per-launch MCP server through which the Codex lead starts its accepted helpers.

The launcher never writes the task log, commits, pushes or answers for the user. Stop it by
creating the --stop-file path; redirect the active turn by writing text to the --steer-file path.
"""
from __future__ import annotations

import argparse
from itertools import chain
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import time

from codex_app_server import AppServer, AppServerExitUnconfirmed, stop
from validate_orchestrator_artifacts import prepare_handoff, read_json
from workflow_artifacts import ValidationError, require
from workflow_protocol import replay

HERE = Path(__file__).resolve().parent
LEADS = {"Planner": "spec-change-wrapper", "Architect": "spec-review-wrapper",
         "Coder": "change-wrapper", "Reviewer": "review-wrapper"}
HELPERS = {"runner": "helpers", "explorer": "exploration_helpers"}
SANDBOXES = {"read-only": "readOnly", "workspace-write": "workspaceWrite", "danger-full-access": "dangerFullAccess"}
CODEX_CONFLICTS = {"OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_API_KEY", "CODEX_OPENAI_BASE_URL", "CODEX_ACCESS_TOKEN"}
CLAUDE_CONFLICTS = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL",
                    "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                    "CLAUDE_CODE_USE_FOUNDRY", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE", "CLAUDE_CODE_EFFORT_LEVEL",
                    "CLAUDE_EFFORT", "CLAUDECODE"}
CORRECTIONS = 3
CORRECTION_LIMIT = ("Fix the report's consistency; never drop or downgrade a finding or change your verdict just to pass "
                    "validation.")
CLAUDE_FAMILIES = {"haiku", "sonnet", "opus", "fable"}
UNSET = {"platform_default", "not_supported"}


def emit(**event):
    print(json.dumps(event, ensure_ascii=True), flush=True)


def clip(text, limit):
    text = text or ""
    return text[:limit] + "…" if len(text) > limit else text


def native_cli(name, explicit):
    binary = explicit or shutil.which(name)
    if not binary:
        raise ValueError(f"The {name} CLI is unavailable on PATH.")
    conflicting = CLAUDE_CONFLICTS if name == "claude" else CODEX_CONFLICTS
    return binary, {key: value for key, value in os.environ.items() if key.upper() not in conflicting}


def identity(invocation):
    return {name: invocation[name] for name in ("role", "trigger_event_id", "attempt")}


class Requests:
    """Answer the guest's server requests. Nothing here grants new user authority."""

    def __init__(self, notify=None):
        self.notify = notify
        self.declined = []

    def __call__(self, server, message):
        method, params = message["method"], message.get("params") or {}
        meta = params.get("_meta") or {}
        if (method == "mcpServer/elicitation/request" and params.get("serverName") == "orchestrator_flow"
                and meta.get("codex_approval_kind") == "mcp_tool_call"):
            server.send(id=message["id"], result={"action": "accept", "content": {}})
            return
        questions = [q.get("question", "") for q in params.get("questions") or [] if isinstance(q, dict)]
        detail = params.get("command") or params.get("reason") or params.get("message") or "; ".join(questions)
        record = {"method": method[:120], "detail": clip(detail if isinstance(detail, str) else json.dumps(detail), 300)}
        if len(self.declined) < 10:
            self.declined.append(record)
        if self.notify:
            self.notify(event="request_declined", **record)
        if method == "mcpServer/elicitation/request":
            server.send(id=message["id"], result={"action": "decline"})
        elif method == "item/permissions/requestApproval":
            server.send(id=message["id"], result={"permissions": {}, "scope": "turn"})
        elif method in {"item/commandExecution/requestApproval", "item/fileChange/requestApproval"}:
            server.send(id=message["id"], result={"decision": "decline"})
        elif method == "item/tool/requestUserInput":
            server.send(id=message["id"], result={"answers": {}})
        else:
            server.send(id=message["id"], error={"code": -32601, "message": "Request declined by the Orchestrator Flow client."})


class Control:
    """Stop and steer controls checked between App Server messages."""

    def __init__(self, stop_file=None, steer_file=None, notify=None):
        self.stop_file, self.steer_file, self.notify = stop_file, steer_file, notify
        self.server = self.thread = self.turn = None
        self.stopped = False
        self.steers = 0

    def __call__(self):
        if self.stop_file and self.stop_file.exists():
            self.stopped = True
            return True
        if self.steer_file and self.turn and self.steer_file.exists():
            text = self.steer_file.read_text(encoding="utf-8-sig").strip()
            self.steer_file.unlink()
            if text:
                self.steers += 1
                self.server.send(id=f"steer-{self.steers}", method="turn/steer", params={
                    "threadId": self.thread, "expectedTurnId": self.turn, "input": [{"type": "text", "text": text}]})
                if self.notify:
                    self.notify(event="steer_sent", text=clip(text, 200))
        return False


def thread_params(workspace, settings, sandbox, mcp=None):
    # A lead's helper tool needs an approval in the read-only sandbox, so leads route approvals to this client.
    approval = "on-request" if mcp else "never"
    config = {}
    if sandbox == "workspace-write":
        config["sandbox_workspace_write"] = {"network_access": False, "writable_roots": []}
    if settings["reasoning_effort"] not in UNSET:
        config["model_reasoning_effort"] = settings["reasoning_effort"]
    if mcp:
        config["mcp_servers.orchestrator_flow"] = mcp
    params = {"cwd": str(workspace), "modelProvider": "openai", "sandbox": sandbox,
              "approvalPolicy": approval, "approvalsReviewer": "user", "config": config}
    if settings["model"] != "platform_default":
        params["model"] = settings["model"]
    return params


def open_thread(server, workspace, settings, sandbox, mcp=None, resume=None, ephemeral=False):
    account = server.request("account/read", {"refreshToken": False}).get("account") or {}
    require(account.get("type") == "chatgpt", "Codex App Server does not report the accepted ChatGPT sign-in.")
    params = thread_params(workspace, settings, sandbox, mcp)
    if resume:
        thread = server.request("thread/resume", {"threadId": resume, **params})
    else:
        thread = server.request("thread/start", {**params, "ephemeral": ephemeral})
    box = thread["sandbox"]
    require(thread["approvalPolicy"] == params["approvalPolicy"] and thread["approvalsReviewer"] == "user"
            and box["type"] == SANDBOXES[sandbox]
            and (sandbox == "danger-full-access" or not box.get("networkAccess") and not box.get("writableRoots")),
            "Codex App Server did not apply the requested sandbox and approval settings.")
    require(Path(thread["cwd"]).resolve() == workspace.resolve() and thread["modelProvider"] == "openai",
            "Codex App Server did not select the intended checkout and first-party provider.")
    return thread


def same_setting(requested, reported):
    return isinstance(reported, str) and requested.strip().casefold() == reported.strip().casefold()


def settings_check(settings, thread):
    """Report the served settings. A substantive difference cannot satisfy the accepted assignment."""
    mismatch, notices = False, []
    for name, requested, reported in (("model", settings["model"], thread["model"]),
                                      ("effort", settings["reasoning_effort"], thread.get("reasoningEffort"))):
        if requested in UNSET or requested == reported:
            continue
        if same_setting(requested, reported):
            notices.append(f"Codex reported {name} {reported!r} for {requested!r} (case or spacing difference).")
        elif name == "effort" and reported is None:
            notices.append(f"Codex did not report effective effort for the requested {requested!r}.")
        else:
            mismatch = True
            notices.append(f"Codex reported {name} {reported!r} instead of the accepted {requested!r}.")
    return mismatch, notices


def run_turn(server, thread, text, control=None, notify=None):
    """Run one turn and collect its own events. Completion alone establishes no handoff."""
    thread_id = thread["thread"]["id"]
    result = {"status": "unconfirmed", "final": None, "commands": [], "command_count": 0, "failed_commands": 0,
              "notices": [], "rerouted": None}
    early = []
    final_phase = False
    try:
        turn = server.request("turn/start", {"threadId": thread_id, "input": [{"type": "text", "text": text}]},
                              early.append)
        turn_id = turn["turn"]["id"]
        if control:
            control.thread, control.turn = thread_id, turn_id
        for message in chain(early, server.messages()):
            if "method" not in message:
                if str(message.get("id", "")).startswith("steer-") and "error" in message:
                    result["notices"].append("Steer rejected: " + clip(message["error"].get("message"), 200))
                continue
            method, params = message["method"], message.get("params", {})
            if method in {"warning", "guardianWarning"}:
                # Warnings carry no turn: a warning without a thread is server-wide; otherwise it must target this thread.
                target = params.get("threadId")
                if target == thread_id or (method == "warning" and target is None):
                    notice = clip(params.get("message"), 300)
                    if len(result["notices"]) < 8:
                        result["notices"].append(notice)
                    if notify:
                        notify(event="warning", message=notice)
                continue
            if params.get("threadId") != thread_id or params.get("turnId", params.get("turn", {}).get("id")) != turn_id:
                continue
            if method == "turn/completed":
                result["status"] = params["turn"]["status"]
                error = params["turn"].get("error")
                if error:
                    result["notices"].append(clip(error.get("message"), 300))
                break
            if method == "item/completed":
                observe_item(params["item"], result, notify)
                item = params["item"]
                if item["type"] == "agentMessage" and (item.get("phase") == "final_answer"
                                                       or item.get("phase") is None and not final_phase):
                    result["final"], final_phase = item["text"], item.get("phase") == "final_answer"
            elif method == "model/rerouted":
                if not same_setting(thread["model"], params.get("toModel")):
                    result["rerouted"] = clip(params.get("toModel"), 120)
            elif method == "error":
                notice = clip(params.get("message") or (params.get("error") or {}).get("message", method), 300)
                if len(result["notices"]) < 8:
                    result["notices"].append(notice)
                if notify:
                    notify(event="warning", message=notice)
    except InterruptedError as exc:
        result["status"] = "interrupted"
        result["notices"].append(str(exc))
    finally:
        if control:
            control.turn = None
    if result["rerouted"]:
        result["notices"].append(f"Model rerouted to {result['rerouted']}; this turn cannot satisfy the accepted model.")
    return result


def observe_item(item, result, notify):
    kind = item["type"]
    if kind == "commandExecution":
        result["command_count"] += 1
        result["failed_commands"] += item["status"] != "completed" or item.get("exitCode") not in (0, None)
        if len(result["commands"]) < 8:
            result["commands"].append({"command": clip(item["command"], 240), "status": item["status"],
                                       "exit_code": item.get("exitCode"), "output": clip(item.get("aggregatedOutput"), 400)})
        if notify:
            notify(event="command", command=clip(item["command"], 160), status=item["status"], exit_code=item.get("exitCode"))
    elif notify and kind == "fileChange":
        notify(event="files", status=item.get("status"), paths=[c.get("path") for c in item.get("changes", [])][:10])
    elif notify and kind == "mcpToolCall":
        arguments = item.get("arguments") if isinstance(item.get("arguments"), dict) else {}
        notify(event="tool", server=item.get("server"), tool=item.get("tool"), kind=arguments.get("kind"),
               status=item.get("status"))
    elif notify and kind == "agentMessage" and item.get("phase") == "commentary":
        notify(event="progress", text=clip(item.get("text"), 300))


def codex_helper(explicit, kind, settings, request, workspace, cancelled=lambda: False, notify=None):
    """One ephemeral read-only explorer or workspace-write runner turn with bounded evidence."""
    binary, env = native_cli("codex", explicit)
    requests = Requests(notify)
    sandbox = "read-only" if kind == "explorer" else "workspace-write"
    context = ("Act as a read-only explorer for a lead agent. Inspect the actual sources and cite file and line evidence."
               if kind == "explorer" else
               "Act as a check runner for a lead agent. Run the lead's exact checks. Report actual exit statuses and results. "
               "If your shell would mask a check's exit code, preserve it; under PowerShell end the command with "
               "`; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`.")
    context += (" Do not intentionally edit project files or publish. Use native tools and report any limitations. "
                "Keep the final report concise.\n\n")
    with AppServer(binary, workspace, env, cancelled, requests) as server:
        server.initialize()
        thread = open_thread(server, workspace, settings, sandbox, ephemeral=True)
        mismatch, notices = settings_check(settings, thread)
        turn = {"status": "blocked", "final": "", "commands": [], "command_count": 0, "notices": [], "rerouted": None}
        if not mismatch:
            turn = run_turn(server, thread, context + request, notify=notify)
    return {"provider": "codex", "model": turn["rerouted"] or thread["model"], "effort": thread.get("reasoningEffort"),
            "sandbox": thread["sandbox"]["type"], "turn_status": turn["status"], "report": clip(turn["final"], 4000),
            "commands": turn["commands"], "command_event_count": turn["command_count"],
            "declined_requests": requests.declined, "notices": notices + turn["notices"],
            "settings_mismatch": mismatch or bool(turn["rerouted"])}


def claude_helper(explicit, kind, settings, request, workspace, skill, cancelled):
    """Run the accepted native Claude flow-runner or flow-explorer for a Codex lead."""
    binary, env = native_cli("claude", explicit)
    status = subprocess.run([binary, "auth", "status", "--json"], cwd=workspace, env=env, capture_output=True,
                            encoding="utf-8", errors="replace", timeout=30)
    signed_in = json.loads(status.stdout or "{}")
    require(status.returncode == 0 and signed_in.get("loggedIn") and signed_in.get("authMethod") == "claude.ai",
            "Claude Code does not report the accepted first-party sign-in.")
    argv = [binary, "-p", "--agent", f"flow-{kind}", "--permission-mode", "dontAsk", "--permission-prompts", "none",
            "--output-format", "stream-json", "--verbose", "--allowedTools", "Read,Glob,Grep,Bash,PowerShell,WebFetch,WebSearch",
            "--disallowedTools", "Edit,Write,NotebookEdit,EnterWorktree,ExitWorktree"]
    if settings["model"] != "platform_default":
        argv += ["--model", settings["model"]]
    if settings["reasoning_effort"] not in UNSET:
        argv += ["--effort", settings["reasoning_effort"]]
    python = sys.executable
    prompt = (f"Orchestrator Flow {kind} helper for a Codex lead. The skill directory is {skill}; run its workflow "
              f"scripts with {python}. Follow your agent contract and report actual results concisely.\n\n{request}")
    lines = Queue()
    process = subprocess.Popen(argv, cwd=workspace, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def read():
        for line in process.stdout:
            lines.put(line)
        lines.put(None)

    reader = Thread(target=read, daemon=True)
    reader.start()
    process.stdin.write(prompt.encode("utf-8"))
    process.stdin.close()
    report = {"provider": "claude-code", "models": [], "turn_status": "unconfirmed", "report": "", "permission_denials": []}
    try:
        while True:
            if cancelled():
                report["turn_status"] = "interrupted"
                break
            try:
                line = lines.get(timeout=0.1)
            except Empty:
                continue
            if line is None:
                break
            try:
                event = json.loads(line)
            except ValueError:
                continue
            message = event.get("message") if isinstance(event, dict) else None
            if event.get("type") == "assistant" and not event.get("parent_tool_use_id") and isinstance(message, dict):
                model = message.get("model")
                if isinstance(model, str) and model and not model.startswith("<") and model not in report["models"]:
                    report["models"].append(model)
            elif event.get("type") == "result":
                report["turn_status"] = "failed" if event.get("is_error") else "completed"
                report["report"] = clip(event.get("result"), 6000)
                report["permission_denials"] = [d.get("tool_name") for d in event.get("permission_denials") or []
                                                if isinstance(d, dict)][:10]
    finally:
        stop(process)
        reader.join(timeout=0.2)
        if not reader.is_alive():
            process.stdout.close()
    report["exit_code"] = process.returncode
    report["settings_mismatch"], report["notices"] = claude_model_check(settings["model"], report["models"])
    return report


def claude_model_check(requested, served):
    """A case or spacing difference is a notice; another served model cannot satisfy the assignment."""
    if requested == "platform_default":
        return False, []
    expected = requested.split("[", 1)[0].strip().casefold()
    mismatch, notices = False, []
    for model in served:
        actual = model.split("[", 1)[0].strip().casefold()
        if expected in CLAUDE_FAMILIES and actual.startswith(f"claude-{expected}-") or actual == expected:
            if actual == expected and model != requested:
                notices.append(f"Claude reported model {model!r} for {requested!r} (case or spacing difference).")
            continue
        mismatch = True
        notices.append(f"Claude reported model {model!r} instead of the accepted {requested!r}.")
    return mismatch, notices


def serve(log_path, workspace, scratch, claude_bin, codex_bin, skill):
    """Serve the guest's helper tool over MCP stdio for one launch. Each call uses the log's current assignment."""
    tool = {"name": "helper", "description": "Start your accepted Orchestrator Flow explorer or runner helper with its "
                                             "accepted provider, model and effort. Returns its actual bounded evidence.",
            "inputSchema": {"type": "object", "properties": {"kind": {"enum": list(HELPERS)}, "request": {"type": "string"}},
                            "required": ["kind", "request"]}}
    stopping = (scratch / "helper-stop").exists
    for line in sys.stdin.buffer:
        request = json.loads(line)
        if "id" not in request:
            continue
        method, reply = request["method"], {"jsonrpc": "2.0", "id": request["id"]}
        if method == "initialize":
            reply["result"] = {"protocolVersion": request["params"]["protocolVersion"], "capabilities": {"tools": {}},
                               "serverInfo": {"name": "orchestrator-flow", "version": "1"}}
        elif method == "tools/list":
            reply["result"] = {"tools": [tool]}
        elif method == "ping":
            reply["result"] = {}
        elif method == "tools/call":
            active = scratch / "helper-running"
            try:
                args = request["params"].get("arguments", {})
                state = replay(read_json(log_path))
                route = state.assignment(state.config, HELPERS[args["kind"]])
                require(request["params"]["name"] == "helper", "Unknown tool; use helper.")
                require(not stopping(), "The Orchestrator is stopping this launch.")
                active.touch()
                confirmed = True
                try:
                    if route["platform"] == "codex":
                        report = codex_helper(codex_bin, args["kind"], route["assignment"], args["request"], workspace, stopping)
                    else:
                        report = claude_helper(claude_bin, args["kind"], route["assignment"], args["request"], workspace,
                                               skill, stopping)
                except AppServerExitUnconfirmed:
                    confirmed = False
                    raise
                finally:
                    if confirmed:
                        active.unlink(missing_ok=True)
                failed = report["turn_status"] != "completed" or report.get("settings_mismatch", False)
                reply["result"] = {"isError": failed, "content": [{"type": "text", "text": json.dumps(report, ensure_ascii=False)}]}
            except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
                reply["result"] = {"isError": True, "content": [{"type": "text", "text": clip(str(exc), 1000)}]}
        else:
            reply["error"] = {"code": -32601, "message": "Unsupported method"}
        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()


def stop_helper(scratch):
    (scratch / "helper-stop").touch()
    deadline = time.monotonic() + 8
    while (scratch / "helper-running").exists():
        if time.monotonic() >= deadline:
            return "A helper's exit is unconfirmed; reconcile helper liveness before conflicting work."
        time.sleep(0.1)
    return None


def authorize(state, invocation):
    if invocation["role"] == "Coder":
        start = state.starts.get("Coder", {})
        authorization = state.authorizations.get(state.coding_authorization, {})
        require(invocation["trigger_event_id"] == start.get("trigger_event_id")
                and state.status in {"coding_in_progress", "blocked"}
                and authorization.get("kind") == "coding" and authorization.get("decision") == "granted"
                and authorization.get("scope_epoch") == state.scope_epoch,
                "Coder needs current explicit coding authorization for this assignment.")


def shape(role):
    wrapper = f"the complete {LEADS[role]} object, whose `context` is your invocation."
    if role != "Coder":
        return wrapper
    return (wrapper[:-1] + "; or, for a coordination report such as a yield or blocker, the coding-updated details object "
            "itself: `invocation` plus only summary, task_progress, blockers, references, work_scope and yielded.")


def prompt(state, invocation, routes, log_ref, skill, context):
    role = invocation["role"]
    writer = role in {"Planner", "Coder"}
    authority = ("Publish your owned checkpoints to the recorded feature branch with Git and checkpoint_state.py, "
                 "recording attempt before each push. Never force-push, merge or switch branches."
                 if writer else "You are read-only: change no files and no Git state. Use the shell to read, inspect Git "
                                "and run the workflow reader and validator. Your sandbox cannot write, so run tests, "
                                "builds and other checks that write files through your runner helper. An access-denied "
                                "error from your own sandbox is an environment limit: rerun that check through your "
                                "runner helper; it is not a finding.")
    expected = shape(role)
    return f"""This is an Orchestrator Flow assignment from a Claude Code Orchestrator. You are the {role}.
Read {skill}/SKILL.md, your role contract {skill}/references/{role.lower()}.md and {skill}/references/assurance.md,
and the protocol sections they cite. Follow the consumer's project instructions. Run the skill's workflow
scripts with {sys.executable}. Use your native tools and discover the files and checks your role needs.
{authority}
The Orchestrator owns the task log, user interaction, approvals and final acceptance; never edit the task log.
Your permissions do not expand the approved scope. Return a question or blocker in your output when work
needs a user decision or new authority.

For a helper, call the orchestrator_flow `helper` tool with kind explorer or runner and a bounded request.
It starts the accepted provider, model and effort. If it fails, use its evidence and report the limitation.

Your final message is your role's JSON alone, with no code fences, prose or enclosing object: {expected}
Validate a wrapper first with validate_orchestrator_artifacts.py {LEADS[role]} - on stdin.
Use this invocation: {json.dumps(invocation)}.

Feature: {state.log['feature']}. Authoritative log: {log_ref}.
Branch and baseline: {json.dumps(state.log['branch_context'])}.
Artifacts: {json.dumps(state.artifacts)}. Approval bases: {json.dumps(state.approvals)}.
Active start: {json.dumps(state.entries.get(invocation['trigger_event_id'], {}).get('details', {}))}.
Helper routes: {json.dumps(routes)}.

Assignment context:
{context}
"""


def check_return(log_path, invocation, text):
    """Return (value, diagnostic) for the guest's actual final message."""
    try:
        value = json.loads(text or "")
    except ValueError as exc:
        return None, f"The final message is not JSON ({exc}). Return your role's JSON alone."
    if not isinstance(value, dict):
        return None, "The final message is not a JSON object."
    context = value.get("context", value.get("invocation"))
    if not isinstance(context, dict) or any(context.get(key) != item for key, item in invocation.items()):
        return value, (f"The top level must be {shape(invocation['role'])} It must name role {invocation['role']}, "
                       f"trigger_event_id {invocation['trigger_event_id']} and attempt {invocation['attempt']}.")
    try:
        prepare_handoff(read_json(log_path), value)
    except (ValueError, OSError) as exc:
        return value, str(exc)
    return value, None


def run_helper(args, state, workspace, request, control):
    kind = next((k for k, category in HELPERS.items() if category == request["helper"]), None)
    require(kind, "Unknown helper assignment")
    route = state.assignment(state.config, request["helper"])
    require(route["platform"] == "codex", "This helper assignment does not select Codex.")
    report = codex_helper(args.codex_bin, kind, route["assignment"], request["context"], workspace, control, emit)
    emit(event="helper_return", **report)
    return 0 if report["turn_status"] == "completed" and not report["settings_mismatch"] else 1


def run(args):
    request = read_json(args.request)
    workspace = args.workspace.resolve()
    log_path = workspace / args.log
    state = replay(read_json(log_path))
    control = Control(args.stop_file, args.steer_file, emit)
    if request.get("helper"):
        return run_helper(args, state, workspace, request, control)
    invocation = identity(request["invocation"])
    require(invocation["role"] in LEADS, "Unknown lead role")
    authorize(state, invocation)
    route = state.assignment(state.config, invocation["role"], invocation)
    require(route["platform"] == "codex", "This assignment does not select Codex.")
    routes = {kind: state.assignment(state.config, category) for kind, category in HELPERS.items()}
    skill = (args.codex_skill or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills/orchestrator-flow")
    require((skill / "SKILL.md").is_file(), f"The Codex Orchestrator Flow skill is not installed at {skill}.")
    binding = {"feature": state.log["feature"], "role": invocation["role"], "trigger_event_id": invocation["trigger_event_id"]}
    handle = request.get("resume") or {}
    resume = handle.get("thread") if all(handle.get(key) == value for key, value in binding.items()) else None
    sandbox = "danger-full-access" if invocation["role"] in {"Planner", "Coder"} else "read-only"
    binary, env = native_cli("codex", args.codex_bin)
    requests = Requests(emit)
    outcome = {"thread": resume, "wrapper": None, "validated": False, "diagnostic": None, "turn_status": "not_started",
               "settings_mismatch": False, "notices": []}
    helper_warning = None
    with tempfile.TemporaryDirectory(prefix="flow-codex-guest-", ignore_cleanup_errors=True) as directory:
        scratch = Path(directory)
        mcp = {"command": sys.executable, "args": ["-B", str(HERE / "codex_guest.py"), "_tools", str(log_path),
                                                   str(workspace), str(scratch), args.claude_bin or "", args.codex_bin or ""],
               "startup_timeout_sec": 60, "tool_timeout_sec": 2592000}
        try:
            with AppServer(binary, workspace, env, control, requests) as server:
                control.server = server
                try:
                    server.initialize()
                    thread = open_thread(server, workspace, route["assignment"], sandbox, mcp, resume)
                    outcome["thread"] = thread["thread"]["id"]
                    mismatch, notices = settings_check(route["assignment"], thread)
                    outcome.update(observed={"model": thread["model"], "effort": thread.get("reasoningEffort")},
                                   settings_mismatch=mismatch, notices=notices)
                    emit(event="started", thread=outcome["thread"], resumed=bool(resume), model=thread["model"],
                         effort=thread.get("reasoningEffort"), sandbox=thread["sandbox"]["type"], notices=notices)
                    if mismatch:
                        outcome["diagnostic"] = "Codex did not serve the accepted settings; no turn was started."
                    else:
                        text = prompt(state, {**invocation, "context_id": outcome["thread"]}, routes, args.log, skill,
                                      request["context"])
                        for correction in range(CORRECTIONS + 1):
                            turn = run_turn(server, thread, text, control, emit)
                            outcome["turn_status"] = turn["status"]
                            outcome["notices"] += turn["notices"]
                            if turn["rerouted"]:  # Record the model that actually served the turn.
                                outcome["settings_mismatch"] = True
                                outcome["observed"]["model"] = turn["rerouted"]
                            emit(event="turn_completed", status=turn["status"], commands=turn["command_count"],
                                 failed_commands=turn["failed_commands"])
                            if turn["final"] is not None:
                                value, outcome["diagnostic"] = check_return(log_path, invocation, turn["final"])
                                outcome["wrapper"] = value if value is not None else outcome["wrapper"]
                                outcome["validated"] = outcome["diagnostic"] is None
                                if value is None:
                                    outcome["final_text"] = clip(turn["final"], 2000)
                            elif turn["status"] == "completed":
                                outcome["diagnostic"] = "The turn completed without a final message."
                            if outcome["validated"] or turn["status"] != "completed" or correction == CORRECTIONS:
                                break
                            emit(event="correction_requested", diagnostic=clip(outcome["diagnostic"], 500))
                            text = (f"The Orchestrator could not accept your final message: {outcome['diagnostic']}\n"
                                    f"{CORRECTION_LIMIT} Correct it within this same assignment. Reuse your completed work and published "
                                    "checkpoints; change files or publish again only when the correction requires it. "
                                    "Your final message must be the complete JSON alone.")
                finally:
                    helper_warning = stop_helper(scratch)
        except AppServerExitUnconfirmed as exc:
            outcome["exit_unconfirmed"] = str(exc)
        except InterruptedError:
            pass
    thread_id = outcome.pop("thread")
    report = {**outcome, "thread": thread_id, "resume": {**binding, "thread": thread_id} if thread_id else None,
              "declined_requests": requests.declined}
    if helper_warning:
        report["helper_stop_warning"] = helper_warning
    if control.stopped:
        emit(event="stopped", **report)
        return 2
    if outcome["wrapper"] is not None:
        emit(event="handoff", **report)
        clean = not helper_warning and "exit_unconfirmed" not in outcome and not outcome["settings_mismatch"]
        return 0 if outcome["validated"] and clean else 1
    emit(event="blocked", message=outcome["diagnostic"] or "Codex returned no applicable handoff.", **report)
    return 1


def main():
    if sys.argv[1:2] == ["_tools"]:
        log_path, workspace, scratch, claude_bin, codex_bin = sys.argv[2:]
        serve(Path(log_path), Path(workspace), Path(scratch), claude_bin or None, codex_bin or None, HERE.parent)
        return 0
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run",))
    parser.add_argument("--workspace", type=Path, required=True, help="Consumer checkout root")
    parser.add_argument("--log", required=True, help="Task log reference relative to the workspace")
    parser.add_argument("--request", required=True, help="Assignment JSON file, or - for stdin")
    parser.add_argument("--stop-file", type=Path, help="A path whose creation stops the launch")
    parser.add_argument("--steer-file", type=Path, help="A path whose text is sent to the active turn")
    parser.add_argument("--codex-bin")
    parser.add_argument("--claude-bin")
    parser.add_argument("--codex-skill", type=Path, help="Installed Codex Orchestrator Flow skill")
    return launch(parser.parse_args())


def launch(args):
    try:
        return run(args)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        emit(event="blocked", message=clip(str(exc), 1000))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

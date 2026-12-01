#!/usr/bin/env python3
"""Launch a native Claude Code role from a Codex Orchestrator."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from codex_app_server import AppServerExitUnconfirmed
from guest_native import claude_command, codex_helper, emit, models_differ, native_turn, signed_in
from validate_orchestrator_artifacts import prepare_handoff, read_json, record_handoff
from workflow_artifacts import ValidationError, require
from workflow_protocol import replay

LEADS = ("Planner", "Architect", "Coder", "Reviewer")
HELPERS = {"runner": "helpers", "explorer": "exploration_helpers"}


def identity(invocation):
    return {name: invocation[name] for name in ("role", "trigger_event_id", "attempt")}


def tool(name, description, properties):
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties)}}


def serve(log_path, invocation, routes, codex, capture, workspace):
    tools = [tool("handback", "Submit your actual Flow wrapper or Coder coordination details.",
                  {"wrapper": {"type": "object"}})]
    offers_helper = any(route["platform"] == "codex" for route in routes.values())
    if offers_helper:
        tools.append(tool("helper", "Delegate to an explorer or runner assigned to Codex.",
                          {"kind": {"enum": list(HELPERS)}, "request": {"type": "string"}}))
    for line in sys.stdin.buffer:
        request = json.loads(line)
        if "id" not in request:
            continue
        method = request["method"]
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        if method == "initialize":
            reply["result"] = {"protocolVersion": request["params"]["protocolVersion"],
                               "capabilities": {"tools": {}}, "serverInfo": {"name": "orchestrator-flow", "version": "1"}}
        elif method == "tools/list":
            reply["result"] = {"tools": tools}
        elif method == "ping":
            reply["result"] = {}
        elif method == "tools/call":
            try:
                name, args = request["params"]["name"], request["params"].get("arguments", {})
                failed = False
                if name == "handback":
                    message = handback(log_path, invocation, capture, args["wrapper"])
                elif name == "helper" and offers_helper:
                    state = replay(read_json(log_path))
                    route = state.assignment(state.config, HELPERS[args["kind"]])
                    require(route["platform"] == "codex",
                            f"Use native Agent for the current Claude helper with {json.dumps(route['assignment'])}. "
                            "If unavailable, return the request to Orchestrator for coordination.")
                    active = capture.parent / "helper-running"
                    require(not active.exists(), "Prior Codex App Server exit is unconfirmed.")
                    active.touch()
                    confirmed = True
                    try:
                        report = codex_helper(codex, args["kind"], route["assignment"], args["request"], workspace,
                                              (capture.parent / "helper-stop").exists)
                    except AppServerExitUnconfirmed:
                        confirmed = False
                        raise
                    finally:
                        if confirmed:
                            active.unlink(missing_ok=True)
                    failed = report["turn_status"] != "completed" or report["settings_mismatch"]
                    message = json.dumps(report, ensure_ascii=False, separators=(",", ":"))
                else:
                    raise ValidationError("Unknown tool")
                reply["result"] = {"isError": failed, "content": [{"type": "text", "text": message}]}
            except (ValueError, KeyError, TypeError, OSError) as exc:
                reply["result"] = {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
        else:
            reply["error"] = {"code": -32601, "message": "Unsupported method"}
        emit(**reply)


def handback(log_path, invocation, capture, wrapper):
    require(isinstance(wrapper, dict), "Submit the role wrapper as an object.")
    context = wrapper.get("context", wrapper.get("invocation", {}))
    require(isinstance(context, dict) and all(context.get(key) == value for key, value in invocation.items()),
            "Return must name the dispatched role, trigger and attempt.")
    if capture.exists():
        require(not read_json(capture)["validated"], "The handback was already accepted. End this turn.")
    capture.write_text(json.dumps({"wrapper": wrapper, "validated": False, "diagnostic": "Validation started."}),
                       encoding="utf-8")
    error = None
    try:
        # Check workflow validity in-turn. The recorder separately verifies
        # delivery so a failed push cannot erase this report.
        prepare_handoff(read_json(log_path), wrapper)
    except (ValueError, OSError) as exc:
        error = str(exc)
    capture.write_text(json.dumps({"wrapper": wrapper, "validated": error is None, "diagnostic": error}), encoding="utf-8")
    if error:
        raise ValidationError(f"{error} Fix the report's consistency; never drop or downgrade a finding or "
                              "change your verdict just to pass validation.")
    return "Handback validated. End this turn. The Orchestrator records it after checking checkpoint delivery."


def authorize(state, invocation):
    if invocation["role"] == "Coder":
        start = state.starts.get("Coder", {})
        authorization = state.authorizations.get(state.coding_authorization, {})
        require(invocation["trigger_event_id"] == start.get("trigger_event_id")
                and state.status in {"coding_in_progress", "blocked"}
                and authorization.get("kind") == "coding" and authorization.get("decision") == "granted"
                and authorization.get("scope_epoch") == state.scope_epoch,
                "Coder needs current explicit coding authorization for this assignment.")


def stop_helper(scratch):
    (scratch / "helper-stop").touch()
    deadline = time.monotonic() + 8
    while (scratch / "helper-running").exists():
        if time.monotonic() >= deadline:
            return "Codex App Server exit is unconfirmed; reconcile helper liveness before conflicting work."
        time.sleep(0.1)


def prompt(state, invocation, routes, log_path, skill, python, context, helper):
    return f"""This is an Orchestrator Flow assignment from a Codex host. Load the applicable native role
and assurance references from {skill} and follow the consumer's project instructions.
Run Claude workflow scripts with {python}. Use native tools. Publish producer checkpoints with
Git and checkpoint_state.py, including attempt before each push. The Orchestrator owns the
task log, operational decisions, user approvals and final acceptance. Permission rules do not
expand the approved scope. Ask the Orchestrator if an operation needs new user authority.

Feature: {state.log['feature']}. Invocation: {json.dumps(invocation)}.
Authoritative log: {log_path}. Branch and baseline: {json.dumps(state.log['branch_context'])}.
Artifacts: {json.dumps(state.artifacts)}. Approval bases: {json.dumps(state.approvals)}.
Active start: {json.dumps(state.entries.get(invocation['trigger_event_id'], {}).get('details', {}))}.
Helper routes at launch: {json.dumps(routes)}. Apply any accepted helper updates the Orchestrator sends to subsequent calls.
For a helper assigned Claude, use native Agent with the accepted model and effort and the
appropriate flow-runner or flow-explorer agent. For a helper assigned Codex, use the
orchestrator_flow helper tool with the actual command or bounded exploration request.
If the accepted route fails, include the blocker so the Orchestrator can coordinate.
{('Return your normal helper evidence in your final response.' if helper else
  'Submit the existing role wrapper or Coder coordination details through the orchestrator_flow handback tool. '
  'Use the supplied invocation, including its session context_id. Correct validation diagnostics in this turn. '
  'After the handback succeeds, end your turn. Use Planner questions or Coder blockers for user decisions.')}

Assignment context:
{context}
"""


def run(args):
    request = read_json(args.request)
    invocation = identity(request["invocation"])
    require(invocation["role"] in LEADS, "Unknown lead role")
    workspace = args.workspace.resolve()
    log_path = workspace / args.log
    state = replay(read_json(log_path))
    helper = request.get("helper")
    role = next((kind for kind, category in HELPERS.items() if category == helper), invocation["role"].lower())
    require(helper is None or role in HELPERS, "Unknown helper assignment")
    if not helper:
        authorize(state, invocation)
    route = state.assignment(state.config, helper or role, invocation)
    require(route["platform"] == "claude-code", "This assignment does not select Claude Code.")
    routes = {kind: state.assignment(state.config, category) for kind, category in HELPERS.items()} if not helper else {}
    binding = {"feature": state.log["feature"], "role": invocation["role"], "trigger_event_id": invocation["trigger_event_id"]}
    handle = request.get("resume") or {}
    resume = not helper and all(handle.get(key) == value for key, value in binding.items()) and handle.get("session")
    session = resume or str(uuid4())
    skill = args.claude_skill or Path(os.getenv("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "skills/orchestrator-flow"
    venv = skill / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = args.claude_python or (venv if venv.is_file() else sys.executable)
    text = prompt(state, {**invocation, "context_id": session}, routes, args.log, skill.resolve(),
                  python, request["context"], helper)
    binary, env = signed_in("claude", args.claude_bin, workspace)
    with tempfile.TemporaryDirectory(prefix="flow-guest-", ignore_cleanup_errors=True) as directory:
        scratch = Path(directory)
        capture = scratch / "handback.json"
        mcp = None
        if not helper:
            # The per-launch stdio server captures the actual tool input.
            command = [sys.executable, "-B", str(HERE / "guest.py"), "_tools", str(log_path),
                       json.dumps(invocation), json.dumps(routes), args.codex_bin or "", str(capture), str(workspace)]
            mcp = {"mcpServers": {"orchestrator_flow": {"command": command[0], "args": command[1:]}}}
        argv = claude_command(binary, role, route["assignment"], session, bool(resume), routes, mcp)
        helper_stop_warning = None

        def before_stop():
            nonlocal helper_stop_warning
            helper_stop_warning = stop_helper(scratch)

        has_codex_helpers = any(route["platform"] == "codex" for route in routes.values())
        code, stopped, observed = native_turn(argv, env, workspace, text, scratch, args.stop_file,
                                              before_stop=before_stop if has_codex_helpers else None)
        session = observed.get("session") or session
        if helper and observed.get("result"):
            emit(event="helper_return", report=observed["result"], observed=observed["models"])
        if capture.exists():
            reported = read_json(capture)
            mismatch = models_differ(route["assignment"]["model"], observed["models"])
            emit(event="handoff", **reported, session=session, resume={**binding, "session": session},
                 observed=observed["models"], exit_code=code,
                 review_model_mismatch=mismatch and invocation["role"] in {"Architect", "Reviewer"},
                 **({"helper_stop_warning": helper_stop_warning} if helper_stop_warning else {}))
            if reported["validated"] and not stopped and not helper_stop_warning:
                return 0
        if helper_stop_warning:
            emit(event="blocked", message=helper_stop_warning, exit_code=code, session=session,
                 resume={**binding, "session": session})
            return 1
        if stopped:
            emit(event="stopped", exit_code=code, session=session, resume={**binding, "session": session})
            return 2
        if helper and code == 0 and observed.get("result"):
            return 0
        emit(event="blocked", message=observed.get("error") or "Claude exited without a validated handback.",
             exit_code=code, session=session, resume={**binding, "session": session})
        return 1


def main():
    if sys.argv[1:2] == ["_tools"]:
        log, invocation, routes, codex, capture, workspace = sys.argv[2:]
        serve(Path(log), json.loads(invocation), json.loads(routes), codex, Path(capture), Path(workspace))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    launch = commands.add_parser("run")
    launch.add_argument("--workspace", type=Path, required=True)
    launch.add_argument("--log", required=True)
    launch.add_argument("--request", required=True, help="Assignment JSON file or - for stdin")
    launch.add_argument("--stop-file", type=Path, help="Optional file that signals the launcher to stop its CLI")
    launch.add_argument("--claude-bin")
    launch.add_argument("--codex-bin")
    launch.add_argument("--claude-skill", type=Path)
    launch.add_argument("--claude-python")
    record = commands.add_parser("record", help="Record one guest handoff event from UTF-8 stdin")
    record.add_argument("--log", type=Path, required=True)
    record.add_argument("--workspace", type=Path)
    record.add_argument("--accept-substitution", action="store_true",
                        help="Record the flagged review after recording the user's acceptance of the substitution")
    args = parser.parse_args()
    try:
        if args.command == "run":
            return run(args)
        event = read_json("-")
        require(isinstance(event, dict) and event.get("event") == "handoff", "Expected the guest's handoff event.")
        if event["review_model_mismatch"] and not args.accept_substitution:
            raise ValidationError(f"review_model_mismatch: observed {event['observed']}. Keep this handoff as evidence. "
                                  "Rerun the review on the accepted model, or record the user's acceptance of the "
                                  "substitution and retry this handoff with --accept-substitution.")
        record_handoff((args.workspace or Path.cwd()) / args.log, event["wrapper"], args.workspace)
        print("RECORDED: verified native handoff; checkpoint delivery is still required")
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        emit(event="blocked", message=str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

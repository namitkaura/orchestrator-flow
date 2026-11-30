#!/usr/bin/env python3
"""Run one accepted Claude role turn from a Codex Orchestrator on Windows."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guest_native import (authentic_environment, claude_command, claude_turn, codex_helper,
                          json_text, settings_for, verify_sign_in)
from guest_process import Job, start_contained
from guest_workspace import Workspace, ValidationError, clipped, path_parts, require
from checkpoint_state import inspect_delivery
from validate_orchestrator_artifacts import prepare_handoff, validate_workspace
from workflow_artifacts import load_schemas, workflow_version
from workflow_protocol import ARTIFACTS, replay

WRAPPER = {"Planner": "spec-change-wrapper", "Architect": "spec-review-wrapper",
           "Coder": "change-wrapper", "Reviewer": "review-wrapper"}
EXPECTED_ROLE = {"spec_in_progress": "Planner", "spec_in_review": "Architect", "coding_in_progress": "Coder",
                 "blocked": "Coder", "code_in_review": "Reviewer"}
HELPER_KIND = {"helpers": "runner", "exploration_helpers": "explorer"}


def load_object(path):
    value = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    require(isinstance(value, dict), "Expected a JSON object")
    return value


def handoff_schema(role, coordination=False):
    schemas, _ = load_schemas()

    def expand(value):
        if isinstance(value, list):
            return [expand(item) for item in value]
        if not isinstance(value, dict):
            return value
        if value.get("$ref", "").startswith("urn:orchestrator-flow:common#/$defs/"):
            return expand(schemas["common"]["$defs"][value["$ref"].split("/")[-1]])
        return {k: expand(v) for k, v in value.items() if k not in {"$id", "$schema"}}

    if coordination:
        history = schemas["task-log"]["properties"]["history"]["items"]["oneOf"]
        coord = next(e["properties"]["details"] for e in history
                     if e["properties"]["event"].get("const") == "coding-updated")
        return expand(coord)
    return expand(schemas[WRAPPER[role]])


def binary_path(requested, name):
    found = requested or shutil.which(name)
    if not found and name == "claude":
        found = Path.home() / ".local" / "bin" / "claude.exe"
    require(found and Path(found).is_file(), f"Local {name} executable is unavailable")
    resolved = Path(found).resolve(strict=True)
    require(resolved.suffix.casefold() == ".exe", f"Use an explicit native {name} .exe path")
    return str(resolved)


def planner_paths(state, invocation, requested=None):
    earliest = ARTIFACTS.index(state.earliest_artifact)
    carried = state.outputs.get("spec", "0")
    pending = next((name for name in ARTIFACTS[earliest:] if name not in state.approvals), None)
    if state.feedback_ref or int(carried) < int(invocation["trigger_event_id"]):
        pending = state.earliest_artifact
    if requested is not None:
        require(requested in ARTIFACTS[earliest:], "Planner artifact is outside the recorded revision scope")
        require(pending is None or ARTIFACTS.index(requested) <= ARTIFACTS.index(pending),
                "The pending earlier specification artifact must yield first")
    target = requested or pending
    paths = [state.log["feature_dir"] + "/research/"]
    if target:
        require(all(name in state.approvals for name in ARTIFACTS[:ARTIFACTS.index(target)]),
                "Approve upstream specifications before drafting this artifact")
        paths.append(state.log[target + "_ref"])
        if target == "tasks":
            paths.append(state.log["feature_dir"] + "/manual-test-plan.md")
    return paths


def run_config(args, request):
    allowed = {"invocation", "context", "write_paths", "checks", "resume", "helper", "planner_artifact"}
    require(request.keys() <= allowed and isinstance(request.get("context"), str) and request["context"].strip(),
            "Supply the invocation and bounded authoritative role context")
    require(len(request["context"]) <= 60_000, "Keep the guest context bounded")
    context = request["invocation"]
    require(isinstance(context, dict) and set(context) == {"role", "trigger_event_id", "attempt"}
            and context["role"] in WRAPPER and type(context["attempt"]) is int, "Supply the logical invocation identity")
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    manifest = {"workspace": str(args.workspace.resolve(strict=True)), "log_ref": args.log,
                "invocation": context, "write_paths": [], "checks": {},
                "claude_bin": binary_path(args.claude_bin, "claude"),
                "claude_skill": str((args.claude_skill or home / "skills/orchestrator-flow").resolve(strict=True)),
                "claude_agents": str((args.claude_agents or home / "agents/orchestrator-flow").resolve(strict=True))}
    ws = Workspace(manifest)
    state, role = ws.state, ws.role
    require(ws.log["task_log_ref"] == args.log and ws.log["workflow_version"] == workflow_version(),
            "Use the authoritative current-version log")
    require(state.config["capability"]["platform"] == "codex", "This route is for a Codex-hosted workflow")
    require(ws.git("rev-parse", "--show-toplevel").replace("\\", "/").casefold() == ws.root.as_posix().casefold(),
            "Supply the consumer Git root")
    require(EXPECTED_ROLE.get(state.status) == role and role in state.starts, "No matching lead is eligible for this turn")
    require(state.starts[role]["trigger_event_id"] == context["trigger_event_id"], "Wrong active invocation trigger")
    require(context["attempt"] == len(state.errors.get(context["trigger_event_id"], [])) + 1
            and state.role_recovery_gate(context) is None, "Invocation attempt or recovery authorization is unavailable")
    require(not state.next_action().startswith("yield_coder_"), "Yield for the required review before continuing Coder")
    ws.assert_ownership()
    delivery = inspect_delivery(ws.root, ws.log)
    require(delivery["delivery"] == "delivered", "Reconcile checkpoints and deliver the recorded assignment before dispatch")
    helper = request.get("helper")
    require(helper is None or helper in HELPER_KIND, "Unknown existing helper category")
    route = state.assignment(state.config, helper or role, context)
    require(route["platform"] == "claude-code" and route["assignment"],
            "This assignment does not select the Claude Code guest route")
    settings_for(route["platform"], route["assignment"])

    paths, checks = request.get("write_paths", []), request.get("checks", {})
    require(isinstance(paths, list) and all(isinstance(ref, str) and path_parts(ref.rstrip("/")) for ref in paths),
            "Supply approved workspace-relative write paths")
    require(isinstance(checks, dict) and all(isinstance(name, str) and name and isinstance(argv, list)
                and argv and all(isinstance(arg, str) and arg and "\0" not in arg for arg in argv)
                for name, argv in checks.items()), "Checks require predefined IDs and exact argument vectors")
    if role == "Planner":
        require(not paths and not checks, "Planner cannot select Coder paths or execute checks")
    elif role != "Coder" or helper:
        require(not paths, "Only the authorized Coder can receive implementation paths")
    requested_artifact = request.get("planner_artifact")
    require(requested_artifact is None or role == "Planner" and not helper,
            "Only a Planner lead can receive a selected specification artifact")
    if not helper and role == "Planner":
        paths = planner_paths(state, context, requested_artifact)
    elif not helper and role == "Coder":
        authorization = state.authorizations.get(state.coding_authorization, {})
        require(authorization.get("kind") == "coding" and authorization.get("decision") == "granted"
                and authorization.get("scope_epoch") == state.scope_epoch, "Coder needs current explicit coding authorization")
        paths = [*paths, ws.log["tasks_ref"]]

    start = state.entries[context["trigger_event_id"]]["details"]
    scope = start.get("work_scope", {"kind": "feature"})
    assurance = state.config["assurance_level"]
    if role in {"Architect", "Reviewer"}:
        stage = "spec" if role == "Architect" else state.stage(scope)
        assurance = state.level(stage, state.review_configurations[context["trigger_event_id"]])
    manifest.update(write_paths=paths, checks=checks, head=ws.head, log_hash=hash_bytes(ws.log_bytes),
                    route=route, assurance=assurance, branch=ws.branch, source=start,
                    artifacts=state.artifacts, approvals=state.approvals, work_scope=scope)
    manifest["helper_routes"] = {category: state.assignment(state.config, category)
                                 for category in HELPER_KIND}
    manifest["codex_bin"] = args.codex_bin or shutil.which("codex")
    manifest["checks"] = {name: checked_command(argv) for name, argv in checks.items()}
    return manifest, ws, HELPER_KIND.get(helper, "lead")


def hash_bytes(value):
    import hashlib
    return hashlib.sha256(value).hexdigest()


def checked_command(argv):
    executable = shutil.which(argv[0]) or argv[0]
    executable = Path(executable)
    require(executable.is_absolute() and executable.is_file() and executable.suffix.casefold() == ".exe",
            "Accepted checks need a native executable name on PATH or an absolute .exe path")
    return [str(executable.resolve(strict=True)), *argv[1:]]


def role_prompt(manifest, kind, request, session):
    role = manifest["invocation"]["role"]
    invoked = {**manifest["invocation"], "context_id": session}
    name = {"lead": role.lower(), "runner": "runner", "explorer": "explorer"}[kind]
    role_source = (Path(manifest["claude_agents"]) / f"flow-{name}.md").read_text(encoding="utf-8-sig")
    if kind != "lead":
        return (f"Execute the bounded Orchestrator Flow {name} assignment. Use only the supplied flow MCP tools. "
                "For a runner actually call run_check once per requested ID. Return concise evidence.\n"
                f"{role_source}\nAccepted request from the lead:\n{request}")
    return (
        f"You are the delegated Claude Code {role} of a Codex-hosted Orchestrator Flow feature.\n"
        f"Your invocation (use verbatim in the return): {json_text(invoked)}\n"
        f"Accepted settings: {json_text(manifest['route'])}. Assurance: {manifest['assurance']}.\n"
        f"Branch/baseline: {json_text(manifest['branch'])}. Scope: {json_text(manifest['work_scope'])}.\n"
        f"Artifacts and approval bases: {json_text(manifest['artifacts'])} / {json_text(manifest['approvals'])}.\n"
        f"Assignment start, including source references: {json_text(manifest['source'])}.\n"
        f"Authoritative history: {manifest['log_ref']}. Owned paths: {json_text(manifest['write_paths'])}.\n"
        f"Helper settings: {json_text(manifest['helper_routes'])}. Approved check IDs: {json_text(list(manifest['checks']))}.\n"
        "Read your installed Claude role contract and assurance guidance using contract; read project guidance using read. "
        "Use the flow MCP tools in place of shell, native Agent, file edits, SendMessage and validation commands. "
        "Use spec (continuing offsets) for current spec bodies, diff/read to inspect actual code, "
        "helper for bounded exploration or check execution with the accepted provider, and publish for producer checkpoints. "
        "Use question for material host questions and progress for short status. These tools cannot grant new authority. "
        "At a coherent gate submit the actual JSON wrapper exactly once with handback. Correct any diagnostic and try again. "
        "If Coder needs a decision or is yielding incomplete work, use coordinate for the existing coding-updated details. "
        "When submission succeeds, finish your turn with a short acknowledgement; the host takes the wrapper from the tool call. "
        "Planner ends the turn at each draft gate. The host handles all approvals and records the log.\n\n"
        f"Native agent instructions:\n{role_source}\n\nAuthoritative context from Orchestrator:\n{request}"
    )


def ready_path(path):
    return path.with_suffix(".ready")


def tool_names(kind, role):
    if kind == "runner":
        return ("run_check",)
    if kind == "explorer":
        return ("read", "files", "spec", "diff", "status")
    tools = ("contract", "read", "files", "spec", "diff", "status",
             "handback", "helper", "progress", "question")
    if role == "Coder":
        return tools + ("write", "remove", "publish", "coordinate")
    return tools + ("write", "publish") if role == "Planner" else tools


def tool_specs(kind, role):
    string = {"type": "string"}
    number = {"type": "integer", "minimum": 0}
    strings = {"type": "array", "items": string, "maxItems": 100}
    wrapper = handoff_schema(role) if kind == "lead" else {"type": "object"}
    coordination = handoff_schema(role, coordination=True) if kind == "lead" and role == "Coder" else {"type": "object"}
    return {name: {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": fields, "required": required, "additionalProperties": False}}
            for name, description, fields, required in (
        ("contract", "Read the indicated installed Claude skill reference.", {"name": string}, ["name"]),
        ("read", "Read a workspace text file in chunks.", {"path": string, "offset": number}, ["path"]),
        ("spec", "Read the specification body in chunks. Set history to true to read Revision History separately.",
         {"path": string, "offset": number, "history": {"type": "boolean"}}, ["path"]),
        ("files", "List current tracked and unignored files.", {"prefix": string}, []),
        ("diff", "Read the actual diff from the recorded feature baseline.", {"path": string, "offset": number}, []),
        ("status", "Inspect the current branch, HEAD and changed-file names.", {}, []),
        ("write", "Create an owned file or replace one exact existing substring.",
         {"path": string, "text": string, "before": string}, ["path", "text"]),
        ("remove", "Remove an explicitly owned Coder implementation file.", {"path": string}, ["path"]),
        ("publish", "Publish the explicitly listed owned files with one subject. Required trailers are added automatically.",
         {"paths": strings, "message": string}, ["paths", "message"]),
        ("handback", "Yield this turn with your actual unchanged role wrapper. A successful handback closes further work.",
         {"wrapper": wrapper}, ["wrapper"]),
        ("coordinate", "Yield incomplete Coder work or ask for a decision using the existing coding-updated details.",
         {"wrapper": coordination}, ["wrapper"]),
        ("helper", "Run an existing bounded helper using its accepted provider, model and effort. "
         "Use explorer for source questions or runner for approved command IDs.",
         {"kind": {"enum": ["explorer", "runner"]}, "request": string, "checks": strings}, ["kind", "request"]),
        ("run_check", "Run only the accepted command assigned to this check ID.", {"check_id": string}, ["check_id"]),
        ("question", "Request a host decision at the next coherent boundary.", {"message": string}, ["message"]),
        ("progress", "Send concise progress to the host.", {"message": string}, ["message"]),
    ) if name in tool_names(kind, role)}


class Tools:
    def __init__(self, path, kind):
        self.path, self.kind = path, kind
        self.manifest = load_object(path)
        self.ws = Workspace(self.manifest)
        require(hash_bytes(self.ws.log_bytes) == self.manifest["log_hash"]
                and self.ws.head == self.manifest["head"], "The workspace changed before guest tools initialized")
        self.specs = tool_specs(kind, self.ws.role)
        self.handed_back = False

    def call(self, name, args):
        from jsonschema import validate
        from jsonschema.exceptions import ValidationError as InputError

        require(name in self.specs, "Tool is unavailable for this role")
        require(not self.handed_back, "This guest has yielded after its validated handback")
        try:
            validate(args, self.specs[name]["inputSchema"])
        except InputError as exc:
            location = ".".join(map(str, exc.absolute_path)) or "arguments"
            detail = exc.message if exc.validator in {"required", "additionalProperties"} else f"violates {exc.validator}"
            raise ValidationError(f"{location}: {detail}") from exc
        stop = Path(self.manifest["stop_path"])
        limit = time.monotonic() + 5
        while not ready_path(self.path).is_file() and not stop.exists() and time.monotonic() < limit:
            time.sleep(0.03)
        require(ready_path(self.path).is_file() and not stop.exists(), "The host has not verified this native session")
        if name in {"question", "progress"}:
            return {"received": True, "message": "The host receives this event. Continue independent approved work or yield."}
        if name in {"contract", "helper"}:
            return getattr(self, name)(**args)
        if name in {"handback", "coordinate"}:
            result = self.ws.validate_return(args["wrapper"])
            self.handed_back = True
            return result
        return getattr(self.ws, name)(**args)

    def contract(self, name):
        name = name.removesuffix(".md")
        require(name in {self.ws.role.lower(), "assurance", "maximum-assurance", "implementation-phases",
                         "workflow-protocol", "workflow-recovery"}, "Contract is outside the role's installed references")
        return (Path(self.manifest["claude_skill"]) / "references" / (name + ".md")).read_text(encoding="utf-8-sig")

    def helper(self, kind, request, checks=()):
        require(not self.ws.delivery_uncertain, "Checkpoint delivery needs Orchestrator reconciliation")
        require(0 < len(request) <= 5000, "Keep helper work bounded")
        require(kind != "runner" or self.ws.role != "Planner", "Planner can only request exploration helpers")
        require((kind == "runner") == bool(checks), "Runner requests must name approved checks")
        approved = self.manifest["checks"]
        require(len(set(checks)) == len(checks) and all(check in approved for check in checks),
                "Permission denied: check is outside the accepted scope")
        category = "helpers" if kind == "runner" else "exploration_helpers"
        route = self.manifest["helper_routes"][category]
        child, session = self.path.with_name(uuid4().hex + ".json"), str(uuid4())
        output = child.with_suffix(".checks")
        manifest = {**self.manifest, "head": self.ws.git("rev-parse", "HEAD"), "write_paths": [],
                    "checks": {key: approved[key] for key in checks}, "check_evidence": str(output)}
        child.write_text(json_text(manifest), encoding="utf-8")
        try:
            prompt = role_prompt(manifest, kind, f"{request}\nCheck IDs: {json_text(list(checks))}", session)
            result = run_helper(manifest, child, kind, route, prompt, session)
            if checks:
                result["checks"] = check_evidence(output, checks)
            return result
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            if isinstance(exc, subprocess.TimeoutExpired):
                Path(self.manifest["stop_path"]).touch()
            raise ValidationError(f"{route['platform']} {kind} helper blocked: {clipped(str(exc), 700)}. "
                                  "Return the blocker to Orchestrator for the existing coordinated fallback.") from exc
        finally:
            for file in (child, ready_path(child), output):
                file.unlink(missing_ok=True)


def run_helper(manifest, path, kind, route, prompt, session):
    provider, settings = route["platform"], route["assignment"]
    env = authentic_environment(provider)
    if provider == "codex":
        require(manifest.get("codex_bin"), "The local Codex CLI is missing")
        manifest["codex_bin"] = binary_path(manifest["codex_bin"], "codex")
        ready_path(path).touch(exist_ok=False)
        with tempfile.TemporaryDirectory(prefix="flow-helper-") as cwd:
            return codex_helper(manifest, path, kind, settings, prompt, cwd, env)
    require(provider == "claude-code", f"Helper provider {provider!r} is unavailable")
    argv, names = claude_command(manifest, path, kind, settings, session,
                                 tool_names(kind, manifest["invocation"]["role"]))
    process = subprocess.Popen(argv, cwd=manifest["workspace"], env=env, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        output, _, observed = claude_turn(process, prompt, session, settings, names,
                                          ready_path(path), Path(manifest["stop_path"]).exists, lambda *_a, **_k: None, 220)
    finally:
        if process.poll() is None:
            Path(manifest["stop_path"]).touch()
    return {"provider": provider, "session": session, **observed, "report": clipped(output["report"], 6000)}


def check_evidence(output, expected):
    actual = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()] if output.exists() else []
    require({record["check_id"] for record in actual} == set(expected),
            "Helper completed without executing the requested checks")
    return actual


def serve(path, kind):
    tools = Tools(path, kind)
    for line in sys.stdin.buffer:
        message = json.loads(line)
        if "id" not in message:  # MCP notifications are unacknowledged.
            continue
        method = message["method"]
        response = {"jsonrpc": "2.0", "id": message["id"]}
        if method == "initialize":
            version = message.get("params", {}).get("protocolVersion", "2024-11-05")
            response["result"] = {"protocolVersion": version, "capabilities": {"tools": {}},
                                  "serverInfo": {"name": "flow", "version": "1"}}
        elif method == "tools/list":
            response["result"] = {"tools": list(tools.specs.values())}
        elif method == "tools/call":
            try:
                params = message["params"]
                value = tools.call(params["name"], params.get("arguments") or {})
                if params["name"] == "run_check" and tools.manifest.get("check_evidence"):
                    with Path(tools.manifest["check_evidence"]).open("a", encoding="utf-8") as evidence:
                        evidence.write(json_text({"check_id": params["arguments"]["check_id"],
                                                  "exit_code": value["exit_code"]}) + "\n")
                text = value if isinstance(value, str) else json_text(value)
                response["result"] = {"content": [{"type": "text", "text": text}]}
            except Exception as exc:  # Report tool failure in-protocol, without a traceback or input dump.
                response["result"] = {"isError": True, "content": [{"type": "text", "text": clipped(str(exc), 900)}]}
        elif method == "ping":
            response["result"] = {}
        else:
            response["error"] = {"code": -32601, "message": "Unsupported MCP method"}
        print(json_text(response), flush=True)


def run(args):
    require(os.name == "nt", "Verified Claude guest process containment is currently available on Windows only")
    request = load_object(args.request)
    manifest, ws, kind = run_config(args, request)
    require(not any(path.resolve().is_relative_to(ws.root) for path in (args.request, args.control)),
            "Keep the temporary request and stop control outside the consumer checkout")
    handle = request.get("resume")
    binding = {"workspace": manifest["workspace"], "feature": ws.log["feature"],
               "invocation": ws.invocation, "route": manifest["route"]}
    if handle is not None:
        require(kind == "lead" and isinstance(handle, dict) and handle.get("binding") == binding,
                "Resume handle must match the workspace, logical invocation and accepted settings")
        session = str(UUID(handle["session"]))
    else:
        session = str(uuid4())
    handle_out = {"session": session, "binding": binding}
    env = authentic_environment("claude-code")
    args.control.mkdir()
    stop_path = args.control.resolve(strict=True) / "stop"

    def report(event, **fields):
        if event == "helper_completed" and "session" in fields:
            fields["helper_session"] = fields.pop("session")
        if event == "started" and kind == "lead":
            fields["resume"] = handle_out
        print(json_text({"event": event, "session": session, "invocation": ws.invocation, **fields}), flush=True)

    with tempfile.TemporaryDirectory(prefix="flow-guest-") as temp:
        path = Path(temp) / "turn.json"
        manifest["stop_path"] = str(stop_path)
        evidence_file = path.with_suffix(".checks")
        if kind == "runner":
            require(manifest["checks"], "Runner requests must name approved checks")
            manifest["check_evidence"] = str(evidence_file)
        path.write_text(json_text(manifest), encoding="utf-8")
        with Job() as job:
            try:
                verify_sign_in("claude-code", manifest["claude_bin"], manifest["workspace"], env)
                if stop_path.exists():
                    raise InterruptedError("Guest stop requested")
                argv, names = claude_command(manifest, path, kind, manifest["route"]["assignment"], session,
                                             tool_names(kind, ws.role), resume=handle is not None)
                prompt = role_prompt(manifest, kind, request["context"], session)
                if kind == "runner":
                    prompt += "\nCheck IDs: " + json_text(list(manifest["checks"]))
                with ExitStack() as streams:
                    process = start_contained(job, argv, ws.root, env)
                    for pipe in (process.stdin, process.stdout, process.stderr):
                        streams.callback(pipe.close)
                    try:
                        result, turn, observed = claude_turn(process, prompt, session, manifest["route"]["assignment"],
                                                            names, ready_path(path), stop_path.exists, report, args.timeout,
                                                            expect_handback=kind == "lead")
                    finally:
                        job.stop()
                report("quiescent", active_processes=0)
            except (InterruptedError, TimeoutError, KeyboardInterrupt) as exc:
                job.stop()
                report("stopped", active_processes=0, reason=str(exc))
                return 2
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
                job.stop()
                report("blocked", active_processes=0, reason=clipped(str(exc), 900))
                return 1
        if kind != "lead":
            checks = check_evidence(evidence_file, manifest["checks"]) if kind == "runner" else []
            report("helper_return", turn=turn, observed=observed, report=result["report"], checks=checks)
            return 0
        actual = result.get("context", result.get("invocation"))
        require(actual == {**ws.invocation, "context_id": session}, "Role return does not match the Claude session and invocation")
        require(ws.log_path.read_bytes() == ws.log_bytes, "Authoritative history changed during guest execution; reconcile the return")
        if inspect_delivery(ws.root, ws.log)["delivery"] != "delivered":
            report("unrecorded_return", turn=turn, observed=observed, resume=handle_out, wrapper=result)
            report("blocked", reason="Reconcile producer checkpoint delivery before recording or continuing")
            return 1
        candidate = prepare_handoff(ws.log, result)
        validate_workspace(replay(candidate), ws.root)
        report("handoff", turn=turn, observed=observed, resume=handle_out, wrapper=result)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    launch = commands.add_parser("run")
    launch.add_argument("--workspace", type=Path, required=True)
    launch.add_argument("--log", required=True, help="Workspace-relative authoritative task log")
    launch.add_argument("--request", type=Path, required=True, help="Temporary Codex-authored assignment context JSON")
    launch.add_argument("--control", type=Path, required=True, help="Fresh temporary directory for a stop request")
    launch.add_argument("--claude-bin")
    launch.add_argument("--codex-bin")
    launch.add_argument("--claude-skill", type=Path)
    launch.add_argument("--claude-agents", type=Path)
    launch.add_argument("--timeout", type=int, default=900)
    stop = commands.add_parser("stop")
    stop.add_argument("--control", type=Path, required=True)
    tools = commands.add_parser("_tools")
    tools.add_argument("path", type=Path)
    tools.add_argument("kind", choices=("lead", "explorer", "runner"))
    args = parser.parse_args()
    try:
        if args.command == "_tools":
            serve(args.path, args.kind)
        elif args.command == "stop":
            (args.control / "stop").touch()
            print(json_text({"event": "stop_requested", "message": "Await the running supervisor's stopped result."}))
        else:
            require(args.timeout > 0, "Timeout must be positive")
            return run(args)
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json_text({"event": "blocked", "reason": clipped(str(exc), 900)}), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

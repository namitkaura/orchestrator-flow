"""Claude-hosted Codex guest launcher: role settings, authentic returns, controls and recording."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from flow_fixtures import Flow

CLAUDE = Path(__file__).resolve().parents[1] / ".claude/skills/orchestrator-flow"
sys.path.insert(0, str(CLAUDE / "scripts"))
import claude_log
import codex_guest
from codex_app_server import AppServer

EXIT_CODE_RULE = "under PowerShell end the command with `; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`"
CODEX = {"provider": "codex", "model": "gpt-6-luna", "reasoning_effort": "medium"}


class Scripted(AppServer):
    """An App Server double that answers each client message from a script."""

    def __init__(self, workspace, cancelled, on_request, turns, served_model=None):
        super().__init__("codex", workspace, {}, cancelled, on_request)
        self.sent, self.turns, self.served_model, self.count = [], list(turns), served_model, 0

    def __enter__(self):
        self.process = SimpleNamespace(poll=lambda: 0)
        return self

    def __exit__(self, *exc):
        return False

    def push(self, *messages):
        for message in messages:
            self.lines.put((json.dumps(message) + "\n").encode("utf-8"))

    def send(self, **message):
        self.sent.append(message)
        method, params = message.get("method"), message.get("params", {})
        if method == "initialize":
            self.push({"id": message["id"], "result": {}})
        elif method == "account/read":
            self.push({"id": message["id"], "result": {"account": {"type": "chatgpt"}}})
        elif method in {"thread/start", "thread/resume"}:
            sandbox = {"type": codex_guest.SANDBOXES[params["sandbox"]], "networkAccess": False}
            self.push({"id": message["id"], "result": {
                "thread": {"id": params.get("threadId", "thread-1")}, "cwd": params["cwd"],
                "model": self.served_model or params.get("model"), "modelProvider": "openai",
                "reasoningEffort": params["config"].get("model_reasoning_effort"),
                "approvalPolicy": params["approvalPolicy"], "approvalsReviewer": params["approvalsReviewer"], "sandbox": sandbox}})
        elif method == "turn/start":
            self.count += 1
            turn = f"turn-{self.count}"
            self.push({"id": message["id"], "result": {"turn": {"id": turn, "status": "inProgress"}}},
                      *self.turns.pop(0)(params["threadId"], turn))
        elif method == "turn/steer":
            self.push({"id": message["id"], "result": {"turnId": params["expectedTurnId"]}})


def item(thread, turn, value):
    return {"method": "item/completed", "params": {"threadId": thread, "turnId": turn, "item": value}}


def final(text):
    return lambda thread, turn: [item(thread, turn, {"type": "agentMessage", "phase": "final_answer", "text": text}),
                                 completed(thread, turn)]


def completed(thread, turn, status="completed"):
    return {"method": "turn/completed", "params": {"threadId": thread, "turn": {"id": turn, "status": status}}}


class Launch:
    """Run the launcher against a scripted App Server in a temporary workspace."""

    def __init__(self, test, log, request):
        self.temp = tempfile.TemporaryDirectory()
        test.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "skill").mkdir()
        (self.root / "skill/SKILL.md").write_text("Codex skill", encoding="utf-8")
        (self.root / "task_log.json").write_text(json.dumps(log), encoding="utf-8")
        (self.root / "request.json").write_text(json.dumps(request), encoding="utf-8")
        self.args = SimpleNamespace(workspace=self.root, log="task_log.json", request=str(self.root / "request.json"),
                                    stop_file=self.root / "stop", steer_file=self.root / "steer", codex_bin=None,
                                    claude_bin=None, codex_skill=self.root / "skill")

    def __call__(self, *turns, served_model=None):
        servers = []

        def launch(binary, workspace, env, cancelled, on_request):
            servers.append(Scripted(workspace, cancelled, on_request, turns, served_model))
            return servers[-1]

        output = StringIO()
        with patch("codex_guest.native_cli", return_value=("codex", {})), patch(
                "codex_guest.AppServer", side_effect=launch), redirect_stdout(output):
            code = codex_guest.launch(self.args)
        self.server = servers[-1] if servers else None
        self.events = [json.loads(line) for line in output.getvalue().splitlines()]
        return code, self.events[-1]

    def sent(self, method):
        return [message for message in self.server.sent if message.get("method") == method]


def codex_planner_flow():
    flow = Flow(platform="claude-code")
    flow.log["workflow_version"] = "2.2.0"
    flow.override("/capability/roles/planner", CODEX)
    return flow


class LeadLaunchTests(unittest.TestCase):
    def planner(self):
        flow = codex_planner_flow()
        previous = deepcopy(flow.log)
        wrapper = flow.spec_output("requirements")
        invocation = codex_guest.identity(wrapper["context"])
        return Launch(self, previous, {"invocation": invocation, "context": "Draft requirements."}), wrapper, previous

    def test_writer_uses_full_access_without_prompts_and_returns_the_actual_validated_wrapper(self):
        launch, wrapper, previous = self.planner()
        code, outcome = launch(final(json.dumps(wrapper)))
        self.assertEqual(code, 0)
        start = launch.sent("thread/start")[0]["params"]
        self.assertEqual((start["sandbox"], start["approvalPolicy"], start["approvalsReviewer"]),
                         ("danger-full-access", "on-request", "user"))
        self.assertEqual((start["model"], start["config"]["model_reasoning_effort"]), ("gpt-6-luna", "medium"))
        tools = start["config"]["mcp_servers.orchestrator_flow"]
        self.assertEqual(tools["args"][2], "_tools")
        text = launch.sent("turn/start")[0]["params"]["input"][0]["text"]
        self.assertIn('"context_id": "thread-1"', text)
        self.assertIn("spec-change-wrapper", text)
        self.assertEqual(outcome["event"], "handoff")
        self.assertTrue(outcome["validated"])
        self.assertEqual(outcome["wrapper"], wrapper)
        self.assertEqual(outcome["resume"], {"feature": "example", "role": "Planner", "trigger_event_id": "1",
                                             "thread": "thread-1"})
        self.assertEqual(outcome["observed"], {"model": "gpt-6-luna", "effort": "medium"})
        self.assertEqual(json.loads((launch.root / "task_log.json").read_text()), previous)

    def test_review_roles_run_in_the_read_only_sandbox(self):
        flow = Flow(platform="claude-code").finish_spec()
        flow.log["workflow_version"] = "2.2.0"
        flow.override("/capability/roles/architect", CODEX)
        flow.start_review("spec")
        previous = deepcopy(flow.log)
        wrapper = flow.review_output("spec")
        launch = Launch(self, previous, {"invocation": codex_guest.identity(wrapper["context"]), "context": "Review."})
        code, outcome = launch(final(json.dumps(wrapper)))
        self.assertEqual(code, 0)
        self.assertEqual(launch.sent("thread/start")[0]["params"]["sandbox"], "read-only")
        self.assertIn("access-denied error from your own sandbox is an environment limit",
                      json.dumps(launch.sent("turn/start")[0]["params"]))
        self.assertTrue(outcome["validated"])

    def test_warnings_follow_native_scope_and_evidence_stays_turn_scoped(self):
        launch, wrapper, _ = self.planner()

        def warned(thread, turn):
            return [{"method": "warning", "params": {"message": "server-wide"}},
                    {"method": "warning", "params": {"threadId": None, "message": "also server-wide"}},
                    {"method": "warning", "params": {"threadId": thread, "message": "this thread"}},
                    {"method": "guardianWarning", "params": {"threadId": thread, "message": "guardian for this thread"}},
                    {"method": "warning", "params": {"threadId": "other", "message": "foreign warning"}},
                    {"method": "guardianWarning", "params": {"threadId": "other", "message": "foreign guardian"}},
                    item(thread, "other-turn", {"type": "commandExecution", "command": "foreign", "status": "completed"}),
                    item(thread, "other-turn", {"type": "agentMessage", "phase": "final_answer", "text": "foreign answer"}),
                    completed("other", turn, "failed"), completed(thread, "other-turn", "failed"),
                    *final(json.dumps(wrapper))(thread, turn)]

        code, outcome = launch(warned)
        self.assertEqual((code, outcome["event"]), (0, "handoff"))
        self.assertEqual(outcome["wrapper"], wrapper)
        self.assertEqual([e["message"] for e in launch.events if e["event"] == "warning"],
                         ["server-wide", "also server-wide", "this thread", "guardian for this thread"])
        self.assertFalse(any(e["event"] == "command" for e in launch.events))

    def test_resume_handle_continues_the_same_thread_only_for_the_same_assignment(self):
        launch, wrapper, _ = self.planner()
        request = json.loads((launch.root / "request.json").read_text())
        for handle, resumed in (({"feature": "example", "role": "Planner", "trigger_event_id": "1", "thread": "kept"}, True),
                                ({"feature": "example", "role": "Planner", "trigger_event_id": "9", "thread": "other"}, False)):
            with self.subTest(resumed=resumed):
                (launch.root / "request.json").write_text(json.dumps({**request, "resume": handle}))
                code, outcome = launch(final(json.dumps(wrapper)))
                self.assertEqual(code, 0)
                self.assertEqual(bool(launch.sent("thread/resume")), resumed)
                self.assertEqual(outcome["thread"], "kept" if resumed else "thread-1")

    def test_only_the_dispatched_turns_actual_final_message_counts_and_diagnostics_get_correction_turns(self):
        launch, wrapper, _ = self.planner()

        def foreign_and_prose(thread, turn):
            return [item(thread, "other-turn", {"type": "agentMessage", "phase": "final_answer", "text": json.dumps(wrapper)}),
                    item(thread, turn, {"type": "agentMessage", "phase": "final_answer", "text": "Done, all good."}),
                    completed(thread, turn)]

        wrong_attempt = {**wrapper, "context": {**wrapper["context"], "attempt": 2}}
        code, outcome = launch(foreign_and_prose, final(json.dumps(wrong_attempt)), final(json.dumps(wrapper)))
        self.assertEqual(code, 0)
        corrections = [e for e in launch.events if e["event"] == "correction_requested"]
        self.assertEqual(len(corrections), 2)
        self.assertIn("not JSON", corrections[0]["diagnostic"])
        self.assertIn("attempt 1", corrections[1]["diagnostic"])
        self.assertEqual(len(launch.sent("turn/start")), 3)
        self.assertEqual(outcome["wrapper"], wrapper)

    def test_completed_turns_without_an_applicable_return_do_not_advance(self):
        launch, wrapper, _ = self.planner()
        invalid = {**wrapper, "summary": None}
        code, outcome = launch(*[final(json.dumps(invalid))] * (codex_guest.CORRECTIONS + 1))
        self.assertEqual(code, 1)
        self.assertEqual(outcome["event"], "handoff")
        self.assertFalse(outcome["validated"])
        self.assertEqual(outcome["wrapper"], invalid)
        self.assertIn("invalid_native_output", outcome["diagnostic"])
        code, outcome = launch(*[lambda thread, turn: [completed(thread, turn)]] * (codex_guest.CORRECTIONS + 1))
        self.assertEqual((code, outcome["event"]), (1, "blocked"))
        self.assertIn("without a final message", outcome["message"])

    def test_approval_requests_are_declined_and_surfaced_while_the_own_helper_tool_is_allowed(self):
        launch, wrapper, _ = self.planner()

        def requests(thread, turn):
            return [{"id": "a", "method": "item/commandExecution/requestApproval",
                     "params": {"threadId": thread, "turnId": turn, "command": "git push --force"}},
                    {"id": "b", "method": "mcpServer/elicitation/request",
                     "params": {"threadId": thread, "serverName": "orchestrator_flow", "_meta": {"codex_approval_kind": "mcp_tool_call"}}},
                    {"id": "c", "method": "mcpServer/elicitation/request",
                     "params": {"threadId": thread, "serverName": "other", "message": "Allow other tool?",
                                "_meta": {"codex_approval_kind": "mcp_tool_call"}}},
                    {"id": "d", "method": "item/tool/requestUserInput",
                     "params": {"threadId": thread, "turnId": turn, "questions": [{"id": "q", "header": "h", "question": "Which?"}]}},
                    *final(json.dumps(wrapper))(thread, turn)]

        code, outcome = launch(requests)
        self.assertEqual(code, 0)
        replies = {m["id"]: m.get("result", m.get("error")) for m in launch.server.sent if m.get("id") in {"a", "b", "c", "d"}}
        self.assertEqual(replies, {"a": {"decision": "decline"}, "b": {"action": "accept", "content": {}},
                                   "c": {"action": "decline"}, "d": {"answers": {}}})
        self.assertEqual([r["detail"] for r in outcome["declined_requests"]], ["git push --force", "Allow other tool?", "Which?"])
        self.assertEqual(sum(e["event"] == "request_declined" for e in launch.events), 3)

    def test_settings_are_checked_before_work_and_a_reroute_cannot_satisfy_the_assignment(self):
        launch, wrapper, _ = self.planner()
        code, outcome = launch(served_model="other-model")
        self.assertEqual((code, outcome["event"]), (1, "blocked"))
        self.assertTrue(outcome["settings_mismatch"])
        self.assertEqual(launch.sent("turn/start"), [])

        def rerouted(thread, turn):
            return [{"method": "model/rerouted", "params": {"threadId": thread, "turnId": turn, "toModel": "other-model"}},
                    *final(json.dumps(wrapper))(thread, turn)]

        code, outcome = launch(rerouted)
        self.assertEqual(code, 1)
        self.assertTrue(outcome["validated"])
        self.assertTrue(outcome["settings_mismatch"])
        self.assertEqual(outcome["observed"]["model"], "other-model")
        self.assertIn("other-model", " ".join(outcome["notices"]))
        output = launch.root / "launch.output"
        output.write_text("".join(json.dumps(event) + "\n" for event in launch.events), encoding="utf-8")
        printed = StringIO()
        with redirect_stdout(printed):
            self.assertEqual(claude_log.main(["record-return", "--log", str(launch.root / "task_log.json"),
                                              "--guest-output", str(output)]), 0)
        self.assertIn("observed model other-model, recorded gpt-6-luna", json.loads(printed.getvalue())["capability_note"])

    def test_stop_and_steer_controls_act_on_the_active_turn(self):
        launch, wrapper, _ = self.planner()

        def steer(thread, turn):
            launch.args.steer_file.write_text("Yield at your next coherent step.", encoding="utf-8")
            return final(json.dumps(wrapper))(thread, turn)

        code, _ = launch(steer)
        self.assertEqual(code, 0)
        sent = launch.sent("turn/steer")[0]["params"]
        self.assertEqual((sent["expectedTurnId"], sent["input"][0]["text"]), ("turn-1", "Yield at your next coherent step."))
        self.assertFalse(launch.args.steer_file.exists())

        def hang(thread, turn):
            launch.args.stop_file.touch()
            return []

        code, outcome = launch(hang)
        self.assertEqual((code, outcome["event"]), (2, "stopped"))
        self.assertEqual(outcome["turn_status"], "interrupted")

    def test_assignment_must_select_codex_and_coder_needs_current_authorization(self):
        flow = Flow(platform="claude-code")
        flow.log["workflow_version"] = "2.2.0"
        launch = Launch(self, flow.log, {"invocation": codex_guest.identity(flow.context("Planner")), "context": "x"})
        code, outcome = launch()
        self.assertEqual((code, outcome["event"]), (1, "blocked"))
        self.assertIn("does not select Codex", outcome["message"])
        flow.override("/capability/roles/coder", CODEX)
        coder = {"role": "Coder", "trigger_event_id": "1", "attempt": 1}
        launch = Launch(self, flow.log, {"invocation": coder, "context": "x"})
        code, outcome = launch()
        self.assertIn("coding authorization", outcome["message"])


class HelperTests(unittest.TestCase):
    def test_coordinated_codex_helper_returns_bounded_command_evidence(self):
        flow = Flow(platform="claude-code")
        flow.log["workflow_version"] = "2.2.0"
        flow.override("/capability/roles/helpers", {"provider": "codex", "model": "gpt-6-luna", "reasoning_effort": "low"})
        launch = Launch(self, flow.log, {"helper": "helpers", "context": "Run python -B test_x.py."})

        def check(thread, turn):
            return [item(thread, turn, {"type": "commandExecution", "status": "failed", "command": "python -B test_x.py",
                                        "exitCode": 7, "aggregatedOutput": "assertion failed"}),
                    *final("The check failed with exit 7.")(thread, turn)]

        code, outcome = launch(check)
        self.assertEqual(code, 0)
        start = launch.sent("thread/start")[0]["params"]
        self.assertEqual((start["sandbox"], start["approvalPolicy"], start["ephemeral"]), ("workspace-write", "never", True))
        self.assertFalse(start["config"]["sandbox_workspace_write"]["network_access"])
        self.assertEqual(outcome["event"], "helper_return")
        self.assertEqual(outcome["commands"][0]["exit_code"], 7)
        self.assertEqual(outcome["report"], "The check failed with exit 7.")

    def test_codex_helper_turn_text_keeps_helper_rules_without_naming_the_workflow(self):
        # Codex matches skills by description, so naming the workflow would pull in the Orchestrator's skill.
        rules = {"exploration_helpers": ("read-only", "cite file and line evidence"),
                 "helpers": ("Run the lead's exact checks", "actual exit statuses", EXIT_CODE_RULE)}
        for category, expected in rules.items():
            with self.subTest(category=category):
                codex = {"provider": "codex", "model": "gpt-6-luna", "reasoning_effort": "low"}
                flow = Flow(platform="claude-code", exploration_helpers=codex.copy())
                flow.log["workflow_version"] = "2.2.0"
                flow.override("/capability/roles/helpers", codex.copy())
                launch = Launch(self, flow.log, {"helper": category, "context": "The lead's request."})
                code, _ = launch(final("Done."))
                self.assertEqual(code, 0)
                text = json.dumps(launch.sent("turn/start")[0]["params"])
                self.assertNotIn("Orchestrator Flow", text)
                for rule in (*expected, "Do not intentionally edit project files or publish", "The lead's request."):
                    self.assertIn(rule, text)
                if EXIT_CODE_RULE not in expected:
                    self.assertNotIn("LASTEXITCODE", text)

    def test_guest_helper_tool_routes_each_kind_to_its_current_accepted_provider(self):
        flow = Flow(platform="claude-code", exploration_helpers={"model": "haiku", "reasoning_effort": "medium"})
        flow.log["workflow_version"] = "2.2.0"
        flow.override("/capability/roles/helpers", {"provider": "codex", "model": "gpt-6-luna", "reasoning_effort": "low"})
        routes = {"explorer": {"model": "haiku", "reasoning_effort": "medium"}, "runner": {"model": "gpt-6-luna", "reasoning_effort": "low"}}
        calls = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                 {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "helper", "arguments": {"kind": "explorer", "request": "Find X."}}},
                 {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "helper", "arguments": {"kind": "runner", "request": "Run Y."}}},
                 {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "helper", "arguments": {"kind": "runner", "request": "Run Z."}}},
                 {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "other", "arguments": {"kind": "runner", "request": "Run Z."}}}]
        with tempfile.TemporaryDirectory() as temp:
            scratch = Path(temp)
            (scratch / "task_log.json").write_text(json.dumps(flow.log), encoding="utf-8")
            stdin = SimpleNamespace(buffer=BytesIO("".join(json.dumps(c) + "\n" for c in calls).encode()))
            output = StringIO()

            def runner(*args):
                (scratch / "helper-stop").touch()  # A stop request refuses later helper calls.
                return {"turn_status": "completed", "settings_mismatch": False, "provider": "codex"}

            with patch("codex_guest.claude_helper", return_value={"turn_status": "completed", "provider": "claude-code"}) as claude, \
                    patch("codex_guest.codex_helper", side_effect=runner) as codex, patch("sys.stdin", stdin), redirect_stdout(output):
                codex_guest.serve(scratch / "task_log.json", scratch, scratch, None, None, CLAUDE)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4, 5, 6])
        self.assertEqual(replies[1]["result"]["tools"][0]["inputSchema"]["properties"]["kind"]["enum"], ["runner", "explorer"])
        self.assertEqual(claude.call_args.args[1:4], ("explorer", routes["explorer"], "Find X."))
        self.assertEqual(codex.call_args.args[1:4], ("runner", routes["runner"], "Run Y."))
        self.assertFalse(replies[2]["result"]["isError"])
        self.assertTrue(replies[4]["result"]["isError"])
        self.assertIn("stopping", replies[4]["result"]["content"][0]["text"])
        self.assertEqual(replies[5]["result"]["content"][0]["text"], "Unknown tool; use helper.")
        self.assertFalse((scratch / "helper-running").exists())

    def test_claude_helper_uses_the_native_agent_with_accepted_settings_and_no_edit_tools(self):
        stream = [{"type": "system", "subtype": "init"},
                  {"type": "assistant", "message": {"model": "claude-haiku-5-5", "content": []}},
                  {"type": "result", "is_error": False, "result": "Observed marker at README.md:4.",
                   "permission_denials": [{"tool_name": "Write"}]}]
        script = "import sys; sys.stdin.read(); print('\\n'.join(sys.argv[1:]))"
        launched = []

        def popen(argv, **kwargs):
            launched.append(argv)
            return codex_guest_popen([sys.executable, "-c", script, *map(json.dumps, stream)], **kwargs)

        auth = SimpleNamespace(returncode=0, stdout=json.dumps({"loggedIn": True, "authMethod": "claude.ai"}))
        with patch("codex_guest.native_cli", return_value=("claude", {})), patch(
                "codex_guest.subprocess.run", return_value=auth), patch("codex_guest.subprocess.Popen", side_effect=popen):
            report = codex_guest.claude_helper(None, "explorer", {"model": "haiku", "reasoning_effort": "medium"}, "Find the marker.",
                                               Path.cwd(), CLAUDE, lambda: False)
        argv = launched[0]
        self.assertEqual(argv[argv.index("--agent") + 1], "flow-explorer")
        self.assertEqual((argv[argv.index("--model") + 1], argv[argv.index("--effort") + 1]), ("haiku", "medium"))
        self.assertIn("Edit", argv[argv.index("--disallowedTools") + 1].split(","))
        self.assertTrue({"Bash", "PowerShell"} <= set(argv[argv.index("--allowedTools") + 1].split(",")))
        self.assertEqual(report["models"], ["claude-haiku-5-5"])
        self.assertEqual((report["turn_status"], report["report"]), ("completed", "Observed marker at README.md:4."))
        self.assertEqual(report["permission_denials"], ["Write"])
        self.assertFalse(report["settings_mismatch"])

    def test_claude_helper_model_is_checked_against_the_accepted_assignment(self):
        cases = (("haiku", ["claude-haiku-5-5"], False, 0), ("claude-haiku-5-5", ["Claude-Haiku-5-5"], False, 1),
                 ("haiku", ["claude-sonnet-5-5"], True, 1), ("platform_default", ["claude-sonnet-5-5"], False, 0))
        for requested, served, mismatch, notices in cases:
            with self.subTest(requested=requested, served=served):
                result = codex_guest.claude_model_check(requested, served)
                self.assertEqual((result[0], len(result[1])), (mismatch, notices))


codex_guest_popen = codex_guest.subprocess.Popen


class GuestRecordingTests(unittest.TestCase):
    def test_flagged_review_return_cannot_satisfy_the_gate_until_the_substitution_is_accepted(self):
        flow = Flow(platform="claude-code").finish_spec()
        flow.log["workflow_version"] = "2.2.0"
        flow.override("/capability/roles/architect", CODEX)
        flow.start_review("spec")
        previous = deepcopy(flow.log)
        wrapper = flow.review_output("spec")
        launch = Launch(self, previous, {"invocation": codex_guest.identity(wrapper["context"]), "context": "Review."})

        def rerouted(thread, turn):
            return [{"method": "model/rerouted", "params": {"threadId": thread, "turnId": turn, "toModel": "other-model"}},
                    *final(json.dumps(wrapper))(thread, turn)]

        code, outcome = launch(rerouted)
        self.assertEqual(code, 1)
        self.assertTrue(outcome["validated"] and outcome["settings_mismatch"])
        log, output = launch.root / "task_log.json", launch.root / "launch.output"
        output.write_text("".join(json.dumps(event) + "\n" for event in launch.events), encoding="utf-8")
        before = log.read_bytes()
        argv = ["record-return", "--log", str(log), "--guest-output", str(output)]
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            self.assertEqual(claude_log.main(argv), 1)
        self.assertIn("settings_mismatch", stderr.getvalue())
        self.assertIn("--accept-substitution", stderr.getvalue())
        self.assertEqual(log.read_bytes(), before)
        capability = previous["capability"]
        accepted = {**capability, "acknowledged_limitations": [*capability["acknowledged_limitations"],
                                                               "Architect review served by other-model."]}
        acceptance = {"actor": "User", "requestor": "User", "event": "user-override", "details": {
            "changes": [{"target": "/capability", "previous": capability, "new": accepted}],
            "rationale": "The user accepted the substituted model for this review.",
            "user_statement": "Accept the other-model review."}}
        stdin = SimpleNamespace(buffer=BytesIO(json.dumps(acceptance).encode("utf-8")))
        with patch("sys.stdin", stdin), redirect_stdout(StringIO()):
            self.assertEqual(claude_log.main(["append-entry", "--log", str(log)]), 0)
        printed = StringIO()
        with redirect_stdout(printed):
            self.assertEqual(claude_log.main([*argv, "--accept-substitution"]), 0)
        summary = json.loads(printed.getvalue())
        self.assertEqual((summary["recorded"]["event"], summary["status"]), ("spec-reviewed", "spec_approved"))
        self.assertIn("observed model other-model, recorded gpt-6-luna", summary["capability_note"])
        self.assertEqual(json.loads(log.read_text())["history"][-1]["spec_review_wrapper"], wrapper)

    def test_record_return_reads_the_finished_launch_output_once(self):
        flow = codex_planner_flow()
        previous = deepcopy(flow.log)
        wrapper = flow.spec_output("requirements")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            log, output = root / "task_log.json", root / "launch.output"
            log.write_text(json.dumps(previous), encoding="utf-8")
            output.write_text(json.dumps({"event": "started", "thread": "thread-1"}) + "\n", encoding="utf-8")
            argv = ["record-return", "--log", str(log), "--guest-output", str(output)]
            stderr = StringIO()
            with patch("sys.stderr", stderr):
                self.assertEqual(claude_log.main(argv), 1)
            self.assertIn("no_completed_report", stderr.getvalue())
            with output.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"event": "handoff", "wrapper": wrapper, "validated": True, "thread": "thread-1",
                                         "observed": {"model": "gpt-6-luna", "effort": "medium"}}) + "\n")
            printed = StringIO()
            with redirect_stdout(printed):
                self.assertEqual(claude_log.main(argv), 0)
            summary = json.loads(printed.getvalue())
            self.assertEqual((summary["source"], summary["agent_id"]), ("codex_guest", "thread-1"))
            self.assertEqual(summary["recorded"]["event"], "spec-updated")
            self.assertNotIn("capability_note", summary)
            self.assertEqual(json.loads(log.read_text())["history"][-1]["spec_change_wrapper"], wrapper)
            stderr = StringIO()
            with patch("sys.stderr", stderr):
                self.assertEqual(claude_log.main(argv), 1)
            self.assertIn("already_recorded", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()

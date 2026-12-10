"""Shared version and provider semantics, plus guest attribution and stop guards."""
from copy import deepcopy
from contextlib import nullcontext, redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from threading import Event, Thread
from types import SimpleNamespace
from unittest.mock import Mock, patch

from flow_fixtures import Flow

ROOT = Path(__file__).resolve().parents[1] / ".codex/skills/orchestrator-flow"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codex-hosted")]
from codex_app_server import AppServer
from guest_native import claude_command, codex_helper, helper_turn, models_differ, native_turn
from guest import HELPERS, handback, identity, main as guest_main, run as run_guest, serve
from validate_orchestrator_artifacts import prepare_handoff, prepare_version_advance
from workflow_artifacts import ValidationError, validate_capability, workflow_version
from workflow_protocol import replay, resume_action

EXIT_CODE_RULE = "under PowerShell end the command with `; if ($?) { exit 0 } elseif ($LASTEXITCODE) { exit $LASTEXITCODE } else { exit 1 }`"


class VersionAndProviderTests(unittest.TestCase):
    def test_advancement_preserves_approved_history_and_requires_delivered_quiescent_boundary(self):
        flow = Flow()
        flow.spec_output("requirements")
        flow.approve("requirements")
        flow.log["workflow_version"] = "2.1.3"
        old = flow.log
        before = deepcopy(old)
        pending = resume_action(old, {"delivery": "uncommitted"}, reader_version="2.2.0")
        self.assertNotIn("version_action", pending)
        ready = resume_action(old, {"delivery": "delivered"}, reader_version="2.2.0")
        self.assertEqual(ready["version_action"], "advance_workflow_version")
        active = resume_action(Flow(version="2.0.0").log, {"delivery": "delivered", "invocation": "running"}, reader_version="2.2.0")
        self.assertNotIn("version_action", active)
        new = prepare_version_advance(old, "2.2.0")
        self.assertEqual(old, before)
        self.assertEqual(new["history"][:-1], old["history"])
        self.assertEqual(new["history"][-1]["details"], {"from_version": "2.1.3", "to_version": "2.2.0"})
        self.assertEqual(replay(new, previous=old).approvals, replay(old).approvals)
        self.assertIs(prepare_version_advance(new, "2.2.0"), new)
        with self.assertRaisesRegex(ValidationError, "stop before mutation"):
            prepare_version_advance(new, "2.1.3")

    def test_advancement_from_v22_preserves_accepted_review_and_approvals(self):
        flow = Flow(version="2.0.0").finish_spec()
        flow.review("spec")
        old = prepare_version_advance(flow.log, "2.2.0")
        original = replay(old, reader_version="2.2.0")

        installed = workflow_version()
        new = prepare_version_advance(old, installed)
        self.assertEqual(new["history"][:-1], old["history"])
        self.assertEqual(new["history"][-1]["details"], {"from_version": "2.2.0", "to_version": installed})
        advanced = replay(new, previous=old)
        self.assertEqual(advanced.approvals, original.approvals)
        self.assertEqual(advanced.reviews, original.reviews)
        self.assertEqual(advanced.next_action(), "obtain_coding_authorization")
        with self.assertRaisesRegex(ValidationError, "stop before mutation"):
            prepare_version_advance(new, "2.2.0")

    def test_transition_history_rejects_unrecorded_forward_downgrade_wrong_origin_and_rewrite(self):
        old = Flow(version="2.0.0").log
        current = prepare_version_advance(old, "2.2.0")
        later = prepare_version_advance(current, "2.2.1")
        self.assertEqual(replay(later, reader_version="2.2.1", previous=current).version, "2.2.1")
        malformed = [
            ({**old, "workflow_version": "2.2.0"}, old),
            ({**current, "workflow_version": "2.0.0"}, None),
            (deepcopy(current), old),
            (deepcopy(later), current),
        ]
        malformed[2][0]["history"][-1]["details"]["from_version"] = "2.1.3"
        malformed[3][0]["history"][-1]["details"]["from_version"] = "2.0.0"
        for log, previous in malformed:
            with self.subTest(version=log["workflow_version"], previous=bool(previous)), self.assertRaises(ValidationError):
                replay(log, reader_version="2.2.1", previous=previous)

    def test_explicit_guest_and_host_relative_helper_survive_accepted_host_switch(self):
        flow = Flow(version="2.0.0")
        flow.spec_output("requirements")
        flow.log = prepare_version_advance(flow.log, "2.2.0")
        guest = {"provider": "claude-code", "model": "haiku", "reasoning_effort": "medium"}
        flow.override("/capability/roles/planner", guest)
        state = replay(flow.log)
        self.assertEqual(state.assignment(state.config, "Planner")["platform"], "claude-code")
        self.assertEqual(state.assignment(state.config, "exploration_helpers")["platform"], "codex")
        switched = deepcopy(flow.log["capability"])
        switched["platform"] = "claude-code"
        switched["roles"]["helpers"] = {"model": "sonnet", "reasoning_effort": "low"}
        flow.override("/capability", switched)
        continued = replay(flow.log)
        self.assertEqual(continued.active_context("Planner"), state.active_context("Planner"))
        self.assertEqual(continued.artifacts, state.artifacts)
        self.assertEqual(continued.assignment(continued.config, "exploration_helpers")["platform"], "claude-code")
        self.assertEqual(continued.config["capability"]["roles"]["planner"], guest)

    def test_matching_intermediate_model_name_does_not_hide_a_different_provider(self):
        config = Flow().configuration()
        capability = config["capability"]
        capability["roles"]["reviewer"].update(provider="claude-code", reasoning_effort="high")
        intermediate = {"model": "example-model", "reasoning_effort": "low"}
        capability["stage_assignments"] = {"intermediate_reviewer": intermediate}
        with self.assertRaisesRegex(ValidationError, "Reviewer provider"):
            validate_capability(config)
        intermediate["provider"] = "claude-code"
        validate_capability(config)

    def test_shared_recorder_preserves_real_coder_coordination_payload(self):
        flow = Flow().finish_spec()
        flow.review("spec")
        flow.authorize()
        flow.start_coding()
        coord = {"invocation": flow.context("Coder"), "summary": "Finished the coherent current step and yielded.",
                 "yielded": True}
        candidate = prepare_handoff(flow.log, coord)
        self.assertEqual(candidate["history"][-1]["event"], "coding-updated")
        self.assertEqual(candidate["history"][-1]["details"], coord)
        self.assertIsNone(replay(candidate).inflight)


class GuestRecordingTests(unittest.TestCase):
    def record(self, path, event, *flags):
        output = StringIO()
        stdin = SimpleNamespace(buffer=BytesIO(json.dumps(event).encode("utf-8")))
        with patch("sys.argv", ["guest.py", "record", "--log", str(path), *flags]), \
                patch("sys.stdin", stdin), redirect_stdout(output):
            status = guest_main()
        return status, output.getvalue()

    def test_flagged_independent_reviews_require_acceptance_before_recording(self):
        for phase, role, key in (("spec", "Architect", "spec_review_wrapper"), ("code", "Reviewer", "review_wrapper")):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as tmp:
                flow = Flow().finish_spec()
                flow.log["workflow_version"] = "2.2.0"
                flow.override("/capability/roles/" + role.lower(),
                              {"provider": "claude-code", "model": "opus", "reasoning_effort": "high"})
                if phase == "code":
                    flow.review("spec")
                    flow.authorize()
                    flow.start_coding()
                    flow.code_output(progress=True)
                flow.start_review(phase)
                wrapper = deepcopy(flow).review_output(phase)
                event = {"event": "handoff", "wrapper": wrapper, "validated": True,
                         "review_model_mismatch": True, "observed": ["sonnet"]}
                path = Path(tmp) / "task_log.json"
                before = json.dumps(flow.log).encode("utf-8")
                path.write_bytes(before)
                code, output = self.record(path, event)
                result = json.loads(output)
                self.assertEqual((code, result["event"]), (1, "blocked"))
                self.assertIn("--accept-substitution", result["message"])
                self.assertIn("sonnet", result["message"])
                self.assertEqual(path.read_bytes(), before)

                capability = deepcopy(flow.log["capability"])
                capability["acknowledged_limitations"].append(f"I accept the {role} review served by sonnet.")
                flow.override("/capability", capability)
                flow.log["history"][-1]["details"]["user_statement"] = capability["acknowledged_limitations"][-1]
                path.write_text(json.dumps(flow.log), encoding="utf-8")
                self.assertEqual(self.record(path, event, "--accept-substitution")[0], 0)
                recorded = json.loads(path.read_bytes())
                self.assertEqual(recorded["history"][:-1], flow.log["history"])
                self.assertEqual(recorded["history"][-1][key], wrapper)
                self.assertEqual(recorded["status"], phase + "_approved")

    def test_ordinary_guest_handoffs_use_the_existing_recorder(self):
        flow = Flow()
        planner = deepcopy(flow).spec_output("requirements")
        coding = Flow().finish_spec()
        coding.review("spec")
        coding.authorize()
        coding.start_coding()
        yield_report = {"invocation": coding.context("Coder"), "summary": "Yielded at the current step.", "yielded": True}
        for log, wrapper, key in ((flow.log, planner, "spec_change_wrapper"), (coding.log, yield_report, "details")):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "task_log.json"
                path.write_text(json.dumps(log), encoding="utf-8")
                event = {"event": "handoff", "wrapper": wrapper, "review_model_mismatch": False, "validated": True}
                self.assertEqual(self.record(path, event)[0], 0)
                self.assertEqual(json.loads(path.read_bytes())["history"][-1][key], wrapper)


class NativeBoundariesTests(unittest.TestCase):
    def test_live_helper_dispatch_follows_subsequent_accepted_overrides(self):
        flow = Flow(exploration_helpers={"model": "initial-explorer", "reasoning_effort": "high"})
        flow.log["workflow_version"] = "2.2.0"
        claude = {"provider": "claude-code", "model": "haiku", "reasoning_effort": "medium"}
        flow.override("/capability/roles/planner", claude)
        state = replay(flow.log)
        routes = {kind: state.assignment(state.config, category) for kind, category in HELPERS.items()}
        revised = {"model": "new-codex-model", "reasoning_effort": "low"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "task_log.json"

            def requests():
                for number, change in enumerate((None, revised, claude, revised), 1):
                    if change:
                        flow.override("/capability/roles/exploration_helpers", change)
                    log.write_text(json.dumps(flow.log), encoding="utf-8")
                    yield json.dumps({"id": number, "method": "tools/call", "params": {"name": "helper",
                                      "arguments": {"kind": "explorer", "request": "Read a fixture."}}}).encode()

            output = StringIO()
            with patch("guest.sys.stdin", SimpleNamespace(buffer=requests())), redirect_stdout(output), \
                    patch("guest.codex_helper", return_value={"turn_status": "completed", "settings_mismatch": False}) as run:
                serve(log, identity(flow.context("Planner")), routes, "codex", root / "capture.json", root)
            self.assertEqual([call.args[2] for call in run.call_args_list],
                             [routes["explorer"]["assignment"], revised, revised])
            replies = [json.loads(line)["result"] for line in output.getvalue().splitlines()]
            self.assertEqual([reply["isError"] for reply in replies], [False, False, True, False])
            redirect = replies[2]["content"][0]["text"]
            self.assertIn("native Agent", redirect)
            self.assertIn("haiku", redirect)
            self.assertIn("Orchestrator", redirect)

    def test_actual_handback_is_captured_even_when_validation_needs_correction(self):
        flow = Flow()
        previous = deepcopy(flow.log)
        wrapper = flow.spec_output("requirements")
        invocation = identity(wrapper["context"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            log, capture = root / "log.json", root / "capture.json"
            log.write_text(json.dumps(previous), encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "dispatched"):
                handback(log, invocation, capture, {"context": {**invocation, "attempt": 2}})
            self.assertFalse(capture.exists())
            with self.assertRaisesRegex(ValidationError, "invalid_native_output"):
                handback(log, invocation, capture, {"context": invocation})
            self.assertFalse(json.loads(capture.read_text())["validated"])
            handback(log, invocation, capture, wrapper)
            self.assertEqual(json.loads(capture.read_text())["wrapper"], wrapper)
            self.assertEqual(json.loads(log.read_text()), previous)

    def test_role_modes_and_model_observations(self):
        settings = {"model": "haiku", "reasoning_effort": "medium"}
        for role in ("planner", "coder", "architect", "runner", "reviewer", "explorer"):
            argv = claude_command("claude", role, settings, "session", False, {}, None)
            self.assertEqual(argv[argv.index("--permission-mode") + 1], "dontAsk")
            allowed = argv[argv.index("--allowedTools") + 1].split(",")
            denied = argv[argv.index("--disallowedTools") + 1].split(",")
            self.assertTrue({"Bash", "PowerShell"} <= set(allowed))
            self.assertNotIn("Bash", denied)
            if role not in {"planner", "coder"}:
                self.assertTrue({"Edit", "Write", "NotebookEdit"} <= set(denied))
        self.assertFalse(models_differ("haiku", ["claude-haiku-5-5"]))
        self.assertTrue(models_differ("claude-haiku-5-5", ["claude-sonnet-5-5"]))

    def test_codex_helper_checks_settings_and_keeps_command_evidence_separate(self):
        workspace = Path("consumer checkout").resolve()
        settings = {"model": "gpt-6-luna", "reasoning_effort": "medium"}
        thread = {"thread": {"id": "thread"}, "cwd": str(workspace), "model": "GPT-6-LUNA",
                  "modelProvider": "openai", "reasoningEffort": None, "approvalPolicy": "never",
                  "approvalsReviewer": "user", "sandbox": {"type": "workspaceWrite", "networkAccess": False}}
        server = self.app_server(workspace, [
            {"id": 1, "result": {}},
            {"id": 2, "result": {"account": {"type": "chatgpt"}}},
            {"id": 3, "result": thread},
            self.item("other-turn", {"type": "commandExecution", "status": "completed", "command": "foreign"}),
            self.item("turn", {"type": "commandExecution", "status": "completed", "command": "check good",
                               "exitCode": 0, "aggregatedOutput": "observed pass"}),
            {"id": "server-approval", "method": "item/commandExecution/requestApproval", "params": {}},
            {"id": "server-mcp", "method": "mcpServer/elicitation/request", "params": {}},
            {"id": 4, "result": {"turn": {"id": "turn", "status": "inProgress"}}},
            self.item("turn", {"type": "commandExecution", "status": "failed", "command": "check bad",
                               "exitCode": 7, "aggregatedOutput": "observed failure"}),
            self.item("turn", {"type": "agentMessage", "phase": "final_answer", "text": "Finished reporting"}),
            {"method": "item/agentMessage/delta", "params": {"threadId": "thread", "turnId": "turn",
                                                            "delta": "raw-stream-only"}},
            {"method": "turn/completed", "params": {"threadId": "thread", "turn": {"id": "turn", "status": "completed"}}},
        ])
        def attach(*args):
            server.on_request = args[4]
            return nullcontext(server)

        with patch("guest_native.native_cli", return_value=("codex", {})), patch(
                "guest_native.AppServer", side_effect=attach) as launch:
            result = codex_helper("codex", "runner", settings, "Run the fixture checks.", workspace)
        self.assertEqual(launch.call_args.args[:3], ("codex", workspace, {}))
        sent = list(map(json.loads, server.process.stdin.getvalue().splitlines()))
        self.assertEqual([entry.get("method") for entry in sent[:5]],
                         ["initialize", "initialized", "account/read", "thread/start", "turn/start"])
        start = sent[3]["params"]
        self.assertEqual(start["cwd"], str(workspace))
        self.assertTrue(start["ephemeral"])
        self.assertEqual((start["sandbox"], start["approvalPolicy"], start["approvalsReviewer"]),
                         ("workspace-write", "never", "user"))
        self.assertEqual(sent[5]["result"], {"decision": "decline"})
        self.assertEqual(sent[6]["result"], {"action": "decline"})
        self.assertEqual(result["turn_status"], "completed")
        self.assertEqual(result["model"], "GPT-6-LUNA")
        self.assertIsNone(result["effort"])
        self.assertFalse(result["settings_mismatch"])
        self.assertIn("case or spacing difference", result["notices"][0])
        self.assertIn("did not report effective effort", result["notices"][1])
        self.assertEqual(result["command_event_count"], 2)
        self.assertEqual([command["exit_code"] for command in result["commands"]], [0, 7])
        self.assertEqual(result["refusal_count"], 2)
        self.assertNotIn("raw-stream-only", json.dumps(result))

    def test_codex_helper_turn_text_keeps_helper_rules_without_naming_the_workflow(self):
        # Codex matches skills by description, so naming the workflow would pull in the Orchestrator's skill.
        thread = {"model": "gpt-6-luna", "reasoningEffort": "low", "sandbox": {"type": "readOnly"}}
        rules = {"explorer": ("read-only", "cite file and line evidence"),
                 "runner": ("Run the lead's exact checks", "actual exit statuses", EXIT_CODE_RULE)}
        for kind, expected in rules.items():
            with self.subTest(kind=kind):
                server = Mock()
                with patch("guest_native.native_cli", return_value=("codex", {})), patch(
                        "guest_native.AppServer", return_value=nullcontext(server)), patch(
                        "guest_native.helper_thread", return_value=thread), patch(
                        "guest_native.helper_settings", return_value=(False, [])), patch(
                        "guest_native.helper_turn", return_value={"notices": []}) as turn:
                    codex_helper("codex", kind, {}, "The lead's request.", Path.cwd())
                text = turn.call_args.args[2]
                self.assertNotIn("Orchestrator Flow", text)
                for rule in (*expected, "Do not intentionally edit project files or publish", "The lead's request."):
                    self.assertIn(rule, text)
                if EXIT_CODE_RULE not in expected:
                    self.assertNotIn("LASTEXITCODE", text)

    def test_material_helper_settings_mismatch_reports_observed_values_without_running_a_turn(self):
        workspace = Path.cwd()
        settings = {"model": "gpt-6-luna", "reasoning_effort": "medium"}
        for model, effort in (("other-model", "medium"), ("gpt-6-luna", "high")):
            with self.subTest(model=model, effort=effort):
                thread = {"thread": {"id": "thread"}, "cwd": str(workspace), "model": model,
                          "modelProvider": "openai", "reasoningEffort": effort, "approvalPolicy": "never",
                          "approvalsReviewer": "user", "sandbox": {"type": "readOnly", "networkAccess": False}}
                server = self.app_server(workspace, [
                    {"id": 1, "result": {}},
                    {"id": 2, "result": {"account": {"type": "chatgpt"}}},
                    {"id": 3, "result": thread},
                ])
                with patch("guest_native.native_cli", return_value=("codex", {})), patch(
                        "guest_native.AppServer", return_value=nullcontext(server)), patch("guest_native.helper_turn") as turn:
                    result = codex_helper("codex", "explorer", settings, "Inspect the fixture.", workspace)
                turn.assert_not_called()
                self.assertEqual((result["model"], result["effort"]), (model, effort))
                self.assertEqual(result["turn_status"], "blocked")
                self.assertTrue(result["settings_mismatch"])
                self.assertIn("instead of the accepted", result["notices"][0])

    def test_only_the_reported_desktop_runtime_inherits_registered_core(self):
        root = Path.cwd().resolve()
        desktop = root / "desktop" / "codex"
        alias = root / "desktop" / ".." / "desktop" / "codex"
        custom = root / "custom" / "codex"
        for binary, runtime, selector, expected in (
                (desktop, desktop, "1", "1"), (alias, desktop, "1", "1"), ("codex", desktop, "1", "1"),
                (custom, desktop, "1", None), (custom, None, "1", None), (desktop, desktop, None, None)):
            parent = {"CODEX_SANDBOX_NETWORK_DISABLED": "1"}
            if runtime:
                parent["CODEX_APP_RUNTIME_CLI_PATH"] = str(runtime)
            if selector:
                parent["CODEX_WINDOWS_REGISTERED_CORE"] = selector
            original = parent.copy()
            with self.subTest(binary=binary, runtime=runtime, selector=selector), patch("guest_native.os.environ", parent), \
                    patch("guest_native.shutil.which", side_effect=lambda name: str(desktop) if name == "codex" else None), \
                    patch("guest_native.AppServer", side_effect=OSError("probe boundary")) as spawn:
                with self.assertRaisesRegex(OSError, "probe boundary"):
                    codex_helper(str(binary), "explorer", {}, "fixture", root)
                child = spawn.call_args.args[2]
                expected_env = original.copy()
                if expected is None:
                    expected_env.pop("CODEX_WINDOWS_REGISTERED_CORE", None)
                self.assertEqual(child, expected_env)
                self.assertEqual(parent, original)

    def test_mid_turn_model_substitution_preserves_evidence_and_marks_assignment_mismatch(self):
        server = self.app_server(Path.cwd(), [
            {"id": 1, "result": {"turn": {"id": "turn", "status": "inProgress"}}},
            {"method": "model/rerouted", "params": {"threadId": "thread", "turnId": "turn", "toModel": "other-model"}},
            self.item("turn", {"type": "agentMessage", "phase": "final_answer", "text": "Captured evidence"}),
            {"method": "turn/completed", "params": {"threadId": "thread", "turn": {"id": "turn", "status": "completed"}}},
        ])
        result = helper_turn(server, {"thread": {"id": "thread"}, "model": "gpt-6-luna"}, "Read the fixture.")
        self.assertEqual(result["report"], "Captured evidence")
        self.assertEqual(result["turn_status"], "completed")
        self.assertTrue(result["settings_mismatch"])
        self.assertIn("other-model", result["notices"][0])

    def test_turn_status_and_missing_command_evidence_remain_distinct(self):
        for status in ("completed", "failed"):
            with self.subTest(status=status):
                turn = {"id": "turn", "status": status}
                if status == "failed":
                    turn["error"] = {"message": "fixture turn failed"}
                server = self.app_server(Path.cwd(), [
                    {"id": 1, "result": {"turn": {"id": "turn", "status": "inProgress"}}},
                    self.item("turn", {"type": "agentMessage", "phase": "final_answer", "text": "Claimed a pass"}),
                    {"method": "turn/completed", "params": {"threadId": "thread", "turn": turn}},
                ])
                result = helper_turn(server, {"thread": {"id": "thread"}}, "Run a check.")
                self.assertEqual(result["turn_status"], status)
                self.assertEqual(result["command_event_count"], 0)
                self.assertEqual(result["commands"], [])
                self.assertEqual("fixture turn failed" in result["notices"], status == "failed")

    def test_helper_warnings_follow_native_scope_and_evidence_stays_turn_scoped(self):
        server = self.app_server(Path.cwd(), [
            {"method": "warning", "params": {"message": "server-wide"}},
            {"id": 1, "result": {"turn": {"id": "turn", "status": "inProgress"}}},
            {"method": "warning", "params": {"threadId": None, "message": "also server-wide"}},
            {"method": "warning", "params": {"threadId": "thread", "message": "this thread"}},
            {"method": "guardianWarning", "params": {"threadId": "thread", "message": "guardian for this thread"}},
            {"method": "warning", "params": {"threadId": "other", "message": "foreign warning"}},
            {"method": "guardianWarning", "params": {"threadId": "other", "message": "foreign guardian"}},
            self.item("other-turn", {"type": "commandExecution", "command": "foreign", "status": "completed"}),
            self.item("other-turn", {"type": "agentMessage", "phase": "final_answer", "text": "foreign answer"}),
            {"method": "turn/completed", "params": {"threadId": "other", "turn": {"id": "turn", "status": "failed"}}},
            {"method": "turn/completed", "params": {"threadId": "thread", "turn": {"id": "other-turn", "status": "failed"}}},
            {"method": "turn/completed", "params": {"threadId": "thread", "turn": {"id": "turn", "status": "completed"}}},
        ])
        result = helper_turn(server, {"thread": {"id": "thread"}}, "Inspect.")
        self.assertEqual(result["notices"], ["server-wide", "also server-wide", "this thread", "guardian for this thread"])
        self.assertEqual(result["commands"], [])
        self.assertEqual(result["report"], "")
        self.assertEqual(result["turn_status"], "completed")

    def test_cancelled_app_server_is_reaped(self):
        cancel = Event()
        popen = subprocess.Popen

        def sleeper(argv, **kwargs):
            return popen([sys.executable, "-c", "import time; time.sleep(30)"], **kwargs)

        with patch("codex_app_server.subprocess.Popen", side_effect=sleeper) as launch:
            with AppServer("codex", Path.cwd(), os.environ.copy(), cancel.is_set) as server:
                self.assertIsNone(server.process.poll())
                cancel.set()
                with self.assertRaises(InterruptedError):
                    next(server.messages())
            self.assertIsNotNone(server.process.poll())
        self.assertEqual(launch.call_args.args[0], ["codex", "app-server", "--listen", "stdio://"])

    @staticmethod
    def item(turn_id, item):
        return {"method": "item/completed", "params": {"threadId": "thread", "turnId": turn_id, "item": item}}

    @staticmethod
    def app_server(workspace, incoming):
        server = AppServer("codex", workspace, {}, lambda: False)
        server.process = SimpleNamespace(stdin=BytesIO())
        for message in incoming:
            server.lines.put((json.dumps(message) + "\n").encode("utf-8"))
        return server

    def test_stop_waits_for_launched_process(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            marker, signal = root / "started", root / "stop"

            def interrupt():
                deadline = time.monotonic() + 5
                while not marker.exists() and time.monotonic() < deadline:
                    time.sleep(.02)
                signal.touch()

            watcher = Thread(target=interrupt)
            watcher.start()
            code, stopped, _ = native_turn(
                [sys.executable, "-c", "import pathlib,sys,time; pathlib.Path(sys.argv[1]).touch(); time.sleep(30)", str(marker)],
                os.environ.copy(), root, "", root, signal)
            watcher.join()
            self.assertTrue(marker.exists())
            self.assertTrue(stopped)
            self.assertNotEqual(code, 0)

    def test_unconfirmed_helper_stop_preserves_validated_handback_and_blocks_conflicting_work(self):
        flow = Flow()
        flow.log["workflow_version"] = "2.2.0"
        flow.override("/capability/roles/planner", {"provider": "claude-code", "model": "haiku",
                                                   "reasoning_effort": "medium"})
        previous = deepcopy(flow.log)
        wrapper = flow.spec_output("requirements")
        invocation = identity(wrapper["context"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            log, request = root / "task_log.json", root / "request.json"
            log.write_text(json.dumps(previous), encoding="utf-8")
            request.write_text(json.dumps({"invocation": invocation, "context": "Test fixture."}), encoding="utf-8")
            args = SimpleNamespace(workspace=root, log=log.name, request=str(request), stop_file=None,
                                   claude_bin=None, codex_bin=None, claude_skill=None, claude_python=None)

            def complete_turn(argv, env, cwd, text, scratch, stop_file, before_stop):
                handback(log, invocation, scratch / "handback.json", wrapper)
                (scratch / "helper-running").touch()
                with patch("guest.time.monotonic", side_effect=[0, 9]):
                    before_stop()
                self.assertTrue((scratch / "helper-stop").is_file())
                return 0, False, {"models": ["haiku"]}

            output = StringIO()
            with patch("guest.signed_in", return_value=("claude", {})), patch(
                    "guest.native_turn", side_effect=complete_turn), redirect_stdout(output):
                self.assertEqual(run_guest(args), 1)
            captured, blocked = map(json.loads, output.getvalue().splitlines())
            self.assertEqual(captured["event"], "handoff")
            self.assertTrue(captured["validated"])
            self.assertEqual(captured["wrapper"], wrapper)
            self.assertEqual(blocked["event"], "blocked")
            self.assertEqual(blocked["message"], captured["helper_stop_warning"])
            self.assertIn("before conflicting work", blocked["message"])
            self.assertEqual(json.loads(log.read_text()), previous)


if __name__ == "__main__":
    unittest.main()

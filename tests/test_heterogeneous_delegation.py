"""Shared version and provider semantics, plus guest attribution and stop guards."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import UUID

from flow_fixtures import Flow

ROOT = Path(__file__).resolve().parents[1] / ".codex/skills/orchestrator-flow"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codex-hosted")]
from guest_native import claude_turn
from guest_process import Job, start_contained
from guest_workspace import Workspace
from guest import planner_paths
from validate_orchestrator_artifacts import prepare_handoff, prepare_version_advance
from workflow_artifacts import ValidationError, validate_capability
from workflow_protocol import replay, resume_action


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
        active = resume_action(Flow().log, {"delivery": "delivered", "invocation": "running"}, reader_version="2.2.0")
        self.assertNotIn("version_action", active)
        new = prepare_version_advance(old, "2.2.0")
        self.assertEqual(old, before)
        self.assertEqual(new["history"][:-1], old["history"])
        self.assertEqual(new["history"][-1]["details"], {"from_version": "2.1.3", "to_version": "2.2.0"})
        self.assertEqual(replay(new, previous=old).approvals, replay(old).approvals)
        self.assertIs(prepare_version_advance(new, "2.2.0"), new)
        with self.assertRaisesRegex(ValidationError, "stop before mutation"):
            prepare_version_advance(new, "2.1.3")

    def test_transition_history_rejects_unrecorded_forward_downgrade_wrong_origin_and_rewrite(self):
        old = Flow().log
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
        flow = Flow()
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

    def test_planner_can_revise_an_approved_artifact_without_bypassing_upstream_approval(self):
        flow = Flow().finish_spec()
        state = replay(flow.log)
        state.earliest_artifact = "design"
        revision = {"trigger_event_id": str(len(flow.log["history"]) + 1)}
        self.assertIn(flow.log["design_ref"], planner_paths(state, revision))
        with self.assertRaisesRegex(ValidationError, "pending earlier"):
            planner_paths(state, revision, "tasks")
        with self.assertRaisesRegex(ValidationError, "recorded revision scope"):
            planner_paths(state, revision, "requirements")
        del state.approvals["requirements"]
        with self.assertRaisesRegex(ValidationError, "Approve upstream"):
            planner_paths(state, revision)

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


class NativeBoundariesTests(unittest.TestCase):
    SESSION = str(UUID(int=1))
    TURN = UUID(int=2)

    def result(self, **updates):
        return {"type": "result", "subtype": "success", "is_error": False, "session_id": self.SESSION,
                "user_message_uuids": [str(self.TURN)], **updates}

    def turn(self, output, *message_events, handback=False):
        tools = {"mcp__flow__handback"} if handback else set()
        initial = {"type": "system", "subtype": "init", "session_id": self.SESSION,
                   "model": "claude-haiku-5-5", "apiKeySource": "none", "permissionMode": "dontAsk",
                   "tools": [*tools, "StructuredOutput"]}
        encoding = lambda messages: BytesIO(("\n".join(map(json.dumps, messages)) + "\n").encode())

        class Process:
            stdin = BytesIO()
            stdout = encoding([initial, *message_events, output])
            stderr = BytesIO()

            @staticmethod
            def wait(timeout):
                return 0

        with patch("guest_native.uuid4", return_value=self.TURN), tempfile.TemporaryDirectory() as temp:
            return claude_turn(Process(), "Test prompt", self.SESSION, {"model": initial["model"], "reasoning_effort": "medium"},
                               tools, Path(temp) / "ready", lambda: False, lambda *_a, **_k: None, 10,
                               expect_handback=handback)

    def test_completed_status_or_wrong_turn_cannot_supply_a_handoff(self):
        with self.assertRaisesRegex(ValidationError, "without a structured"):
            self.turn(self.result(result="Done"))
        wrong = {**self.result(structured_output={"report": "foreign result"}), "user_message_uuids": [str(UUID(int=3))]}
        with self.assertRaisesRegex(ValidationError, "exact session and user turn"):
            self.turn(wrong)
        actual = {"report": "Café <keep exact value>"}
        self.assertEqual(self.turn(self.result(structured_output=actual))[0], actual)

    def test_lead_handback_selects_the_validated_tool_input_unchanged(self):
        original = {"summary": "Unchanged café < value", "questions": []}
        agent = {"type": "assistant", "session_id": self.SESSION, "message": {"content": [{
            "type": "tool_use", "id": "tool-call", "name": "mcp__flow__handback", "input": {"wrapper": original},
        }]}}
        tool_reply = {"type": "user", "session_id": self.SESSION, "message": {"content": [{
            "type": "tool_result", "tool_use_id": "tool-call", "content": [{"type": "text", "text": '{"valid":true}'}],
        }]}}
        result = self.result(structured_output={"summary": "Different output"})
        with self.assertRaisesRegex(ValidationError, "without a structured"):
            self.turn(result, agent, handback=True)
        self.assertEqual(self.turn(result, agent, tool_reply, handback=True)[0], original)

    def test_writing_is_confined_to_owned_paths_and_coder_task_progress(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".docs/specs/example").mkdir(parents=True)
            tasks = root / ".docs/specs/example/tasks.md"
            tasks.write_text("- [ ] 1. Preserve approved task wording\n", encoding="utf-8")
            flow = Flow()
            path = root / flow.log["task_log_ref"]
            path.write_text(json.dumps(flow.log), encoding="utf-8")
            with patch.object(Workspace, "git", return_value="HEAD"):
                ws = Workspace({"workspace": str(root), "invocation": {"role": "Coder"},
                                "log_ref": flow.log["task_log_ref"], "write_paths": ["src/", flow.log["tasks_ref"]]})
            with patch.object(ws, "assert_ownership"):
                with self.assertRaisesRegex(ValidationError, "outside the approved"):
                    ws.write("outside.py", "changed")
                with self.assertRaisesRegex(ValidationError, "belongs to Orchestrator"):
                    ws.write(flow.log["task_log_ref"].upper() if os.name == "nt" else flow.log["task_log_ref"], "{}")
                with self.assertRaisesRegex(ValidationError, "task progress only"):
                    ws.write(flow.log["tasks_ref"], "Rewrite approved behavior", "Preserve approved task wording")
                ws.write(flow.log["tasks_ref"], "[x]", "[ ]")
                self.assertIn("- [x]", tasks.read_text())
                ws.role = "Reviewer"
                with self.assertRaisesRegex(ValidationError, "read-only"):
                    ws.write("src/product.py", "changed")

    @unittest.skipUnless(os.name == "nt", "Windows Job Objects")
    def test_windows_stop_verifies_full_process_tree_without_stopping_sibling(self):
        sleeper = [sys.executable, "-c", "import time; time.sleep(30)"]
        with subprocess.Popen(sleeper) as sibling, tempfile.TemporaryDirectory() as temp:
            try:
                with Job() as job:
                    parent = "import subprocess,sys,time; p=subprocess.Popen(sys.argv[1:]); print(p.pid, flush=True); time.sleep(30)"
                    guest = start_contained(job, [sys.executable, "-c", parent, *sleeper], temp, os.environ.copy())
                    with guest.stdin, guest.stdout, guest.stderr:
                        try:
                            deadline = time.monotonic() + 5
                            while job.active() < 3 and time.monotonic() < deadline:
                                time.sleep(0.05)
                            self.assertGreaterEqual(job.active(), 3)
                        finally:
                            job.stop()
                        self.assertEqual(job.active(), 0)
                        self.assertIsNone(sibling.poll())
                    guest.wait(timeout=5)
            finally:
                sibling.terminate()


if __name__ == "__main__":
    unittest.main()

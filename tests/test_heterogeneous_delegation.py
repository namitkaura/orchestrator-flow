"""Shared version and provider semantics, plus guest attribution and stop guards."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from threading import Thread
from unittest.mock import patch

from flow_fixtures import Flow

ROOT = Path(__file__).resolve().parents[1] / ".codex/skills/orchestrator-flow"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "codex-hosted")]
from guest_native import claude_command, codex_helper, models_differ, native_turn
from guest import handback, identity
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
            self.assertIn("Bash", allowed)
            self.assertNotIn("Bash", denied)
            if role not in {"planner", "coder"}:
                self.assertTrue({"Edit", "Write", "NotebookEdit"} <= set(denied))
        self.assertFalse(models_differ("haiku", ["claude-haiku-5-5"]))
        self.assertTrue(models_differ("claude-haiku-5-5", ["claude-sonnet-5-5"]))

    def test_codex_helper_selects_consumer_repository_explicitly(self):
        workspace = Path("consumer checkout").resolve()
        settings = {"model": "gpt-6-luna", "reasoning_effort": "medium"}
        with patch("guest_native.signed_in", return_value=("codex", {})) as sign_in, patch(
                "guest_native.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "source evidence", "")) as run:
            self.assertEqual(codex_helper("codex", "explorer", settings, "Inspect the source.", workspace),
                             "source evidence")
        sign_in.assert_called_once_with("codex", "codex", workspace)
        argv = run.call_args.args[0]
        self.assertEqual(argv[argv.index("-C") + 1], str(workspace))
        self.assertNotIn("--skip-git-repo-check", argv)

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


if __name__ == "__main__":
    unittest.main()

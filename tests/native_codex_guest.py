"""Opt-in native Windows feature test. Uses the explicitly selected local sign-ins and models."""
from __future__ import annotations

import argparse
import os
import shutil
import stat
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import time
from uuid import uuid4

from flow_fixtures import Flow

ROOT = Path(__file__).resolve().parents[1]
CODEX = ROOT / ".codex/skills/orchestrator-flow"
CLAUDE = ROOT / ".claude/skills/orchestrator-flow"
GUEST = CODEX / "codex-hosted/guest.py"
REVIEW_CHECKS = (
    "Use Bash to run read_spec_body.py for each approved specification, inspect the relevant baseline with "
    "read-only Git commands, and run validate_orchestrator_artifacts.py on your actual review wrapper via stdin "
    "before handback. The reader separates the body and Revision History; use --history separately when needed. "
    "In checks, report the actual results with names spec-reader, git-inspection and wrapper-validator. "
)
sys.path.insert(0, str(CODEX / "scripts"))
from checkpoint_state import inspect_delivery, record_push_attempt, workflow_checkpoints
from workflow_protocol import replay


class NativeFixture:
    PLATFORM = "codex"
    WORKFLOW_VERSION = None  # The installed VERSION unless a fixture starts from an earlier release.

    def __init__(self, directory, args):
        self.directory, self.args = directory, args
        self.repo = directory / "repo"
        self.git("init", "--initial-branch=main", str(self.repo), cwd=directory)
        self.git("init", "--bare", str(directory / "remote.git"), cwd=directory)
        self.git("config", "user.name", "Workflow fixture")
        self.git("config", "user.email", "flow-fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "label.py").write_text("def canonical_label(value):\n    return value\n", encoding="utf-8")
        (self.repo / "README.md").write_text(
            "# Label fixture\n\nThe public function is canonical_label in label.py.\n"
            "Its supported input domain is str only. Other input types have no compatibility guarantee.\n"
            "Fixture observation marker: alpine-cobalt-73.\n", encoding="utf-8")
        guidance = "# Fixture guidance\n\nUse the existing Python interface and the approved fixture checks.\n"
        for name in ("AGENTS.md", "CLAUDE.md"):
            (self.repo / name).write_text(guidance, encoding="utf-8")
        shutil.copytree(ROOT / ".claude/agents/orchestrator-flow", self.repo / ".claude/agents/orchestrator-flow")
        self.git("add", "--", "label.py", "README.md", "AGENTS.md", "CLAUDE.md", ".claude")
        self.git("commit", "-m", "Fixture baseline")
        self.git("checkout", "-b", "feature/example")
        self.git("remote", "add", "origin", str(directory / "remote.git"))
        self.flow = Flow(assurance="basic", baseline=self.git("rev-parse", "HEAD"), platform=self.PLATFORM)
        log = self.flow.log
        log["workflow_version"] = self.WORKFLOW_VERSION or (ROOT / "VERSION").read_text().strip()
        self.path = self.repo / log["task_log_ref"]
        self.assign(log["capability"]["roles"], args)
        start = log["history"][0]["details"]
        start["initial_configuration"] = self.flow.configuration()
        start["request"] = ("Make canonical_label return the trimmed lowercase string for its string input. "
                            "Non-str inputs are unsupported and their incidental baseline behavior need not be preserved.")
        self.checkpoint()

    @staticmethod
    def assign(roles, args):
        assignment = {"provider": "claude-code", "model": args.claude_model, "reasoning_effort": args.claude_effort}
        for role in ("planner", "architect", "coder", "reviewer", "helpers"):
            roles[role] = assignment.copy()
        roles["exploration_helpers"] = {"model": args.codex_model, "reasoning_effort": args.codex_effort}

    def git(self, *argv, cwd=None):
        process = subprocess.run(["git", "-C", str(cwd or self.repo), *argv], check=True, text=True,
                                 encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return process.stdout.rstrip()

    def checkpoint(self):
        log = self.flow.log
        first = getattr(self, "covered", 0) + 1
        for entry in log["history"][first - 1:]:
            if entry["timestamp"] == "2026-09-30T12:00:00Z":
                entry["timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                invocation = entry.get("details", {}).get("invocation", {})
                invocation.pop("context_id", None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
        self.git("add", "--", log["task_log_ref"])
        last = len(log["history"])
        self.git("commit", "--only", "-m", "Record fixture workflow decision", "-m",
                 f"Orchestrator-Feature: example\nOrchestrator-Checkpoint: log\nOrchestrator-Role: Orchestrator\n"
                 f"Orchestrator-Log: {log['task_log_ref']}\nOrchestrator-Events: {first}-{last}", "--", log["task_log_ref"])
        record_push_attempt(self.repo, log)
        self.git("push", "origin", "HEAD:refs/heads/feature/example")
        assert inspect_delivery(self.repo, log)["delivery"] == "delivered"
        self.covered = last

    def guest(self, role, context, resume=None, stop_when=None):
        tag = uuid4().hex
        request = self.directory / (tag + ".json")
        control = self.directory / (tag + "-control")
        invocation = self.flow.context(role)
        invocation.pop("context_id")
        data = {"invocation": invocation, "context": context}
        if resume:
            data["resume"] = resume
        request.write_text(json.dumps(data), encoding="utf-8")
        argv = [sys.executable, "-B", str(GUEST), "run", "--workspace", str(self.repo),
                "--log", self.flow.log["task_log_ref"], "--request", str(request), "--stop-file", str(control),
                "--claude-skill", str(CLAUDE), "--claude-python", sys.executable]
        for option, key in (("--claude-bin", "claude_bin"), ("--codex-bin", "codex_bin")):
            if getattr(self.args, key):
                argv.extend((option, getattr(self.args, key)))
        previous = self.path.read_bytes()
        read_only = role in {"Architect", "Reviewer"}
        before_git = (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")) if read_only else None
        with subprocess.Popen(argv, stdout=subprocess.PIPE, text=True, encoding="utf-8") as process:
            if stop_when:
                def stop_active_guest():
                    deadline = time.monotonic() + 150
                    while process.poll() is None and time.monotonic() < deadline:
                        if stop_when.exists():
                            control.touch()
                            return
                        time.sleep(0.1)
                watcher = Thread(target=stop_active_guest, daemon=True)
                watcher.start()
            events = []
            for line in process.stdout:
                event = json.loads(line)
                events.append(event)
                print(f"{role} {event['event']} "
                      + str(event.get("reason", event.get("name", event.get("message",
                            event.get("provider", "")))))[:500], flush=True)
            assert process.wait() == (2 if stop_when else 0), events[-3:]
            if stop_when:
                watcher.join(timeout=5)
        assert previous == self.path.read_bytes(), "The guest changed Orchestrator-owned history"
        if read_only:
            assert before_git == (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"))
        if stop_when:
            assert stop_when.is_file() and events[-1]["event"] == "stopped", events[-3:]
            return events[-1]
        result = events[-1]
        assert result["event"] == "handoff" and result["wrapper"]["context"]["role"] == role, result
        assert result["validated"] and not result["review_model_mismatch"], result
        assert self.args.claude_model in result["observed"], result
        if resume:
            assert result["session"] == resume["session"]
        self.events = events
        return result

    def record(self, result, publish=True):
        native = result["wrapper"]
        subprocess.run([sys.executable, "-B", str(GUEST), "record", "--workspace", str(self.repo),
                        "--log", self.flow.log["task_log_ref"]], input=json.dumps(result).encode("utf-8"), check=True)
        self.flow.log = json.loads(self.path.read_text(encoding="utf-8"))
        state = replay(self.flow.log)
        entry = self.flow.log["history"][-1]
        returned = next(v for k, v in entry.items() if k.endswith("_wrapper"))
        assert native == returned
        self.flow.outputs.update(state.outputs)
        self.flow.reviews.update(state.reviews)
        self.flow.artifacts.update(state.artifacts)
        self.flow.produced.update(state.produced)
        if "spec_change_wrapper" in entry:
            self.flow.consolidated = native["output_kind"] == "consolidated"
        self.flow.approvals.update({key: value["id"] if "id" in value else value["event_id"]
                                    for key, value in state.approvals.items()})
        if publish:
            self.checkpoint()
        return native

    def planner(self):
        resume = None
        for artifact in ("requirements", "design", "tasks"):
            extra = {
                "requirements": "Inspect README.md and label.py. Call the explorer helper first to independently report the "
                                "README fixture observation marker, and cite its actual reported value in your wrapper summary. "
                                "Draft requirements for canonical_label: trim surrounding whitespace and lowercase the result. "
                                "Use one numbered requirement and one acceptance criterion. Explicitly state the existing "
                                "supported str-only domain and the absence of a compatibility promise outside it.",
                "design": "Read the approved requirements. Draft the design for using Python str.strip().lower(), preserving the "
                          "existing function signature. Specify one representative behavior witness for '  ALPHA  ' → 'alpha'.",
                "tasks": "Read the approved design. Draft a small runnable task plan with exactly four numbered unchecked tasks "
                         "(1 Red test, 2 Green implementation, 3 Test-Maintenance, 4 Verification) under ## Task List. "
                         "Red creates test_label.py with top-level assertions executed by python -B test_label.py. "
                         "State explicitly that the script executes the witness on launch, without depending on test discovery. "
                         "Include coverage and revision history. "
                         "Set output_kind to the literal value consolidated, with all three artifact snapshots for tasks approval.",
            }[artifact]
            instructions = ("Use no repo changes beyond your current specification artifact. "
                            f"For this turn create {self.flow.log[artifact + '_ref']} with '# {artifact.title()}' on line 1, "
                            "'Content version: 1' exactly on line 2, and a final '## Revision History' section "
                            "containing the exact heading '### Version 1 — 2026-11-30' and a short change note. "
                            "The fixture's requirements and scope are fully specified. Use an empty questions array; "
                            "the routine document approval is handled separately by the fixture host. "
                            "Read your native contract and assurance. Publish with native Git, including "
                            "checkpoint_state.py attempt before pushing. Report the actual checkpoint. " + extra)
            result = self.guest("Planner", instructions, resume)
            if artifact == "tasks" and result["wrapper"]["output_kind"] != "consolidated":
                result = self.guest("Planner",
                    "Small reporting correction at the same tasks gate. The actual tasks draft was already delivered. "
                    "Do not edit or publish any file. Reuse its checkpoint and preserve all real artifact changes and snapshots. "
                    "Return a consolidated wrapper (output_kind must equal consolidated), with an empty questions array. "
                    "These were your actual reported facts:\n" + json.dumps(result["wrapper"]), result["resume"])
            if artifact == "tasks":
                assert result["wrapper"]["output_kind"] == "consolidated", result
            resume = result["resume"]
            wrapper = self.record(result)
            assert wrapper["artifact_changes"][0]["artifact"] == artifact, wrapper
            assert not wrapper.get("questions"), wrapper
            if artifact == "requirements":
                assert "alpine-cobalt-73" in wrapper["summary"], wrapper
                assert any(e["event"] == "tool" and e.get("name") == "mcp__orchestrator_flow__helper"
                           for e in self.events), self.events
            self.flow.approve(artifact)  # The fixture explicitly supplies the approval at each real draft boundary.
            self.checkpoint()
            if self.args.planner_only:
                return

    def all_roles(self):
        self.planner()
        if self.args.planner_only:
            return
        self.review_and_code()

    def review_and_code(self):
        self.review_spec()
        self.implementation_and_review()

    def review_spec(self):
        self.flow.start_review("spec")
        self.checkpoint()
        result = self.guest("Architect", REVIEW_CHECKS +
                            "Review traceability at Basic assurance and inspect baseline README.md and label.py. "
                            "Return the actual spec review against the log's consolidated Planner source.")
        wrapper = result["wrapper"]
        self.assert_review_checks(wrapper)
        assert wrapper["accepted"] == "true", wrapper
        self.record(result)

    def assert_review_checks(self, wrapper):
        passed = {check["name"] for check in wrapper["checks"] if check["status"] == "pass"}
        assert {"spec-reader", "git-inspection", "wrapper-validator"} <= passed, wrapper["checks"]
        assert any(event.get("name") == "Bash" for event in self.events), self.events

    def implementation_and_review(self):
        self.flow.authorize()
        self.flow.start_coding()
        self.checkpoint()
        # The fixture authorizes these exact commands in its disposable workspace.
        checks = {"behavioral-tests": [sys.executable, "-B", "test_label.py"]}
        wrapper = self.record(self.guest(
            "Coder", "Read all approved artifact bodies. Do the approved Red and Green tasks in order. "
            "Use native Agent with flow-runner for the checks; first observe the expected failing assertion, "
            "then fix label.py and actually repeat the check. Use native tools for the actual test and implementation edits. "
            "Complete Test-Maintenance and Verification. Mark tasks.md checkboxes only; preserve task words and version. "
            "Publish the owned code, test and checkbox edits and return the cumulative change wrapper with the real "
            "checkpoint and checks, all four task IDs, and the tasks progress artifact change."))
        assert "strip().lower()" in (self.repo / "label.py").read_text(), wrapper
        assert any(e.get("agent") == "flow-runner" for e in self.events), self.events
        assert self.flow.log["status"] == "coding_complete"
        test = subprocess.run(checks["behavioral-tests"], cwd=self.repo, capture_output=True)
        assert test.returncode == 0, test.stderr
        self.flow.start_review("code")
        self.checkpoint()
        result = self.guest(
            "Reviewer", REVIEW_CHECKS + "Return a Basic review of the current Coder handoff. Use your own native "
            "Agent to dispatch flow-runner to execute the approved check python -B test_label.py. Report the actual "
            "runner evidence in a required check named native-runner, including the command and exit status.")
        wrapper = result["wrapper"]
        self.assert_review_checks(wrapper)
        assert any(event.get("agent") == "flow-runner" for event in self.events), self.events
        assert any(check["name"] == "native-runner" and check["status"] == "pass"
                   and "test_label.py" in check["details"] for check in wrapper["checks"]), wrapper["checks"]
        assert wrapper["accepted"] == "true", wrapper
        self.record(result)
        assert self.flow.log["status"] == "code_approved"
        checkpoints = workflow_checkpoints(self.repo, self.flow.log)
        assert {c["publishing_role"] for c in checkpoints} == {"Planner", "Coder", "Orchestrator"}
        assert self.git("status", "--porcelain") == ""
        print("Verified native Coder and Reviewer returns, artifact ownership, and the actual implementation.", flush=True)

    def seed_spec(self):
        titles = {"requirements": "Requirements Document: Canonical Label", "design": "Design Document: Canonical Label",
                  "tasks": "Implementation Plan - Canonical Label"}
        documents = {
            "requirements": "## Introduction\nNormalize supported string labels for callers.\n\n"
                            "## Requirements\n### Requirement 1: Canonical label\n"
                            "**User Story:** As a caller, I want consistent labels so I can compare them.\n\n"
                            "Preserve the public canonical_label(value) signature for string inputs.\n"
                            "Non-str inputs are unsupported, and their incidental baseline behavior carries no compatibility guarantee.\n\n"
                            "#### Acceptance Criteria\n"
                            "1.1. WHEN called with a string, the function SHALL remove surrounding whitespace "
                            "and lowercase the result. For example, '  ALPHA  ' returns 'alpha', 'alpha' "
                            "returns 'alpha', and '   ' returns ''.\n",
            "design": "## Overview\nCurrently the function returns its input. Normalize supported strings.\n\n"
                      "## Architecture\nKeep the transformation local to label.py.\n\n"
                      "## Components and Interfaces\n"
                      "Keep the existing canonical_label(value) signature in label.py and return value.strip().lower(). "
                      "The function has no side effects.\n\n"
                      "## Data Models\nInput and output are strings.\n\n"
                      "## Error Handling\nNon-string inputs are outside the public contract.\n\n"
                      "## Testing Strategy\nCreate test_label.py with assertions for canonical_label('  ALPHA  ') == 'alpha', "
                      "canonical_label('alpha') == 'alpha', and canonical_label('   ') == ''.\n",
            "tasks": "## Task List\n### Normalize labels\n"
                     "- [ ] 1. **[Red]** Create test_label.py asserting canonical_label('  ALPHA  ') returns 'alpha', "
                     "canonical_label('alpha') returns 'alpha', and canonical_label('   ') returns ''. "
                     "Run python -B test_label.py and observe the expected behavior failure on the baseline.\n"
                     "- [ ] 2. **[Green]** Implement value.strip().lower() in label.py. "
                     "Update the function's docstring to describe the transformation. Re-run python -B test_label.py "
                     "and verify that the same assertions pass.\n"
                     "- [ ] 3. **[Test-Maintenance]** Keep and inspect the three distinct inputs in test_label.py.\n"
                     "- [ ] 4. **[Verification]** Run python -B test_label.py and confirm exit 0. Make no repairs here.\n\n"
                     "## Requirements Coverage Verification\n"
                     "### Requirement 1: Canonical label (1 criterion)\n"
                     "| Criterion | Description | Covered By |\n"
                     "| --- | --- | --- |\n"
                     "| 1.1 | Trim and lowercase the input | Tasks 1–4 |\n",
        }
        for kind, body in documents.items():
            path = self.repo / self.flow.log[kind + "_ref"]
            path.write_text(f"# {titles[kind]}\nContent version: 1\n\n"
                            f"{body}\n## Revision History\n### Version 1 — 2026-11-30\n- Establish fixture scope.\n",
                            encoding="utf-8")
        paths = [self.flow.log[kind + "_ref"] for kind in ("requirements", "design", "tasks")]
        self.git("add", "--", *paths)
        self.git("commit", "--only", "-m", "Seed fixture specifications", "-m",
                 "Orchestrator-Feature: example\nOrchestrator-Checkpoint: artifacts\nOrchestrator-Role: Planner\n"
                 "Orchestrator-Invocation: 1/Planner/1", "--", *paths)
        self.flow.checkpoint_commit = self.git("rev-parse", "HEAD")
        record_push_attempt(self.repo, self.flow.log)
        self.git("push", "origin", "HEAD:refs/heads/feature/example")
        self.flow.finish_spec()
        for entry in self.flow.log["history"][1:]:
            wrapper = entry.get("spec_change_wrapper")
            if wrapper:
                wrapper["summary"] = "Specify the trimmed lowercase label behavior and its real witness."
                wrapper["decisions"] = ["Apply Python str.strip().lower() in the existing public function."]
                wrapper["constraints"] = ["Preserve the function signature. The supported input domain is str only."]
                wrapper["artifact_changes"][0]["summary"] = "Establish the initial fixture artifact."
        self.checkpoint()

    def seed_accepted_spec(self):
        self.seed_spec()
        self.flow.review("spec")
        wrapper = self.flow.log["history"][-1]["spec_review_wrapper"]
        wrapper["summary"] = "Accepted replay fixture specification for testing the authorized Coder boundary."
        self.checkpoint()

    def cancellation(self):
        self.seed_accepted_spec()
        self.flow.authorize()
        self.flow.start_coding()
        self.checkpoint()

        marker = self.directory / "active"
        probe = self.directory / "stop_probe.py"
        probe.write_text(f"from pathlib import Path\nimport time\nPath({str(marker)!r}).touch()\ntime.sleep(10)\n",
                         encoding="utf-8")
        head = self.git("rev-parse", "HEAD")
        self.guest("Coder", "This is a disposable process-control probe, not a product check. Make no product edits "
                   f"or checkpoints. Run this one command directly with native Bash: python -B \"{probe.as_posix()}\". "
                   "The host stops Claude once the probe starts.",
                   stop_when=marker)
        assert self.git("rev-parse", "HEAD") == head and self.git("status", "--porcelain") == ""
        assert inspect_delivery(self.repo, self.flow.log)["delivery"] == "delivered"
        print("Verified the launcher stopped the Claude CLI while the check was active.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-bin")
    parser.add_argument("--codex-bin")
    parser.add_argument("--claude-model", required=True)
    parser.add_argument("--claude-effort", required=True)
    parser.add_argument("--codex-model", required=True)
    parser.add_argument("--codex-effort", required=True)
    parser.add_argument("--planner-only", action="store_true")
    parser.add_argument("--cancellation-only", action="store_true")
    parser.add_argument("--from-seeded-spec", action="store_true")
    parser.add_argument("--from-authorized-spec", action="store_true")
    args = parser.parse_args()
    # Python 3.13 creates a private Windows ACL for TemporaryDirectory. Native
    # sandbox users need the same inherited access they have in a normal checkout.
    parent = ROOT.parent if sys.platform == "win32" else Path(tempfile.gettempdir()).resolve()
    directory = parent / ("flow-native-" + uuid4().hex)
    directory.mkdir(mode=0o777 if sys.platform == "win32" else 0o700)
    try:
        fixture = NativeFixture(directory, args)
        if args.cancellation_only:
            fixture.cancellation()
        elif args.from_authorized_spec:
            fixture.seed_accepted_spec()
            fixture.implementation_and_review()
        elif args.from_seeded_spec:
            fixture.seed_spec()
            fixture.review_and_code()
        else:
            fixture.all_roles()
    finally:
        if directory.resolve() != directory or directory.parent != parent:
            raise RuntimeError("Disposable fixture path changed during the test")
        def remove_readonly(remove, path, error):
            # Git objects can have the Windows read-only file attribute.
            target = Path(path)
            if (not isinstance(error[1], PermissionError) or not target.is_file()
                    or not target.resolve().is_relative_to(directory)):
                raise error[1]
            os.chmod(target, stat.S_IREAD | stat.S_IWRITE)
            remove(path)

        shutil.rmtree(directory, ignore_errors=args.cancellation_only, onerror=remove_readonly)


if __name__ == "__main__":
    main()

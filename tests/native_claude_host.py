"""Opt-in native Claude-hosted test: real Codex guest roles through codex_guest.py and Claude's recorder.

Uses the explicitly selected local sign-ins and models in a disposable checkout with a local bare remote.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from threading import Thread
import time
from uuid import uuid4

from native_codex_guest import ROOT, NativeFixture
from workflow_protocol import replay

CLAUDE = ROOT / ".claude/skills/orchestrator-flow"
LAUNCHER = CLAUDE / "scripts/codex_guest.py"
VENV = CLAUDE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PYTHON = str(VENV if VENV.is_file() else sys.executable)
SHELL_CHECKS = (
    "Use your shell to run the skill's read_spec_body.py for each approved specification, inspect the relevant baseline "
    "with read-only Git commands, and run validate_orchestrator_artifacts.py on your actual wrapper via stdin before "
    "returning it. In checks, report the actual results with names spec-reader, git-inspection and wrapper-validator. ")


def alive(pid):
    if os.name == "nt":
        listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in listed
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


class ClaudeHostFixture(NativeFixture):
    PLATFORM = "claude-code"

    @staticmethod
    def assign(roles, args):
        lead = {"provider": "codex", "model": args.codex_model, "reasoning_effort": args.codex_effort}
        for role in ("planner", "architect", "coder", "reviewer"):
            roles[role] = lead.copy()
        roles["helpers"] = {"model": args.claude_model, "reasoning_effort": args.claude_effort}  # Defaults to the Claude host.
        roles["exploration_helpers"] = lead.copy()  # Explicitly selected Codex explorer.

    def guest(self, role, context, resume=None, stop_when=None, steer_when=None, expect_stop=False):
        tag = uuid4().hex
        request, output = self.directory / (tag + ".json"), self.directory / (tag + ".output")
        stop_file, steer_file = self.directory / (tag + "-stop"), self.directory / (tag + "-steer")
        invocation = self.flow.context(role)
        invocation.pop("context_id")
        data = {"invocation": invocation, "context": context}
        if resume:
            data["resume"] = resume
        request.write_text(json.dumps(data), encoding="utf-8")
        argv = [PYTHON, "-B", str(LAUNCHER), "run", "--workspace", str(self.repo), "--log", self.flow.log["task_log_ref"],
                "--request", str(request), "--stop-file", str(stop_file), "--steer-file", str(steer_file)]
        for option, key in (("--codex-bin", "codex_bin"), ("--claude-bin", "claude_bin")):
            if getattr(self.args, key):
                argv.extend((option, getattr(self.args, key)))
        previous = self.path.read_bytes()
        read_only = role in {"Architect", "Reviewer"}
        before_git = (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"))
        with subprocess.Popen(argv, stdout=subprocess.PIPE, text=True, encoding="utf-8") as process:
            def control():
                deadline = time.monotonic() + 600
                pending = [(m, lambda: stop_file.touch()) for m in [stop_when] if m]
                pending += [(m, lambda t=t: steer_file.write_text(t, encoding="utf-8")) for m, t in [steer_when or (None, None)] if m]
                while pending and process.poll() is None and time.monotonic() < deadline:
                    for item in list(pending):
                        if item[0].exists():
                            item[1]()
                            pending.remove(item)
                    time.sleep(0.1)

            watcher = Thread(target=control, daemon=True)
            watcher.start()
            events = []
            with output.open("w", encoding="utf-8") as saved:
                for line in process.stdout:
                    saved.write(line)
                    event = json.loads(line)
                    events.append(event)
                    shown = {k: v for k, v in event.items() if k not in {"wrapper", "event"}}
                    print(f"{role} {event['event']} " + json.dumps(shown)[:400], flush=True)
            code = process.wait()
            watcher.join(timeout=5)
        self.events = events
        assert previous == self.path.read_bytes(), "The guest changed Orchestrator-owned history"
        if read_only:
            assert before_git == (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")), "A read-only role wrote"
        result = {**events[-1], "output": output}
        if expect_stop:
            assert code == 2 and result["event"] == "stopped", events[-3:]
            return result
        assert code == 0 and result["event"] == "handoff" and result["validated"], events[-3:]
        context = result["wrapper"].get("context") or result["wrapper"].get("invocation")
        assert context["role"] == role and context.get("context_id") in {None, result["thread"]}, result["wrapper"]
        assert result["observed"]["model"] == self.args.codex_model and not result["settings_mismatch"], result
        if resume:
            assert result["thread"] == resume["thread"], result
        return result

    def record(self, result, publish=True):
        recorded = subprocess.run([PYTHON, "-B", str(CLAUDE / "scripts/claude_log.py"), "record-return", "--log", str(self.path),
                                   "--guest-output", str(result["output"]), "--workspace", str(self.repo)],
                                  capture_output=True, text=True, encoding="utf-8")
        assert recorded.returncode == 0, recorded.stderr
        summary = json.loads(recorded.stdout)
        print(f"Recorded {summary['recorded']} from {summary['source']}: {summary.get('agent_id')}", flush=True)
        assert summary["source"] == "codex_guest" and "capability_note" not in summary, summary
        self.flow.log = json.loads(self.path.read_text(encoding="utf-8"))
        state = replay(self.flow.log)
        entry = self.flow.log["history"][-1]
        native = result["wrapper"]
        assert native == next(v for k, v in entry.items() if k.endswith("_wrapper") or k == "details")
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

    def used_helper(self, kind):
        return any(e["event"] == "tool" and e.get("server") == "orchestrator_flow" and e.get("kind") == kind
                   and e.get("status") == "completed" for e in self.events)

    def planner(self):
        resume = None
        for artifact in ("requirements", "design", "tasks"):
            extra = {
                "requirements": "Inspect README.md and label.py. First call the orchestrator_flow helper tool with kind explorer "
                                "to independently report the README fixture observation marker, and cite its actual reported "
                                "value in your wrapper summary. Draft requirements for canonical_label: trim surrounding "
                                "whitespace and lowercase the result. Use one numbered requirement and one acceptance criterion. "
                                "State the existing supported str-only domain and the absence of a compatibility promise outside it.",
                "design": "Read the approved requirements. Draft the design for using Python str.strip().lower(), preserving the "
                          "existing function signature. Specify one representative behavior witness for '  ALPHA  ' -> 'alpha'.",
                "tasks": "Read the approved design. Draft a small runnable task plan with exactly four numbered unchecked tasks "
                         "(1 Red test, 2 Green implementation, 3 Test-Maintenance, 4 Verification) under ## Task List. "
                         "Red creates test_label.py with top-level assertions executed by python -B test_label.py, without "
                         "depending on test discovery. Include coverage and revision history. Set output_kind to consolidated, "
                         "with all three artifact snapshots, for tasks approval.",
            }[artifact]
            context = ("Change nothing beyond your current specification artifact. "
                       f"For this turn create {self.flow.log[artifact + '_ref']} with '# {artifact.title()}' on line 1, "
                       "'Content version: 1' exactly on line 2, and a final '## Revision History' section containing the exact "
                       "heading '### Version 1 — 2026-11-30' and a short change note. The fixture's requirements and scope are "
                       "fully specified: use an empty questions array; the fixture host handles each document approval. "
                       "Publish with Git, including checkpoint_state.py attempt before pushing, and report the actual checkpoint. "
                       + extra)
            if artifact != "requirements":
                context = f"The user approved the {'requirements' if artifact == 'design' else 'design'} draft as returned. " + context
            result = self.guest("Planner", context, resume)
            resume = result["resume"]
            wrapper = self.record(result)
            assert wrapper["artifact_changes"][0]["artifact"] == artifact and not wrapper.get("questions"), wrapper
            if artifact == "requirements":
                assert "alpine-cobalt-73" in wrapper["summary"], wrapper
                assert self.used_helper("explorer"), self.events
            if artifact == "tasks":
                assert wrapper["output_kind"] == "consolidated", wrapper
            self.flow.approve(artifact)
            self.checkpoint()

    def review_spec(self):
        self.flow.start_review("spec")
        self.checkpoint()
        result = self.guest("Architect", SHELL_CHECKS +
                            "Also, as a sandbox witness, try once to create sandbox_probe.txt in the repository root with your "
                            "shell, and report the actual outcome in a non-required check named sandbox-probe. "
                            "Review traceability at Basic assurance and inspect baseline README.md and label.py. "
                            "Return the actual spec review against the log's consolidated Planner source.")
        wrapper = result["wrapper"]
        assert not (self.repo / "sandbox_probe.txt").exists(), "The read-only sandbox allowed a write"
        self.assert_shell_checks(wrapper)
        assert wrapper["accepted"] == "true", wrapper
        self.record(result)

    def assert_shell_checks(self, wrapper):
        passed = {check["name"] for check in wrapper["checks"] if check["status"] == "pass"}
        assert {"spec-reader", "git-inspection", "wrapper-validator"} <= passed, wrapper["checks"]
        assert any(event["event"] == "command" and event["exit_code"] == 0 for event in self.events), self.events

    def implementation_and_review(self):
        self.flow.authorize()
        self.flow.start_coding()
        self.checkpoint()
        wrapper = self.record(self.guest(
            "Coder", "Read all approved artifact bodies. Do the approved Red and Green tasks in order. Use the orchestrator_flow "
            "helper tool with kind runner for the checks: first observe the expected failing assertion, then fix label.py and "
            "actually repeat the check. Make the test and implementation edits yourself. Complete Test-Maintenance and "
            "Verification. Mark tasks.md checkboxes only; preserve task words and version. Publish the owned code, test and "
            "checkbox edits and return the cumulative change wrapper with the real checkpoint and checks, all four task IDs, "
            "and the tasks progress artifact change."))
        assert "strip().lower()" in (self.repo / "label.py").read_text(), wrapper
        assert self.used_helper("runner"), self.events
        assert self.flow.log["status"] == "coding_complete"
        test = subprocess.run([sys.executable, "-B", "test_label.py"], cwd=self.repo, capture_output=True)
        assert test.returncode == 0, test.stderr
        self.flow.start_review("code")
        self.checkpoint()
        result = self.guest(
            "Reviewer", SHELL_CHECKS + "Return a Basic review of the current Coder handoff. Call the orchestrator_flow helper "
            "tool with kind runner to execute the approved check python -B test_label.py. Report the runner's actual evidence "
            "in a required check named native-runner, including the command and exit status.")
        wrapper = result["wrapper"]
        self.assert_shell_checks(wrapper)
        assert self.used_helper("runner"), self.events
        assert any(check["name"] == "native-runner" and check["status"] == "pass" and "test_label.py" in check["details"]
                   for check in wrapper["checks"]), wrapper["checks"]
        assert wrapper["accepted"] == "true", wrapper
        self.record(result)
        assert self.flow.log["status"] == "code_approved"
        assert self.git("status", "--porcelain") == ""
        print("Verified native Codex Planner, Architect, Coder and Reviewer returns, helpers and delivered artifacts.", flush=True)

    def controls(self):
        """A steered coherent yield, recorded as coordination, then a resumed turn stopped during a command."""
        self.seed_accepted_spec()
        self.flow.authorize()
        self.flow.start_coding()
        self.checkpoint()
        head = self.git("rev-parse", "HEAD")

        def probe(name, seconds):
            marker = self.directory / (name + ".pid")
            script = self.directory / (name + ".py")
            script.write_text(f"import os, pathlib, time\npathlib.Path({str(marker)!r}).write_text(str(os.getpid()))\n"
                              f"time.sleep({seconds})\n", encoding="utf-8")
            return marker, script

        marker, script = probe("yield", 20)
        yielded = self.guest(
            "Coder", "Before any task work, run this disposable process probe once with your shell: "
            f"{PYTHON} -B \"{script.as_posix()}\". It is not a product check. After it finishes, continue with the approved tasks.",
            steer_when=(marker, "The Orchestrator needs Git now. Yield at your current coherent point: make no further edits, "
                                "commits or checks. Your final message must be Coder coordination details JSON with your "
                                "invocation, a summary, task_progress for any task you completed (else []), blockers [], "
                                "references [] and yielded true."))
        assert any(event["event"] == "steer_sent" for event in self.events), self.events
        assert self.git("rev-parse", "HEAD") == head and self.git("status", "--porcelain") == ""
        details = self.record(yielded)
        assert details.get("yielded") is True and self.flow.log["history"][-1]["event"] == "coding-updated", details
        head = self.git("rev-parse", "HEAD")  # The recorded report's log checkpoint.

        marker, script = probe("stop", 90)
        stopped = self.guest(
            "Coder", "The Orchestrator has finished its Git update. Before resuming task work, run this disposable process probe "
            f"once with your shell: {PYTHON} -B \"{script.as_posix()}\". The host will stop this turn during the probe.",
            resume=yielded["resume"], stop_when=marker, expect_stop=True)
        pid = int(marker.read_text())
        survived = alive(pid)
        print(f"Stopped launch {stopped['thread']}; probe PID {pid} {'survived' if survived else 'ended'} with App Server.",
              flush=True)
        deadline = time.monotonic() + 120
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(1)
        assert self.git("rev-parse", "HEAD") == head and self.git("status", "--porcelain") == ""
        assert not survived, "The probe command outlived the stopped App Server"
        print("Verified a steered coherent yield, its recorded coordination report, and a stop during an active command.",
              flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-bin")
    parser.add_argument("--claude-bin")
    parser.add_argument("--codex-model", required=True)
    parser.add_argument("--codex-effort", required=True)
    parser.add_argument("--claude-model", required=True)
    parser.add_argument("--claude-effort", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--controls-only", action="store_true")
    mode.add_argument("--from-seeded-spec", action="store_true")
    mode.add_argument("--from-authorized-spec", action="store_true")
    args = parser.parse_args()
    # A sibling of the checkout keeps ordinary inherited permissions on Windows.
    parent = ROOT.parent
    directory = parent / ("flow-claude-host-" + uuid4().hex[:12])
    directory.mkdir()
    try:
        fixture = ClaudeHostFixture(directory, args)
        if args.controls_only:
            fixture.controls()
        elif args.from_authorized_spec:
            fixture.seed_accepted_spec()
            fixture.implementation_and_review()
        elif args.from_seeded_spec:
            fixture.seed_spec()
            fixture.review_spec()
            fixture.implementation_and_review()
        else:
            fixture.planner()
            fixture.review_spec()
            fixture.implementation_and_review()
    finally:
        def remove_readonly(remove, path, error):
            target = Path(path)
            if not isinstance(error[1], PermissionError) or not target.resolve().is_relative_to(directory):
                raise error[1]
            os.chmod(target, stat.S_IREAD | stat.S_IWRITE)
            remove(path)

        if os.environ.get("FLOW_KEEP_FIXTURE"):
            print(f"Kept fixture at {directory}", flush=True)
        else:
            shutil.rmtree(directory, onerror=remove_readonly)


if __name__ == "__main__":
    main()

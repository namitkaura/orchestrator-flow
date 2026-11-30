"""Workspace tools exposed to a restricted Claude delegation session."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from checkpoint_state import advertised_tip, git, inspect_delivery, record_push_attempt, record_push_failure
from read_spec_body import body_chunk, check_document, progress_basis
from workflow_artifacts import ValidationError, require
from workflow_protocol import log_locations, relative_path, replay
from validate_orchestrator_artifacts import prepare_handoff, validate_workspace

MAX_TEXT = 12_000
PRIVATE = {".git", ".claude", ".codex", ".agents", ".aws", ".ssh"}


def clipped(text, limit=MAX_TEXT):
    return text if len(text) <= limit else text[:limit] + "\n[truncated]"


def path_parts(ref):
    parts = relative_path(ref).split("/")
    require(all(part.casefold() not in PRIVATE and not any(c in part for c in '<>"|?*')
                and part == part.rstrip(" .") for part in parts), "Path is protected or invalid")
    return parts


def path_key(ref):
    return os.path.normcase(ref).replace("\\", "/")


def scope_contains(ref, scope):
    ref, scope = path_key(ref), path_key(scope)
    return ref.startswith(scope) if scope.endswith("/") else ref == scope


class Workspace:
    def __init__(self, manifest):
        self.manifest = manifest
        self.root = Path(manifest["workspace"]).resolve(strict=True)
        self.invocation = manifest["invocation"]
        self.role = self.invocation["role"]
        self.log_path = self.path(manifest["log_ref"])
        self.log_bytes = self.log_path.read_bytes()
        self.log = json.loads(self.log_bytes.decode("utf-8-sig"))
        self.state = replay(self.log)
        self.branch = self.log["branch_context"]
        self.head = self.git("rev-parse", "HEAD")
        self.delivery_uncertain = False

    def path(self, ref):
        parts = path_parts(ref)
        candidate = self.root
        for part in parts:
            candidate /= part
            try:
                attrs = candidate.lstat()
            except FileNotFoundError:
                continue
            require(not stat.S_ISLNK(attrs.st_mode) and not getattr(attrs, "st_file_attributes", 0) &
                    getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0), "Symbolic links and junctions are outside guest scope")
            require(stat.S_ISDIR(attrs.st_mode) or stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1,
                    "Guest paths must use directories or ordinary unshared files")
        resolved = candidate.resolve()
        require(resolved.is_relative_to(self.root) and
                path_key(resolved.relative_to(self.root).as_posix()) == path_key(ref),
                "Path escapes the workspace or uses a filesystem alias")
        reserved = os.path.isreserved(candidate) if hasattr(os.path, "isreserved") else candidate.is_reserved()
        require(not reserved, "Path is reserved by the operating system")
        return candidate

    def git(self, *args):
        return git(self.root, "--no-optional-locks", "--literal-pathspecs", *args).stdout.rstrip("\r\n")

    def assert_ownership(self):
        require(not self.delivery_uncertain, "Checkpoint delivery needs Orchestrator reconciliation")
        require(self.log_path.read_bytes() == self.log_bytes, "Orchestrator history changed during the guest turn")
        require(self.git("branch", "--show-current") == self.branch["feature_branch"]
                and self.git("rev-parse", "HEAD") == self.head, "Guest no longer owns the current branch and HEAD")

    def write_allowed(self, ref):
        candidate = self.path(ref)
        directories = log_locations(self.log)
        protected = [f"{d}/{name}" for d in directories for name in ("task_log.json", "known-issues.md")]
        protected.append(".orchestrator-flow.json")
        require(all(not scope_contains(ref, item) for item in protected), "This file belongs to Orchestrator")
        if self.role == "Planner":
            require(any(scope_contains(ref, item) for item in self.manifest["write_paths"]),
                    "This path is outside the Planner's current draft or research scope")
        elif self.role == "Coder":
            require(any(scope_contains(ref, item) for item in self.manifest["write_paths"]),
                    "This path is outside the approved Coder scope")
            protected_docs = [f"{d}/{name}" for d in directories
                              for name in ("requirements.md", "design.md", "manual-test-plan.md", "research/")]
            protected_docs.extend(f"{d}/tasks.md" for d in directories if d != self.log["feature_dir"])
            require(all(not scope_contains(ref, item) for item in protected_docs), "This artifact belongs to Planner")
        else:
            raise ValidationError("This role is read-only")
        return candidate

    def files(self, prefix=""):
        if prefix:
            self.path(prefix.rstrip("/"))
        output = self.git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
        selected = [p for p in dict.fromkeys(output.split("\0")) if p and p.startswith(prefix)
                    and not any(x.casefold() in PRIVATE for x in p.split("/"))]
        return clipped("\n".join(selected))

    def read(self, path, offset=0):
        require(type(offset) is int and offset >= 0, "offset must be a nonnegative integer")
        file = self.path(path)
        require(file.is_file(), "Requested path is not a file")
        with file.open("r", encoding="utf-8-sig", newline="") as stream:
            # Return a chunk with character offsets; contain even sparse or binary files.
            require(file.stat().st_size <= 10_000_000, "Requested file exceeds the text reader limit")
            data = stream.read()
        require(offset <= len(data), "offset is past end of file")
        end = min(len(data), offset + MAX_TEXT)
        return {"text": data[offset:end], "next_offset": end, "eof": end == len(data)}

    def spec(self, path, offset=0, history=False):
        return body_chunk(self.path(path), offset, history=history)

    def diff(self, path="", offset=0):
        require(type(offset) is int and offset >= 0, "offset must be a nonnegative integer")
        if path:
            self.path(path)
        args = ("--", path) if path else ("--",)
        data = self.git("diff", "--no-ext-diff", "--no-textconv", "--no-renames", self.branch["baseline_commit"], *args)
        end = min(len(data), offset + MAX_TEXT)
        require(offset <= end, "offset is past end of diff")
        return {"text": data[offset:end], "next_offset": end, "eof": end == len(data)}

    def status(self):
        return {"branch": self.git("branch", "--show-current"), "head": self.git("rev-parse", "HEAD"),
                "changes": clipped(self.git("status", "--short"))}

    def write(self, path, text, before=None):
        self.assert_ownership()
        file = self.write_allowed(path)
        require(len(text) <= 150_000, "Use a bounded text update")
        exists = file.exists()
        require(not exists or before is not None, "Supply matching existing text for an edit")
        require(exists or before is None, "Cannot replace text in a missing file")
        old = file.read_bytes().decode("utf-8-sig") if exists else ""
        if before is not None:
            require(before and old.count(before) == 1, "Replacement must match existing text exactly once")
            text = old.replace(before, text, 1)
        if self.role == "Coder" and scope_contains(path, self.log["tasks_ref"]):
            require(exists and progress_basis(old) == progress_basis(text), "Coder may change task progress only")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8", newline="")
        return {"path": path, "changed": old != text}

    def remove(self, path):
        self.assert_ownership()
        require(self.role == "Coder" and not scope_contains(path, self.log["tasks_ref"]),
                "Only authorized Coder implementation paths can be removed")
        target = self.write_allowed(path)
        require(target.is_file(), "Removal requires an explicit existing file")
        target.unlink()
        return {"removed": path}

    def publish(self, paths, message):
        self.assert_ownership()
        require(paths and len(set(map(path_key, paths))) == len(paths), "List distinct owned files to publish")
        for path in paths:
            file = self.write_allowed(path)
            tracked = path in self.git("ls-files", "-z", "--cached", "--", path).split("\0")
            require(file.is_file() or not file.exists() and self.role == "Coder" and tracked,
                    "Checkpoints require explicit files or tracked Coder removals")
            if self.role == "Planner" and any(scope_contains(path, self.log[f"{name}_ref"])
                                              for name in ("requirements", "design", "tasks")):
                with file.open(encoding="utf-8-sig") as stream:
                    stream.readline()
                    version = re.fullmatch(r"Content version: ([1-9]\d*)", stream.readline().rstrip("\r\n"))
                require(version and len(version[1]) <= 5, "Specification needs a valid Content version on line 2")
                check_document(file, int(version[1]))
        require(re.fullmatch(r"[^\r\n]{1,150}", message) and "Orchestrator-" not in message,
                "Supply one checkpoint subject without trailers")
        require(inspect_delivery(self.root, self.log)["delivery"] == "delivered",
                "Reconcile prior checkpoint delivery before publishing")
        self.delivery_uncertain = True  # A partially published checkpoint requires host reconciliation.
        untracked = set(self.git("ls-files", "-z", "--others", "--exclude-standard", "--", *paths).split("\0"))
        new_paths = [path for path in paths if path in untracked]
        if new_paths:
            self.git("add", "--intent-to-add", "--", *new_paths)
        footer = [f"Orchestrator-Feature: {self.log['feature']}", "Orchestrator-Checkpoint: artifacts",
                  f"Orchestrator-Role: {self.role}",
                  "Orchestrator-Invocation: {trigger_event_id}/{role}/{attempt}".format(**self.invocation)]
        phase_id = self.state.entries[self.invocation["trigger_event_id"]]["details"].get("work_scope", {}).get("phase_id")
        if phase_id:
            footer.append(f"Orchestrator-Phase: {phase_id}")
        self.git("commit", "--only", "-m", message, "-m", "\n".join(footer), "--", *paths)
        commit = self.git("rev-parse", "HEAD")
        attempt = record_push_attempt(self.root, self.log)
        ref = "refs/heads/" + self.branch["feature_branch"]
        push = git(self.root, "push", "--porcelain", "--", self.branch["remote"], f"{commit}:{ref}", check=False)
        if push.returncode:
            record_push_failure(self.root, self.log["feature"], attempt["attempt_id"], push.returncode,
                                "Guest artifact push failed; inspect the recorded attempt and remote branch")
            raise ValidationError("Artifact push failed; yield ownership for Orchestrator recovery")
        tip = advertised_tip(self.root, self.branch)
        require(tip and git(self.root, "merge-base", "--is-ancestor", commit, tip, check=False).returncode == 0,
                "Artifact delivery is uncertain; yield ownership for Orchestrator recovery")
        self.head = commit
        self.delivery_uncertain = False
        return {"checkpoint_commit": commit, "delivered": True, "publishing_role": self.role}

    def validate_return(self, wrapper):
        candidate = prepare_handoff(self.log, wrapper)
        validate_workspace(replay(candidate), self.root)
        return {"valid": True, "event": candidate["history"][-1]["event"]}

    def run_check(self, check_id):
        argv = self.manifest["checks"].get(check_id)
        require(argv is not None, "Check is outside the accepted command scope")
        # No guest-controlled executable, flags, cwd, environment, or shell.
        with tempfile.TemporaryFile() as output:
            try:
                run = subprocess.run(argv, cwd=self.root, stdin=subprocess.DEVNULL, stdout=output,
                                     stderr=subprocess.STDOUT, timeout=180, check=False)
            except subprocess.TimeoutExpired:
                # A child may still be alive in the supervisor's job. Stop the
                # complete turn before another tool call or writer can run.
                Path(self.manifest["stop_path"]).touch()
                raise ValidationError("Check timed out; stopping the complete guest process tree")
            output.seek(0)
            preview = output.read(MAX_TEXT + 1).decode("utf-8", errors="replace")
        return {"argv": argv, "exit_code": run.returncode, "output": clipped(preview)}

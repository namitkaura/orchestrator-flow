"""Opt-in real Claude Code Orchestrator run in a disposable consumer, answered turn by turn by a tester.

setup  Create the consumer: the live Claude seed, a completed proposal, a local bare remote, and project-level links
       to this checkout's Claude skill and agents. Prints the consumer directory.
say    Send one user message to the headless Orchestrator session (started on first use) and stream a concise
       transcript until the session is idle and waiting for the user. Prints the Orchestrator's last text.

The tester supplies the user's decisions. The driver makes none and never edits the consumer.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from queue import Empty, Queue
from threading import Thread
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SESSION_VARIABLES = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_HOST_SESSION_ID",
                     "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_PID",
                     "CLAUDE_CODE_CHILD_NOTES_DIR", "CLAUDE_EFFORT", "MSYS_NO_PATHCONV")
TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Agent,SendMessage,Skill,TaskOutput,TaskStop"


def git(*argv, cwd):
    subprocess.run(["git", *argv], cwd=cwd, check=True, capture_output=True)


def fixture_directory(parent):
    directory = parent.resolve(strict=True) / ("flow-claude-orchestrator-" + uuid4().hex[:12])
    directory.mkdir()
    return directory


def setup(args):
    directory = fixture_directory(args.parent)
    repo = directory / "line-list"
    shutil.copytree(ROOT / "tests/live/claude/seed", repo)
    git("init", "-q", "--bare", "-b", "main", str(directory / "line-list.git"), cwd=directory)
    git("init", "-q", "-b", "main", cwd=repo)
    git("config", "user.name", "Workflow fixture", cwd=repo)
    git("config", "user.email", "flow-fixture@example.invalid", cwd=repo)
    git("remote", "add", "origin", str(directory / "line-list.git"), cwd=repo)
    feature = repo / ".docs/specs" / args.feature
    feature.mkdir(parents=True)
    shutil.copyfile(ROOT / "tests/live/common/proposals" / args.proposal, feature / "proposal.md")
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "chore: bootstrap the line list project", cwd=repo)
    git("push", "-q", "-u", "origin", "main", cwd=repo)
    install(repo)
    print(repo)


def setup_codex_hosted(args):
    """A delivered log from an earlier Codex-hosted release, paused at the coding-authorization boundary."""
    sys.path.insert(0, str(ROOT / "tests"))
    from native_codex_guest import NativeFixture

    class CodexHosted(NativeFixture):
        WORKFLOW_VERSION = args.from_codex_log

        @staticmethod
        def assign(roles, _):
            for role in ("planner", "architect", "coder", "reviewer", "helpers"):
                roles[role] = {"model": "gpt-6-luna", "reasoning_effort": "medium"}

    directory = fixture_directory(args.parent)
    fixture = CodexHosted(directory, args)
    fixture.seed_accepted_spec()
    install(fixture.repo)
    print(fixture.repo)


def install(repo):
    """Project-level installation for this disposable consumer only; Git ignores it there."""
    (repo / ".claude/skills").mkdir(parents=True, exist_ok=True)
    skill, link = ROOT / ".claude/skills/orchestrator-flow", repo / ".claude/skills/orchestrator-flow"
    if os.name == "nt":
        import _winapi  # A junction needs no symlink privilege.
        _winapi.CreateJunction(str(skill), str(link))
    else:
        os.symlink(skill, link, target_is_directory=True)
    if not (repo / ".claude/agents/orchestrator-flow").exists():
        shutil.copytree(ROOT / ".claude/agents/orchestrator-flow", repo / ".claude/agents/orchestrator-flow")
    with (repo / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
        exclude.write(".claude/\n")


def say(args):
    repo = args.consumer.resolve()
    state_path = repo.parent / "session.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    env = {key: value for key, value in os.environ.items() if key not in SESSION_VARIABLES}
    argv = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--model", args.model, "--permission-mode", "dontAsk", "--allowedTools", TOOLS]
    if args.effort:
        argv += ["--effort", args.effort]
    if state.get("session"):
        argv += ["--resume", state["session"]]
    else:
        state["session"] = str(uuid4())
        argv += ["--session-id", state["session"]]
        state_path.write_text(json.dumps(state), encoding="utf-8")
    message = sys.stdin.read() if args.message == "-" else args.message
    transcript = (repo.parent / "transcript.log").open("a", encoding="utf-8")

    def show(text):
        print(text, flush=True)
        transcript.write(text + "\n")
        transcript.flush()

    show(f"\n=== USER\n{message}")
    process = subprocess.Popen(argv, cwd=repo, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               text=True, encoding="utf-8")
    process.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": message}}) + "\n")
    process.stdin.flush()
    lines = Queue()
    Thread(target=lambda: [lines.put(line) for line in process.stdout] + [lines.put(None)], daemon=True).start()
    running, final, notified, idle = [], "", False, False
    while True:
        try:
            # A notification that arrived during a turn starts another turn shortly after it ends.
            line = lines.get(timeout=30 if idle else None)
        except Empty:
            break
        if line is None:
            break
        event = json.loads(line)
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "assistant" and not event.get("parent_tool_use_id"):
            for block in event["message"]["content"]:
                if block.get("type") == "text" and block["text"].strip():
                    show("ORCHESTRATOR: " + block["text"][:1500])
                elif block.get("type") == "tool_use":
                    show(f"  tool {block['name']}: " + json.dumps(block.get("input"), ensure_ascii=False)[:400])
        elif kind == "user" and not event.get("parent_tool_use_id"):
            for block in event["message"].get("content") if isinstance(event["message"].get("content"), list) else []:
                if block.get("type") == "tool_result" and block.get("is_error"):
                    content = block.get("content")
                    show("  tool error: " + (content if isinstance(content, str) else json.dumps(content))[:400])
        elif kind == "system" and subtype == "background_tasks_changed":
            running = [task.get("description", "")[:80] for task in event.get("tasks", [])]
            show(f"  background tasks: {running}")
        elif kind == "system" and subtype == "init":
            notified = idle = False
            show(f"  session {event.get('session_id', 'unreported')}, model {event.get('model', 'unreported')}")
        elif kind == "system" and subtype == "task_notification":
            notified = True
            show(f"  notification: {event.get('status')} {event.get('summary', '')[:160]}")
        elif kind == "result":
            final = event.get("result") or ""
            show(f"  turn ended ({event.get('subtype')}); background tasks: {running}")
            if not running and not notified:
                break
            idle = not running
    process.stdin.close()
    try:
        process.wait(timeout=15)
    except subprocess.TimeoutExpired:  # An idle session can wait for input that never comes; its state is saved.
        process.terminate()
        process.wait()
    show(f"=== WAITING FOR USER (exit {process.returncode})\n{final}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("setup")
    create.add_argument("--parent", type=Path, default=ROOT.parent, help="Existing parent for the disposable run")
    create.add_argument("--feature", default="v0.2.0-line-filter")
    create.add_argument("--proposal", default="04-contains-filter.md")
    create.add_argument("--from-codex-log", metavar="VERSION",
                        help="Instead, a delivered Codex-hosted log at this earlier workflow version, ready for coding")
    talk = commands.add_parser("say")
    talk.add_argument("consumer", type=Path)
    talk.add_argument("message", help="The user's message, or - for stdin")
    talk.add_argument("--model", default="sonnet", help="The Orchestrator session's model")
    talk.add_argument("--effort", help="The Orchestrator session's native reasoning effort")
    args = parser.parse_args()
    if args.command == "say":
        say(args)
    elif args.from_codex_log:
        setup_codex_hosted(args)
    else:
        setup(args)


if __name__ == "__main__":
    main()

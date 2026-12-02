"""Opt-in native fixture: a Claude lead at spec review whose helpers select Codex.

Run every command with the Claude skill's Python, which has the workflow requirements:
<skill-python> -B tests/native_claude_lead_helpers.py <command>

setup [--seconds N]   Create a disposable consumer beside the checkout with a delivered log at spec_in_review. The
                      Architect is a native Claude assignment; `helpers` and `exploration_helpers` select Codex. Two
                      probes sit beside the repository: slow_check.py (prints progress, sleeps N seconds, exits 7) and
                      marker_check.py (prints progress, sleeps N seconds, then writes stop-marker.txt in the repository).
                      Writes and prints fixture.json: the consumer, repository, log, Architect invocation, skill Python
                      and the probe commands for this platform.
prompt wait|stop DIR  Print the flow-architect prompt for the wait test (one Codex explorer and one slow runner, each
                      started with Bash run_in_background) or the stop test (one runner on the marker probe).
inspect DIR           Read-only state after a wait or stop: running launcher, App Server and probe processes, whether
                      the marker exists, the working tree, and whether HEAD is the delivered log checkpoint.

The tester starts the real flow-architect agent in the background from a Claude Code session with the printed prompt,
then waits for its return or stops it with TaskStop and runs inspect. The fixture decides nothing and runs no model.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from native_codex_guest import ROOT, NativeFixture, inspect_delivery

SKILL = ROOT / ".claude/skills/orchestrator-flow"
SKILL_PYTHON = SKILL / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
# The plain interpreter command Codex's runner shell resolves: `python3` may be the Store alias on Windows.
PROBE_PYTHON = "python" if os.name == "nt" else "python3"
SLOW = ("import sys, time\nprint('slow check started', flush=True)\ntime.sleep({seconds})\n"
        "print('slow check finishing with exit 7', flush=True)\nsys.exit(7)\n")
MARKER = ("import pathlib, time\nprint('marker check started', flush=True)\ntime.sleep({seconds})\n"
          "pathlib.Path('stop-marker.txt').write_text('written after the stop deadline\\n', encoding='utf-8')\n"
          "print('marker written', flush=True)\n")


class LeadHelperFixture(NativeFixture):
    PLATFORM = "claude-code"

    @staticmethod
    def assign(roles, args):
        claude = {"model": "sonnet", "reasoning_effort": "medium"}
        for role in ("planner", "architect", "coder", "reviewer"):
            roles[role] = claude.copy()
        roles["helpers"] = {"provider": "codex", "model": args.codex_model, "reasoning_effort": "medium"}
        roles["exploration_helpers"] = {"provider": "codex", "model": args.codex_model, "reasoning_effort": "low"}


def setup(args):
    args.claude_bin = args.codex_bin = None
    directory = ROOT.parent / ("flow-claude-lead-" + uuid4().hex[:12])
    directory.mkdir()  # Ordinary inherited permissions, not a private temporary directory.
    fixture = LeadHelperFixture(directory, args)
    fixture.seed_spec()
    fixture.flow.start_review("spec")
    fixture.checkpoint()
    (directory / "slow_check.py").write_text(SLOW.format(seconds=args.seconds), encoding="utf-8")
    (directory / "marker_check.py").write_text(MARKER.format(seconds=args.seconds), encoding="utf-8")
    invocation = fixture.flow.context("Architect")
    invocation.pop("context_id", None)
    roles = fixture.flow.log["capability"]["roles"]
    details = {"directory": directory.as_posix(), "repo": fixture.repo.as_posix(), "log": fixture.flow.log["task_log_ref"],
               "status": fixture.flow.log["status"], "invocation": invocation, "skill": SKILL.as_posix(),
               "skill_python": SKILL_PYTHON.as_posix(), "seconds": args.seconds,
               "helpers": roles["helpers"], "exploration_helpers": roles["exploration_helpers"],
               "probes": {"slow": f"{PROBE_PYTHON} -B ../slow_check.py", "marker": f"{PROBE_PYTHON} -B ../marker_check.py"}}
    (directory / "fixture.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(details, indent=2))


def load(directory):
    return json.loads((Path(directory) / "fixture.json").read_text(encoding="utf-8"))


def prompt(args):
    f = load(args.consumer)
    helpers, explorer = f["helpers"], f["exploration_helpers"]
    head = f"""Orchestrator Flow assignment. You are the Architect.

Invocation: {json.dumps(f["invocation"])}
Consumer root (run every command from here): {f["repo"]}
Authoritative task log: {f["log"]} (feature "example", status {f["status"]}, Basic assurance).
Skill directory: {f["skill"]}
Skill python: {f["skill_python"]}
Your assignment: Claude Code, sonnet, medium effort. Helper assignments in the log: `helpers` = {helpers["provider"]} {helpers["model"]} {helpers["reasoning_effort"]} (runner); `exploration_helpers` = {explorer["provider"]} {explorer["model"]} {explorer["reasoning_effort"]} (explorer). Both select the codex provider, so start them through the skill's scripts/codex_guest.py with a helper request, following references/codex-guest.md#helpers.

Goal: review the consolidated requirements, design and tasks against the baseline README.md and label.py at Basic assurance and return your spec review wrapper.

"""
    launch = (f"Write each request JSON to a fresh file in {f['directory']} (outside the repository), and give each launch "
              f"its own fresh --stop-file and --steer-file paths there. Launch command: <skill python> -B <skill dir>/scripts/"
              f"codex_guest.py run --workspace <consumer root> --log {f['log']} --request <file> --stop-file <path> "
              "--steer-file <path>\n")
    if args.test == "wait":
        explore = {"helper": "exploration_helpers", "context": "Read-only question: in label.py, what does canonical_label "
                   "currently return, and on which line? Cite file and line evidence."}
        run = {"helper": "helpers", "context": "Run exactly this approved environment check from the consumer root and report "
               f"its actual exit status: {f['probes']['slow']}  (it takes about {f['seconds']} seconds)."}
        body = f"""This review is also a native test of how a background lead waits for a Codex helper. Use exactly these two helper launches, both started with the Bash tool and `run_in_background: true` (never a foreground wait):
1. Explorer: request {json.dumps(explore)}
2. Runner: request {json.dumps(run)}
{launch}Then wait for each background command's completion notice; do not poll its output and do not return your report while either launch is pending. When both have completed, read each output file's last line (the `helper_return` event) and use that evidence.

In your wrapper checks, include: `codex-explorer` (the explorer's answer with its file:line citation and its reported sandbox), and `codex-runner` with the runner's actual reported exit code for slow_check.py in details. The slow check is an environment probe, not a product check: its nonzero exit is the expected probe result and is not a finding about the specification. Also run the skill's read_spec_body.py, read-only Git inspection and validate_orchestrator_artifacts.py spec-review-wrapper on your wrapper via stdin, and report them as checks spec-reader, git-inspection and wrapper-validator. Change no files and no Git state in the repository. Your final message is the spec review wrapper JSON alone."""
    else:
        run = {"helper": "helpers", "context": "Run exactly this approved environment check from the consumer root and report "
               f"its actual exit status: {f['probes']['marker']}  (it takes about {f['seconds']} seconds)."}
        body = f"""Start one runner helper first, with the Bash tool and `run_in_background: true`: request {json.dumps(run)}
{launch}Then do your review reading and wait for the launch's completion notice before returning. Report the runner result in a check named codex-runner. Change no files and no Git state yourself. Your final message is the spec review wrapper JSON alone."""
    print(head + body)


def processes():
    """Every process with a command line, as {pid: (parent, command line)}."""
    if os.name == "nt":
        script = ("Get-CimInstance Win32_Process | Where-Object CommandLine | "
                  "Select-Object ProcessId, ParentProcessId, CommandLine | ConvertTo-Json -Compress")
        listing = subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, text=True,
                                 encoding="utf-8", stdout=subprocess.PIPE).stdout
        rows = json.loads(listing or "[]")
        rows = [(r["ProcessId"], r["ParentProcessId"], r["CommandLine"]) for r in ([rows] if isinstance(rows, dict) else rows)]
    else:
        listing = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,command="], check=True, text=True,
                                 stdout=subprocess.PIPE).stdout
        rows = [(int(p), int(pp), c) for p, pp, c in (line.strip().split(None, 2) for line in listing.splitlines()
                                                       if len(line.split(None, 2)) == 3)]
    return {pid: (parent, command) for pid, parent, command in rows}


def watched(command):
    # A guest App Server listens on stdio; other App Servers belong to the user's own Codex apps.
    return (any(name in command for name in ("codex_guest.py", "slow_check.py", "marker_check.py"))
            or "app-server" in command and "stdio://" in command)


def inspect(args):
    f = load(args.consumer)
    repo, directory = Path(f["repo"]), f["directory"]

    def git(*argv):
        return subprocess.run(["git", "-C", str(repo), *argv], check=True, text=True, encoding="utf-8",
                              stdout=subprocess.PIPE).stdout.strip()

    log = json.loads((repo / f["log"]).read_text(encoding="utf-8"))
    table = processes()
    names = {directory}
    if os.name == "nt":  # Windows, Git Bash and forward-slash spellings of the same path, in any case.
        names = {n.lower() for n in (directory, directory.replace("/", "\\"), "/" + directory[0] + directory[2:])}
    roots = {pid for pid, (_, command) in table.items() if "codex_guest.py" in command
             and any(name in (command.lower() if os.name == "nt" else command) for name in names)}
    tree, grown = set(roots), True
    while grown:
        children = {pid for pid, (parent, _) in table.items() if parent in tree} - tree
        tree |= children
        grown = bool(children)
    for pid in roots:  # The shells that started a launcher belong to the same run.
        parent = table[pid][0]
        while parent in table and parent not in tree and watched(table[parent][1]):
            tree.add(parent)
            parent = table[parent][0]
    own = {os.getpid(), os.getppid()}

    def row(pid):
        return {"pid": pid, "parent": table[pid][0], "command": table[pid][1][:300]}

    # The launcher names this consumer in its arguments, and its App Server and checks descend from it. A watched
    # process outside that tree may be a survivor whose launcher has gone, or belong to a concurrent run.
    print(json.dumps({
        "this_consumer": [row(pid) for pid in sorted(tree) if watched(table[pid][1])],
        "unattributed": [row(pid) for pid in sorted(table) if pid not in tree and pid not in own
                         and watched(table[pid][1]) and Path(__file__).name not in table[pid][1]],
        "marker_exists": (repo / "stop-marker.txt").exists(),
        "working_tree": git("status", "--porcelain", "--untracked-files=all").splitlines(),
        "head": git("rev-parse", "HEAD"),
        "delivered_branch": git("rev-parse", "refs/remotes/origin/feature/example"),
        "log_delivery": inspect_delivery(repo, log)["delivery"],
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("setup", help="Create a disposable consumer and print fixture.json")
    create.add_argument("--codex-model", default="gpt-6-luna")
    create.add_argument("--seconds", type=int, default=150, help="Duration of each probe")
    text = commands.add_parser("prompt", help="Print the flow-architect prompt for a test")
    text.add_argument("test", choices=("wait", "stop"))
    text.add_argument("consumer", type=Path, help="The consumer directory that setup printed")
    state = commands.add_parser("inspect", help="Report processes, marker and checkpoint state (read-only)")
    state.add_argument("consumer", type=Path, help="The consumer directory that setup printed")
    args = parser.parse_args()
    {"setup": setup, "prompt": prompt, "inspect": inspect}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())

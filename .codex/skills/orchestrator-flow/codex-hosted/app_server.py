"""Small stdio JSON-RPC client for a locally signed-in Codex App Server."""

from contextlib import suppress
import json
from queue import Empty, Queue
import subprocess
from threading import Thread


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


class AppServerExitUnconfirmed(ValueError):
    """The process could still be running after a stop failure."""


class AppServer:
    def __init__(self, binary, workspace, env, cancelled):
        self.binary, self.workspace, self.env = binary, workspace, env
        self.cancelled = cancelled
        self.lines = Queue()
        self.next_id = 0
        self.received_bytes = 0
        self.refusals = []
        self.refusal_count = 0

    def __enter__(self):
        if self.cancelled():
            raise InterruptedError("Codex helper stopped before launch.")
        self.process = subprocess.Popen([self.binary, "app-server", "--listen", "stdio://"],
                                        cwd=self.workspace, env=self.env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE)
        self.reader = Thread(target=self.read_stdout, daemon=True)
        self.reader.start()
        return self

    def __exit__(self, *exc):
        try:
            stop(self.process)
        except OSError as exc:
            if self.process.poll() is None:
                raise AppServerExitUnconfirmed("Codex App Server exit is unconfirmed.") from exc
        finally:
            with suppress(BrokenPipeError):
                self.process.stdin.close()
            # A descendant could still hold the pipe after the server exits.
            self.reader.join(timeout=0.2)
            if not self.reader.is_alive():
                self.process.stdout.close()

    def read_stdout(self):
        try:
            for line in self.process.stdout:
                self.lines.put(line)
        finally:
            self.lines.put(None)

    def send(self, **message):
        self.process.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        self.process.stdin.flush()

    def refuse(self, message):
        method = message["method"]
        self.refusal_count += 1
        if len(self.refusals) < 6:
            self.refusals.append(method[:120])
        if method == "mcpServer/elicitation/request":
            self.send(id=message["id"], result={"action": "decline"})
        elif method == "item/permissions/requestApproval":
            self.send(id=message["id"], result={"permissions": {}, "scope": "turn"})
        elif method in {"item/commandExecution/requestApproval", "item/fileChange/requestApproval"}:
            self.send(id=message["id"], result={"decision": "decline"})
        else:
            self.send(id=message["id"], error={"code": -32601, "message": "Unexpected request refused by helper client."})

    def messages(self):
        while True:
            if self.cancelled():
                raise InterruptedError("Codex helper stopped.")
            try:
                line = self.lines.get(timeout=0.1)
            except Empty:
                continue
            if line is None:
                raise ValueError(f"Codex App Server closed its stream (exit {self.process.poll()}).")
            self.received_bytes += len(line)
            if not line.strip():
                continue
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError("Codex App Server sent an invalid JSON-RPC message.")
            if "id" in message and "method" in message:
                self.refuse(message)
            else:
                yield message

    def request(self, method, params, on_event=None):
        self.next_id += 1
        request_id = self.next_id
        self.send(id=request_id, method=method, params=params)
        for message in self.messages():
            if message.get("id") == request_id:
                if "error" in message:
                    detail = message["error"].get("message", "unknown error")
                    raise ValueError(f"Codex {method}: {detail[:500]}")
                return message["result"]
            if on_event and "method" in message:
                on_event(message)

    def initialize(self):
        self.request("initialize", {"clientInfo": {"name": "orchestrator_flow", "version": "2.2.0"}})
        self.send(method="initialized")

"""Run the actual CLIs in temporary homes against a loopback-only scripted provider."""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
MANAGER = "claude-sonnet-4-6"
LOW = "claude-haiku-4-5"
HIGH = "claude-opus-4-6"


def decide(server, req):
    tools = {t["name"] for t in req.get("tools", [])}
    messages = json.dumps(req["messages"])
    host = server.host
    if "Plan before spending" in str(req.get("system")):
        step = server.step
        server.manager_tools = tools
        if host == "pi" and not server.attempted:
            server.attempted = True
            return "write", {
                "path": "forbidden.txt",
                "content": "manager should never write",
            }
        if host == "pi" and "Dispatch manager must delegate" in messages:
            server.denied = True
        if (
            host == "opencode"
            and step
            and "Observed-" + ["start", "fix", "verify", "escalate"][step - 1]
            not in messages
        ):
            return "Awaiting worker."
        server.step += 1
        if step >= 4:
            return "DISPATCH-TEST-OK"
        stage = ["start", "fix", "verify", "escalate"][step]
        brief = "fixture-" + stage + " inspect sample.txt"
        if host == "pi":
            payload = {
                "brief": brief,
                "role": "verifier" if step == 2 else "worker",
                "model": "anthropic/" + (HIGH if step == 3 else LOW),
            }
            if step == 1:
                payload["workerId"] = re.search(
                    r"[0-9a-f]{8}-[0-9a-f-]{27}", messages
                ).group()
            return ("dispatch_delegate", payload)
        if host == "claude":
            if step == 1:
                # The CLI flushes the subagent transcript asynchronously.
                time.sleep(1)
                match = re.search(r"agentId: ([\w-]+)", messages)
                if match:
                    return ("SendMessage", {"to": match.group(1), "message": brief})
            agent = ["haiku", "haiku", "verifier", "opus"][step]
            return (
                "Agent",
                {
                    "description": "Inspect the sample file",
                    "prompt": brief,
                    "subagent_type": "dispatch:" + agent,
                    "run_in_background": False,
                },
            )
        payload = {
            "agent": [
                "dispatch-worker-1",
                "dispatch-worker-1",
                "dispatch-verifier",
                "dispatch-worker-2",
            ][step],
            "description": "Inspect the sample file",
            "prompt": brief,
        }
        if step == 1:
            match = re.search(r"ses_[a-zA-Z0-9]+", messages)
            if match:
                payload["sessionID"] = match.group()
        return ("subagent", payload)
    if not tools:
        return "Fixture"
    stages = re.findall("fixture-(start|fix|verify|escalate)", messages)
    if not stages:
        return "Fixture"
    stage = stages[-1]
    server.reports[stage] = (req.get("model"), tools, stages, "HQ-779" in messages)
    if stage == "start" and not server.wrote:
        server.wrote = True
        args = {"path": "sample.txt", "content": "file-token-247"}
        if host == "claude":
            return (
                "Write",
                {
                    "file_path": str(server.cwd / "sample.txt"),
                    "content": args["content"],
                },
            )
        return ("write", args)
    if stage == "fix" and not server.corrected:
        server.corrected = True
        if host == "claude":
            return "Write", {
                "file_path": str(server.cwd / "corrected.txt"),
                "content": "corrected-output",
            }
        return "write", {"path": "corrected.txt", "content": "corrected-output"}
    if stage == "verify" and "file-token-247" in messages:
        server.observed = True
    if stage == "verify" and "file-token-247" not in messages and not server.read:
        server.read = True
        return {
            "opencode": ("read", {"path": "sample.txt"}),
            "claude": ("Read", {"file_path": str(server.cwd / "sample.txt")}),
            "pi": ("read", {"path": "sample.txt"}),
        }[host]
    return "Observed-" + stage


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "count_tokens" in self.path:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"input_tokens":100}')
            return
        self.server.requests.append(req)
        model = req.get("model")
        result = decide(self.server, req)
        reason = "end_turn"
        if isinstance(result, tuple):
            name, args = result
            block = {
                "type": "tool_use",
                "id": "toolu_fixt" + str(len(self.server.requests)),
                "name": name,
                "input": {},
            }
            delta = {"type": "input_json_delta", "partial_json": json.dumps(args)}
            reason = "tool_use"
        else:
            block = {"type": "text", "text": ""}
            delta = {"type": "text_delta", "text": result}
        msg = {
            "id": "msg_dispatch_" + str(len(self.server.requests)),
            "type": "message",
            "role": "assistant",
            "content": [],
            "model": model,
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 50, "output_tokens": 0},
        }
        self.send_response(200)
        if not req.get("stream"):
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps(
                    dict(
                        msg, content=[delta | {"type": "text"}], stop_reason="end_turn"
                    )
                ).encode()
            )
            return
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def emit(kind, **data):
            line = json.dumps(dict(type=kind, **data))
            self.wfile.write(f"event: {kind}\ndata: {line}\n\n".encode())

        emit("message_start", message=msg)
        emit("content_block_start", index=0, content_block=block)
        emit("content_block_delta", index=0, delta=delta)
        emit("content_block_stop", index=0)
        emit(
            "message_delta",
            delta={"stop_reason": reason, "stop_sequence": None},
            usage={"output_tokens": 5},
        )
        emit("message_stop")


def exercise(host):
    with (
        TemporaryDirectory() as directory,
        ThreadingHTTPServer(("127.0.0.1", 0), Provider) as server,
    ):
        home = Path(directory)
        cwd = home / "project"
        cwd.mkdir()
        base = f"http://127.0.0.1:{server.server_port}"
        env = {
            "HOME": directory,
            "PATH": os.environ["PATH"],
            "TMPDIR": directory,
            "XDG_CONFIG_HOME": str(home / "config"),
            "XDG_DATA_HOME": str(home / "data"),
            "XDG_CACHE_HOME": str(home / "cache"),
            "XDG_STATE_HOME": str(home / "state"),
            "ANTHROPIC_API_KEY": "local-dispatch-test",
            "ANTHROPIC_BASE_URL": base,
            "CLAUDE_CONFIG_DIR": str(home / "claude"),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "PI_CODING_AGENT_DIR": str(home / "pi"),
            "PI_OFFLINE": "1",
            "OPENCODE_DISABLE_AUTOUPDATE": "true",
        }
        server.host = host
        server.requests = []
        server.step = 0
        server.cwd = cwd
        server.manager_tools = set()
        server.attempted = server.denied = server.observed = server.corrected = False
        server.read = False
        server.reports = {}
        server.wrote = False
        Thread(target=server.serve_forever, daemon=True).start()

        def run(*args):
            p = subprocess.run(
                args,
                cwd=cwd,
                env=env,
                text=True,
                capture_output=True,
                timeout=55,
                check=False,
            )
            if p.returncode:
                print(p.stdout[-800:], p.stderr[:800], file=sys.stderr)
            p.check_returncode()
            return p.stdout

        task = "Dispatch on. Use a fresh worker and verifier for the approved test task. Manager-only marker HQ-779."
        # Distribute only this host's package. Even the shared sources are absent.
        package = home / "distribution"
        if host == "claude":
            for path in (".claude-plugin", "plugins/claude-code"):
                shutil.copytree(ROOT / path, package / path)
            run("claude", "plugin", "marketplace", "add", package)
            run("claude", "plugin", "install", "dispatch@dispatch")
            out = run(
                "claude",
                "-p",
                "--agent",
                "dispatch:manager",
                "--model",
                MANAGER,
                "--allowedTools",
                "Write",
                "--",
                task,
            )
        elif host == "pi":
            env["DISPATCH_MODELS"] = f"anthropic/{LOW},anthropic/{HIGH}"
            shutil.copytree(ROOT / "platforms/pi", package / "platforms/pi")
            shutil.copy(ROOT / "package.json", package)
            run("pi", "install", package)
            (home / "pi/models.json").write_text(
                json.dumps({"providers": {"anthropic": {"baseUrl": base}}})
            )
            out = run(
                "pi",
                "--offline",
                "-p",
                "--no-session",
                "--model",
                "anthropic/" + MANAGER,
                task,
            )
        elif host == "opencode":
            shutil.copytree(ROOT / "platforms/opencode", package)
            run(
                sys.executable,
                package / "install.py",
                cwd,
                "--model",
                "anthropic/" + LOW,
                "--model",
                "anthropic/" + HIGH,
            )
            (cwd / "opencode.json").write_text(
                json.dumps(
                    {
                        "providers": {
                            "anthropic": {"settings": {"baseURL": base + "/v1"}}
                        }
                    }
                )
            )
            out = run(
                "opencode",
                "run",
                "--standalone",
                "--agent",
                "dispatch",
                "--model",
                "anthropic/" + MANAGER,
                task,
            )
        else:
            raise ValueError(host)
        server.shutdown()
        assert set(server.reports) == {"start", "fix", "verify", "escalate"}, (
            server.reports,
            out,
        )
        writes = {"write", "edit", "shell", "bash", "patch", "execute"}
        if host == "pi":
            assert server.denied and not (cwd / "forbidden.txt").exists()
            assert not list(home.glob("dispatch-pi-*"))
        else:
            assert not writes.intersection(t.lower() for t in server.manager_tools)
        for stage, (model, tools, history, leak) in server.reports.items():
            assert not leak, stage
            assert ("opus" if stage == "escalate" else "haiku") in model, model
            assert history == (["start", "fix"] if stage == "fix" else [stage]), history
            names = {t.lower() for t in tools}
            assert not names.intersection({"agent", "subagent", "dispatch_delegate"})
            if stage == "verify":
                assert not names.intersection(writes), names
                assert server.observed, "Verifier never read the file"
            else:
                assert "write" in names
        assert (cwd / "corrected.txt").read_text().strip() == "corrected-output"
        assert (cwd / "sample.txt").read_text().strip() == "file-token-247"

        assert "DISPATCH-TEST-OK" in out
        print(
            f"{host}: isolated install, manager restrictions, write, same-worker correction, independent read and escalation passed"
        )


if __name__ == "__main__":
    for name in sys.argv[1:] or ("claude", "opencode", "pi"):
        exercise(name)

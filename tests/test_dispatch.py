import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "dispatch"


class DispatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="dispatch test ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.env = dict(os.environ, PLUGIN_ROOT=str(PLUGIN),
                        PLUGIN_DATA=str(self.home / "data"), CODEX_HOME=str(self.home))

    def hook(self, tool=None, session="owner", turn="one", **extra):
        event = "PreToolUse" if tool else "UserPromptSubmit"
        data = dict(hook_event_name=event, tool_name=tool,
                    session_id=session, turn_id=turn, **extra)
        entry, = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"][event]
        if tool and not re.search(entry["matcher"], tool):
            return {}
        handler, = entry["hooks"]
        response = subprocess.run(handler["command"], shell=True, env=self.env,
                                  input=json.dumps(data), text=True, check=True,
                                  capture_output=True).stdout
        if not response:
            return {}
        output = json.loads(response)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], event)
        return output

    def test_manager_and_worker(self):
        context = self.hook(prompt="Dispatch on\nFix the parser.")["additionalContext"]
        skill = PLUGIN / "skills/dispatch-manager/SKILL.md"
        self.assertIn(skill.read_text(), context)
        for tool in ("Bash", "apply_patch"):
            self.assertEqual(self.hook(tool)["permissionDecision"], "deny")
            self.assertFalse(self.hook(tool, session="other"))
            self.assertFalse(self.hook(tool, turn="child"))
            self.assertFalse(self.hook(tool, agent_id="worker"))
        self.assertFalse(self.hook("spawn_agent"))
        self.assertFalse(self.hook("followup_task"))

    def test_chat_scope(self):
        self.assertFalse(self.hook(prompt="Explain how Dispatch on works"))
        self.assertFalse(self.hook("Bash"))
        self.assertFalse(list(self.home.iterdir()))
        self.hook(prompt="Dispatch on")
        self.assertIn("additionalContext", self.hook(turn="two", prompt="Approved"))
        self.assertEqual(self.hook("Bash", turn="two")["permissionDecision"], "deny")
        self.assertFalse(self.hook("Bash", turn=""))
        self.hook(prompt="Dispatch off", turn="three")
        self.assertFalse(self.hook("Bash", turn="two"))
        self.assertFalse(self.hook(prompt="More work", turn="four"))

    def test_starter_prompt(self):
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())
        economy, adaptive, review = manifest["interface"]["defaultPrompt"]
        for i, prompt in enumerate((economy, adaptive)):
            with self.subTest(prompt=prompt):
                session = f"strategy-{i}"
                self.assertIn("additionalContext", self.hook(session=session, prompt=prompt))
                self.assertEqual(self.hook("Bash", session=session)["permissionDecision"], "deny")
                self.assertFalse(self.hook("Bash", session=session, turn="worker"))
        self.assertFalse(self.hook(session="review", prompt=review))

    def test_isolated_install(self):
        def codex(*args):
            return json.loads(subprocess.check_output(
                ["codex", "plugin", *args, "--json"], env=self.env, cwd=self.home))
        codex("marketplace", "add", str(ROOT))
        install = codex("add", "dispatch@dispatch-local")
        plugin, = codex("list", "--marketplace", "dispatch-local")["installed"]
        self.assertTrue(plugin["enabled"])
        cached = Path(install["installedPath"])
        for item in PLUGIN.rglob("*"):
            if item.is_file():
                self.assertEqual((cached / item.relative_to(PLUGIN)).read_bytes(),
                                 item.read_bytes(), str(item))
        self.check_discovery()

    def check_discovery(self):
        # A successful install can still leave components undiscoverable.
        requests = [
            ("initialize", {"clientInfo": {"name": "dispatch_test", "version": "1"},
                            "capabilities": {"experimentalApi": True}}),
            ("initialized", {}),
            ("skills/list", {"cwds": [str(self.home)]}),
            ("hooks/list", {"cwds": [str(self.home)]}),
        ]
        with subprocess.Popen(["codex", "app-server"], cwd=self.home, env=self.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True) as server:
            try:
                results = {}
                for i, (method, params) in enumerate(requests):
                    msg = dict(method=method, params=params)
                    if method != "initialized":
                        msg["id"] = i
                    print(json.dumps(msg), file=server.stdin, flush=True)
                    if "id" in msg:
                        for line in server.stdout:
                            response = json.loads(line)
                            if response.get("id") == i:
                                results[method] = response["result"]
                                break
                def ours(kind):
                    return [item for item in results[kind + "/list"]["data"][0][kind]
                            if item.get("pluginId") == "dispatch@dispatch-local"]
                self.assertEqual([s["name"] for s in ours("skills") if s["enabled"]],
                                 ["dispatch:dispatch-manager"])
                self.assertEqual({h["eventName"] for h in ours("hooks")},
                                 {"preToolUse", "userPromptSubmit"})
            finally:
                server.terminate()

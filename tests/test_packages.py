import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from platforms.opencode.install import install, render
from scripts.build import ROOT, outputs


class PackageTests(unittest.TestCase):
    def test_generated_prompts_are_current(self):
        for path, content in outputs():
            with self.subTest(path=path.name):
                self.assertEqual(path.read_text(), content)
                self.assertNotIn("{{ROUTING}}", content)

    def test_manifest_versions(self):
        version = json.loads((ROOT / "package.json").read_text())["version"]
        for path in (
            "plugins/dispatch/.codex-plugin/plugin.json",
            "plugins/claude-code/.claude-plugin/plugin.json",
        ):
            self.assertEqual(json.loads((ROOT / path).read_text())["version"], version)

    def test_opencode_ladder(self):
        files = render(["local/small", "team/large#high"])
        self.assertIn('model: "local/small"', files["dispatch-verifier"])
        self.assertIn('model: "team/large#high"', files["dispatch-worker-2"])
        self.assertLess(
            files["dispatch"].index("local/small"),
            files["dispatch"].index("team/large"),
        )
        for invalid in ([], ["bad"], ["p/m", "p/m"], ["p/m\nmode: primary"]):
            with self.assertRaises(ValueError):
                render(invalid)

    def test_opencode_updates_and_removal(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            project = Path(directory)
            agents = project / ".opencode/agents"
            agents.mkdir(parents=True)
            other = agents / "dispatch-user.md"
            other.write_text("user content")
            install(project, ["local/one", "local/two"])
            install(project, ["local/one"])
            self.assertFalse((agents / "dispatch-worker-2.md").exists())
            install(project, [], remove=True)
            self.assertEqual(list(agents.iterdir()), [other])
            self.assertEqual(other.read_text(), "user content")

    def test_opencode_refuses_collisions(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            project = Path(directory)
            agents = project / ".opencode/agents"
            agents.mkdir(parents=True)
            existing = agents / "dispatch-worker-1.md"
            existing.write_text("existing")
            with self.assertRaises(ValueError):
                install(project, ["p/m"])
            self.assertEqual(existing.read_text(), "existing")
            self.assertFalse((agents / "dispatch.md").exists())
            (agents / "dispatch.md").symlink_to(existing)
            with self.assertRaises(ValueError):
                install(project, ["p/m"])

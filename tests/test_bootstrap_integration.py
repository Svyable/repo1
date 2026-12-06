import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BootstrapIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.state = self.dir / "state.json"
        gh = self.dir / "gh"
        gh.write_text((ROOT / "tests" / "fixtures" / "fake_gh.py").read_text())
        gh.chmod(0o700)
        self.env = dict(os.environ, PATH=str(self.dir) + os.pathsep + os.environ.get("PATH", ""),
                        REPO1_TEST_STATE=str(self.state))
        self.save({"main": {"REPO1.yaml": (ROOT / "REPO1.yaml").read_text(),
                            "AGENTS.md": "test"}, "issue": None, "context": None, "calls": []})

    def save(self, state):
        self.state.write_text(json.dumps(state))

    def read(self):
        return json.loads(self.state.read_text())

    def cli(self, *args, expected=0, script=ROOT / "repo1.py"):
        proc = subprocess.run([sys.executable, str(script), *args], env=self.env,
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc

    def init(self, expected=0, script=ROOT / "repo1.py"):
        return self.cli("init", "example/demo", "--purpose", "A test project",
                        expected=expected, script=script)

    def test_clean_scaffold_bootstrap_and_idempotence(self):
        starter = self.dir / "starter"
        self.cli("scaffold", str(starter))
        self.assertFalse((starter / "docs").exists())
        self.assertNotIn("For this repo:", (starter / "AGENTS.md").read_text())
        self.cli("scaffold", str(starter), expected=1)
        script = starter / "repo1.py"
        self.assertIn("PASS", self.init(script=script).stdout)
        first = self.read()
        self.assertIn("A test project", first["issue"]["body"])
        self.assertIn("a" * 40, first["context"]["STATE.md"])
        self.assertIn("PASS", self.cli("doctor", "example/demo", script=script).stdout)
        self.assertIn("preserving", self.init(script=script).stdout)
        second = self.read()
        self.assertEqual(first["context"], second["context"])
        self.assertEqual(first["issue"], second["issue"])
        self.assertEqual([c for c in first["calls"] if c[0] == "POST"],
                         [c for c in second["calls"] if c[0] == "POST"])

    def test_partial_failure_recovers(self):
        s = self.read()
        s["fail_ref_once"] = True
        self.save(s)
        self.init(expected=1)
        self.assertIsNotNone(self.read()["issue"])
        self.assertIsNone(self.read()["context"])
        self.init()
        self.assertIsNotNone(self.read()["context"])
        self.assertEqual(self.read()["calls"].count(["POST", "issues"]), 1)

    def test_unrelated_issue_is_preserved(self):
        s = self.read()
        s["issue"] = {"number": 1, "state": "open", "body": "Unrelated"}
        self.save(s)
        self.init(expected=1)
        self.assertEqual(self.read()["issue"], s["issue"])
        self.assertFalse(any(c[0] == "POST" for c in self.read()["calls"]))

    def test_nested_context_entrypoint(self):
        s = self.read()
        m = json.loads(s["main"]["REPO1.yaml"])
        m["repo1"]["context"]["entrypoint"] = "knowledge/INDEX.md"
        s["main"]["REPO1.yaml"] = json.dumps(m)
        self.save(s)
        self.init()
        self.assertIn("(../STATE.md)", self.read()["context"]["knowledge/INDEX.md"])

    def test_colliding_context_entrypoint(self):
        s = self.read()
        m = json.loads(s["main"]["REPO1.yaml"])
        m["repo1"]["context"]["entrypoint"] = "decisions"
        s["main"]["REPO1.yaml"] = json.dumps(m)
        self.save(s)
        self.init(expected=1)
        self.assertFalse(any(c[0] == "POST" for c in self.read()["calls"]))

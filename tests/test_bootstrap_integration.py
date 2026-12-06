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

    def test_inspect_pins_reads_and_is_read_only(self):
        self.init()
        s = self.read()
        s["content_refs"] = []
        s["calls"] = []
        s["moving_main"] = {"REPO1.yaml": "invalid"}
        s["moving_context"] = {"STATE.md": "invalid"}
        s["issue"]["updated_at"] = "2026-12-06T00:00:00Z"
        self.save(s)
        first = self.cli("inspect", "example/demo").stdout
        data = json.loads(first)
        self.assertEqual(data["schema"], "repo1.briefing.v1")
        self.assertEqual(data["context"]["freshness"], "current")
        self.assertEqual(data["intent"]["updated_at"], s["issue"]["updated_at"])
        self.assertEqual(data["implementation"]["revision"], "a" * 40)
        self.assertEqual(data["context"]["revision"], "c" * 40)
        self.assertEqual(len(data["files"]), 4)
        self.assertEqual(self.read()["content_refs"], ["a"*40, "c"*40, "a"*40, "c"*40])
        self.assertTrue(all(c[0] == "GET" for c in self.read()["calls"]))
        self.assertEqual(first, self.cli("inspect", "example/demo").stdout)

    def test_inspect_stale_and_truncated(self):
        import hashlib
        self.init()
        s = self.read()
        s["context"]["STATE.md"] = "Observed implementation revision: " + "d"*40 + "\t\r\n" + "é"*800
        s["main"]["AGENTS.md"] = "x" * 600
        self.save(s)
        data = json.loads(self.cli("inspect", "example/demo", "--max-chars", "256").stdout)
        self.assertEqual(data["context"]["freshness"], "older")
        self.assertTrue(data["warnings"])
        agent = next(f for f in data["files"] if f["path"] == "AGENTS.md")
        self.assertTrue(agent["truncated"])
        self.assertEqual(agent["characters"], 600)
        self.assertEqual(len(agent["text"]), 256)
        self.assertEqual(agent["sha256"], hashlib.sha256(b"x"*600).hexdigest())

    def test_inspect_rejects_diverged_and_duplicate_state(self):
        self.init()
        s = self.read()
        for value in ("Observed implementation revision: " + "e"*40,
                      ("Observed implementation revision: " + "a"*40 + "\n")*2):
            s["context"]["STATE.md"] = value
            self.save(s)
            proc = self.cli("inspect", "example/demo", expected=1)
            self.assertEqual(proc.stdout, "")

    def test_inspect_rejects_closed_intent_and_bad_limit(self):
        self.init()
        s = self.read()
        s["issue"]["state"] = "closed"
        self.save(s)
        self.cli("inspect", "example/demo", expected=1)
        self.cli("inspect", "example/demo", "--max-chars", "0", expected=1)

    def checkpoint_file(self, **changes):
        record = {"kind": "lesson", "title": "Test discovery",
                  "implementation_revision": "a"*40, "finding": "Observed a result",
                  "evidence": ["test output"], "limitations": "Simulation only"}
        record.update(changes)
        source = self.dir / "finding.json"
        source.write_text(json.dumps(record))
        return str(source)

    def test_checkpoint_dry_run_publish_and_replay(self):
        import hashlib
        self.init()
        s = self.read()
        s["calls"] = []
        self.save(s)
        source = self.checkpoint_file()
        plan = json.loads(self.cli("checkpoint", "example/demo", source).stdout)
        self.assertEqual(plan["status"], "dry_run")
        self.assertEqual(plan["path"], "checkpoints/" + hashlib.sha256(plan["record_text"].encode()).hexdigest() + ".json")
        self.assertTrue(all(call[0] == "GET" for call in self.read()["calls"]))
        published = json.loads(self.cli("checkpoint", "example/demo", source, "--publish").stdout)
        self.assertEqual(published["status"], "published")
        after = self.read()
        self.assertEqual(after["context"][plan["path"]], plan["record_text"])
        self.assertEqual({k:v for k,v in after["context"].items() if k != plan["path"]}, s["context"])
        self.assertEqual(after["issue"], s["issue"])
        self.assertEqual(after["main"], s["main"])
        replay = json.loads(self.cli("checkpoint", "example/demo", source, "--publish").stdout)
        self.assertEqual(replay["status"], "already_present")
        self.assertEqual(self.read()["calls"].count(["PATCH", "git/refs/heads/context"]), 1)

    def test_checkpoint_rejects_invalid_records_before_writes(self):
        self.init()
        s = self.read()
        s["calls"] = []
        self.save(s)
        for change in ({"implementation_revision":"e"*40}, {"implementation_revision":"abc"},
                       {"evidence":[]}, {"kind":"unknown"}, {"limitations":""},
                       {"title":"invalid\nline"}, {"unexpected":True}):
            self.cli("checkpoint", "example/demo", self.checkpoint_file(**change),
                     "--publish", expected=1)
        self.assertTrue(all(call[0] == "GET" for call in self.read()["calls"]))

    def test_checkpoint_refuses_path_collision_and_truncation(self):
        self.init()
        s = self.read()
        source = self.checkpoint_file()
        for flag in ("folder_collision", "truncated_tree"):
            state = dict(s, calls=[], **{flag:True})
            self.save(state)
            self.cli("checkpoint", "example/demo", source, "--publish", expected=1)
            self.assertTrue(all(call[0] == "GET" for call in self.read()["calls"]))
        self.save(s)
        plan = json.loads(self.cli("checkpoint", "example/demo", source).stdout)
        state = self.read()
        state["context"][plan["path"]] = "different content"
        state["calls"] = []
        self.save(state)
        self.cli("checkpoint", "example/demo", source, "--publish", expected=1)
        self.assertEqual(self.read()["context"][plan["path"]], "different content")
        self.assertTrue(all(call[0] == "GET" for call in self.read()["calls"]))

    def test_checkpoint_concurrent_movement_and_fast_forward_conflict(self):
        self.init()
        s = self.read()
        source = self.checkpoint_file()
        for flag in ("move_context_on_commit", "conflict_on_patch"):
            self.save(dict(s, calls=[], **{flag:True}))
            self.cli("checkpoint", "example/demo", source, "--publish", expected=1)
            after = self.read()
            self.assertEqual(after["context"], s["context"])
            self.assertEqual(after["issue"], s["issue"])
            if flag == "move_context_on_commit":
                self.assertFalse(any(c[0] == "PATCH" for c in after["calls"]))
            else:
                self.assertEqual(after["calls"].count(["PATCH", "git/refs/heads/context"]), 1)

    def install_checkpoint(self, **changes):
        source = self.checkpoint_file(**changes)
        plan = json.loads(self.cli("checkpoint", "example/demo", source).stdout)
        s = self.read()
        s["context"][plan["path"]] = plan["record_text"]
        self.save(s)
        return plan["path"]

    def test_knowledge_rank_filter_and_pinned_read_only(self):
        self.init()
        first = self.install_checkpoint(title="Checkpoint safety", kind="experiment")
        second = self.install_checkpoint(title="Prior result", finding="Checkpoint safety",
                                         kind="experiment")
        self.install_checkpoint(title="Checkpoint safety lesson", kind="lesson")
        s = self.read()
        s["calls"] = []
        s["content_refs"] = []
        s["moving_context"] = {"STATE.md": "wrong"}
        self.save(s)
        result = json.loads(self.cli("knowledge", "example/demo", "CHECKPOINT safety",
                                     "--kind", "experiment").stdout)
        self.assertEqual([x["path"] for x in result["results"]], [first, second])
        self.assertEqual([x["score"] for x in result["results"]], [6, 2])
        self.assertEqual(result["coverage"]["scanned"], 3)
        self.assertTrue(result["coverage"]["complete_scan"])
        self.assertEqual(result["coverage"]["invalid_count"], 0)
        self.assertTrue(all("/blob/" + "c"*40 + "/" in x["url"] for x in result["results"]))
        self.assertTrue(all(x[0] == "GET" for x in self.read()["calls"]))
        self.assertNotIn("context", self.read()["content_refs"])
        again = json.loads(self.cli("knowledge", "example/demo", "CHECKPOINT safety",
                                    "--kind", "experiment").stdout)
        self.assertEqual(result, again)

    def test_knowledge_detects_tampering_and_wrong_identity(self):
        self.init()
        valid = self.install_checkpoint(title="Valid")
        tampered = self.install_checkpoint(title="Tampered")
        s = self.read()
        s["context"][tampered] = s["context"][tampered].replace("Tampered", "Changed")
        s["context"]["checkpoints/" + "e"*64 + ".json"] = "{invalid"
        s["context"]["checkpoints/README.md"] = "notes"
        self.save(s)
        result = json.loads(self.cli("knowledge", "example/demo").stdout)
        self.assertEqual([x["path"] for x in result["results"]], [valid])
        self.assertEqual(result["coverage"]["invalid_count"], 2)
        self.assertEqual(result["coverage"]["ignored_nonrecord_entries"], 1)
        self.assertTrue(any("digest" in x["reason"] for x in result["invalid"]))

    def test_knowledge_bounds_and_empty_results(self):
        self.init()
        empty = json.loads(self.cli("knowledge", "example/demo").stdout)
        self.assertEqual(empty["coverage"]["candidate_count"], 0)
        self.assertTrue(empty["coverage"]["complete_scan"])
        for title in ("Alpha", "Beta", "Gamma"):
            self.install_checkpoint(title=title)
        bounded = json.loads(self.cli("knowledge", "example/demo", "--scan-limit", "2",
                                      "--limit", "1").stdout)
        self.assertEqual(bounded["coverage"]["candidate_count"], 3)
        self.assertEqual(bounded["coverage"]["scanned"], 2)
        self.assertFalse(bounded["coverage"]["complete_scan"])
        self.assertEqual(bounded["coverage"]["match_count_in_scan"], 2)
        self.assertEqual(len(bounded["results"]), 1)
        none = json.loads(self.cli("knowledge", "example/demo", "notpresent").stdout)
        self.assertEqual(none["results"], [])
        self.cli("knowledge", "example/demo", "--scan-limit", "201", expected=1)
        self.cli("knowledge", "example/demo", "!!!", expected=1)
        s = self.read()
        s["truncated_tree"] = True
        self.save(s)
        self.cli("knowledge", "example/demo", expected=1)

    def test_knowledge_rejects_noncanonical_serialization(self):
        self.init()
        path = self.install_checkpoint(title="Noncanonical")
        s = self.read()
        s["context"][path] = json.dumps(json.loads(s["context"][path])) + "\n"
        self.save(s)
        result = json.loads(self.cli("knowledge", "example/demo").stdout)
        self.assertEqual(result["coverage"]["invalid_count"], 1)
        self.assertEqual(result["results"], [])

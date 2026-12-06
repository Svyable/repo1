import copy
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
import repo1

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])


class TestRepo1(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "REPO1.yaml").read_text())

    def test_manifest(self):
        self.assertEqual(repo1.manifest(json.dumps(self.data))["intent"]["number"], 1)

    def test_bad_manifest(self):
        for field, value in (("number", True), ("number", 0), ("evergreen", False)):
            data = copy.deepcopy(self.data)
            data["repo1"]["intent"][field] = value
            with self.assertRaises(repo1.RepoError):
                repo1.manifest(json.dumps(data))
        data = copy.deepcopy(self.data)
        data["repo1"]["context"]["branch"] = "main"
        with self.assertRaises(repo1.RepoError):
            repo1.manifest(json.dumps(data))

    def test_issue(self):
        issue = {"state": "open", "body": repo1.issue_body("Test project")}
        self.assertTrue(repo1.is_evergreen(issue))
        self.assertFalse(repo1.is_evergreen(dict(issue, state="closed")))
        self.assertFalse(repo1.is_evergreen(dict(issue, pull_request={})))
        self.assertFalse(repo1.is_evergreen(dict(issue, body="Other issue")))

    def test_seed(self):
        seed = repo1.seed_files("a" * 40, "CONTEXT.md")
        self.assertIn("a" * 40, seed["STATE.md"])
        self.assertIn("CONTEXT.md", seed)

    @patch("repo1.read_file")
    @patch("repo1.api")
    @patch("repo1.load")
    def test_init_rejects_unrelated_issue(self, load, api, read):
        load.return_value = self.data["repo1"]
        api.side_effect = [{"object": {"sha": "a" * 40}}, {"state": "open", "body": "unrelated"}]
        with self.assertRaises(repo1.RepoError):
            repo1.init("test/example", "Test")
        self.assertEqual(api.call_count, 2)

    @patch("repo1.read_file")
    @patch("repo1.api")
    @patch("repo1.load")
    def test_doctor_accepts_ancestor(self, load, api, read):
        load.return_value = self.data["repo1"]
        api.side_effect = [{"state": "open", "body": repo1.MARKER},
                           {"object": {"sha": "b" * 40}}, {"status": "ahead"}]
        read.side_effect = ["agent", "context", "Observed implementation revision: " + "a" * 40]
        repo1.doctor("test/example")

    def test_site_links(self):
        docs = ROOT / "docs"
        for file in docs.glob("*.html"):
            parser = Links()
            parser.feed(file.read_text(encoding="utf-8"))
            for link in parser.links:
                if link.startswith(("https://", "http://")):
                    continue
                path, _, anchor = link.partition("#")
                target = file.parent / path if path else file
                self.assertTrue(target.is_file(), (file, link))
                if anchor:
                    other = Links()
                    other.feed(target.read_text(encoding="utf-8"))
                    self.assertIn(anchor, other.ids)
            self.assertIn("content", parser.ids)


if __name__ == "__main__":
    unittest.main()

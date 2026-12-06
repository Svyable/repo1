#!/usr/bin/env python3
"""Stateful simulator for gh api. No network, no credentials."""
import base64
import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit, parse_qs

state_path = Path(os.environ["REPO1_TEST_STATE"])
s = json.loads(state_path.read_text())
args = sys.argv[1:]
method = args[args.index("--method") + 1]
endpoint = urlsplit(args[args.index("--method") + 2])
path = unquote(endpoint.path).removeprefix("repos/example/demo").lstrip("/")
data = json.load(sys.stdin) if "--input" in args else None
head = "a" * 40
tree = "b" * 40
commit = "c" * 40
s["calls"].append([method, path])

def finish(value=None, error=None):
    state_path.write_text(json.dumps(s))
    if error:
        print("gh: " + error, file=sys.stderr)
        sys.exit(1)
    print(json.dumps(value))
    sys.exit(0)

if method == "GET":
    if path == "":
        finish({"default_branch": "main"})
    if path.startswith("contents/"):
        branch = parse_qs(endpoint.query)["ref"][0]
        file = path.removeprefix("contents/")
        s.setdefault("content_refs", []).append(branch)
        if branch == head:
            files = s["main"]
        elif branch == commit:
            files = s.get("context") or {}
        elif branch == "main":
            files = s.get("moving_main", s["main"])
        elif branch == "context":
            files = s.get("moving_context", s.get("context") or {})
        else:
            finish(error="Unknown ref (HTTP 404)")
        if file not in files:
            finish(error="Not Found (HTTP 404)")
        finish({"type": "file", "encoding": "base64", "content": base64.b64encode(files[file].encode()).decode()})
    if path == "issues/1":
        if s["issue"] is None:
            finish(error="Not Found (HTTP 404)")
        finish(s["issue"])
    if path == "issues":
        finish([s["issue"]] if s["issue"] else [])
    if path == "git/ref/heads/main":
        finish({"object": {"sha": head}})
    if path == "git/ref/heads/context":
        if s["context"] is None:
            finish(error="Not Found (HTTP 404)")
        finish({"object": {"sha": commit}})
    if path == "compare/" + head + "..." + head:
        finish({"status": "identical"})
    if path == "compare/" + "d" * 40 + "..." + head:
        finish({"status": "ahead"})
    if path == "compare/" + "e" * 40 + "..." + head:
        finish({"status": "diverged"})
elif method == "POST":
    if path == "issues":
        s["issue"] = dict(data, number=1, state="open")
        finish(s["issue"])
    if path == "git/trees":
        s["tree"] = {item["path"]: item["content"] for item in data["tree"]}
        finish({"sha": tree})
    if path == "git/commits":
        if data["tree"] != tree or data["parents"] != [head]:
            finish(error="Bad commit (HTTP 422)")
        finish({"sha": commit})
    if path == "git/refs":
        if s.pop("fail_ref_once", False):
            finish(error="Simulated temporary failure (HTTP 503)")
        if data != {"ref": "refs/heads/context", "sha": commit}:
            finish(error="Bad ref (HTTP 422)")
        s["context"] = s["tree"]
        finish(data)
finish(error="Unexpected request: " + method + " " + path + " (HTTP 500)")

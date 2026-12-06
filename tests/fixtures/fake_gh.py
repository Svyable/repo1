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
new_commit = "f" * 40
context_revision = s.get("context_revision", commit)
root_tree = "1" * 40
checkpoint_tree = "2" * 40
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
        elif branch == context_revision:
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
        finish({"object": {"sha": context_revision}})
    if path == "git/commits/" + context_revision:
        finish({"tree": {"sha": root_tree}})
    if path == "git/trees/" + root_tree:
        entries = []
        if s.get("folder_collision"):
            entries.append({"path":"checkpoints","type":"blob","mode":"120000","sha":checkpoint_tree})
        elif any(p.startswith("checkpoints/") for p in s["context"]):
            entries.append({"path":"checkpoints","type":"tree","mode":"040000","sha":checkpoint_tree})
        finish({"tree":entries,"truncated":s.get("truncated_tree",False)})
    if path == "git/trees/" + checkpoint_tree:
        finish({"tree":[{"path":p.split("/",1)[1],"type":"blob","mode":"100644","sha":tree} for p in s["context"] if p.startswith("checkpoints/")]})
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
        s["tree"] = dict(s["context"]) if data.get("base_tree") == root_tree else {}
        s["tree"].update({item["path"]: item["content"] for item in data["tree"]})
        finish({"sha": tree})
    if path == "git/commits":
        if data["tree"] == tree and data["parents"] == [context_revision] and s["context"] is not None:
            if s.pop("move_context_on_commit", False):
                s["context_revision"] = "9" * 40
            finish({"sha": new_commit})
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
elif method == "PATCH" and path == "git/refs/heads/context":
    if s.pop("conflict_on_patch", False):
        finish(error="Update is not a fast forward (HTTP 422)")
    if data != {"sha": new_commit, "force": False}:
        finish(error="Unsafe update (HTTP 422)")
    s["context"] = s["tree"]
    s["context_revision"] = new_commit
    finish({"object": {"sha": new_commit}})
finish(error="Unexpected request: " + method + " " + path + " (HTTP 500)")

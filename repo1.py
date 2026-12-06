#!/usr/bin/env python3
"""Repo 1 reference initializer and structural conformance doctor (GitHub CLI)."""
import argparse
import base64
import json
import re
import posixpath
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
MARKER = "<!-- repo1:evergreen -->"
SHA = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class RepoError(RuntimeError):
    pass


def api(repo, path="", method="GET", data=None, missing=False):
    cmd = ["gh", "api", "--hostname", "github.com", "--method", method,
           "repos/" + repo + ("/" + path if path else "")]
    if data is not None:
        cmd += ["--input", "-"]
    proc = subprocess.run(cmd, input=json.dumps(data) if data is not None else None,
                          capture_output=True, text=True, check=False)
    if proc.returncode:
        if missing and "HTTP 404" in proc.stderr:
            return None
        raise RepoError(proc.stderr.strip() or "GitHub API request failed")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def component(value):
    return quote(value, safe="")


def read_file(repo, branch, path):
    obj = api(repo, "contents/" + quote(path, safe="/") + "?ref=" + component(branch))
    if obj.get("type") != "file" or obj.get("encoding") != "base64":
        raise RepoError("Expected a regular text file: " + path)
    return base64.b64decode(obj["content"]).decode("utf-8")


def valid_path(path):
    return isinstance(path, str) and bool(path) and all(
        part not in ("", ".", "..") for part in path.split("/")) and not any(
        ch in path for ch in ("\\", "\x00"))


def manifest(text):
    try:
        m = json.loads(text)["repo1"]
        i, c, a, b = m["intent"], m["context"], m["agents"], m["implementation"]["branch"]
        if (m["version"] != "1.0.0" or i["type"] != "github_issue"
                or i["evergreen"] is not True or type(i["number"]) is not int
                or i["number"] < 1 or not isinstance(b, str) or not b
                or not isinstance(c["branch"], str) or not c["branch"] or c["branch"] == b
                or not valid_path(c["entrypoint"]) or c["entrypoint"] == "STATE.md"
                or not valid_path(a["entrypoint"])):
            raise ValueError("invalid manifest fields")
        return m
    except (KeyError, TypeError, ValueError) as exc:
        raise RepoError("Invalid v1 manifest: " + str(exc)) from exc


def load(repo):
    default = api(repo)["default_branch"]
    m = manifest(read_file(repo, default, "REPO1.yaml"))
    if m["implementation"]["branch"] != default:
        raise RepoError("Manifest implementation branch must be the default branch")
    return m


def is_evergreen(issue):
    return (issue is not None and "pull_request" not in issue
            and issue.get("state") == "open" and MARKER in (issue.get("body") or ""))


def issue_body(purpose):
    return (MARKER + "\n\n## North Star\n" + purpose.strip()
            + "\n\n## First principles\nRespect project permissions; preserve verifiable evidence."
              "\n\n## Current state\nInitialization.\n\n## Strategic direction\nDefine bounded objectives."
              "\n\n## Success conditions\nSet measurable project-specific outcomes."
              "\n\n## Context\nRead the manifest and context branch."
              "\n\nKeep open while active. Update intent only with maintainer authorization.\n")


def seed_files(main_sha, entrypoint):
    result = {}
    for path in sorted((ROOT / "template" / "context").rglob("*")):
        if path.is_file() and not path.is_symlink():
            rel = path.relative_to(ROOT / "template" / "context").as_posix()
            if rel == "CONTEXT.md":
                rel = entrypoint
            if rel in result:
                raise RepoError("Context entrypoint collides with a seed file")
            content = path.read_text(encoding="utf-8").replace("__MAIN_SHA__", main_sha)
            if path.name == "CONTEXT.md":
                content = re.sub(r"\]\(([^)]+)\)", lambda m: "](" + posixpath.relpath(m[1], posixpath.dirname(entrypoint) or ".") + ")", content)
            result[rel] = content
    if any(other.startswith(path + "/") for path in result for other in result):
        raise RepoError("Context entrypoint collides with a seed directory")
    if "STATE.md" not in result or entrypoint not in result:
        raise RepoError("Context seed is incomplete")
    return result


def init(repo, purpose):
    m = load(repo)
    n, b, c = m["intent"]["number"], m["implementation"]["branch"], m["context"]
    read_file(repo, b, m["agents"]["entrypoint"])
    head = api(repo, "git/ref/heads/" + component(b))["object"]["sha"]
    if not SHA.fullmatch(head):
        raise RepoError("Unexpected implementation SHA")
    seed = seed_files(head, c["entrypoint"])
    issue = api(repo, "issues/" + str(n), missing=True)
    if issue is None:
        if n != 1 or api(repo, "issues?state=all&per_page=1"):
            raise RepoError("Issue mapping needs manual migration; no issue created")
        if not purpose.strip():
            raise RepoError("Purpose cannot be blank")
        issue = api(repo, "issues", "POST", {"title": "Issue One — Evergreen intent",
                                              "body": issue_body(purpose)})
        if issue["number"] != n:
            raise RepoError("Created issue #" + str(issue["number"]) +
                            " but expected #1; review and explicitly remap before retrying")
    if not is_evergreen(issue):
        raise RepoError("Mapped issue is not an open Repo 1 evergreen issue; no overwrite")
    ref = api(repo, "git/ref/heads/" + component(c["branch"]), missing=True)
    if ref is None:
        tree = api(repo, "git/trees", "POST", {"tree": [
            {"path": path, "mode": "100644", "type": "blob", "content": value}
            for path, value in seed.items()]})
        commit = api(repo, "git/commits", "POST", {
            "message": "Initialize Repo 1 context", "tree": tree["sha"], "parents": [head]})
        api(repo, "git/refs", "POST", {"ref": "refs/heads/" + c["branch"], "sha": commit["sha"]})
        print("Created context branch")
    else:
        print("Context branch already exists; preserving it")
    doctor(repo)


def doctor(repo):
    m = load(repo)
    b, c, n = m["implementation"]["branch"], m["context"], m["intent"]["number"]
    if not is_evergreen(api(repo, "issues/" + str(n), missing=True)):
        raise RepoError("Evergreen issue missing, closed or unmarked")
    read_file(repo, b, m["agents"]["entrypoint"])
    read_file(repo, c["branch"], c["entrypoint"])
    state = read_file(repo, c["branch"], "STATE.md")
    match = re.search(r"(?m)^Observed implementation revision: ([0-9a-f]{40})\s*$", state)
    if not match:
        raise RepoError("STATE.md lacks an observed implementation revision")
    head = api(repo, "git/ref/heads/" + component(b))["object"]["sha"]
    comparison = api(repo, "compare/" + match[1] + "..." + head)
    if comparison["status"] not in ("ahead", "identical"):
        raise RepoError("Observed revision is not an ancestor of current implementation")
    if match[1] != head:
        print("WARNING: context records an older implementation revision; review freshness")
    print("PASS: Repo 1 v1 structural conformance (not semantic validation)")


def scaffold(destination):
    """Create a new, minimal adoption directory; never overwrite existing paths."""
    target = Path(destination).expanduser()
    target.mkdir(parents=False, exist_ok=False)
    for name in ("REPO1.yaml", "AGENTS.md", "repo1.py", "LICENSE"):
        shutil.copyfile(ROOT / name, target / name)
    agent = target / "AGENTS.md"
    agent.write_text(agent.read_text(encoding="utf-8").split("\nFor this repo:", 1)[0].rstrip() + "\n\nDefine project-specific test and build commands here.\n", encoding="utf-8")
    shutil.copytree(ROOT / "template" / "context", target / "template" / "context")
    (target / "README.md").write_text("# Your project\n\nRead AGENTS.md and REPO1.yaml. Define your purpose in Issue One.\n", encoding="utf-8")
    print("Created minimal Repo 1 starter at " + str(target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="Provision evergreen issue and context branch")
    p.add_argument("repo")
    p.add_argument("--purpose", required=True)
    p = sub.add_parser("doctor", help="Read-only remote structural checks")
    p.add_argument("repo")
    p = sub.add_parser("scaffold", help="Create a minimal local starter in a new directory")
    p.add_argument("destination")
    args = parser.parse_args()
    if args.command == "scaffold":
        try:
            scaffold(args.destination)
        except (RepoError, OSError, ValueError) as exc:
            print("ERROR: " + str(exc), file=sys.stderr)
            return 1
        return 0
    if not REPO.fullmatch(args.repo) or any(s in (".", "..") for s in args.repo.split("/")):
        parser.error("Repository must be OWNER/REPO")
    try:
        if args.command == "init":
            init(args.repo, args.purpose)
        else:
            doctor(args.repo)
    except (RepoError, OSError, ValueError, KeyError, TypeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

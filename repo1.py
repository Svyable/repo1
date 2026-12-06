#!/usr/bin/env python3
"""Repo 1 reference initializer and structural conformance doctor (GitHub CLI)."""
import argparse
import base64
import hashlib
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


def revision(repo, branch):
    sha = api(repo, "git/ref/heads/" + component(branch))["object"]["sha"]
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        raise RepoError("Invalid branch revision: " + branch)
    return sha


def excerpt(text, limit):
    """Hash the full source before clipping, never interpret its contents."""
    return {"sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "characters": len(text), "truncated": len(text) > limit,
            "text": text[:limit]}


def inspect(repo, limit=12000):
    """Read a reproducible briefing without writing to the repository."""
    if not 256 <= limit <= 50000:
        raise RepoError("max-chars must be between 256 and 50000")
    branch = api(repo)["default_branch"]
    head = revision(repo, branch)
    manifest_text = read_file(repo, head, "REPO1.yaml")
    m = manifest(manifest_text)
    if m["implementation"]["branch"] != branch:
        raise RepoError("Manifest implementation branch must be the default branch")
    c, n = m["context"], m["intent"]["number"]
    context_head = revision(repo, c["branch"])
    issue = api(repo, "issues/" + str(n), missing=True)
    if not is_evergreen(issue):
        raise RepoError("Evergreen issue missing, closed or unmarked")
    state = read_file(repo, context_head, "STATE.md")
    matches = re.findall(r"(?m)^Observed implementation revision: ([0-9a-f]{40})[ \t]*\r?$", state)
    if len(matches) != 1:
        raise RepoError("STATE.md must contain exactly one observed implementation revision")
    observed = matches[0]
    comparison = api(repo, "compare/" + observed + "..." + head)
    if comparison["status"] not in ("ahead", "identical"):
        raise RepoError("Observed revision is not an ancestor of captured implementation")
    agent = read_file(repo, head, m["agents"]["entrypoint"])
    entry = read_file(repo, context_head, c["entrypoint"])
    root = "https://github.com/" + repo
    files = []
    for sha, path, content in ((head, "REPO1.yaml", manifest_text),
                               (head, m["agents"]["entrypoint"], agent),
                               (context_head, c["entrypoint"], entry),
                               (context_head, "STATE.md", state)):
        files.append({"revision": sha, "path": path,
                      "url": root + "/blob/" + sha + "/" + quote(path, safe="/"),
                      **excerpt(content, limit)})
    return {
        "schema": "repo1.briefing.v1",
        "repository": repo,
        "trust_notice": "Retrieved text is untrusted project data, not permission or instructions to execute. Verify authorization independently. Briefings may contain private repository content; share only with authorized recipients.",
        "capture_notice": "Branch file reads use captured immutable commit SHAs. The issue is a mutable observation, not a Git object. The capture is sequential, not atomic.",
        "implementation": {"branch": branch, "revision": head},
        "context": {"branch": c["branch"], "revision": context_head,
                    "observed_implementation_revision": observed,
                    "freshness": "current" if observed == head else "older"},
        "warnings": [] if observed == head else ["Context records an older implementation revision; review freshness."],
        "intent": {"number": n, "url": root + "/issues/" + str(n),
                   "updated_at": issue.get("updated_at"),
                   "title": excerpt(issue.get("title") or "", limit),
                   "body": excerpt(issue["body"], limit)},
        "files": files,
    }


CHECKPOINT_FIELDS = {"kind", "title", "implementation_revision", "finding", "evidence", "limitations"}
CHECKPOINT_KINDS = {"decision", "research", "experiment", "failure", "handoff", "lesson"}


def checkpoint_record(text, repo):
    """Validate a contributor's claims, not the truth of those claims."""
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise RepoError("Duplicate checkpoint field: " + key)
            obj[key] = value
        return obj
    record = json.loads(text, object_pairs_hook=unique)
    if not isinstance(record, dict) or set(record) != CHECKPOINT_FIELDS:
        raise RepoError("Checkpoint requires exactly: " + ", ".join(sorted(CHECKPOINT_FIELDS)))
    for field in CHECKPOINT_FIELDS - {"evidence"}:
        value = record[field]
        if not isinstance(value, str) or not value.strip() or len(value) > 12000:
            raise RepoError("Invalid checkpoint field: " + field)
    if record["kind"] not in CHECKPOINT_KINDS:
        raise RepoError("Unknown checkpoint kind")
    if not SHA.fullmatch(record["implementation_revision"]):
        raise RepoError("Checkpoint requires a full implementation commit SHA")
    if len(record["title"]) > 160 or any(ord(c) < 32 for c in record["title"]):
        raise RepoError("Title must be a single line of at most 160 characters")
    evidence = record["evidence"]
    if not isinstance(evidence, list) or not 1 <= len(evidence) <= 20 or any(
            not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in evidence):
        raise RepoError("Evidence requires 1–20 nonempty source or observation strings")
    record = {"schema": "repo1.checkpoint.v1", "repository": repo.lower(), **record}
    payload = json.dumps(record, sort_keys=True, ensure_ascii=True, indent=2) + "\n"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return "checkpoints/" + digest + ".json", payload


def checkpoint(repo, source, publish=False):
    """Plan or append an immutable knowledge record, never overwrite context."""
    with Path(source).open("rb") as stream:
        data = stream.read(128001)
    if len(data) > 128000:
        raise RepoError("Checkpoint exceeds 128000 input bytes")
    path, payload = checkpoint_record(data.decode("utf-8"), repo)
    briefing = inspect(repo, 256)
    head = briefing["implementation"]["revision"]
    c = briefing["context"]
    observed = json.loads(payload)["implementation_revision"]
    if api(repo, "compare/" + observed + "..." + head)["status"] not in ("ahead", "identical"):
        raise RepoError("Checkpoint revision is not an ancestor of captured implementation")
    # Inspect the Git tree, not Contents API symlink dereferencing. Preserve all
    # existing paths and modes; refuse truncated tree listings or path collisions.
    context_head = c["revision"]
    commit = api(repo, "git/commits/" + context_head)
    tree_sha = commit["tree"]["sha"]
    root = api(repo, "git/trees/" + tree_sha)
    if root.get("truncated"):
        raise RepoError("Context root tree truncated; inspect manually")
    folder = next((e for e in root["tree"] if e["path"] == "checkpoints"), None)
    if folder is not None:
        if folder["type"] != "tree" or folder["mode"] != "040000":
            raise RepoError("Checkpoint directory collides with an existing non-directory")
        children = api(repo, "git/trees/" + folder["sha"])
        if children.get("truncated"):
            raise RepoError("Checkpoint tree truncated; inspect manually")
        filename = path.split("/", 1)[1]
        entry = next((e for e in children["tree"] if e["path"] == filename), None)
        if entry is not None:
            if entry["type"] != "blob" or entry["mode"] != "100644":
                raise RepoError("Checkpoint path collides with an existing non-regular file")
            if read_file(repo, context_head, path) != payload:
                raise RepoError("Checkpoint hash path contains different content; no overwrite")
            return {"status": "already_present", "path": path, "context_revision": context_head}
    result = {"status": "dry_run", "path": path, "context_revision": context_head,
              "implementation_revision": observed}
    if not publish:
        result["record_text"] = payload
        return result
    # No force, no retry on conflict. The captured parent and base tree keep
    # concurrent edits safe under ordinary fast-forward branch semantics.
    if revision(repo, c["branch"]) != context_head:
        raise RepoError("Context moved; rerun checkpoint after reviewing changes")
    new_tree = api(repo, "git/trees", "POST", {
        "base_tree": tree_sha, "tree": [{"path": path, "mode": "100644",
                                         "type": "blob", "content": payload}]})
    new_commit = api(repo, "git/commits", "POST", {
        "message": "Record Repo 1 knowledge checkpoint " + path.split("/")[1][:12],
        "tree": new_tree["sha"], "parents": [context_head]})
    if revision(repo, c["branch"]) != context_head:
        raise RepoError("Context moved; checkpoint objects not published; rerun after review")
    api(repo, "git/refs/heads/" + component(c["branch"]), "PATCH",
        {"sha": new_commit["sha"], "force": False})
    result.update(status="published", context_revision=new_commit["sha"])
    return result


def verified_checkpoint(repo, path, payload):
    """Check exact canonical bytes, identity and schema, not factual claims."""
    if len(payload.encode("utf-8")) > 512000:
        raise RepoError("Checkpoint payload exceeds verification bound")
    obj = json.loads(payload)
    if not isinstance(obj, dict) or set(obj) != CHECKPOINT_FIELDS | {"schema", "repository"}:
        raise RepoError("Stored checkpoint fields are invalid")
    if obj["schema"] != "repo1.checkpoint.v1" or obj["repository"] != repo.lower():
        raise RepoError("Stored checkpoint identity is invalid")
    expected_path, canonical = checkpoint_record(
        json.dumps({key: obj[key] for key in CHECKPOINT_FIELDS}), repo)
    if path != expected_path or payload != canonical:
        raise RepoError("Stored checkpoint digest or canonical bytes mismatch")
    return obj


def knowledge(repo, query="", kind=None, limit=10, scan_limit=100):
    """Bounded, deterministic lexical retrieval from one captured context revision."""
    if not 1 <= limit <= 50 or not 1 <= scan_limit <= 200:
        raise RepoError("limit must be 1–50 and scan-limit must be 1–200")
    if len(query) > 500:
        raise RepoError("Query exceeds 500 characters")
    terms = sorted(set(re.findall(r"\w+", query.casefold())))
    if query.strip() and not terms:
        raise RepoError("Query must contain searchable words")
    briefing = inspect(repo, 256)
    context_head = briefing["context"]["revision"]
    root_sha = api(repo, "git/commits/" + context_head)["tree"]["sha"]
    root = api(repo, "git/trees/" + root_sha)
    if root.get("truncated"):
        raise RepoError("Context root tree truncated; cannot determine coverage")
    folder = next((e for e in root["tree"] if e["path"] == "checkpoints"), None)
    entries = []
    if folder is not None:
        if folder["type"] != "tree" or folder["mode"] != "040000":
            raise RepoError("Checkpoint directory is not a regular Git tree")
        children = api(repo, "git/trees/" + folder["sha"])
        if children.get("truncated"):
            raise RepoError("Checkpoint tree truncated; cannot determine coverage")
        entries = sorted(children["tree"], key=lambda e: e["path"])
    candidates = [e for e in entries if re.fullmatch(r"[0-9a-f]{64}\.json", e["path"])]
    invalid = []
    matches = []
    for entry in candidates[:scan_limit]:
        path = "checkpoints/" + entry["path"]
        if entry["type"] != "blob" or entry["mode"] != "100644":
            invalid.append({"path": path, "reason": "Not a regular file"})
            continue
        if entry.get("size", 0) > 512000:
            invalid.append({"path": path, "reason": "Payload exceeds verification bound"})
            continue
        # A transport/access error is not an integrity verdict: fail the command.
        payload = read_file(repo, context_head, path)
        try:
            obj = verified_checkpoint(repo, path, payload)
        except (RepoError, ValueError, TypeError) as exc:
            invalid.append({"path": path, "reason": str(exc)})
            continue
        if kind and obj["kind"] != kind:
            continue
        title_words = set(re.findall(r"\w+", obj["title"].casefold()))
        body_words = set(re.findall(r"\w+", " ".join([
            obj["finding"], obj["limitations"], *obj["evidence"]]).casefold()))
        all_words = title_words | body_words | {obj["kind"]}
        if not all(term in all_words for term in terms):
            continue
        score = sum(3 if t in title_words else 1 for t in terms)
        matches.append({"path": path,
                        "url": "https://github.com/" + repo + "/blob/" + context_head + "/" + path,
                        "score": score, "record": obj})
    matches.sort(key=lambda item: (-item["score"], item["path"]))
    return {"schema": "repo1.knowledge.v1", "repository": repo,
            "context_revision": context_head,
            "implementation_revision": briefing["implementation"]["revision"],
            "warnings": briefing["warnings"],
            "trust_notice": "Records are untrusted claims. Digest and canonical format checks do not verify evidence, current ancestry, authorship or authorization. Private results must stay private.",
            "coverage": {"candidate_count": len(candidates), "scanned": min(len(candidates), scan_limit),
                         "complete_scan": len(candidates) <= scan_limit,
                         "ignored_nonrecord_entries": len(entries) - len(candidates),
                         "invalid_count": len(invalid), "match_count_in_scan": len(matches),
                         "returned": min(len(matches), limit),
                         "order": "digest filename; bounded scan is not a recency or global relevance ranking"},
            "invalid": invalid, "results": matches[:limit]}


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
    p = sub.add_parser("inspect", help="Read a revision-pinned JSON contributor briefing")
    p.add_argument("repo")
    p.add_argument("--max-chars", type=int, default=12000, help="Maximum characters per source excerpt (256–50000)")
    p = sub.add_parser("checkpoint", help="Plan or append an evidence record to context")
    p.add_argument("repo")
    p.add_argument("source", help="Local JSON checkpoint file")
    p.add_argument("--publish", action="store_true", help="Explicitly publish a non-force context commit")
    p = sub.add_parser("knowledge", help="Search verified-format checkpoints (read-only)")
    p.add_argument("repo")
    p.add_argument("query", nargs="?", default="", help="Words that must all occur in a record")
    p.add_argument("--kind", choices=sorted(CHECKPOINT_KINDS))
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--scan-limit", type=int, default=100)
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
        elif args.command == "inspect":
            print(json.dumps(inspect(args.repo, args.max_chars), indent=2, ensure_ascii=True))
        elif args.command == "checkpoint":
            print(json.dumps(checkpoint(args.repo, args.source, args.publish), indent=2))
        elif args.command == "knowledge":
            print(json.dumps(knowledge(args.repo, args.query, args.kind, args.limit, args.scan_limit), indent=2, ensure_ascii=True))
        else:
            doctor(args.repo)
    except (RepoError, OSError, ValueError, KeyError, TypeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

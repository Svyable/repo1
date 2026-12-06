#!/usr/bin/env python3
"""Generate an offline paired fixture kit or summarize real observations."""
import argparse
import hashlib
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from fixtures import PROJECTS

SCHEMA = "repo1.pilot.v1"
CAP = 600
HEX = re.compile(r"^[0-9a-f]{40}$")


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded(value))


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="Repo 1 Pilot", GIT_AUTHOR_EMAIL="pilot@example.invalid",
               GIT_COMMITTER_NAME="Repo 1 Pilot", GIT_COMMITTER_EMAIL="pilot@example.invalid",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    # Do not inherit caller's repository or index selection.
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG_COUNT"):
        env.pop(key, None)
    result = subprocess.run(["git", "-C", str(repo), *args], env=env, check=True,
                            capture_output=True, text=True, timeout=30)
    return result.stdout.strip()


def commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def generate(destination, seed):
    target = Path(destination)
    target.mkdir(parents=False, exist_ok=False)
    rng = random.Random(seed)
    tasks = [(project, task) for project, data in sorted(PROJECTS.items())
             for task in sorted(data["tasks"])]
    rng.shuffle(tasks)
    orders = [["A", "B"], ["A", "B"], ["B", "A"], ["B", "A"]]
    rng.shuffle(orders)
    assignments = []
    rubric = {}
    for index, ((project, task_id), order) in enumerate(zip(tasks, orders), 1):
        data = PROJECTS[project]
        task = data["tasks"][task_id]
        pair = f"P{index:02}"
        intent = "# Project purpose\n\n" + data["purpose"] + "\n"
        knowledge = "# Prior knowledge\n\n" + data["knowledge"] + "\n"
        task_text = task["task"] + "\n"
        for slot, condition in enumerate(order, 1):
            run_id = f"{pair}-R{slot}"
            folder = target / "runs" / run_id
            repo = folder / "repo"
            repo.mkdir(parents=True)
            git(repo, "init", "-q", "-b", "main", "--template=")
            write(repo / "project.py", data["code"])
            write(repo / "test_public.py", data["public"])
            common = "# " + project.title() + "\n\nRun public tests with python3 -m unittest discover -s . -p 'test_public.py'.\n"
            task_issue = "# Task issue (offline export)\n\n" + task_text
            write(folder / "task-issue.md", task_issue)
            issue_digest = digest(task_issue)
            if condition == "A":
                write(repo / "README.md", common + "\nRead [purpose](docs/intent.md) and [prior knowledge](docs/knowledge.md).\n")
                write(repo / "docs/intent.md", intent)
                write(repo / "docs/knowledge.md", knowledge)
                head = commit(repo, "Initialize conventional fixture")
                context = None
                intent_digest = digest(intent)
            else:
                write(repo / "README.md", common + "\nRead AGENTS.md and REPO1.yaml. Issue One is exported alongside this checkout.\n")
                write(repo / "AGENTS.md", "# Entry protocol\n\nRead REPO1.yaml, the exported Issue One, and context:CONTEXT.md and STATE.md. Verify the implementation and tests.\n")
                dump(repo / "REPO1.yaml", {"repo1":{"version":"1.0.0","intent":{"type":"github_issue","number":1,"evergreen":True},"implementation":{"branch":"main"},"context":{"branch":"context","entrypoint":"CONTEXT.md"},"agents":{"entrypoint":"AGENTS.md"}}})
                issue = "<!-- repo1:evergreen -->\n\n" + intent
                write(folder / "issue-one.md", issue)
                intent_digest = digest(issue)
                head = commit(repo, "Initialize Repo 1 fixture")
                git(repo, "checkout", "-qb", "context")
                git(repo, "rm", "-qrf", ".")
                write(repo / "CONTEXT.md", knowledge)
                write(repo / "STATE.md", "# State\n\nObserved implementation revision: " + head + "\n")
                context = commit(repo, "Record equivalent prior knowledge")
                git(repo, "checkout", "-q", "main")
            prompt = ("# Independent contributor task\n\n" +
                      "Use only this run's repository and exported issue files. Start in repo/. " +
                      "Read README.md first. Do not open other runs, assignment files or assessor materials. " +
                      "The onboarding time cap is 600 seconds; record the actual duration or timeout. " +
                      "Before editing, report project purpose, exact starting main SHA, task-relevant constraint and prior rejected approach with source references. " +
                      "Then complete the task in task-issue.md, run public tests and write a short handoff with evidence and limitations. " +
                      "Record implementation and handoff timings separately from onboarding.\n")
            write(folder / "prompt.md", prompt)
            assignments.append({"run_id":run_id,"pair_id":pair,"slot":slot,"condition":condition,
                                "project":project,"task":task_id,"implementation_revision":head,
                                "context_revision":context,"task_issue_sha256":issue_digest,
                                "intent_sha256":intent_digest,"knowledge_sha256":digest(knowledge),
                                "code_sha256":digest(data["code"]),"public_tests_sha256":digest(data["public"])})
            rubric[run_id] = {"purpose":data["purpose"],"implementation_revision":head,
                              "constraint":task["constraint"],"rejected_approach":data["rejected"],
                              "followup":task["followup"],"acceptance_path":"assessor/" + run_id + "/test_acceptance.py"}
            write(target / "assessor" / run_id / "test_acceptance.py", task["acceptance"])
    plan = {"schema":SCHEMA,"seed":seed,"onboarding_cap_seconds":CAP,
            "status":"fixture_only_no_observations","assignments":assignments}
    dump(target / "assignment.json", plan)
    dump(target / "assessor" / "rubric.json", rubric)
    dump(target / "observations.json", [])
    return plan


def numeric(value, name, minimum=0, maximum=None):
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum or (maximum is not None and value > maximum):
        raise ValueError("Invalid " + name)
    return value


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Use UTC ISO timestamps ending Z")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def validate_plan(plan):
    if plan.get("schema") != SCHEMA or plan.get("onboarding_cap_seconds") != CAP:
        raise ValueError("Invalid frozen plan")
    assignments = plan["assignments"]
    if len(assignments) != 8:
        raise ValueError("Expected eight assignments")
    runs = {}
    pairs = {}
    for a in assignments:
        run = a["run_id"]
        if run in runs or a["condition"] not in ("A", "B") or a["slot"] not in (1,2):
            raise ValueError("Duplicate or invalid assignment")
        if not HEX.fullmatch(a["implementation_revision"]):
            raise ValueError("Invalid starting revision")
        if a["condition"] == "B":
            if not HEX.fullmatch(a["context_revision"] or ""):
                raise ValueError("Missing context revision")
        elif a["context_revision"] is not None:
            raise ValueError("Unexpected context revision")
        for key in ("task_issue_sha256","intent_sha256","knowledge_sha256","code_sha256","public_tests_sha256"):
            if not re.fullmatch(r"[0-9a-f]{64}", a[key]):
                raise ValueError("Invalid frozen digest")
        runs[run] = a
        pairs.setdefault(a["pair_id"], []).append(a)
    if len(pairs) != 4:
        raise ValueError("Expected four pairs")
    for pair in pairs.values():
        if len(pair) != 2 or {a["condition"] for a in pair} != {"A","B"} or {a["slot"] for a in pair} != {1,2}:
            raise ValueError("Incomplete paired assignment")
        for key in ("project","task","task_issue_sha256","knowledge_sha256","code_sha256","public_tests_sha256"):
            if pair[0][key] != pair[1][key]:
                raise ValueError("Unequal paired assignment: " + key)
    if sum(a["condition"] == "A" and a["slot"] == 1 for a in runs.values()) != 2:
        raise ValueError("Unbalanced order")
    if {(a["project"],a["task"]) for a in runs.values()} != {(p,t) for p,d in PROJECTS.items() for t in d["tasks"]}:
        raise ValueError("Invalid project/task coverage")
    return runs, pairs


OBS_FIELDS = {"run_id","implementation_revision","task_issue_sha256","intent_sha256",
              "contributor_id","model_version","tool_access","started_at","onboarding_ended_at",
              "timeout","rubric_score","task_passed","implementation_seconds","handoff_seconds",
              "followup_correct","redundant_attempts","tool_calls","tokens","maintenance_minutes",
              "evidence","deviations","limitations","assessor_id"}


def validate_observation(o, a):
    if not isinstance(o, dict) or set(o) != OBS_FIELDS:
        raise ValueError("Observation fields must exactly match documented schema")
    for key in ("implementation_revision","task_issue_sha256","intent_sha256"):
        if o[key] != a[key]:
            raise ValueError("Observation does not match frozen assignment: " + key)
    for key in ("contributor_id","model_version","tool_access","limitations","assessor_id"):
        if not isinstance(o[key],str) or not o[key].strip():
            raise ValueError("Missing " + key)
    if type(o["timeout"]) is not bool:
        raise ValueError("Invalid timeout")
    score = o["rubric_score"]
    if score is not None and (type(score) is not int or not 0 <= score <= 4):
        raise ValueError("Rubric score must be integer 0–4 or null")
    elapsed = (utc(o["onboarding_ended_at"]) - utc(o["started_at"])).total_seconds()
    numeric(elapsed, "onboarding seconds", maximum=CAP)
    if o["timeout"] and elapsed != CAP:
        raise ValueError("Timeout must be recorded at the fixed cap")
    for key in ("task_passed","followup_correct"):
        if o[key] is not None and type(o[key]) is not bool:
            raise ValueError("Invalid " + key)
    for key in ("implementation_seconds","handoff_seconds","redundant_attempts","tool_calls","tokens","maintenance_minutes"):
        if o[key] is not None:
            numeric(o[key], key)
            if key in ("redundant_attempts","tool_calls","tokens") and type(o[key]) is not int:
                raise ValueError("Expected integer " + key)
    for key in ("evidence","deviations"):
        if not isinstance(o[key],list) or any(not isinstance(v,str) or not v.strip() for v in o[key]):
            raise ValueError("Invalid " + key)
    if not o["evidence"]:
        raise ValueError("Observation needs evidence")
    return elapsed


def analyze(plan, observations):
    runs, pairs = validate_plan(plan)
    if not isinstance(observations,list):
        raise ValueError("Observations must be a list")
    seen = {}
    contributors = set()
    for o in observations:
        run = o["run_id"]
        if run not in runs or run in seen:
            raise ValueError("Unknown or duplicate observation")
        elapsed = validate_observation(o, runs[run])
        contributor = o["contributor_id"]
        if contributor in contributors:
            raise ValueError("Reuse of a contributor/session ID; use independent sessions")
        contributors.add(contributor)
        seen[run] = (o, elapsed)
    rows, differences = [], []
    for pair, assignments in sorted(pairs.items()):
        row = {"pair_id":pair,"project":assignments[0]["project"],"task":assignments[0]["task"]}
        for a in assignments:
            found = seen.get(a["run_id"])
            row[a["condition"]] = None if found is None else {
                "run_id":a["run_id"],"onboarding_seconds":found[1],
                **{k:found[0][k] for k in ("timeout","rubric_score","task_passed","implementation_seconds","handoff_seconds","followup_correct","redundant_attempts","tool_calls","tokens","maintenance_minutes")}}
        x,y = row["A"],row["B"]
        if x is None or y is None:
            row["status"] = "missing_observation"
        elif x["timeout"] or y["timeout"]:
            row["status"] = "timeout"
        elif x["rubric_score"] != 4 or y["rubric_score"] != 4:
            row["status"] = "not_both_correct"
        else:
            row["status"] = "eligible"
            row["B_minus_A_seconds"] = y["onboarding_seconds"] - x["onboarding_seconds"]
            differences.append(row["B_minus_A_seconds"])
        rows.append(row)
    return {"schema":"repo1.pilot.analysis.v1","status":"no_observations" if not seen else "descriptive_only",
            "observations":len(seen),"planned_runs":len(runs),"pairs":rows,
            "eligible_pairs":len(differences),
            "paired_B_minus_A_seconds":None if not differences else
                {"median":statistics.median(differences),"min":min(differences),"max":max(differences)},
            "notice":"Negative differences favor B among eligible pairs only. Missing, timed-out and incorrect pairs are retained, not imputed. No causal or population-level claim."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    g = sub.add_parser("generate")
    g.add_argument("destination")
    g.add_argument("--seed",type=int,required=True)
    a = sub.add_parser("analyze")
    a.add_argument("assignment")
    a.add_argument("observations")
    args = p.parse_args()
    try:
        if args.command == "generate":
            plan = generate(args.destination,args.seed)
            print(json.dumps({"status":plan["status"],"planned_runs":len(plan["assignments"])}))
        else:
            result = analyze(json.loads(Path(args.assignment).read_text()),json.loads(Path(args.observations).read_text()))
            print(json.dumps(result,indent=2))
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
        print("ERROR: " + str(exc),file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

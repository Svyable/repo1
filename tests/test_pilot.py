"""Tests of the pilot harness, not human or agent adoption observations."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "pilot" / "run.py"


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class EvaluationKit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.kit = Path(cls.temp.name) / "kit"
        proc = run(sys.executable, str(SCRIPT), "generate", str(cls.kit), "--seed", "20261206")
        if proc.returncode:
            raise RuntimeError(proc.stdout + proc.stderr)
        cls.plan = json.loads((cls.kit / "assignment.json").read_text())
        cls.rubric = json.loads((cls.kit / "assessor" / "rubric.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_reproducible_plan_and_no_overwrite(self):
        other = Path(self.temp.name) / "again"
        proc = run(sys.executable, str(SCRIPT), "generate", str(other), "--seed", "20261206")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.plan, json.loads((other / "assignment.json").read_text()))
        self.assertNotEqual(run(sys.executable, str(SCRIPT), "generate", str(other), "--seed", "1").returncode, 0)
        self.assertEqual(json.loads((self.kit / "observations.json").read_text()), [])

    def test_equal_facts_code_tasks_and_actual_git_revisions(self):
        pairs = {}
        for a in self.plan["assignments"]:
            folder = self.kit / "runs" / a["run_id"]
            repo = folder / "repo"
            pairs.setdefault(a["pair_id"], []).append(a)
            self.assertEqual(run("git","rev-parse","HEAD",cwd=repo).stdout.strip(), a["implementation_revision"])
            self.assertEqual(sha((repo / "project.py").read_text()), a["code_sha256"])
            self.assertEqual(sha((repo / "test_public.py").read_text()), a["public_tests_sha256"])
            self.assertEqual(sha((folder / "task-issue.md").read_text()), a["task_issue_sha256"])
            if a["condition"] == "A":
                knowledge = (repo / "docs" / "knowledge.md").read_text()
                intent = (repo / "docs" / "intent.md").read_text()
            else:
                self.assertEqual(run("git","rev-parse","context",cwd=repo).stdout.strip(), a["context_revision"])
                knowledge = run("git","show","context:CONTEXT.md",cwd=repo).stdout
                state = run("git","show","context:STATE.md",cwd=repo).stdout
                self.assertIn(a["implementation_revision"], state)
                intent = (folder / "issue-one.md").read_text()
            self.assertEqual(sha(knowledge), a["knowledge_sha256"])
            self.assertEqual(sha(intent), a["intent_sha256"])
        for pair in pairs.values():
            self.assertEqual({x["condition"] for x in pair}, {"A","B"})
            for key in ("knowledge_sha256","code_sha256","public_tests_sha256","task_issue_sha256"):
                self.assertEqual(pair[0][key], pair[1][key])
            folders = {a["condition"]:self.kit/"runs"/a["run_id"] for a in pair}
            self.assertEqual((folders["A"]/"repo/docs/intent.md").read_text(),
                             (folders["B"]/"issue-one.md").read_text().split("\n\n",1)[1])
        self.assertEqual(sum(a["condition"]=="A" and a["slot"]==1 for a in self.plan["assignments"]),2)

    def test_task_acceptance_discriminates_and_public_tests_pass(self):
        solutions = {
            ("intervals","reverse"): ("return abs(end - start)", "if end < start:\n        raise ValueError('invalid interval')\n    return end - start"),
            ("intervals","adjacent"): ("return a_start <= b_end and b_start <= a_end", "return a_start < a_end and b_start < b_end and a_start < b_end and b_start < a_end"),
            ("inventory","oversell"): ("result = dict(stock)", "if quantity < 0 or quantity > stock.get(item, 0):\n        raise ValueError('invalid quantity')\n    result = dict(stock)"),
            ("inventory","zero"): ("return sorted(stock)", "return sorted(item for item, count in stock.items() if count > 0)")
        }
        for a in self.plan["assignments"]:
            with self.subTest(run=a["run_id"]), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                repo = self.kit / "runs" / a["run_id"] / "repo"
                for name in ("project.py","test_public.py"):
                    shutil.copyfile(repo/name, work/name)
                public = run(sys.executable,"-B","-m","unittest","discover","-s",".","-p","test_public.py",cwd=work)
                self.assertEqual(public.returncode,0,public.stderr)
                shutil.copyfile(self.kit/self.rubric[a["run_id"]]["acceptance_path"], work/"test_acceptance.py")
                failed = run(sys.executable,"-B","-m","unittest","discover","-s",".","-p","test_*.py",cwd=work)
                self.assertNotEqual(failed.returncode,0)
                self.assertRegex(failed.stderr, r"FAILED \((failures|errors)=")
                before, after = solutions[(a["project"],a["task"])]
                code = (work/"project.py").read_text()
                self.assertIn(before,code)
                (work/"project.py").write_text(code.replace(before,after))
                passed = run(sys.executable,"-B","-m","unittest","discover","-s",".","-p","test_*.py",cwd=work)
                self.assertEqual(passed.returncode,0,passed.stderr)

    def analyze(self, observations, plan=None, expected=0):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/"plan.json").write_text(json.dumps(self.plan if plan is None else plan))
            (p/"obs.json").write_text(json.dumps(observations))
            proc = run(sys.executable,str(SCRIPT),"analyze",str(p/"plan.json"),str(p/"obs.json"))
            self.assertEqual(proc.returncode,expected,proc.stdout+proc.stderr)
            return json.loads(proc.stdout) if expected == 0 else proc.stderr

    def observation(self,a,seconds=60,**updates):
        # Explicitly synthetic test fixture; never written to real observations.json.
        from datetime import datetime,timedelta,timezone
        start = datetime(2026,1,1,tzinfo=timezone.utc)
        end = start+timedelta(seconds=seconds)
        result = {k:a[k] for k in ("run_id","implementation_revision","task_issue_sha256","intent_sha256")}
        result.update(contributor_id="synthetic-"+a["run_id"],model_version="test-only",tool_access="test-only",
                      started_at=start.isoformat().replace("+00:00","Z"),onboarding_ended_at=end.isoformat().replace("+00:00","Z"),
                      timeout=False,rubric_score=4,task_passed=True,implementation_seconds=None,handoff_seconds=None,
                      followup_correct=None,redundant_attempts=None,tool_calls=None,tokens=None,maintenance_minutes=None,
                      evidence=["synthetic test fixture"],deviations=[],limitations="Not participant data",assessor_id="test")
        result.update(updates)
        return result

    def test_analysis_preserves_missing_timeout_incorrect_and_pairs(self):
        empty=self.analyze([])
        self.assertEqual(empty["status"],"no_observations")
        self.assertIsNone(empty["paired_B_minus_A_seconds"])
        pairs={}
        for a in self.plan["assignments"]:
            pairs.setdefault(a["pair_id"],{})[a["condition"]]=a
        p1,p2,p3,p4=[pairs[k] for k in sorted(pairs)]
        obs=[self.observation(p1["A"],80),self.observation(p1["B"],50),
             self.observation(p2["A"],600,timeout=True),self.observation(p2["B"],80),
             self.observation(p3["A"],40,rubric_score=3),self.observation(p3["B"],50),
             self.observation(p4["A"],70)]
        result=self.analyze(obs)
        self.assertEqual(result["eligible_pairs"],1)
        self.assertEqual(result["paired_B_minus_A_seconds"],{"median":-30.0,"min":-30.0,"max":-30.0})
        self.assertEqual([p["status"] for p in result["pairs"]],["eligible","timeout","not_both_correct","missing_observation"])
        self.assertIsNone(result["pairs"][0]["A"]["tokens"])

    def test_analysis_rejects_bad_data(self):
        a,b=self.plan["assignments"][:2]
        o=self.observation(a)
        for obs in ([o,o],[dict(o,rubric_score=True)],[dict(o,implementation_revision="f"*40)],
                    [dict(o,timeout=True)],[dict(o,evidence=[])],[dict(o,tokens=-1)],
                    [o,self.observation(b,contributor_id=o["contributor_id"])]):
            self.analyze(obs,expected=1)
        changed=json.loads(json.dumps(self.plan))
        changed["assignments"][0]["code_sha256"]="f"*64
        self.analyze([],plan=changed,expected=1)

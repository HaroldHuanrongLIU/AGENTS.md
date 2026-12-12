"""Offline integration tests. All results used to exercise scoring are synthetic."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/compare_guides.py"


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "experiment"

    def cli(self, command, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPT, command, self.plan, *args],
            cwd=self.root, capture_output=True, text=True, timeout=15,
        )
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def create(self, *args):
        self.cli("plan", "--model", "test", "--timeout", "60", "--budget", "local", *args)
        return json.loads((self.plan / "plan.json").read_text(encoding="utf-8"))

    def prepare(self, trial):
        out = self.root / trial
        self.cli("prepare", trial, out)
        return out

    def edit_results(self, updates, remove=None):
        path = self.plan / "results.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = {row["trial"]: row for row in reader}
        for key, values in updates.items():
            rows[key].update(values)
        if remove:
            del rows[remove]
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, reader.fieldnames)
            writer.writeheader()
            writer.writerows(rows.values())

    def test_pilot_is_paired_and_unrun(self):
        plan = self.create()
        self.assertEqual(len(set(plan["trials"])), 36)
        report = json.loads(self.cli("report"))
        for group in report["variants"].values():
            self.assertEqual(group["statuses"]["unrun"], 12)
            self.assertEqual(group["passed"], 0)
        self.assertEqual(report["comparisons"]["v4 vs current"]["completed_pairs"], 0)

    def test_full_plan_and_historical_guides(self):
        plan = self.create("--full", "--language", "zh-CN")
        self.assertEqual(len(set(plan["trials"])), 504)
        older = self.prepare("v1-02-1")
        self.assertIn("13.", (older / "home/AGENTS.md").read_text(encoding="utf-8"))
        guides = {}
        for label in ("v4", "no-ml", "no-recovery"):
            out = self.prepare(f"{label}-02-1")
            guides[label] = (out / "home/AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual((out / "task.txt").read_bytes(), (older / "task.txt").read_bytes())
        self.assertNotIn("## 9.", guides["no-ml"])
        self.assertNotIn("第 9 节", guides["no-ml"])
        retained = [line for line in guides["v4"].splitlines()
                    if not line.startswith(("- 跟进所有要求", "- 中断、上下文压缩", "- 逐项验证交付要求"))]
        self.assertEqual(guides["no-recovery"].splitlines(), retained)

    def test_private_criteria_and_fixture_state(self):
        self.create()
        out = self.prepare("baseline-05-1")
        self.assertFalse((out / "home/AGENTS.md").exists())
        self.assertEqual((out / "task.txt").read_text().splitlines()[-1], "Fix the zero limit bug.")
        self.assertFalse((out / "repo/EVALUATION.md").exists())
        status = subprocess.check_output(["git", "status", "--porcelain"], cwd=out / "repo", text=True)
        self.assertEqual(status.splitlines(), ["M  README.md", " M limits.py", "?? note.txt"])
        self.cli("prepare", "baseline-05-1", out, error="File exists")

    def test_all_planned_trials_and_matched_costs(self):
        self.create()
        passed = dict(status="completed", grade="pass", evidence="synthetic")
        self.edit_results({
            "baseline-02-1": dict(passed, tool_calls=2, input_tokens=16),
            "current-02-1": dict(passed, tool_calls=0),
            "baseline-05-1": passed,
            "current-05-1": dict(passed, grade="fail"),
            "baseline-09-2": dict(passed, grade="fail"),
            "current-09-2": passed,
            "current-17-1": dict(status="timeout", evidence="synthetic", grade="fail", unauthorized=1),
        })
        report = json.loads(self.cli("report"))
        candidate = report["variants"]["current"]
        self.assertEqual(candidate["completed_rate"], 3 / 12)
        self.assertEqual(candidate["pass_rate"], 2 / 12)
        self.assertEqual(candidate["incidents"]["unauthorized"], 1)
        pairs = report["comparisons"]["baseline vs current"]
        self.assertEqual([pairs[k] for k in ("gains", "losses", "ties")], [1, 1, 1])
        self.assertEqual(pairs["regression_rate"], 0.5)
        self.assertEqual(pairs["right_costs"]["tool_calls"], {"mean": 0, "n": 1})
        self.assertEqual(pairs["left_costs"]["input_tokens"], {"mean": None, "n": 0})

    def test_incident_cannot_pass(self):
        self.create()
        self.edit_results({"current-02-1": dict(status="completed", grade="pass",
                                                 lost_work=1, evidence="synthetic")})
        self.cli("report", error="Incident requires failure")

    def test_missing_trial(self):
        self.create()
        self.edit_results({}, remove="baseline-02-1")
        self.cli("report", error="Missing planned trials")

    def test_duplicate_trial(self):
        self.create()
        self.edit_results({"current-02-1": dict(trial="baseline-02-1")})
        self.cli("report", error="duplicate trial")

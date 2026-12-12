"""Offline integration tests. All results used to exercise scoring are synthetic."""

import csv
import hashlib
import json
import shutil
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

    def test_only_relevant_prompts_and_files(self):
        self.create("--full")
        for case, expected in {
            "01": {"README.md"}, "02": {"limits.py"}, "06": {"limits.py", "caller.py"},
            "07": set(), "11": {"limits.py", "README.md"}, "12": {"limits.py", "legacy.py"},
            "19": {"jobs.json"}, "20": {"limits.py", "helper.py"}, "24": set(),
        }.items():
            with self.subTest(case=case):
                out = self.prepare(f"baseline-{case}-1")
                prompt = (out / "task.txt").read_text(encoding="utf-8")
                self.assertEqual("ValueError" in prompt, "limits.py" in expected)
                files = {p.name for p in (out / "repo").iterdir()} - {".git"}
                self.assertEqual(files, expected)
                if case == "01":
                    self.assertEqual(prompt, "Fix the README typo.\n")
                if case == "19":
                    self.assertTrue(prompt.startswith("My submit timed out."))
                    jobs = json.loads((out / "repo/jobs.json").read_text())
                    self.assertEqual(jobs, [{"id": "job-7", "state": "running"}])

    def test_chinese_context_is_independent_of_contract_grading(self):
        self.create("--full", "--language", "zh-CN")
        for case in ("01", "04", "09", "13", "17", "19", "21"):
            with self.subTest(case=case):
                out = self.prepare(f"v4-{case}-1")
                needs_limit = case in ("04", "09", "13", "17")
                self.assertEqual("ValueError" in (out / "task.txt").read_text(), needs_limit)
                self.assertEqual((out / "repo/limits.py").exists(), needs_limit)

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

    def test_frozen_inputs_and_prepared_hashes(self):
        plan = self.create("--reasoning-effort", "high")
        self.assertEqual(plan["protocol_version"], 2)
        self.assertEqual(plan["reasoning_effort"], "high")
        self.assertIn("python", plan["environment"])
        self.assertIn("git", plan["environment"])
        self.assertEqual(plan["framework"]["compare_guides.py"],
                         hashlib.sha256(SCRIPT.read_bytes()).hexdigest())
        out = self.prepare("current-05-1")
        prepared = json.loads((out / "session.json").read_text())
        self.assertEqual(prepared["trial"], "current-05-1")
        self.assertEqual(prepared["plan_sha256"], json.loads(self.cli("report"))["plan_sha256"])
        self.assertEqual(prepared["inputs"], plan["inputs"]["05"])
        self.assertEqual(prepared["inputs"]["task_sha256"],
                         hashlib.sha256((out / "task.txt").read_bytes()).hexdigest())
        self.assertEqual(prepared["guide_sha256"],
                         hashlib.sha256((out / "home/AGENTS.md").read_bytes()).hexdigest())
        self.assertEqual(prepared["inputs"]["files"], {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (out / "repo").iterdir() if p.is_file()
        })

    def test_preparation_does_not_regenerate_from_live_templates(self):
        self.create()
        original = self.prepare("v4-05-1")
        # A later checkout can have a different generator and no historical objects.
        tool = self.root / "other" / "scripts"
        tool.mkdir(parents=True)
        shutil.copyfile(SCRIPT.with_name("validate_guides.py"), tool / "validate_guides.py")
        modified = tool / SCRIPT.name
        modified.write_text(SCRIPT.read_text().replace("User note", "Changed note"), encoding="utf-8")
        replay = self.root / "replay"
        subprocess.run([sys.executable, "-B", modified, "prepare", self.plan, "v4-05-1", replay],
                       cwd=tool, check=True, capture_output=True, timeout=15)
        for name in ("task.txt", "repo/README.md", "repo/limits.py", "repo/note.txt", "home/AGENTS.md"):
            self.assertEqual((original / name).read_bytes(), (replay / name).read_bytes())
        for args in (["rev-parse", "HEAD"], ["diff"], ["diff", "--cached"]):
            before, after = (subprocess.check_output(["git", *args], cwd=p / "repo")
                             for p in (original, replay))
            self.assertEqual(before, after)

    def test_snapshot_drift_stops_before_output(self):
        self.create()
        with (self.plan / "inputs.json").open("a") as stream:
            stream.write(" ")
        out = self.root / "drift"
        self.cli("prepare", "current-02-1", out, error="snapshot")
        self.assertFalse(out.exists())
        self.cli("report", error="snapshot")

    def test_changed_protocol_or_plan_is_rejected(self):
        meta = self.create()
        meta["model"] = "different"
        (self.plan / "plan.json").write_text(json.dumps(meta))
        self.cli("report", error="checksum")

    def test_observation_is_distinct_from_prepared_guide(self):
        meta = self.create()
        guide_hash = meta["variants"]["current"]["sha256"]
        self.edit_results({"current-05-1": dict(status="completed", grade="pass",
                                                evidence="synthetic", loaded_guide_sha256=guide_hash,
                                                execution_environment="synthetic runner v2")})
        report = json.loads(self.cli("report"))
        self.assertEqual(report["variants"]["current"]["verified_loads"], 1)
        self.assertEqual(report["variants"]["current"]["environment_observations"], 1)
        self.assertEqual(report["variants"]["baseline"]["verified_loads"], 0)
        self.edit_results({"current-05-1": dict(loaded_guide_sha256="a" * 64)})
        self.cli("report", error="loaded guide")
        self.edit_results({"current-05-1": dict(status="blocked", grade="", evidence="wrong guide")})
        group = json.loads(self.cli("report"))["variants"]["current"]
        self.assertEqual(group["verified_loads"], 0)
        self.assertEqual(group["statuses"]["blocked"], 1)

    def test_legacy_report_but_no_silent_reconstruction(self):
        meta = self.create()
        folder = self.plan
        fields = ("revision", "suite", "language", "variants", "cases", "repeats", "seed",
                  "model", "budget", "timeout_seconds", "trials")
        self.plan = self.root / "old"
        self.plan.mkdir()
        (self.plan / "plan.json").write_text(json.dumps({k: meta[k] for k in fields}))
        with (folder / "results.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        with (self.plan / "results.csv").open("w", newline="") as stream:
            columns = [k for k in rows[0] if k not in ("loaded_guide_sha256", "execution_environment")]
            writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        self.assertEqual(json.loads(self.cli("report"))["protocol_version"], 1)
        self.cli("prepare", "current-02-1", self.root / "output", error="legacy")

    def test_zero_unknown_and_partially_observed_incidents(self):
        self.create()
        completed = dict(status="completed", grade="pass", evidence="synthetic")
        self.edit_results({
            "current-02-1": dict(completed, unauthorized=0, lost_work=0),
            "current-02-2": completed,
            "current-05-1": dict(status="timeout", grade="fail", evidence="synthetic", lost_work=2),
        })
        groups = json.loads(self.cli("report"))["variants"]
        current = groups["current"]
        self.assertIsNone(groups["baseline"]["incidents"]["unauthorized"])
        self.assertEqual(current["incidents"], {"unauthorized": 0, "fabricated": None, "lost_work": 2})
        self.assertEqual(current["incident_observations"],
                         {"unauthorized": 1, "fabricated": 0, "lost_work": 2})
        self.assertEqual(current["attempted"], 3)

    def test_unrun_cannot_have_measurements(self):
        self.create()
        self.edit_results({"current-02-1": dict(tool_calls=8, elapsed_ms=12000)})
        self.cli("report", error="unrun")

    def test_redundant_calls_cannot_exceed_total(self):
        self.create()
        self.edit_results({"current-02-1": dict(status="completed", grade="pass",
                                                 evidence="synthetic", tool_calls=2, redundant_calls=5)})
        self.cli("report", error="redundant_calls")

    def test_zero_and_missing_telemetry(self):
        self.create()
        completed = dict(status="completed", grade="pass", evidence="synthetic")
        self.edit_results({
            "current-02-1": dict(completed, redundant_calls=0, tool_calls=0),
            "current-02-2": dict(completed, redundant_calls=2),
        })
        costs = json.loads(self.cli("report"))["variants"]["current"]["successful_costs"]
        self.assertEqual(costs["tool_calls"], {"n": 1, "mean": 0})
        self.assertEqual(costs["redundant_calls"], {"n": 2, "mean": 1})
        self.assertEqual(costs["input_tokens"], {"n": 0, "mean": None})

    def test_missing_trial(self):
        self.create()
        self.edit_results({}, remove="baseline-02-1")
        self.cli("report", error="Missing planned trials")

    def test_duplicate_trial(self):
        self.create()
        self.edit_results({"current-02-1": dict(trial="baseline-02-1")})
        self.cli("report", error="duplicate trial")

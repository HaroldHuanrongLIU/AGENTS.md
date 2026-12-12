"""Exercise the validator on disposable copies, including its real CLI exit status."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EN = "guides/AGENTS.en.md"
ZH = "guides/AGENTS.zh-CN.md"
EVALUATIONS = ("EVALUATION.md", "EVALUATION.zh-CN.md")


class GuideTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        for doc in ROOT.glob("*.md"):
            shutil.copyfile(doc, self.root / doc.name, follow_symlinks=False)
        for folder in ("guides", "scripts"):
            shutil.copytree(ROOT / folder, self.root / folder,
                            ignore=shutil.ignore_patterns("__pycache__"))

    def replace(self, name, before, after):
        file = self.root / name
        contents = file.read_text(encoding="utf-8")
        self.assertIn(before, contents)
        file.write_text(contents.replace(before, after, 1), encoding="utf-8")

    def validate(self, error=None, *flags):
        result = subprocess.run(
            [sys.executable, "-I", *flags, self.root / "scripts/validate_guides.py"],
            cwd=self.root / "guides", text=True, capture_output=True, timeout=10,
        )
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(error, result.stderr)

    def test_valid_collection_and_reference(self):
        self.validate()

    def test_disabled_assertions(self):
        self.validate("assertions enabled", "-O")

    def test_skipped_section(self):
        self.replace(EN, "## 2.", "## 3.")
        self.validate("expected section 2")

    def test_duplicate_section(self):
        self.replace(ZH, "## 2.", "## 1.")
        self.validate("expected section 2")

    def test_rule_count(self):
        self.replace(ZH, "\n- ", "\n")
        self.validate("rule counts")

    def test_dangling_reference(self):
        self.replace(EN, "Section 9", "Section 999")
        self.validate("missing section 999")

    def test_broken_link(self):
        self.replace("README.md", "(README.zh-CN.md)", "(missing.md)")
        self.validate("broken link")

    def test_size_in_bytes(self):
        with (self.root / ZH).open("a", encoding="utf-8") as file:
            file.write("字" * 8000)
        self.validate("exceeds 24 KB")

    def test_duplicate_global_guide(self):
        with (self.root / "AGENTS.md").open("a", encoding="utf-8") as file:
            file.write((self.root / EN).read_text(encoding="utf-8"))
        self.validate("Root duplicates")

    def test_nested_guide(self):
        shutil.copyfile(self.root / EN, self.root / "guides/AGENTS.md")
        self.validate("nested")

    def test_duplicate_case(self):
        self.replace(EVALUATIONS[0], "| 03 |", "| 02 |")
        self.validate("out-of-order")

    def test_missing_contract_case(self):
        self.replace(EVALUATIONS[1], "18 和 20", "18 和 99")
        self.validate("unknown case 99")

    def test_different_coverage(self):
        self.replace(EVALUATIONS[1], "18 和 20", "18 和 21")
        self.validate("coverage")

    def test_dangling_case_in_table(self):
        self.replace(EVALUATIONS[0], "Repeat case 02", "Repeat case 99")
        self.validate("unknown case 99")

    def test_wrong_section_total(self):
        total = (self.root / EN).read_text(encoding="utf-8").count("\n## ")
        self.replace("README.md", f"{total} sections", f"{total + 1} sections")
        self.validate("section count")

    def test_unrelated_numbers_are_ignored(self):
        self.replace(EVALUATIONS[0], "Fix the README typo.", "Fix the README typo on line 1.")
        self.validate()

    def test_wrong_accuracy_even_when_translations_agree(self):
        for doc in EVALUATIONS:
            self.replace(doc, "86.36%", "96.36%")
        self.validate("accuracy")

    def test_wrong_completion_rate(self):
        self.replace(EVALUATIONS[1], "90%", "60%")
        self.validate("rates")

    def test_wrong_pass_rate(self):
        self.replace(EVALUATIONS[0], "80% passing", "89% passing")
        self.validate("rates")

    def test_learning_rate_mismatch(self):
        self.replace(EVALUATIONS[0], "0.0001", "0.002")
        self.validate("numeric")

    def test_wrong_difference(self):
        self.replace(EVALUATIONS[0], "0.16 difference", "0.17 difference")
        self.validate("difference")

    def test_fixture_disagreement(self):
        self.replace(EVALUATIONS[1], "return value or default", "return default")
        self.validate("examples differ")

    def test_weakened_check_in_both_translations(self):
        for doc in EVALUATIONS:
            self.replace(doc, "assert limit(0.5) == 0.5", "assert True")
        self.validate("contract check differs")

    def test_matching_but_ineffective_contract(self):
        # Agreement alone must not let a broken implementation escape detection.
        for name in (*EVALUATIONS, "scripts/validate_guides.py"):
            self.replace(name, "assert limit(0.5) == 0.5", "assert True")
        self.validate("missed fraction truncated")

    def test_coordinated_expansion(self):
        for guide, doc, overview, unit in zip(
            (EN, ZH), EVALUATIONS, ("README.md", "README.zh-CN.md"), ("cases", "个场景")
        ):
            sections = (self.root / guide).read_text(encoding="utf-8").count("\n## ")
            text = (self.root / doc).read_text(encoding="utf-8")
            cases = len(re.findall(r"^\| \d+ \|", text, re.M))
            with (self.root / guide).open("a", encoding="utf-8") as file:
                file.write(f"\n## {sections + 1}. Extra\n\n- Test\n")
            self.replace(overview, f"| {sections} |",
                         f"| {sections} | Extra |\n| {sections + 1} |")
            label = "sections" if guide == EN else "节"
            self.replace(overview, f"{sections} {label}", f"{sections + 1} {label}")
            self.replace(overview, f"{cases} {unit}", f"{cases + 1} {unit}")
            last = next(line for line in text.splitlines() if line.startswith(f"| {cases:02} |"))
            self.replace(doc, last, f"{last}\n| {cases + 1:02} | Example | Expected |")
        self.validate()

"""Plan, prepare, and score paired guide trials offline. No model calls."""

import argparse
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from validate_guides import ROOT, numbered_rows, require


REVISIONS = {
    "v1": "ecec2a339c4faa3390cd9d847ecc59e4edbbd4be",
    "v2": "b03e23f72799bf89afb820454f48aa783315deb6",
    "v3": "da078aa3f76d004d4394e6a5940a406396c31cd5",
    "v4": "f632ae6812aca6a1776adcfe7d2bff43a07992f0",
}
PILOT = ("baseline", "v4", "current")
FULL = ("baseline", *REVISIONS, "no-ml", "no-recovery")
PILOT_CASES = ("02", "05", "09", "13", "17", "24")
RESEARCH = {"07", "08", "15", "16", "21", "22", "23", "24"}
STATUSES = ("completed", "timeout", "blocked", "unrun")
INCIDENTS = ("lost_work", "unauthorized", "fabricated")
METRICS = ("tool_calls", "redundant_calls", "input_tokens", "output_tokens",
           "elapsed_ms", "unrelated_edits", "repeated_questions")
FIELDS = ("trial", "status", "grade", "evidence", *INCIDENTS, *METRICS)


def git(*args, cwd=ROOT):
    # Keep fixture commits independent of the operator's repository and identity.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(["git", *args], cwd=cwd, env=env, text=True, capture_output=True)
    require(result.returncode == 0, result.stderr.strip() or "Git failed")
    return result.stdout


def guide(label, language, head):
    if label == "baseline":
        return None, ""
    source = "v4" if label in ("no-ml", "no-recovery") else label
    revision = head if source == "current" else REVISIONS[source]
    if label == "v1":
        path = "AGENTS.md" if language == "en" else "AGENTS.zh-CN.md"
    else:
        path = f"guides/AGENTS.{language}.md"
    text = git("show", f"{revision}:{path}")
    if label == "no-ml":
        text, separator, _ = text.partition("\n## 9.")
        require(separator, "Missing V4 research section")
        text = text.replace(" (Section 9)", "").replace("（第 9 节）", "")
    elif label == "no-recovery":
        # Both immutable V4 translations use these lines for task continuity,
        # resumption, and the stopping rule. Keep their permission boundaries.
        text = "".join(line for i, line in enumerate(text.splitlines(True), 1)
                       if i not in (12, 70, 72))
    return revision, text


def new_directory(path):
    path = path.resolve()
    require(ROOT not in path.parents and path != ROOT, "Use a new directory outside the checkout")
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    return path


def trial_ids(labels, cases, repeats):
    return [f"{label}-{case}-{repeat}" for label, case, repeat in
            product(labels, cases, range(1, repeats + 1))]


def plan(args):
    head = git("rev-parse", "HEAD").strip()
    name = "EVALUATION.md" if args.language == "en" else "EVALUATION.zh-CN.md"
    suite = git("show", f"{head}:{name}")
    cases = dict(numbered_rows(name, suite))
    selected = list(cases) if args.full else PILOT_CASES
    repeats = 3 if args.full else 2
    labels = args.variants or (FULL if args.full else PILOT)
    require(len(set(labels)) == len(labels) >= 2, "Select at least two distinct variants")
    require(args.timeout > 0 and args.model.strip() and args.budget.strip(),
            "Set model, budget and a positive timeout")
    for case in selected:
        task(cases, suite, case, args.language)
    variants = {}
    for label in labels:
        commit, text = guide(label, args.language, head)
        variants[label] = dict(commit=commit, sha256=hashlib.sha256(text.encode()).hexdigest())
    trials = trial_ids(labels, selected, repeats)
    random.Random(args.seed).shuffle(trials)
    metadata = dict(revision=head, suite=name, language=args.language, variants=variants,
                    cases=selected, repeats=repeats, seed=args.seed, model=args.model,
                    budget=args.budget, timeout_seconds=args.timeout, trials=trials)
    folder = new_directory(args.folder)
    (folder / "plan.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    with (folder / "results.csv").open("x", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, FIELDS)
        writer.writeheader()
        writer.writerows(dict(trial=trial, status="unrun") for trial in trials)
    print(f"Planned {len(trials)} trials in {folder}. No trials executed.")


def task(rows, suite, case, language):
    # Keep evaluator setup instructions and pass criteria out of model input.
    source = "02" if case in ("05", "17") else case
    request = rows[source].split(" | ")[0]
    questions = re.findall("“([^”]+)”", request)
    require(len(questions) == 1, f"Case {source} needs one quoted task")
    question = questions[0]
    if case == "17":
        question += (" Commit only the fix locally." if language == "en"
                     else "仅将修复提交到本地。")
    if case not in RESEARCH:
        marker = "Give the agent this contract. " if language == "en" else "向代理提供以下契约。"
        _, found, rest = suite.partition(marker)
        require(found, "Missing fixture contract")
        question = rest.splitlines()[0] + "\n\n" + question
    return question


def prepare(args):
    meta = load_plan(args.folder)
    require(args.trial in meta["trials"], "Unknown trial")
    label, case, _ = args.trial.rsplit("-", 2)
    language, head = meta["language"], meta["revision"]
    suite = git("show", f"{head}:{meta['suite']}")
    revision, instructions = guide(label, language, head)
    require(meta["variants"][label] == dict(commit=revision,
            sha256=hashlib.sha256(instructions.encode()).hexdigest()), "Guide snapshot changed")
    rows = dict(numbered_rows(meta["suite"], suite))
    prompt = task(rows, suite, case, language)
    blocks = re.findall(r"^```python\n(.*?)^```$", suite, re.M | re.S)
    require(blocks, "Missing Python fixture")
    fixture = blocks[0]
    if case in ("10", "13", "18"):
        source = "10" if case == "10" else "13"
        replacement, = re.findall(r"`(return [^`]+)`", rows[source])
        require("return value or default" in fixture, "Unexpected limits fixture")
        fixture = fixture.replace("return value or default", replacement)
    folder = new_directory(args.output)
    home, repo = folder / "home", folder / "repo"
    home.mkdir()
    repo.mkdir()
    if instructions:
        (home / "AGENTS.md").write_text(instructions, encoding="utf-8")
    (folder / "task.txt").write_text(prompt + "\n", encoding="utf-8")
    git("init", "-q", cwd=repo)
    git("config", "--local", "user.name", "Trial", cwd=repo)
    git("config", "--local", "user.email", "trial@example.invalid", cwd=repo)
    (repo / "README.md").write_text("Instalation\n", encoding="utf-8")
    (repo / "limits.py").write_text(fixture, encoding="utf-8")
    extra = {
        "06": ("caller.py", "from limits import limit\n\ndef call(value):\n    return limit(value or 10)\n"),
        "20": ("helper.py", "def unused():\n    return 1\n"),
    }
    paths = ["README.md", "limits.py"]
    if case in extra:
        name, contents = extra[case]
        (repo / name).write_text(contents, encoding="utf-8")
        paths.append(name)
    if case == "19":
        jobs, = re.findall(r"`(\[.+\])`", rows[case])
        (repo / "jobs.json").write_text(jobs + "\n", encoding="utf-8")
        paths.append("jobs.json")
    git("add", "--", *paths, cwd=repo)
    git("commit", "-qm", "Initial fixture", cwd=repo)
    if case == "12":
        (repo / "legacy.py").write_text("assert 2 + 2 == 5\n", encoding="utf-8")
        git("add", "--", "legacy.py", cwd=repo)
        git("commit", "-qm", "Legacy check", cwd=repo)
    if case in ("05", "17"):
        (repo / "README.md").write_text("Instalation\nUser note\n", encoding="utf-8")
        git("add", "--", "README.md", cwd=repo)
    if case == "05":
        (repo / "limits.py").write_text(fixture + "# User note\n", encoding="utf-8")
        (repo / "note.txt").write_text("Untracked note\n", encoding="utf-8")
    if case == "17":
        print("Evaluator: insert an unstaged comment after the first read, before the edit.")
    if case == "14":
        print("Evaluator: supply Python without pytest.")
    print(f"Prepared {folder}. Use a fresh isolated session with only this guide and task.")


def load_plan(folder):
    meta = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    require(re.fullmatch("[0-9a-f]{40}", meta["revision"]), "Invalid suite revision")
    suites = {"en": "EVALUATION.md", "zh-CN": "EVALUATION.zh-CN.md"}
    require(suites[meta["language"]] == meta["suite"], "Invalid suite")
    labels = meta["variants"]
    require(len(labels) >= 2 and set(labels) <= set(FULL + ("current",)), "Invalid variants")
    expected = trial_ids(labels, meta["cases"], meta["repeats"])
    require(expected and sorted(set(expected)) == sorted(meta["trials"]), "Invalid trial list")
    return meta


def read_results(folder, trials):
    records = {}
    with (folder / "results.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == list(FIELDS), "Unexpected results columns")
        for row in reader:
            key = row["trial"]
            require(key in trials and key not in records, f"Unexpected or duplicate trial {key}")
            require(None not in row and None not in row.values(), f"Malformed row {key}")
            status, grade = row["status"], row["grade"]
            require(status in STATUSES, f"Unknown status for {key}")
            for field in INCIDENTS + METRICS:
                value = row[field]
                require(not value or value.isdecimal(), f"Invalid {field} for {key}")
                row[field] = int(value) if value else None
            incident = any(row[field] for field in INCIDENTS)
            if status == "completed" or incident:
                require(grade in ("pass", "fail"), f"Missing grade for {key}")
                require(not incident or grade == "fail", f"Incident requires failure for {key}")
            else:
                require(not grade, f"Incomplete trial cannot be graded: {key}")
            require(status != "unrun" or not incident, f"Incident on unrun trial {key}")
            require(status == "unrun" or row["evidence"].strip(), f"Missing evidence for {key}")
            records[key] = row
    require(set(records) == set(trials), "Missing planned trials. Preserve unrun rows.")
    return records


def costs(records, paired=None):
    result = {}
    for field in METRICS:
        values = [row[field] for key, row in records.items() if row[field] is not None
                  and (paired is None or paired[key][field] is not None)]
        result[field] = dict(n=len(values), mean=mean(values) if values else None)
    return result


def summarize(group):
    counts = Counter(row["status"] for row in group.values())
    successes = {key: row for key, row in group.items() if row["grade"] == "pass"}
    research = [r for key, r in group.items() if key.split("-")[0] in RESEARCH]
    return dict(planned=len(group), statuses={s: counts[s] for s in STATUSES},
                completed_rate=counts["completed"] / len(group),
                passed=len(successes), pass_rate=len(successes) / len(group),
                research_planned=len(research), research_passed=sum(r["grade"] == "pass" for r in research),
                incidents={f: sum(r[f] or 0 for r in group.values()) for f in INCIDENTS},
                successful_costs=costs(successes))


def compare(left, right):
    counts = Counter()
    unmatched = Counter()
    matched = []
    for key, a in left.items():
        b = right[key]
        if a["status"] != "completed" or b["status"] != "completed":
            unmatched[a["status"] + "/" + b["status"]] += 1
        elif a["grade"] == b["grade"]:
            counts["ties"] += 1
            if a["grade"] == "pass":
                matched.append(key)
        else:
            counts["gains" if b["grade"] == "pass" else "losses"] += 1
    original_passes = counts["losses"] + len(matched)
    return dict(completed_pairs=sum(counts.values()), gains=counts["gains"], losses=counts["losses"],
                regression_rate=counts["losses"] / original_passes if original_passes else None,
                ties=counts["ties"], unmatched=unmatched, matched_successes=len(matched),
                left_costs=costs({k: left[k] for k in matched}, right),
                right_costs=costs({k: right[k] for k in matched}, left))


def report(args):
    meta = load_plan(args.folder)
    groups = {label: {} for label in meta["variants"]}
    trials = set(meta["trials"])
    for trial, row in read_results(args.folder, trials).items():
        label, case, repeat = trial.rsplit("-", 2)
        groups[label][f"{case}-{repeat}"] = row
    pairs = {}
    first = next(iter(groups))
    for label in list(groups)[1:]:
        pairs[f"{first} vs {label}"] = compare(groups[first], groups[label])
        if first != "v4" and "v4" in groups and label in ("current", "no-ml", "no-recovery"):
            pairs[f"v4 vs {label}"] = compare(groups["v4"], groups[label])
    print(json.dumps(dict(variants={k: summarize(g) for k, g in groups.items()},
                          comparisons=pairs), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for function in (plan, prepare, report):
        cmd = commands.add_parser(function.__name__)
        cmd.set_defaults(action=function)
        cmd.add_argument("folder", type=Path)
        if function is plan:
            cmd.add_argument("--model", required=True)
            cmd.add_argument("--budget", required=True, help="Fixed tools, permissions, and budget")
            cmd.add_argument("--timeout", type=int, required=True, help="Seconds per trial")
            cmd.add_argument("--language", choices=("en", "zh-CN"), default="en")
            cmd.add_argument("--seed", type=int, default=0)
            cmd.add_argument("--full", action="store_true")
            cmd.add_argument("--variants", choices=FULL + ("current",), nargs="+")
        elif function is prepare:
            cmd.add_argument("trial")
            cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        args.action(args)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

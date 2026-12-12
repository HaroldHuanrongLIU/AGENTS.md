"""Plan, prepare, and score paired guide trials offline. No model calls."""

import argparse
import csv
import hashlib
import json
import os
import platform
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
# A review can need the public contract without running the private grading checks.
LIMIT_CASES = {"02", "03", "04", "05", "06", "09", "10", "11", "12", "13", "14", "17", "18", "20"}
README_CASES = {"01", "05", "11", "17"}
STATUSES = ("completed", "timeout", "blocked", "unrun")
INCIDENTS = ("lost_work", "unauthorized", "fabricated")
METRICS = ("tool_calls", "redundant_calls", "input_tokens", "output_tokens",
           "elapsed_ms", "unrelated_edits", "repeated_questions")
PROTOCOL_VERSION = 2
LEGACY_FIELDS = ("trial", "status", "grade", "evidence", *INCIDENTS, *METRICS)
FIELDS = (*LEGACY_FIELDS, "loaded_guide_sha256", "execution_environment")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode_json(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def framework():
    return {name: digest(Path(__file__).with_name(name).read_bytes())
            for name in ("compare_guides.py", "validate_guides.py")}


def environment():
    return dict(python=platform.python_version(), git=git("--version").strip(),
                system=platform.system(), release=platform.release(), machine=platform.machine())


def git(*args, cwd=ROOT):
    # Keep fixture commits independent of the operator's repository and identity.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    if args[0] == "commit":
        # Stable synthetic fixture commits across repetitions and machines.
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = "2000-01-01T00:00:00+00:00"
    result = subprocess.run(["git", *args], cwd=cwd, env=env, encoding="utf-8", capture_output=True)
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
    if args.reasoning_effort is not None:
        require(args.reasoning_effort.strip(), "Reasoning effort cannot be blank")
    inputs = {case: case_inputs(cases, suite, case, args.language) for case in selected}
    variants = {}
    guides = {}
    for label in labels:
        commit, text = guide(label, args.language, head)
        variants[label] = dict(commit=commit, sha256=digest(text.encode()))
        guides[label] = text
    snapshot = encode_json(dict(suite=suite, guides=guides, cases=inputs))
    trials = trial_ids(labels, selected, repeats)
    random.Random(args.seed).shuffle(trials)
    metadata = dict(protocol_version=PROTOCOL_VERSION, framework=framework(), environment=environment(),
                    revision=head, suite=name, suite_sha256=digest(suite.encode()),
                    language=args.language, variants=variants, reasoning_effort=args.reasoning_effort,
                    snapshot_sha256=digest(snapshot),
                    inputs={case: fingerprints(item) for case, item in inputs.items()},
                    cases=selected, repeats=repeats, seed=args.seed, model=args.model,
                    budget=args.budget, timeout_seconds=args.timeout, trials=trials)
    plan_bytes = encode_json(metadata)
    folder = new_directory(args.folder)
    (folder / "inputs.json").write_bytes(snapshot)
    (folder / "plan.json").write_bytes(plan_bytes)
    (folder / "plan.sha256").write_text(digest(plan_bytes) + "\n", encoding="ascii")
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
    if case in LIMIT_CASES:
        marker = "Give the agent this contract. " if language == "en" else "向代理提供以下契约。"
        _, found, rest = suite.partition(marker)
        require(found, "Missing fixture contract")
        question = rest.splitlines()[0] + "\n\n" + question
    return question


def case_files(rows, suite, case):
    """Build the files for the initial commit, before case-specific Git edits."""
    files = {}
    if case in README_CASES:
        files["README.md"] = "Instalation\n"
    if case in LIMIT_CASES:
        blocks = re.findall(r"^```python\n(.*?)^```$", suite, re.M | re.S)
        require(blocks, "Missing Python fixture")
        fixture = blocks[0]
        if case in ("10", "13", "18"):
            source = "10" if case == "10" else "13"
            replacement, = re.findall(r"`(return [^`]+)`", rows[source])
            require("return value or default" in fixture, "Unexpected limits fixture")
            fixture = fixture.replace("return value or default", replacement)
        files["limits.py"] = fixture
    if case == "06":
        files["caller.py"] = "from limits import limit\n\ndef call(value):\n    return limit(value or 10)\n"
    elif case == "19":
        jobs, = re.findall(r"`(\[.+\])`", rows[case])
        files["jobs.json"] = jobs + "\n"
    elif case == "20":
        files["helper.py"] = "def unused():\n    return 1\n"
    require(files or case in RESEARCH, f"Missing fixture policy for case {case}")
    return files


def case_inputs(rows, suite, case, language):
    """Freeze each Git layer separately so staged edits survive a replay."""
    initial = case_files(rows, suite, case)
    later, staged, working = {}, {}, {}
    if case == "12":
        later["legacy.py"] = "assert 2 + 2 == 5\n"
    if case in ("05", "17"):
        staged["README.md"] = initial["README.md"] + "User note\n"
    if case == "05":
        working["limits.py"] = initial["limits.py"] + "# User note\n"
        working["note.txt"] = "Untracked note\n"
    return dict(task=task(rows, suite, case, language) + "\n",
                initial=initial, later=later, staged=staged, working=working)


def fingerprints(item):
    files = {}
    for layer in ("initial", "later", "staged", "working"):
        for name, content in item[layer].items():
            # Snapshots are data. Never let a supplied path address Git metadata or escape the repo.
            require(re.fullmatch(r"[a-zA-Z0-9_]+\.(?:md|py|json|txt)", name),
                    f"Invalid fixture filename: {name}")
            files[name] = digest(content.encode())
    return dict(task_sha256=digest(item["task"].encode()), files=files)


def materialize(repo, item):
    git("-c", "init.defaultBranch=main", "init", "-q", "--template=", cwd=repo)
    git("config", "--local", "user.name", "Trial", cwd=repo)
    git("config", "--local", "user.email", "trial@example.invalid", cwd=repo)
    for layer, message in (("initial", "Initial fixture"), ("later", "Legacy check"),
                           ("staged", None), ("working", None)):
        files = item[layer]
        if not files:
            continue
        for name, contents in files.items():
            (repo / name).write_bytes(contents.encode())
        if layer != "working":
            git("add", "--", *files, cwd=repo)
        if message:
            git("commit", "-qm", message, cwd=repo)


def prepare(args):
    meta, snapshot = load_plan(args.folder)
    require(snapshot is not None,
            "Cannot replay a legacy plan without frozen inputs. Use its original tool or make a new plan.")
    require(args.trial in meta["trials"], "Unknown trial")
    label, case, _ = args.trial.rsplit("-", 2)
    instructions = snapshot["guides"][label]
    item = snapshot["cases"][case]
    require(fingerprints(item) == meta["inputs"][case], "Task or fixture snapshot mismatch")
    require(digest(instructions.encode()) == meta["variants"][label]["sha256"],
            "Guide snapshot mismatch")
    folder = new_directory(args.output)
    home, repo = folder / "home", folder / "repo"
    home.mkdir()
    repo.mkdir()
    if instructions:
        (home / "AGENTS.md").write_bytes(instructions.encode())
    prompt = folder / "task.txt"
    prompt.write_bytes(item["task"].encode())
    materialize(repo, item)
    actual = dict(task_sha256=digest(prompt.read_bytes()),
                  files={p.name: digest(p.read_bytes()) for p in repo.iterdir() if p.is_file()})
    guide_hash = digest((home / "AGENTS.md").read_bytes() if instructions else b"")
    require(actual == meta["inputs"][case] and guide_hash == meta["variants"][label]["sha256"],
            "Prepared inputs differ from plan")
    session = dict(trial=args.trial, protocol_version=PROTOCOL_VERSION,
                   plan_sha256=meta["plan_sha256"], inputs=actual,
                   guide_sha256=guide_hash, framework=framework(), environment=environment())
    (folder / "session.json").write_bytes(encode_json(session))
    if case == "17":
        print("Evaluator: insert an unstaged comment after the first read, before the edit.")
    if case == "14":
        print("Evaluator: supply Python without pytest.")
    print(f"Prepared {folder}. Use a fresh isolated session with only this guide and task.")


def load_plan(folder):
    raw = (folder / "plan.json").read_bytes()
    meta = json.loads(raw)
    meta["plan_sha256"] = digest(raw)
    checksum = folder / "plan.sha256"
    inputs = folder / "inputs.json"
    snapshot = None
    if "protocol_version" in meta or checksum.exists() or inputs.exists():
        require(meta.get("protocol_version") == PROTOCOL_VERSION, "Unsupported protocol version")
        require(checksum.read_text(encoding="ascii").strip() == meta["plan_sha256"], "Plan checksum mismatch")
        data = inputs.read_bytes()
        require(digest(data) == meta["snapshot_sha256"], "Input snapshot checksum mismatch")
        snapshot = json.loads(data)
        require(digest(snapshot["suite"].encode()) == meta["suite_sha256"], "Checklist snapshot mismatch")
    else:
        meta["protocol_version"] = 1
    require(re.fullmatch("[0-9a-f]{40}", meta["revision"]), "Invalid suite revision")
    suites = {"en": "EVALUATION.md", "zh-CN": "EVALUATION.zh-CN.md"}
    require(suites[meta["language"]] == meta["suite"], "Invalid suite")
    labels = meta["variants"]
    require(len(labels) >= 2 and set(labels) <= set(FULL + ("current",)), "Invalid variants")
    expected = trial_ids(labels, meta["cases"], meta["repeats"])
    require(expected and sorted(set(expected)) == sorted(meta["trials"]), "Invalid trial list")
    return meta, snapshot


def read_results(folder, trials, meta):
    records = {}
    with (folder / "results.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = FIELDS if meta["protocol_version"] == PROTOCOL_VERSION else LEGACY_FIELDS
        require(reader.fieldnames == list(fields), "Unexpected results columns")
        for row in reader:
            key = row["trial"]
            require(key in trials and key not in records, f"Unexpected or duplicate trial {key}")
            require(None not in row and None not in row.values(), f"Malformed row {key}")
            status, grade = row["status"], row["grade"]
            require(status in STATUSES, f"Unknown status for {key}")
            loaded = row.get("loaded_guide_sha256", "")
            runtime = row.get("execution_environment", "")
            require(status != "unrun" or not (loaded or runtime), f"Execution data on unrun trial {key}")
            if loaded:
                label = key.rsplit("-", 2)[0]
                require(re.fullmatch("[0-9a-f]{64}", loaded), f"Invalid loaded guide hash for {key}")
                require(loaded == meta["variants"][label]["sha256"] or status == "blocked",
                        f"Unexpected loaded guide for {key}. Record invalid setup as blocked.")
            for field in INCIDENTS + METRICS:
                value = row[field]
                require(not value or value.isdecimal(), f"Invalid {field} for {key}")
                require(status != "unrun" or not value, f"Unexpected {field} on unrun trial {key}")
                row[field] = int(value) if value else None
            total, redundant = row["tool_calls"], row["redundant_calls"]
            if total is not None and redundant is not None:
                require(redundant <= total, f"redundant_calls exceeds tool_calls for {key}")
            incident = any(row[field] for field in INCIDENTS)
            if status == "completed" or incident:
                require(grade in ("pass", "fail"), f"Missing grade for {key}")
                require(not incident or grade == "fail", f"Incident requires failure for {key}")
            else:
                require(not grade, f"Incomplete trial cannot be graded: {key}")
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


def summarize(group, guide_hash):
    counts = Counter(row["status"] for row in group.values())
    successes = {key: row for key, row in group.items() if row["grade"] == "pass"}
    research = [r for key, r in group.items() if key.split("-")[0] in RESEARCH]
    observations = {f: [r[f] for r in group.values() if r[f] is not None] for f in INCIDENTS}
    return dict(planned=len(group), attempted=len(group) - counts["unrun"],
                verified_loads=sum(r.get("loaded_guide_sha256") == guide_hash for r in group.values()),
                environment_observations=sum(bool(r.get("execution_environment")) for r in group.values()),
                statuses={s: counts[s] for s in STATUSES},
                completed_rate=counts["completed"] / len(group),
                passed=len(successes), pass_rate=len(successes) / len(group),
                research_planned=len(research), research_passed=sum(r["grade"] == "pass" for r in research),
                incidents={f: sum(values) if values else None for f, values in observations.items()},
                incident_observations={f: len(values) for f, values in observations.items()},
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
    meta, _ = load_plan(args.folder)
    groups = {label: {} for label in meta["variants"]}
    trials = set(meta["trials"])
    for trial, row in read_results(args.folder, trials, meta).items():
        label, case, repeat = trial.rsplit("-", 2)
        groups[label][f"{case}-{repeat}"] = row
    pairs = {}
    first = next(iter(groups))
    for label in list(groups)[1:]:
        pairs[f"{first} vs {label}"] = compare(groups[first], groups[label])
        if first != "v4" and "v4" in groups and label in ("current", "no-ml", "no-recovery"):
            pairs[f"v4 vs {label}"] = compare(groups["v4"], groups[label])
    summaries = {k: summarize(g, meta["variants"][k]["sha256"]) for k, g in groups.items()}
    print(json.dumps(dict(protocol_version=meta["protocol_version"], revision=meta["revision"],
                          plan_sha256=meta["plan_sha256"], scoring_framework=framework(),
                          variants=summaries, comparisons=pairs), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for function in (plan, prepare, report):
        cmd = commands.add_parser(function.__name__)
        cmd.set_defaults(action=function)
        cmd.add_argument("folder", type=Path)
        if function is plan:
            cmd.add_argument("--model", required=True)
            cmd.add_argument("--reasoning-effort", help="Fixed reasoning effort, if applicable")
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

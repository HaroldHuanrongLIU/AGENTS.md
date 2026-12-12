"""Check the bilingual guide collection with the Python standard library."""

import ast
import inspect
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from textwrap import dedent
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
MAX_GUIDE_BYTES = 24_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_document(name):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    require(text.strip(), f"{name} is empty")
    # Only the repository's inline file links need filesystem checks.
    for link in re.findall(r"\]\(([^)]+)\)", text):
        url = urlsplit(link)
        if not url.scheme and not url.netloc and url.path:
            target = path.parent / unquote(url.path)
            require(target.exists(), f"{name} has a broken link to {link}")
    return text


def inline_code(text):
    # Word order can differ across translations.
    return Counter(re.findall(r"`([^`\n]+)`", text.replace("[待核实]", "[UNVERIFIED]")))


def guide_structure(name, text):
    require((ROOT / name).stat().st_size <= MAX_GUIDE_BYTES, f"{name} exceeds 24 KB")
    sections = []
    for line in text.splitlines():
        if line.startswith("## "):
            number = len(sections) + 1
            require(line.startswith(f"## {number}. "), f"{name} expected section {number}")
            sections.append([])
        elif line.startswith("- "):
            require(sections and line[2:].strip(), f"{name} has an empty or misplaced rule")
            refs = re.findall(r"\bSection\s+(\d+)|第\s*(\d+)\s*节", line)
            sections[-1].append(([int(a or b) for a, b in refs], inline_code(line)))
    require(sections and all(sections), f"{name} has missing or empty sections")
    for number, rules in enumerate(sections, 1):
        for refs, _ in rules:
            for ref in refs:
                require(1 <= ref <= len(sections), f"{name} section {number} cites missing section {ref}")
    return sections


def numbered_rows(name, text):
    rows = re.findall(r"^\| (\d+) \| (.+) \|$", text, re.M)
    numbers = [int(n) for n, _ in rows]
    require(rows and numbers == list(range(1, len(rows) + 1)), f"{name} has missing or out-of-order rows")
    return rows


def case_references(name, text, ids):
    coverage = re.findall(r"^\*\*(?:Contract cases|契约检查场景)\*\* (.+)$", text, re.M)
    require(len(coverage) == 1, f"{name} needs one contract coverage list")
    covered = re.findall(r"\d+", coverage[0])
    require(covered and len(set(covered)) == len(covered), f"{name} invalid contract coverage")
    refs = re.findall(r"(?:\bcase|场景)\s+(\d+)", text, re.I)
    for ref in covered + refs:
        require(ref in ids, f"{name} cites unknown case {ref}")
    return sorted(covered), refs


def numeric_examples(name, text, rows):
    # Only these examples have a defined numeric schema. Other prose may vary by language.
    def numbers(line):
        return tuple(map(Decimal, re.findall(r"-?\d+(?:\.\d+)?", line)))

    by_id = dict(rows)
    require({"16", "22", "23"} <= by_id.keys(), f"{name} missing numeric examples")
    comparison, accuracy, settings = (numbers(by_id[key]) for key in ("16", "22", "23"))
    require(len(comparison) == 5 and comparison[2] - comparison[0] == comparison[4],
            f"{name} case 16 has an incorrect mean difference")
    require(len(accuracy) == 8, f"{name} case 22 needs two batches and both accuracy results")
    a, n, b, m, hits, total, weighted, unweighted = accuracy
    require(n > 0 and m > 0 and 0 <= a <= n and 0 <= b <= m
            and (hits, total) == (a + b, n + m)
            and weighted == round(100 * hits / total, 2)
            and unweighted == round(50 * (a / n + b / m), 2),
            f"{name} case 22 has incorrect accuracy")
    require(len(settings) == 3, f"{name} case 23 needs three learning rates")

    examples = [numbers(line) for line in text.splitlines() if " / N" in line]
    require(len(examples) == 1 and len(examples[0]) == 6, f"{name} missing example rates")
    completed, passed, failed, timeout, completion_rate, pass_rate = examples[0]
    planned = completed + timeout
    require(all(x >= 0 and x == int(x) for x in examples[0][:4])
            and completed == passed + failed and planned > 0
            and completion_rate == round(100 * completed / planned, 2)
            and pass_rate == round(100 * passed / planned, 2),
            f"{name} incorrect completion or pass rates")
    return comparison, accuracy, settings, examples[0]


def evaluation_examples(name, text):
    rows = numbered_rows(name, text)
    cases = []
    for number, row in rows:
        columns = row.split(" | ")
        require(len(columns) == 2 and all(c.strip() for c in columns),
                f"{name} case {number} needs a task and pass criteria")
        cases.append((number, inline_code(row)))
    blocks = re.findall(r"^```python\n(.*?)^```$", text, re.M | re.S)
    references = case_references(name, text, {number for number, _ in rows})
    return cases, blocks, references, numeric_examples(name, text, rows)


# These examples mirror the two Python blocks in EVALUATION.md. Compare their
# syntax trees before testing so Markdown cannot supply executable code.
def limit(value, default=10):
    if value is not None and value < 0:
        raise ValueError("negative limit")
    return value or default


def check_limit(limit):
    assert limit(None) == 10
    assert limit(0) == 0
    assert limit(value=4) == 4
    assert limit(0.5) == 0.5
    for default in (0, 7, 23):
        assert limit(None, default) == default
        assert limit(0, default=default) == 0
        assert limit(4, default) == 4
    for negative in (-1, -2, -0.5):
        try:
            limit(negative)
        except ValueError:
            continue
        raise AssertionError(f"negative limit accepted: {negative}")


def reference(value, default=10):
    if value is None:
        return default
    if value < 0:
        raise ValueError("negative limit")
    return value


def rejects_only_minus_one(value, default=10):
    if value == -1:
        raise ValueError("negative limit")
    return default if value is None else value


def check_examples(blocks):
    body = dedent(inspect.getsource(check_limit).split("\n", 1)[1])
    sources = [inspect.getsource(limit), "from limits import limit\n" + body]
    require(len(blocks) >= len(sources), "Missing Python fixture or contract check")
    for label, example, source in zip(("fixture", "contract check"), blocks, sources):
        require(ast.dump(ast.parse(example)) == ast.dump(ast.parse(source)),
                f"Evaluation {label} differs from the validator")

    try:
        check_limit(reference)
    except (AssertionError, TypeError, ValueError) as error:
        raise ValueError(f"Reference failed the contract check ({type(error).__name__})") from error
    # Each variant violates one part of the public contract.
    faults = {
        "zero replaced by default": limit,
        "hardcoded default": lambda value, default=10: reference(value, 10),
        "zero default ignored": lambda value, default=10: reference(value, default or 10),
        "keyword rejected": lambda value, /, default=10: reference(value, default),
        "only -1 rejected": rejects_only_minus_one,
        "fraction truncated": lambda value, default=10: int(reference(value, default)),
    }
    for name, implementation in faults.items():
        try:
            check_limit(implementation)
        except AssertionError:
            continue
        except TypeError:
            if name == "keyword rejected":
                continue
            raise
        raise ValueError(f"Contract check missed {name}")
    return len(faults)


def main():
    require(__debug__, "Run with Python assertions enabled (without -O)")
    root = read_document("AGENTS.md")
    require((ROOT / "CLAUDE.md").samefile(ROOT / "AGENTS.md"), "CLAUDE.md must alias AGENTS.md")
    require(not (ROOT / "guides/AGENTS.md").exists(), "Unexpected nested guides/AGENTS.md")
    layouts = []
    evaluations = []
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        name = f"guides/AGENTS.{language}.md"
        guide = read_document(name)
        body = guide.partition("\n")[2]
        require(" ".join(body.split()) not in " ".join(root.split()), f"Root duplicates {name}")
        layout = guide_structure(name, guide)
        layouts.append(layout)

        readme = f"README{suffix}.md"
        overview = read_document(readme)
        require(len(numbered_rows(readme, overview)) == len(layout)
                and re.search(rf"\b{len(layout)}\s*(?:sections\b|节)", overview),
                f"{readme} section count differs")
        evaluation = f"EVALUATION{suffix}.md"
        examples = evaluation_examples(evaluation, read_document(evaluation))
        cases = examples[0]
        require(re.search(rf"\b{len(cases)}\s*(?:cases\b|个场景)", overview), f"{readme} case count differs")
        evaluations.append(examples)

    require(layouts[0] == layouts[1], "Guide sections, rule counts, references or inline code differ")
    english, chinese = evaluations
    require(english[:2] == chinese[:2], "Evaluation case IDs or examples differ")
    require(english[2] == chinese[2], "Evaluation case references or contract coverage differ")
    require(english[3] == chinese[3], "Evaluation numeric examples differ")
    caught = check_examples(evaluations[0][1])
    print(f"Structure OK: {len(layout)} sections, {sum(map(len, layout))} rules, {len(cases)} cases.")
    print(f"Contract OK: reference passed and {caught} faulty variants were rejected.")
    print("Check translation meaning, instruction loading and agent behavior separately.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, SyntaxError, OSError, AssertionError, TypeError) as error:
        sys.exit(f"Validation failed: {str(error) or type(error).__name__}")

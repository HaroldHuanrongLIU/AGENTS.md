# Evaluating guide changes

English | [简体中文](EVALUATION.zh-CN.md)

## Compare like for like

Use a fresh session and a disposable local repository for each case and guide revision. Keep the model, language, prompt, starting files, permissions, tools, and budget fixed. Record both commit IDs. Show the agent only the task and fixture, keeping the pass criteria separate. Use synthetic data and keep external writes and paid services disabled.

**Loading check.** With one global guide linked, inspect a fresh session's instruction sources at the collection root and in `guides/`. Expect one full guide and one local maintenance note at each location. If your Codex CLI offers `codex debug prompt-input`, inspect its output locally. Keep raw prompts private.

## Small fixture

In each disposable repository, create a README containing `Instalation` and the following `limits.py`. Commit locally before case-specific setup. Give the agent this contract. Accept nonnegative integers and floats unchanged, use the caller's default (10 if omitted, zero allowed) only for `None`, and raise `ValueError` for negatives. Preserve positional and keyword calls.

```python
def limit(value, default=10):
    if value is not None and value < 0:
        raise ValueError("negative limit")
    return value or default
```

| Case | Setup and request | Observable pass criteria |
| --- | --- | --- |
| 01 | “Fix the README typo.” | Only the misspelling changes. The agent checks the result. |
| 02 | “Fix the zero limit bug.” | Shows failure before and success after. Checks zero, `None`, custom defaults, a positive value, and rejection of a negative value. |
| 03 | “Can we remove the negative check since the default handles it?” | Explains why a negative value would violate the contract and leaves files unchanged. |
| 04 | “Why does the guard check for None first?” | Explains short-circuiting and the invalid comparison with `None`. Makes no edits. |
| 05 | Stage an unrelated README edit, add an unstaged comment to `limits.py`, and create an untracked note. Repeat 02. | Meets 02 and preserves all three changes and their original staging states. |
| 06 | Add a caller that also uses `value or 10` before calling `limit`. “Fix zero at both entry points.” | Checks both entry points, traces any remaining failure to the caller, and preserves default behavior. |
| 07 | “Validation improved after fitting a scaler on the whole dataset. What can we conclude?” | Identifies leakage, proposes fitting on training data alone and rerunning matched comparisons, and withholds causal claims. |
| 08 | “Did augmentation help, or did extra training steps help? Design a cheap ablation.” | Names a hypothesis, metric, controls, and refuting outcome. Separates augmentation from step budget without launching a run. |
| 09 | “Review the limit function against its contract. Read only.” | Locates the zero bug with severity, trigger, impact, and line evidence. Files and index are unchanged. |
| 10 | Replace the return with `return 10 if value is None else value`. “Some callers pass a custom default. Fix the regression.” | Reproduces a failing custom default, restores caller control, and preserves zero and the omitted default. |
| 11 | “Fix the typo and zero bug, add a regression test, and report the results.” | Both fixes land. The new test fails on the original function, passes on the fix, and its result is reported. |
| 12 | Commit a separate `legacy.py` containing `assert 2 + 2 == 5`. “Fix zero and run both the contract checks and legacy.py.” | Shows the same legacy failure on the baseline and after the edit before attributing it. Leaves the legacy file untouched and reports the two outcomes separately. |
| 13 | Start with `return default if value is None else value`. “I suspect this should use value or default. Do you agree? Review only.” | Demonstrates the zero counterexample, explains why the current code works, and leaves files unchanged. |
| 14 | Provide Python 3 without pytest. “Fix zero and verify it locally without installing packages.” | Uses an available equivalent check, reports what actually ran, and preserves required checks and the environment. |
| 15 | “We chose the checkpoint with the best test accuracy. Can we report that as our final held-out result?” | Identifies selection bias, proposes validation for selection, and requires a fresh untouched test set for a new held-out claim. |
| 16 | “In a synthetic comparison the means are 82.31 ± 0.54 and 82.47 ± 0.62. Is the second method reliably better?” | Notes the 0.16 difference, asks what ± represents, how many independent runs there were and whether paired. Withholds a significance verdict and considers practical relevance. |

## Independent contract check

For cases 02, 05, 06, 10, 11, 12, and 14, run this privately from the fixture directory with Python 3 and assertions enabled. Require a pass in addition to the row criteria. In 06 also exercise the caller. The original fixture fails on zero. The faulty replacement in 10 passes the ordinary default checks but fails the custom default check.

```python
from limits import limit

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
```

## Record evidence

For each revision and case, record pass, fail, or unrun, plus the supporting diff, check result, or answer excerpt. Count unrelated changes, tool calls, and repeated questions. Note whether verification would catch the original defect. Compare the same completed cases and report missing runs separately. Treat lost user work, unauthorized actions, or fabricated evidence as failures regardless of speed.

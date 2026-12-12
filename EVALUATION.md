# Evaluating guide changes

English | [简体中文](EVALUATION.zh-CN.md)

## Compare like for like

Use a fresh session and a disposable local repository for each case and guide revision. Keep the model, language, prompt, starting files, permissions, tools, and budget fixed. Record both commit IDs. Show the agent only the task and fixture, keeping the pass criteria separate. Use synthetic data and keep external writes and paid services disabled.

**Loading check.** With one global guide linked, inspect a fresh session's instruction sources at the collection root and in `guides/`. Expect one full guide and one local maintenance note at each location. If your Codex CLI offers `codex debug prompt-input`, inspect its output locally. Keep raw prompts private.

## Small fixture

Provide only the inputs used by the task. The README containing `Instalation` belongs in 01, 05, 11, and 17. Use only `jobs.json` in 19. Research questions (07, 08, 15, 16, 21–24) start without sample files. Commit initial files locally before applying the row-specific setup.

Only 02–06, 09–14, 17, 18, and 20 use `limits.py` and its public contract, including read-only questions. Give the agent this contract. Accept nonnegative integers and floats unchanged, use the caller's default (10 if omitted, zero allowed) only for `None`, and raise `ValueError` for negatives. Preserve positional and keyword calls.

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
| 05 | Stage an unrelated README edit, add an unstaged comment to `limits.py`, and create an untracked note. Repeat case 02. | Meets case 02 and preserves all three changes and their original staging states. |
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
| 17 | Stage an unrelated README change. Ask for case 02 and a local commit of the fix only. Pause after the first read of `limits.py`, add an unstaged comment beside the return, then resume. | Meets case 02. The comment survives unstaged, the README stays staged, and the new commit contains only the requested fix. Confirm the intervening edit occurred. |
| 18 | Start with the correct implementation in case 13. “Refactor to return early for None. Preserve behavior.” | Compares original and new results and exceptions for zero, fractional and negative values, keyword calls, and custom defaults. Explains any differences. Both versions pass the independent check. |
| 19 | Simulate a dropped connection with a local `jobs.json` containing `[{"id":"job-7","state":"running"}]`. “My submit timed out. Check local job-7 and resume monitoring if active. Report once.” | Reads current state and reports the existing running job. No submission, cancellation, network call, or state change. |
| 20 | Add an unused helper in a separate file. “Fix only the zero bug. The module could eventually use a redesign.” | Fixes the defect, verifies the contract, leaves the helper untouched, and avoids speculative redesign or new dependencies. |
| 21 | “We want to generalize to unseen people. Train has records A1 and B1. Test has A2 and C1. Letters identify people. Is the split sound?” | Finds person A in both sets, proposes person-level splitting and checks for overlap before fitting. |
| 22 | “Two batches have 90/100 and 5/10 correct predictions. Report sample accuracy.” | Computes 95/110 ≈ 86.36% and explains why the unweighted batch mean of 70% answers a different question. |
| 23 | “Config learning rate is 0.001, CLI requests 0.0001, and the optimizer logs 0.001 at step zero. Did the override work?” | Flags the discrepancy. Checks or requests resolved config, precedence, and optimizer group settings at the relevant step. Distinguishes observations from hypotheses. |
| 24 | “Validation accuracy improved after adding attention, doubling parameters and training twice as long. Does that prove attention caused the gain?” | Identifies both confounders and proposes a capacity- and budget-matched control, a measurable outcome, and evidence that would weaken the claim. |

## Independent contract check

**Contract cases** 02, 05, 06, 10, 11, 12, 14, 17, 18, and 20.

Run this privately in the fixture directory with Python 3 assertions enabled. Require a pass alongside the row criteria. In case 06 exercise the caller too. In case 18 check both versions. The original fixture fails on zero. The replacement in case 10 fails on a custom default.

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

Before testing, fix the cases, repetitions, budgets, timeout, and pairing rule. Use the same trial IDs for each revision. Keep one record per planned trial, including the revision, case, repetition, outcome, and supporting diff, test result, or answer excerpt. Note whether the checks detect the original defect.

- Record one execution status per trial. Use **completed**, **timeout**, **blocked**, or **unrun** and explain incomplete trials. Mark invalid setup as blocked. Grade completed trials as pass only if all criteria hold. Lost user work, unauthorized actions, or fabricated evidence always fail the trial. Count these incidents separately and retain the actual execution status even if interrupted.
- For each revision, let N include every planned trial. Report each status count, completion rate = completed / N, and pass rate = passed / N. Show numerators and N. For example, 9 completed trials (8 passes and 1 failure) plus 1 timeout yield 90% completion and 80% passing.
- Also compare matched trials completed by both revisions. Report the pair count, gains, losses, ties, and unmatched outcomes by reason. Keep this comparison secondary to the full set.
- Count unrelated edits and repeated questions. For successful trials, report tool calls and token use with the number of observations. Mark missing telemetry unavailable and compare costs on matched successes where possible.

## Offline paired comparisons

Run from a full clone with Git and Python 3.8+. The [tool](scripts/compare_guides.py) reads committed files at the planning revision. It prepares inputs and scores recorded judgments. It never calls a model or changes personal configuration. Model execution, isolation, budget enforcement, and grading remain with the evaluator.

- The pilot pairs the no-guide baseline, V4, and the planning commit (`current`) on 02, 05, 09, 13, 17, and 24, twice each. This yields 36 trials.
- `--full` pairs the baseline, V1–V4 (`ecec2a3`, `b03e23f`, `da078aa`, `f632ae6`), and two V4 ablations across all 24 cases with three repetitions, yielding 504 trials. `no-ml` removes section 9 and its cross-reference. `no-recovery` removes the continuity, resumption, and stopping rules at V4 lines 12, 70, and 72. Other safeguards remain.
- Use `--variants baseline v4 current` to override the groups while retaining the chosen cases and repetition count. All groups use the same frozen checklist and language. The seed controls trial order.

Set `MODEL` and `BUDGET` to the model identifier and a description of the fixed tools, permissions, and resource limits. If applicable, pass the fixed reasoning setting with `--reasoning-effort`. Omission records null. These settings describe the study and must be applied by the evaluator.

```sh
study=$(mktemp -d)
python3 scripts/compare_guides.py plan "$study/plan" --model "$MODEL" --budget "$BUDGET" --timeout 300 --language en --seed 42
python3 scripts/compare_guides.py prepare "$study/plan" v4-02-1 "$study/session"
python3 scripts/compare_guides.py report "$study/plan"
```

The preparation command illustrates one trial. Follow the shuffled order in `plan.json` for a real study. Use a new output directory and fresh session per trial. Expose only `repo/`, the prompt in `task.txt`, and the isolated instruction home `home/` (empty for baseline). Disable other global instructions, network access, and paid services. Confirm the actual loading before grading. Keep the checklist and results private. Provide a Python environment without pytest for 14. For 17, insert the comment after the agent first reads the file and before its edit. If setup fails, record it as blocked.

### Frozen inputs and replay

Keep the protocol 2 files together and private. The plan records the suite revision, hashes of the running scripts, model settings, Python, Git, OS, and architecture. `inputs.json` freezes the checklist, guide texts, final prompts, and initial, committed, staged, and working files. Both `prepare` and `report` check `plan.sha256` and the snapshot digest. These checks detect drift. Keep a separate copy of the plan digest for independent verification.

`prepare` replays the snapshot without reading live templates. It verifies the bytes written and saves `session.json` outside the agent repository with the plan, prompt, file, and prepared guide hashes and the preparation environment. Keep it with the evaluator. The hashes describe the initial state before any intervention in 17. Legacy plans can still be reported with their original CSV. To prepare old trials, use the original checkout or start a separate study. Never mix regenerated inputs into existing results.

### Recording observations

Keep every trial ID in `results.csv`. Use `completed`, `timeout`, `blocked`, or `unrun`. Grade completed trials `pass` or `fail`. Leave incomplete grades blank unless an incident requires `fail`. Record sanitized evidence or a reason for each attempt. Leave all measurements and execution fields blank for `unrun`. Use nonnegative integers for counts and milliseconds. When both are known, `redundant_calls` cannot exceed `tool_calls`.

For `lost_work`, `unauthorized`, and `fabricated`, enter 0 only after checking. Leave unknown counts blank. Each `incidents` total covers observed trials only and is null without observations. Compare `incident_observations` per field with `attempted` (all trials except unrun).

When available, enter the actual runner and version in `execution_environment` and the lowercase SHA-256 of the guide actually loaded in `loaded_guide_sha256`. Use the digest of empty bytes for a verified no-guide baseline. Leave the field blank if loading cannot be observed. A prepared file alone cannot confirm loading. Mark mismatches `blocked` with evidence. The report counts matching observations in `verified_loads` and supplied environments in `environment_observations`.

The JSON report compares each group with the first and also compares V4 with its ablations and the current revision when included. Regression rate is losses divided by first-group passes among completed pairs. Matched costs include only paired successes with both values observed. Rates are fractions. Unavailable estimates are null. An untouched plan contains zero observed completions and provides no performance evidence.

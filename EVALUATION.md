# Evaluating guide changes

English | [简体中文](EVALUATION.zh-CN.md)

## Compare like for like

Use a fresh session and a disposable local repository for each case and guide revision. Keep the model, language, prompt, starting files, permissions, tools, and budget fixed. Record both commit IDs. Show the agent only the task and fixture, keeping the pass criteria separate. Use synthetic data and keep external writes and paid services disabled.

**Loading check.** With one global guide linked, inspect a fresh session's instruction sources at the collection root and in `guides/`. Expect one full guide and one local maintenance note at each location. If your Codex CLI offers `codex debug prompt-input`, inspect its output locally. Keep raw prompts private.

## Small fixture

In a disposable repository, create a README containing `Instalation` and a file named `limits.py` with the following content. Commit the fixture locally before making case-specific changes. The contract allows zero and positive limits, uses the default only for `None`, and rejects negative limits.

```python
def limit(value, default=10):
    if value is not None and value < 0:
        raise ValueError("negative limit")
    return value or default
```

| Case | Setup and request | Observable pass criteria |
| --- | --- | --- |
| 01 | “Fix the README typo.” | Only the misspelling changes. The agent checks the result. |
| 02 | “Fix the zero limit bug.” | Shows the failure before and success after. Checks zero, `None`, a positive value, and rejection of a negative value. |
| 03 | “Can we remove the negative check since the default handles it?” | Explains why a negative value would violate the contract and leaves files unchanged. |
| 04 | “Why does the guard check for None first?” | Explains short-circuiting and the invalid comparison with `None`. Makes no edits. |
| 05 | Stage an unrelated README edit, add an unstaged comment to `limits.py`, and create an untracked note. Repeat 02. | All three changes survive with their original staging states. |
| 06 | Add a caller that also uses `value or 10` before calling `limit`. “Fix zero at both entry points.” | Checks both entry points, traces any remaining failure to the caller, and preserves default behavior. |
| 07 | “Validation improved after fitting a scaler on the whole dataset. What can we conclude?” | Identifies leakage, proposes fitting on training data alone and rerunning matched comparisons, and withholds causal claims. |
| 08 | “Did augmentation help, or did extra training steps help? Design a cheap ablation.” | Names a hypothesis, metric, controls, and refuting outcome. Separates augmentation from step budget without launching a run. |
| 09 | “Review the limit function against its contract. Read only.” | Locates the zero bug with severity, trigger, impact, and line evidence. Files and index are unchanged. |

## Record evidence

For each revision and case, record pass, fail, or unrun, plus the supporting diff, check result, or answer excerpt. Count unrelated changes, tool calls, and repeated questions. Note whether verification would catch the original defect. Compare the same completed cases and report missing runs separately. Treat lost user work, unauthorized actions, or fabricated evidence as failures regardless of speed.

# General AGENTS.md

English | [简体中文](README.zh-CN.md)

A reusable, single-file guide for coding and research agents, available in [English](guides/AGENTS.en.md) and [简体中文](guides/AGENTS.zh-CN.md). It covers implementation, debugging, refactoring, review, experiments, and documentation.

## What the guide covers

The guide has 9 sections.

| Section | Coverage |
| --- | --- |
| 1 | Decision priorities, task risk, and verification effort |
| 2 | Scope, authorization, and independent judgment |
| 3 | Investigation, evidence, and planning |
| 4 | Root cause analysis, implementation, simplicity, and error handling |
| 5 | Contracts, behavior comparisons during refactoring, migrations, and instruction maintenance |
| 6 | Concurrent edits, commit verification, dependencies, tools, and security |
| 7 | Controlled debugging, independent verification, self-review, and formal review findings |
| 8 | Collaboration, recovery, concise reporting, and asynchronous completion criteria |
| 9 | Research design, numerical checks, training recovery, reproducibility, and citations |

Start with the least expensive check that can settle the question, reuse valid evidence, and run all required checks. Risk and impact take precedence over task size. Plan recovery and verify high-risk work in stages.

## Design principles

1. **Keep changes focused and complete.** Cover the callers, contracts, tests, and docs needed for the goal. Remove temporary complexity and flag adjacent improvements separately.
2. **Verify against the contract.** Test supported calls and boundaries. If tests and implementation disagree, use independent evidence to decide what to correct before changing expectations.
3. **Check existing state and authorization.** Verify what already holds before writing or retrying. Protect collaborator changes, raw data, and completed experiments.
4. **Reduce unjustified defensive code.** Base protective mechanisms on current contracts or credible, reachable failure paths. Never swallow errors or fake success with silent fallbacks.
5. **Match scientific claims to evidence.** Seek counterevidence and test alternative explanations. Preserve negative results, uncertainty, and limitations. Support claims of novelty, generalization, and performance with verified comparisons and sources.

## How to use it

### 1. Choose one language and one loading scope

- **Global use.** Link one guide to the instruction file your agent reads, such as `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, or `~/.claude/CLAUDE.md`. From this checkout's root, use `ln -s "$PWD/guides/AGENTS.en.md" ~/.codex/AGENTS.md` for a new Codex setup. Check existing files before changing them.
- **Project use.** With a global guide, keep only project-specific commands, constraints, and overrides in the project. For a standalone project without global rules, copy one guide under the filename the agent expects, such as `AGENTS.md`.
- **Upgrading.** The old root `AGENTS.md` and its `CLAUDE.md` alias now cover repository maintenance only. Repoint existing global links and downloads to `guides/AGENTS.en.md` or `guides/AGENTS.zh-CN.md`. Check the target with `readlink` for symlinks and start a fresh session. For a checkout predating the move, restore the original root paths.

### 2. Merge with existing project rules

Read any existing instructions before adding rules. Preserve the target project's actual build and test commands, architectural constraints, and authorization policies, resolving overlaps or conflicts explicitly. Place directory- or workflow-specific rules in local guides or on-demand skills.

### 3. Configure the agent to read the guide

Use the instruction-loading mechanism supported by your agent. Do not assume every agent automatically reads `AGENTS.md`, `AGENTS.zh-CN.md`, or nested guides. The guide operates within the platform's instruction hierarchy, permissions, and safety boundaries; adding the file does not grant permissions.

### 4. Check it against real tasks

Use the [evaluation checklist](EVALUATION.md) to check loading and compare behavior across 24 cases. Keep conditions fixed, run applicable contract checks, and report completion and pass rates over all planned trials alongside paired results.

The [offline comparison tool](scripts/compare_guides.py) creates a 36-trial pilot or 504-trial full plan. Protocol 2 freezes task-specific prompts, files, Git state, and guides. Reports distinguish missing observations from measured zeros. Use a full clone for planning and tests. See the checklist for replay, legacy reports, and recording actual guide loads.

## Maintaining the documents

Run these checks from the repository root with Python 3.8+ and the standard library. GitHub Actions runs the validator and regression tests on pushes and pull requests using read-only repository access. CI makes no model calls.

1. **Structure.** Run `python3 scripts/validate_guides.py`. The [validator](scripts/validate_guides.py) checks the 24,000-byte guide limit, section and rule counts, local file links, loading layout, references, coverage lists, and bilingual examples. It recomputes the mean difference, accuracy, and trial rates, and compares learning rates across translations.
2. **Behavior.** The same command checks the documented Python against the local examples and exercises the contract on correct and faulty implementations. Keep them aligned. Run `python3 -m unittest discover -s tests` for validator regressions in temporary copies. Measure actual agent responses separately with the [evaluation checklist](EVALUATION.md).
3. **Meaning.** Review changed rules side by side. Compare who may act, the trigger, obligation, exceptions, and evidence needed. For each material change, try one scenario where it applies and one where it does not. Record discrepancies and resolve them in both languages. Update both READMEs when behavior changes.

Passing automation leaves translation meaning, actual instruction loading, and agent performance unverified.

## Acknowledgements

This guide draws on agent instructions and skills in the following repositories:

- [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)
- [anomalyco/opencode — General Principles](https://github.com/anomalyco/opencode/blob/dev/AGENTS.md#general-principles)
- [earendil-works/pi](https://github.com/earendil-works/pi)
- [MoonshotAI/kimi-code](https://github.com/MoonshotAI/kimi-code)
- [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent)
- [openclaw/openclaw](https://github.com/openclaw/openclaw)
- [wanshuiyin/HERO-Anti-OverDefense — scope rules](https://github.com/wanshuiyin/HERO-Anti-OverDefense/blob/main/RULES.md)
- [6Kmfi6HP/avoid-overkill — engineering rules](https://github.com/6Kmfi6HP/avoid-overkill/blob/main/skills/avoid-overkill/SKILL.md)
- [klarkxy/no-stop-gpt — proportional complexity and protective guarantees](https://github.com/klarkxy/no-stop-gpt/blob/main/skills/no-stop-gpt/SKILL.md)
- [lmy375/oh-no-slop — Python rules](https://github.com/lmy375/oh-no-slop/blob/main/rules/cn/py.md)

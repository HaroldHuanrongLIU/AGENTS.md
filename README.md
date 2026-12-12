# General AGENTS.md

English | [简体中文](README.zh-CN.md)

A reusable, single-file guide for coding and research agents, available in [English](guides/AGENTS.en.md) and [简体中文](guides/AGENTS.zh-CN.md). It covers implementation, debugging, refactoring, review, experiments, and documentation.

## What the guide covers

The guide has nine sections.

| Section | Coverage |
| --- | --- |
| 1 | Decision priorities, task risk, and verification effort |
| 2 | Scope, authorization, and independent judgment |
| 3 | Investigation, evidence, and planning |
| 4 | Root cause analysis, implementation, simplicity, and error handling |
| 5 | Contracts, behavior comparisons during refactoring, migrations, and instruction maintenance |
| 6 | Concurrent edits, commit verification, dependencies, tools, and security |
| 7 | Isolated checks, debugging, failure attribution, self-review, and formal review findings |
| 8 | Collaboration, recovery after context compaction or interruption, communication, and completion |
| 9 | Research design, split integrity, metrics, runtime settings, reproducibility, and citations |

Start with the least expensive check that can settle the question, reuse valid evidence, and run all required checks. Risk and impact take precedence over task size. Plan recovery and verify high-risk work in stages.

## Design principles

1. **Keep changes focused and complete.** Cover the callers, contracts, tests, and docs needed for the goal. Remove temporary complexity and flag adjacent improvements separately.
2. **Verify each outcome.** Derive cases from contracts, including boundary inputs and supported calling conventions. Check whether a plausible wrong implementation would pass. Verify every deliverable and complete remaining work within scope.
3. **Respect authorization and protect existing assets.** Verify prior effects before retrying. Preserve collaborator changes and keep raw data and finished experiment outputs read-only.
4. **Reduce unjustified defensive code.** Base protective mechanisms on current contracts or credible, reachable failure paths. Never swallow errors or fake success with silent fallbacks.
5. **Test scientific claims.** Seek counterevidence and compare alternative explanations. Use validation for model selection and held-out tests for final evaluation. Identify independent units and report uncertainty. Trace claims to sources and metrics to runs.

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

## Maintaining the documents

From the repository root, run `python3 scripts/validate_guides.py` with Python 3.8+ and the standard library. The [validator](scripts/validate_guides.py) checks the 24,000-byte limit per guide, bilingual structure, section references, local file links, duplicate loading risks in this repository, and evaluation examples. It compares documented Python with the local fixture and check, then tests a reference implementation and faulty variants. Keep these examples aligned when changing the contract.

Review both translations for matching intent, strength, conditions, and exceptions. Update both READMEs with behavior changes. Actual instruction loading and agent responses require separate checks using the evaluation checklist.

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

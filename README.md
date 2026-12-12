# General AGENTS.md

English | [简体中文](README.zh-CN.md)

A reusable, single-file guide for coding and research agents, available in [English](guides/AGENTS.en.md) and [简体中文](guides/AGENTS.zh-CN.md). It covers implementation, debugging, refactoring, review, experiments, and documentation.

## What the guide covers

The guide has nine sections.

| Section | Coverage |
| --- | --- |
| 1 | Effort and checks by task risk |
| 2 | Scope, authorization, and independent judgment |
| 3 | Investigation, evidence, and planning |
| 4 | Root cause analysis, implementation, simplicity, and error handling |
| 5 | Contracts, behavior comparisons during refactoring, migrations, and instruction maintenance |
| 6 | Workspace protection, Git, dependencies, tools, and security |
| 7 | Verification, failure attribution, debugging, and evidence for actionable review findings |
| 8 | Collaboration, recovery after context compaction or interruption, communication, and completion |
| 9 | Research design, ML checks, reproducibility, and citation verification |

Risk and impact determine the checks, even for a one-line change. Low-risk local edits get focused checks. Map contracts across components. For high-risk work, check authorization, plan recovery, and verify in stages.

## Design principles

1. **Keep changes focused and complete.** Cover affected callers, contracts, tests, and docs. Remove temporary complexity and evaluate the cost of the whole design, including its dependencies and state transitions.
2. **Verify each outcome.** Derive cases from contracts, including boundary inputs and supported calling conventions. Check whether a plausible wrong implementation would pass. Verify every deliverable and complete remaining work within scope.
3. **Respect authorization and protect existing assets.** Keep actions within approved scope, preserve collaborator changes, and treat raw datasets and finished experiment outputs as read-only.
4. **Reduce unjustified defensive code.** Base protective mechanisms on current contracts or credible, reachable failure paths. Never swallow errors or fake success with silent fallbacks.
5. **Test scientific claims.** Start with a low-cost falsification test. Use validation for model selection, reserve held-out tests for final evaluation, and report uncertainty and confounders. Trace claims and metrics to supporting sources and real runs.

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

Use the [evaluation checklist](EVALUATION.md) to compare loading and behavior across 16 cases. Keep starting conditions fixed, run the independent contract check for applicable cases, and record evidence.

## Maintaining the documents

When changing the general guide, update both language versions with 1-to-1 section and bullet parity across scope, strength, conditions, exceptions, and cross-references, and keep file sizes well below 24 KB. Treat instruction changes as behavior changes and keep the READMEs aligned.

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

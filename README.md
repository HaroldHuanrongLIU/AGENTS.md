# General AGENTS.md

English | [简体中文](README.zh-CN.md)

A reusable, single-file guide for coding and research agents, available in [English](guides/AGENTS.en.md) and [简体中文](guides/AGENTS.zh-CN.md). It covers implementation, debugging, refactoring, review, experiments, and documentation.

## What the guide covers

The guide contains 13 sections:

| Sections | Coverage |
| --- | --- |
| 1–2 | Scope, authorization, independent judgment, investigation, and planning |
| 3–4 | Design, implementation, proportionate defensive programming, change scope, contracts, and migrations |
| 5–7 | Workspace protection, version control, dependencies, tools, security, and privacy |
| 8–9 | Verification, failure diagnosis, self-review, and code review |
| 10–11 | Parallel collaboration, recovery, communication, and completion |
| 12 | Maintaining project instructions and preventing duplicate rule injection |
| 13 | Research & ML guardrails (prototyping vs. core code, silent tensor/leakage bugs, smoke tests, read-only provenance, and zero-fabrication metrics/citations) |

Local, reversible edits get focused checks. Changes spanning components require a brief assessment of affected contracts and verification steps. High-risk work calls for explicit authorization checks, staged verification, and a recovery plan.

## Design principles

1. **Keep changes focused and complete.** Preserve surrounding structure, cover affected callers, contracts, tests, and documentation, and remove temporary complexity introduced during exploration.
2. **Support completion with meaningful verification.** Checks must demonstrate that intended behavior works—and in ML workflows, run end-to-end smoke tests before costly runs and verify against silent tensor, numerical, or leakage bugs.
3. **Respect authorization and protect existing assets.** Keep actions within approved scope, preserve collaborator changes, and treat raw datasets and finished experiment outputs as read-only.
4. **Reduce unjustified defensive code.** Base protective mechanisms on current contracts or credible, reachable failure paths; never swallow errors or fake success with silent fallbacks.
5. **Keep implementation direct and scientifically honest.** Reuse suitable APIs, preserve exact types and semantics, isolate reproducible baselines via configs, and never fabricate metrics or citations.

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

Verify with a small engineering or experimental task first—checking goal comprehension, edit scope, and verification rigor—then refine local overrides based on observed failure modes.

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

# 通用 AGENTS.md

[English](README.md) | 简体中文

面向编程与科研助手的单文件指南，提供[英文版](guides/AGENTS.en.md)和[简体中文版](guides/AGENTS.zh-CN.md)，覆盖实现、调试、重构、审查、实验和文档工作。

## 指南覆盖什么

指南分为 9 节。

| 章节 | 内容 |
| --- | --- |
| 1 | 决策优先级、任务风险与验证投入 |
| 2 | 范围、授权与独立判断 |
| 3 | 调查、证据与规划 |
| 4 | 根因定位、实现、简化与错误处理 |
| 5 | 契约、重构前后行为对比、迁移与指令维护 |
| 6 | 并发修改保护、提交核验、依赖、工具和安全 |
| 7 | 受控调试、独立验证、自查与正式审查发现 |
| 8 | 协作、任务恢复、简明汇报和异步任务完成标准 |
| 9 | 科研设计、数值检查、训练恢复、可复现性与引用核验 |

先做能解决疑点的最低成本检查，复用有效证据并执行所有必需检查。风险和影响优先于任务规模。高风险任务需制定恢复方案并分阶段验证。

## 设计原则

1. **改动聚焦且完整。** 覆盖目标所需的调用方、契约、测试和文档。清理临时引入的复杂设计，单独列出可选改进。
2. **按契约验证。** 检查受支持的调用方式和边界。测试与实现冲突时，先用独立证据判断应修正哪一方，再决定是否调整预期。
3. **核实已有状态和授权。** 写入或重试前检查目标是否已达成。保护协作者改动、原始数据和已完成的实验。
4. **减少无依据的防御代码。** 防护机制须基于当前契约或可信可达的失败路径，严禁吞异常或静默回退返回伪成功。
5. **科研论断与证据相称。** 主动寻找反证，检验其他解释。保留负面结果、不确定性与局限。用核实过的对比和来源支撑创新性、泛化和性能主张。

## 使用方法

### 1. 选择一种语言和一个加载层级

- **全局使用。** 将一种语言的指南链接到工具读取的指令文件，例如 `~/.codex/AGENTS.md`、`~/.gemini/GEMINI.md` 或 `~/.claude/CLAUDE.md`。首次配置 Codex 可在仓库根目录执行 `ln -s "$PWD/guides/AGENTS.zh-CN.md" ~/.codex/AGENTS.md`。修改前先核对已有文件。
- **项目使用。** 已全局加载时，项目内只写专属命令、约束和覆盖规则。独立分发且无全局规则时，选一份指南复制到项目中，按工具要求命名，例如 `AGENTS.md`。
- **旧版迁移。** 根目录的 `AGENTS.md` 和指向它的 `CLAUDE.md` 现仅用于维护本仓库。原有全局链接和下载地址请改指向 `guides/AGENTS.en.md` 或 `guides/AGENTS.zh-CN.md`。软链接可用 `readlink` 核对目标，再开启新会话。若回退到迁移前的版本，恢复原来的根目录路径。

### 2. 与已有项目规则合并

合并前先阅读目标项目既有指令，保留项目真实的构建与测试要求、架构约束和授权策略，显式消解重叠或冲突规则。目录或专项流程的细则应放在局部指南或按需触发的 Skill 中。

### 3. 配置 agent 读取指南

使用所选 agent 支持的指令加载机制，不要假定所有工具都会自动读取 `AGENTS.md`、`AGENTS.zh-CN.md` 或嵌套目录指南。指南在平台的指令优先级、权限与安全边界内生效；添加文件本身不会授予额外权限。

### 4. 用实际任务检查效果

使用[评估清单](EVALUATION.zh-CN.md)检查加载情况，按 24 个场景比较不同版本。固定初始条件，执行适用的契约检查。同时报告以全部计划试次为分母的完成率、通过率和配对比较结果。

## 文档维护

运行 `python3 -m unittest discover -s tests` 在临时副本中回归测试验证脚本，覆盖文档损坏和双语同步扩展等情况。

在仓库根目录运行 `python3 scripts/validate_guides.py`，需要 Python 3.8 或更高版本，仅使用标准库。[验证脚本](scripts/validate_guides.py)检查每份指南的 24,000 字节上限、双语结构、章节引用、本地文件链接、仓库内重复加载风险和评估样例。脚本先核对文档中的 Python 示例与本地样例及检查代码，再测试正确实现和多种错误实现。修改契约时需保持这些示例一致。

逐条审查中英文的意图、强度、条件和例外。行为变更同步更新两份 README。实际加载情况与代理回答需另按评估清单核验。

## 致谢（Acknowledgements）

本指南参考了以下仓库的 agent 指令与技能：

- [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills)
- [anomalyco/opencode — 通用原则](https://github.com/anomalyco/opencode/blob/dev/AGENTS.md#general-principles)
- [earendil-works/pi](https://github.com/earendil-works/pi)
- [MoonshotAI/kimi-code](https://github.com/MoonshotAI/kimi-code)
- [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent)
- [openclaw/openclaw](https://github.com/openclaw/openclaw)
- [wanshuiyin/HERO-Anti-OverDefense — 范围约束](https://github.com/wanshuiyin/HERO-Anti-OverDefense/blob/main/RULES.md)
- [6Kmfi6HP/avoid-overkill — 工程规则](https://github.com/6Kmfi6HP/avoid-overkill/blob/main/skills/avoid-overkill/SKILL.md)
- [klarkxy/no-stop-gpt — 适度复杂度与必要保障](https://github.com/klarkxy/no-stop-gpt/blob/main/skills/no-stop-gpt/SKILL.md)
- [lmy375/oh-no-slop — Python 规则](https://github.com/lmy375/oh-no-slop/blob/main/rules/cn/py.md)

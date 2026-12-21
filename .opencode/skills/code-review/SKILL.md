---
name: code-review
description: "对本地变更做结构化代码审查：未提交改动、单次提交、提交范围或指定文件/目录——按 A/B/C 优先级清单与风险判级筛出值得修复的问题，交互式选择修复项。适用于提交前自审、模块实现走查、外部产出核验；与 GN-004 治理独立审查分工——本 skill 为开发面自审，GN-004 为独立核验。Use when asked to review local changes, commits, diffs, or files; a structured review pass before submitting work for independent review."
---

<!-- Based on https://github.com/Tencent/tgfx/tree/main/.codebuddy/skills/cr -->
<!-- Adapted for the opencode / Eureka Agent workspace (f33): local-first single-agent flow; GitHub-PR and teams-based routes removed; opencode tool mapping applied -->

# code-review — 代码审查

对本地变更做结构化审查：确定范围 → 审查 → 过滤 → 只呈现确认问题 → 交互式选择修复。

与治理审查分工：本 skill 是**提交前开发面自审**；GN-004（治理独立审查）在其后独立核验——两者不互相替代，本审查结论也不构成治理裁决。

用户可见文本使用用户语言。所有交互一律用 `question` 工具（选项式）；≤4 项一次问；>4 项按优先级/类别分组（每组 ≤4 选项）在同一轮呈现。不要发明运行时没有的工具或语法。

## Route

预检（只记录，不改变路由）：

1. `git branch --show-current` — 记录是否在 main/master。
2. `git status --porcelain` — 记录是否有未提交改动。

按序匹配**第一条**适用规则：

| # | 条件 | 动作 |
|---|------|------|
| 1 | 用户请求为 `diag`（诊断本 skill 自身缺陷，不重审代码） | → `references/diagnosis.md` |
| 2 | 用户指定了提交 / 提交范围 / 文件 / 目录 | → `references/local-review.md`（按指定范围） |
| 3 | 存在未提交改动（且未指定目标） | → `references/local-review.md`（范围 = 未提交改动） |
| 4 | 其余（工作树干净、无指定目标） | → 先用 `question` 问范围（最近一次提交 / 指定提交范围 / 指定文件或目录）；选定后 → `references/local-review.md` |

> 优先级：用户指定的目标 > 工作树状态；状态类条件仅在用户未指定目标时生效。

每个 `→` = 读取该文件并把它作为后续唯一指令；不要凭记忆或习惯审查——每个目标文件定义了取 diff、过滤与修复的具体约束。

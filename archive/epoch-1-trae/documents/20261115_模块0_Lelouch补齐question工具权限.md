---
timestamp: "2026-11-15 17:20:00"
issue_id: "模块0-20261115-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/.opencode/agents/Lelouch.md"
  - "d:/eureka_agent/.opencode/agents/Lelouch-discuss.md"
  - "d:/eureka_agent/opencode/packages/opencode/src/agent/agent.ts"
  - "d:/eureka_agent/opencode/packages/opencode/src/permission/index.ts"
  - "d:/eureka_agent/opencode/packages/opencode/src/tool/registry.ts"
affected_modules: ["模块0"]
---

# Lelouch 缺失 question 工具：权限默认值导致的能力缺口修复

## 第一章：问题分析

### 问题现象

以 Lelouch（`.opencode/agents/Lelouch.md`，`mode: primary`）身份运行的会话，工具面板中**没有 `question` 工具**，导致 EC-7 L3 请示（`rules-0 §四-7`）在指挥档不可执行；其余工具（bash / read / edit / write / glob / grep / task / todowrite / skill / webfetch / websearch + 项目自定义工具）均在。Lelouch-discuss 同病。

### 影响范围

- Lelouch / Lelouch-discuss 两个 primary agent 的「人类信号出口」能力缺失；
- 不影响 subagent（general / eureka / GN-004 / Homura / Geass）——它们本就应 `question: deny`（`rules-7-a` K4：主线程是 `question` 唯一出口）。

### 根因分析

1. `packages/opencode/src/agent/agent.ts` L120–137：内建 `defaults` 权限集中写死 `question: "deny"`、`plan_enter: "deny"`。
2. 同文件 L142–156：内建 `build` agent 显式覆盖 `question: "allow"`、`plan_enter: "allow"`。
3. 同文件 L275–281：**自定义 agent（markdown 定义）权限 = `Permission.merge(defaults, user)`**，其 frontmatter 未声明 `permission` 时**不覆盖 question**，直接继承 deny。
4. `packages/opencode/src/permission/index.ts` L186–198：标量 `"deny"` 归一为规则 `{permission:"question", pattern:"*", action:"deny"}`。
5. 同文件 L204–219 `disabled()` + `visibleTools()`：最后匹配规则为 `pattern:"*" + deny` 的工具**从模型可见工具表中整条剔除**。

⇒ 自定义 primary agent 天然比 `build` 少 `question`（及 `plan_enter`）。这不是 Lelouch 独有缺陷，而是「自定义 agent 不覆盖 defaults」的结构性差异。

## 第二章：修复方案

**方案描述**：在 Lelouch / Lelouch-discuss 的 markdown frontmatter 中声明 `permission: { question: allow, plan_enter: allow }`，与内建 `build` 的权限覆盖逐项对齐。

**替代方案与否决理由**：

- ❌ 全局 `.opencode/opencode.json` 写 `permission.question = allow`：全局 `user` 权限会 merge 进**所有** agent，等于给 subagent 也发 `question`，违反 `rules-7-a` K4。
- ❌ 修改 opencode 内核 `defaults`：参考仓为本工程只读基线（`AGENTS.md §4.2`：`opencode/` 基线零改动），且该默认值对 subagent 是正确的保护。

**风险评估**：`plan_enter` 仅在 `experimentalPlanMode` + `client=cli` 下产生实体工具，默认关闭时无副作用；`question` 授权仅恢复原本设计给主线程的出口能力。

## 第三章：实现步骤

- [x] 1. `.opencode/agents/Lelouch.md` frontmatter 增加 `permission: {question: allow, plan_enter: allow}`
- [x] 2. `.opencode/agents/Lelouch-discuss.md` 同上
- [x] 3. 用真实二进制复核生效后的解析结果（`opencode agent list`，v1.19.0）

> 流程偏差登记：本次为先改配置、后补本文档（配置 4 行 frontmatter，属最小改动），与 `rules-6`「先写文档再改码」顺序不一致，如实登记。

## 第四章：预期效果

**验证方式（已执行）**：

- `opencode agent list`（真实 1.19.0 二进制解析出的 effective ruleset），按 `Permission.disabled()` 同语义（findLast + `pattern=="*"` + deny）复算：

| agent | mode | visible | question |
|---|---|---|---|
| build | primary | 15/16 | allow |
| Lelouch | primary | 15/16 | allow |
| Lelouch-discuss | primary | 15/16 | allow |
| general / eureka / GN-004 / Homura / Geass | subagent / all | 13/16 | **deny（未变）** |

- `build vs Lelouch visibility diff: NONE (fully equivalent)`——仅 `plan_exit` 对两者同为 deny（defaults 设计如此）。
- 复算脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\check_agent_perm.py`。

**回滚方案**：删除两个 frontmatter 的 `permission` 段即回到修复前状态（question 恢复 deny）。

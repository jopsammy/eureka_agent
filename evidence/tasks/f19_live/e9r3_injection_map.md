# E9R3 注入面全穷举清单（F19 R3 追修二批 · 只读源码 recon）

- 任务：通查 fork 内核对**派生会话**（task 工具 spawn 的 subagent session）的全部注入/摘除点，逐项判定「per-agent 显式规则可否免注入」。
- 方法论：只读源码 recon（`opencode/packages/opencode/src/**`），**禁改源码**（本批零源码改动）。
- 运行版本核认：dist exe（`packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`）编译于 2026-09-25 0:55；`tool/task.ts` / `agent/subagent-permissions.ts` mtime = 09-25 0:45–0:46 ⇒ **dist 含最新（D8 裁决后）逻辑**（exe 内嵌 `primary_tools` 字符串 count=3 佐证）。D8（2026-09-24）已从派生注入面摘除 todowrite。
- 日期：2026-10-06

## 机制总览（3 条承重机制）

**M1 派生时会话权限快照 + session 后置优先级（免注入唯一性证明）**
子会话 `session.permission = deriveSubagentSessionPermission(parent, subagent) + childToolDenies`（task.ts:139-171）。
四处求值/可见性组装均为 `merge(agent.permission, session.permission)`（session 在后）：`session/tools.ts:87`、`session/prompt.ts:346`、`session/system.ts:113`、`session/llm.ts:149`；且 `Permission.evaluate` / `Permission.disabled` 用 `findLast`（**末条胜**，permission/index.ts:28-38 / 204-214）。
⇒ **一旦 deny 被注入 session.permission，agent 级 allow 无法覆盖**。「免注入」= 注入点在派生时检查目标 agent 自身 ruleset 是否已有显式规则（有则跳过注入）——这是唯一 config 解法。

**M2 工具摘除规则（「无该工具」的物理条件）**
某工具被从可见工具表摘除 ⇔ 对该权限名 `findLast` 命中的末条规则是 `pattern === "*" && action === "deny"`（permission/index.ts:204-214 `disabled()`）。
⇒ **路径级 deny（如 `public/** deny`）不摘除工具，只在调用时拒绝**；只有 `*: deny`（或覆盖到末条的 deny）才表现「无该工具」。
（本项目六类型宿主均带路径级 public/.anchors 保护 deny ⇒ 不摘除工具，调用时拒绝——即既有 deny 零触碰且行为不变。）

**M3 内建 agent 类型定义 + 宿主后置覆盖**
内建类型（general/explore/plan/…）自带 permission；宿主 `agent.<name>.permission` 经 `Permission.merge(item.permission, fromConfig(value.permission))` **后置追加**（agent.ts:293，末条胜）⇒ 宿主同权限名规则可覆盖内建 deny。但注意 M1：宿主规则**不能**覆盖已被注入 session 的 deny。

## 清单表（注入点 / 能力 / 可否配置解 / 处置）

| # | 注入/摘除点 | 位置（file:line） | 触发条件 | 影响能力 | config 可解？ | 处置 |
|---|---|---|---|---|---|---|
| 1 | task deny 注入（派生主路） | `agent/subagent-permissions.ts:21-27` | 派生会话时目标 agent ruleset **无任何 task 规则**（canTask=false） | task（嵌套） | ✅ 可——per-agent 显式 task 规则 ⇒ 不注入 | **已解**（六类型 `task:*:allow`；eureka/GN-004=10-05 迁移、general/explore=10-05 解锁、Geass/Homura=存量） |
| 2 | task deny 注入（同源双保险） | `tool/task.ts:146-148` | 同上（与 #1 重复条件，逻辑冗余） | task | ✅ 同 #1 | **已解**（同 #1） |
| 3 | `experimental.primary_tools` 逐项 deny 注入 | `tool/task.ts:149-153` | 仅当宿主配置 `experimental.primary_tools` 非空；对列表逐项向 session 注入 `*:deny` | 被列出的工具 | ❌ **不可**——该注入无 per-agent 免注入检查，且注入进 session 后置（M1）无法被 agent 规则覆盖 | **登记（未启用 ⇒ 当前零影响）**。未来若启用且需子代理保留这些工具，须涉源码改动，单独呈裁 |
| 4 | 内建 general `todowrite: "deny"` | `agent/agent.ts:188` | 内建类型定义（非派生注入） | todowrite（仅 general） | ✅ 可——宿主 per-agent 后置覆盖（M3） | **已解**（本批：`agent.general.permission.todowrite="allow"`） |
| 5 | 内建 explore `"*": "deny"` | `agent/agent.ts:201` | 内建类型定义（白名单外全摘） | edit/write/apply_patch/delete 等白名单外工具 | ✅ 可——宿主逐工具 allow 或 `*:allow` 前置均可覆盖 | **部分已解**（本批解 todowrite；task 存量已解）；**edit/write/delete 判定：只读探索＝类型功能设计（非机制剥夺）——登记未全解，如人类要 explore 全功能化＝一行 config，需人类明确** |
| 6 | defaults `question/plan_enter/plan_exit: "deny"` | `agent/agent.ts:119-136`（L126-128） | 全 agent 公共基底（primary 型 build/plan 显式覆盖 allow） | question（人机信号）、plan 模式切换 | ✅ 可（per-agent 单值 `"question":"allow"`） | **判定：question＝人机信号治理面（EC-7/U6 语义）、plan_*＝primary 场景——登记未解，需人类明确** |
| 7 | 内建 plan `task:{general:deny}` + `edit:*:deny` | `agent/agent.ts:156-176` | 内建 plan 型（primary agent） | plan 派 general / plan 写 | ✅ 可 | 登记——plan 是 primary 设计行为，非 subagent 派生面，不在「所有 subagent」范围 |
| 8 | 摘除机制本体 | `permission/index.ts:204-214` | 机制 | 任意工具 | 机制本身 | 登记（见 M2） |
| 9 | ruleset 组装顺序（session 后置） | `session/tools.ts:87`、`session/prompt.ts:346`、`session/system.ts:113`、`session/llm.ts:149` | 机制 | 任意 | 机制本身 | 登记（见 M1；免注入唯一性依据） |
| 10 | API 面 `input.tools` 覆写 session.permission | `session/prompt.ts:1060-1067` | 调用方显式传 `tools` 入参 | 任意 | API 面（非默认注入） | 登记（CLI/正常路径不传；仅显式 API 调用触发） |
| 11 | API 面 session update permission（merge 追加） | `server/routes/instance/httpapi/handlers/session.ts:194-199` | 调用方显式 PUT `permission` payload | 任意 | API 面（只追加不删） | 登记 |
| 12 | 命令面 isSubtask 转换 | `session/prompt.ts:1439-1451` | subagent 型 agent 执行 slash command | 命令执行形态（转 subtask part） | 命令面设计 | 登记（非权限剥夺） |
| 13 | CLI run `--agent` 拒 subagent | `cli/cmd/run.ts:610-617, 649-656` | CLI 面 | CLI 选择 agent | CLI 面设计 | 登记（非权限剥夺；链测试用 primary/all 型 agent） |
| 14 | default agent 选择拒 subagent | `agent/agent.ts:331-337` | 配置 `default_agent` 指向 subagent 时报错 | — | 设计 | 登记 |
| 15 | doom_loop `"ask"` 安全阀 | `agent/agent.ts:121`（defaults） | 死循环检测触发 | 触发 ask（不摘除工具） | — | 登记（ask 语义安全阀，非剥夺） |
| 16 | **父会话 deny 全量传播 + external_directory 传播（父→子）** | `agent/subagent-permissions.ts:23-25`（filter: `rule.permission === "external_directory" \|\| rule.action === "deny"`） | 派生时无条件传播父会话**全部 deny 规则** + external_directory 规则到子会话 | 任一被父 deny 的能力（**含会话级注入项**） | —（机制：父 deny = 子 deny，不可 config 豁免） | 登记（**有意安全设计**；但注意：任何会话级 deny 注入（如 #19）会沿此传播到全部后代——链①实测 L0/L1/L2 session.permission 一致 = 三条 CLI deny 逐层传播） |
| 17 | todo 表 session 隔离 | `session/todo.ts`（D8 注释依据） | 机制 | todo 数据按 session_id 隔离 | — | 登记（非权限面） |
| 18 | skill 工具可见性 | `session/system.ts:99`（`disabled(["skill"], …)`） | 机制（同 M2） | skill | — | 登记（defaults allow ⇒ 无缺口；无内建/宿主 deny） |
| 19 | **CLI 非交互模式会话级 deny 注入** | `cli/cmd/run.ts:430-448`（`interactive ? [] : [question deny, plan_enter deny, plan_exit deny]`） | 非 `-i/--interactive` 的 CLI run/prompt 会话（根会话） | question、plan_enter、plan_exit（经 #16 传播至全部后代） | ❌ 不可（CLI 固定行为，非配置项；`--interactive` 不注入） | **登记（CLI 面适配：无 UI 应答故禁提问/plan 平移）**；对「全能力」目标的影响＝CLI 路径下 question 双重受限（defaults + CLI session deny）；如需全能力 = 涉源码改动或走交互模式 |

## 处置汇总（2026-10-06 当日）

- **当场解（config）**：#4（general todowrite 内建 deny）+ #5 之 todowrite 部分（explore）——即本批六类型 `todowrite:"allow"` 显式规则（eureka/GN-004/Geass/Homura 为「显式化既有 allow」，general/explore 为「实质解锁」）。#1/#2 task 为存量已解。
- **登记待议（涉设计取舍，呈人类）**：#3（primary_tools · 未启用 · 若启用需源码改动）、#5（explore 全功能化＝一行 config）、#6（question 人机信号＝一行 config）。
- **机制/API/CLI 面登记**：#7–#18（均非「内核默认剥夺子代理」的注入面）。

## 附注：本批配置修正记录（2026-10-06）

- 初版六类型 todowrite 以 map 形式 `{"*":"allow"}` 写入 → 新进程 schema 校验拒绝：`Expected PermissionActionConfig | undefined, got {"*":"allow"} agent.<t>.permission.todowrite`（`core/v1/config/permission.ts:30`：`todowrite: Schema.optional(Action)` **只接受单值**；`task/read/edit/bash` 等为 `Rule` 类型才接受 map）。
- 已修正为单值 `"todowrite": "allow"`（`fromConfig` 展开 = `{permission:"todowrite", pattern:"*", action:"allow"}`，**语义不变**）；新进程 `debug config` exit=0、六类型解析含 `"todowrite": "allow"`。
- **教训**：config 修改的终验必须是「**新进程 schema 解析通过**」——`JSON.parse` 通过 ≠ schema 有效（本批初版即被 schema 对账拦下）。

## 证据
- 本清单落盘：`test_reports/f19_live/e9r3_injection_map.md`（本文件）
- 行为级验证：`e9r3_chain1.stdout.jsonl`（general→general 嵌套）、`e9r3_chain2.stdout.jsonl`（eureka 深度 3）、`e9r3_chain3.stdout.jsonl`（子代理 todowrite 实调）

---
timestamp: "2026-10-24 12:52:00"
issue_id: "模块0-20261024-R5-LIVE-F1"
status: "已修复（2026-10-24；根因/证据/复验见 FIX_REPORT.md）"
related_files:
  - "d:/eureka_agent/test_reports/f27/r5/live/cluster_tree_no_child.png"
  - "d:/eureka_agent/test_reports/f27/r5/live/cluster_tree_no_child.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useDelegatedSessions.ts"
affected_modules: ["模块8"]
---

# R5 真机发现 F1：集群树不显示活动子代理 + 根 bucket=unknown

> **性质**：R5 通道 B 首次 UI 级 MDLT 发现（真实 dev + 真实模型 + 真实 general 子代理）。**未修复**。
> **证据**：`test_reports/f27/r5/live/cluster_tree_no_child.{png,json}`。
>
> **2026-10-24 修复登记（原文保留）**：F1a/F1b 已修复并同环境复验（根 `running`、19 节点、`治理 0`、
> 子节点卡可开）。根因 = 主进程 `listChildSessions` 把 task 行 `name` 当 `governance_type` + 根状态查子代理 registry。
> 详见 [FIX_REPORT.md](file:///d:/eureka_agent/test_reports/f27/r5/live/FIX_REPORT.md)。

## 1. 复现

1. dev 实例已起（5173/9333/23333；桥 8770；核 4096，M13 版本）。
2. 通过 CDP 在 Eureka Agent 页输入：`请调用 task 工具委派一个 general 子代理，子代理任务：执行 bash 命令 sleep 300。委派后等待子代理完成，不要自己结束。`
3. 委派区出现 `general 正在被委派：执行 sleep 300` / `general 正在执行子任务…`（**子代理确实在运行**）。
4. 打开集群树面板：**只有根节点** `session_1792593253893_fwntshddj`，`data-cluster-node` 总数 = 1，labels = 0，子节点 = 0；根 bucket = `unknown`；面板显示 `治理 17`、`总节点 0`。

## 2. 判据（器械自检先过）

- 注入动作发生：textarea 原生 setter + Enter，DOM 出现用户消息与 `general 正在被委派` 文本（截图/JSON 在案）。
- DOM 锚点命中：`[data-cluster-node]` 1 个（根），`[data-cluster-tree-trigger]` 1 个；非 0 命中 ⇒ 观测动作成立。
- 反事实：委派区显示子代理运行，而树 0 子节点 ⇒ 不是「树未挂载」类假红。

## 3. 初步归因（待修）

- **F1a 根 bucket=unknown**：`ClusterTreeTrigger.tsx` 的 `stateOf` 对根也走 `subagentStateRegistry.has(id) ? project(id).state : 'unknown'`；根主会话不在子代理 registry ⇒ 恒 unknown。根应取主会话运行态（active/running）或显式 root 口径，不应查子代理 registry。
- **F1b 子节点缺失**：`useDelegatedSessions` 由 `useChildSessions(DB)` ∪ `useDelegatedSubagentBlocks(topic)` 合并；委派 block 已在当前 topic（委派区可见），但 `buildClusterTree` 的 `nodes` 为 0。需诊断：
  - `activeSessionIdMap[agentId]` 与当前消息 topic 是否同一 id；
  - `delegatedSessions` 是否含该 block-only 条目（`childSessionId` 可能为 kernel id，或 null→unattributed 被树过滤）；
  - `governance.main` / `partitionClusterTree` 是否把它误分到治理 dock（面板 `治理 17`，主树 0）。
- 既有单测用 mock 的 `delegatedSessions`，未覆盖「真实 block-only 条目 + 真实 activeSessionId」链路 ⇒ 假绿。

## 4. 影响

- W1-β R4 视觉/R2 终止 UI 在真实 UI 上不可用（看不到子节点就无法选中/终止）。
- 该发现属 R5 双通道职责，**不得**以组件级单测绿替代。

## 5. 处置

- 交 G4/G1 诊断并修复；修复后需**同一真实 dev + 真实子代理**复验（树出现子节点、根 bucket 正确）。
- 修复前 R4/R5 不得宣称闭合。

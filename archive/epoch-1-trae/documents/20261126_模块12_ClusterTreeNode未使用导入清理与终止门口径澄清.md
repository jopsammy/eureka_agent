---
timestamp: "2026-11-26 00:35:00"
issue_id: "模块12-20261126-01"
status: "修复中"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCardModel.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx"
affected_modules: ["模块12"]
---

# 模块12 · ClusterTreeNode 未使用导入清理与「终止门」口径澄清

> **授权**：人类 2026-11-26 裁决「② 删 import + 注释」。
> **触发**：F702 面-A 的 1-01a 规范构建门（`npm run build:unpack` → `typecheck:web`）被本项 TS6133 阻断。

## 第一章 问题分析

- **问题现象**：`modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx(41,3): TS6133 'canTerminateLifecycle' is declared but its value is never read` ⇒ `typecheck:web` RC=2 ⇒ `npm run build:unpack` 整链失败。
- **影响范围**：cherry 标准构建门（PKG 1-01a 的"标准构建可复现"）+ 4-02 发行链；不影响运行时行为。
- **根因（考古，2026-11-18 四态改造残留）**：
  1. `canTerminateLifecycle = (l) => l === 'running'`（`ClusterTreeCardModel.ts:334`）语义为**节点级**终止门；
  2. **全仓唯一终止动作** = `NodeActionPanel.tsx:202` `terminateNode(node.id, 'subtree', …)`（**子树级**）⇒ 无节点级终止入口 ⇒ 该函数**无消费者**；
  3. `f39` spec 明确「unknown / 假 idle ⇒ 终止门按 active 处理（**不 no-op**）」⇒ 把该门接到子树按钮会**违反 f39**（unknown 被错误 no-op）；
  4. 四态文档「preparing/unknown 的**节点级**终止门收紧」在实现上只落了"preparing 不可停"（`NodeActionPanel.tsx:185`），`unknown` 依 f39 不阻断。

## 第二章 修复方案

- **方案**：删除 `ClusterTreeNode.tsx` 的未使用 import，并在 import 组上方加注释，澄清"node-level 门当前无消费者、子树级由 f39 负责、未来引入节点级终止必须接 `canTerminateLifecycle`"。**零行为变更。**
- **替代方案（否决）**：① 把 `canTerminateLifecycle` 接入 `terminateDisabled` —— 会让 `unknown` 节点无法终止子树，**违反 f39「不 no-op」**；② 不动、留残差 —— 标准构建门持续红，且语义口径继续含糊。
- **风险评估**：无功能性风险（删除未被引用的导入）；函数本体与单测保留（`r15NodeStates.test.ts:161,227` 仍覆盖其语义）。

## 第三章 实现步骤

- [ ] `ClusterTreeNode.tsx`：import 块移除 `canTerminateLifecycle,` 一行 + 增注释（3 行）
- [ ] 复跑 `typecheck:web`（经 Python subprocess 调 tsgo）
- [ ] 复跑 `npm run build:unpack` 的 typecheck 前置段（若时间窗允许）
- [ ] 更新协同通告 `test_reports/f702/pkg/20261125T_faceA_101c/COORDINATION_notice_module12_ts6133.md`（补考古结论 + 已执行）

## 第四章 预期效果

- **验证方式**：`typecheck:web` RC=0；`build:unpack` 可过 typecheck 阶段。
- **回滚方案**：恢复该行 import（V=0 无 git，改前已记原文于本节）。
- **改前原文（保留可回溯）**：
  ```
  import {
    canTerminateLifecycle,
    isNodeLifecycleClickable,
    ...
  ```

# R17-TREE-FIX · Group Contract（组级契约 v1 · 2026-11-20）

> 角色：R17-TREE-FIX 新中层（独立，不是旧 R17 lead）。
> 目标：把**集群树 UI / 消费链**修到 live 真实新 root 可测（`node≥10 / label>0 / root_k / root_busy`，停止后终态 DOM 可见）。
> 不跑 R17 全量 n≥21；不宣称 `<300ms` / `D_total` / R17 重跑完成。

## 1. 交付物（组级）

1. A/B 归因（C2 OFF vs C2 ON；同 root、同输入）——含 node/label/root_k/root_busy/terminal facts/notify/commit/agents.db vs kernel `/session` vs DOM 三源。
2. 修复 file:line（renderer/main 最小改动；不写 public/核/桥）。
3. 至少 1 个真实新 root valid；再补 2–3 个稳定性样本（记录 node/label/root_k/root_busy/terminal DOM）。
4. 正确性：不重复节点、terminal exactly-once、root/child 身份、C2 不误伤；红先证；四值。
5. 回滚点 + 残余 + `TREE_READY` 或 `BLOCKED`。

## 2. 消费者

- 人类（闭合裁决）；后续「干净 R17」新中层（消费本组的树可测结论 + 修复落点 + 残余）。

## 3. 共享装置窗口（单实例串行）

- **offset-77 only**：vite 5250 / cdp 9410 / api 23410 (+23411) / bridge 8788 / kernel 23349 / HSG 8798。
- per-offset：`test_reports/r17/arms/clean/userData-77`、`kernel-data-77`；junction `test_reports/instances/dev-77/userData`。
- **offset-59（5232/9392/23392）不碰**；共享核 23336 / 桥 8770 / HSG 8779 / 人类 23333 只读 attach、不重启；23407 只读观察。
- 装置窗口由本中层持有；叶不得直接操作 CDP / 起停实例（只读静态分析另行说明）。

## 4. 写面

- **ALLOWED**：`test_reports/r17_tree_fix/**`；`test_reports/r17/{REPORT.md,GATE.json}` R17-TREE-FIX 段；`.trae/specs/r17-dtotal-under-300/{note.md,tasks.md}`、`.trae/documents/20261120_模块0_R17集群树可测修复.md`；renderer/main **最小修复**（§6 授权清单）。
- **BLOCKED**：`public/**`、核源码、桥源码、`start_dev.py` / `launch_dev70_r17.py`、`current-note.md`（主线程 G2）、offset-59、共享面重启。
- 不写 fixture / 不降 gate / 不伪造。

## 5. 验收判据（TREE_READY）

- 真实新 root（非 fixture），live 观测窗内：`node_count≥10`、`label_count>0`、`root_k` 已解析、`root_busy=true`（可 pause）；
- 停止后终态 DOM 可见（root 或 first-nonroot flip ≥1）；
- A/B 归因有证据；修复有红先证（RED→GREEN）；
- 1 valid + 2–3 稳定性样本；四值明确；残差/回滚点登记。

## 6. 产品修复授权（本任务）

- renderer：集群树消费链（`useChildSessions` / `clusterTree` / `subagentState` / `useSubagentRunning` / `ClusterTree*` / `useClusterTerminalFacts` / `terminalFacts` / `clusterTerminalFactsStore`）及对应 `__tests__`。
- main：`EurekaAgentService` 会话解析 / 登记 / reconcile / IPC 的**最小**修复（如根因在此）。
- 逐项记录 file:line；默认值/回滚单点。

## 7. 失败回退

- 任一叶失败/超时 → 回本组检查点（A/B 归因结果）；不重试同一种做法两次以上。
- live BLOCKED（资源/实例/端口）→ 如实 `BLOCKED(reason)`，不伪造产品红/绿。

## 8. 模式

- 中层 = 组级契约 + 装置窗口 + 整合/验收；静态分析/独立复核外置为叶。
- 每个节点显式召回 G0 / TSL / 波普尔；向下委派 prompt 含强制召回块。

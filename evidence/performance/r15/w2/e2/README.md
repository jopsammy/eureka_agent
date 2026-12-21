# R15 W2-E2 · 节点四态 / ghost / 复活 —— 证据包

> 叶：W2-E2（模块12）。不越级宣称 R15 闭合；最终验收归 R15 中层 / 人类。
> 语义权威：`.trae/specs/r15-stop-scope-identity/spec.md` §2.4 / §2.5；验收 B-2 / B-3 / `unknown ≠ stopped`。
> 四锚已读（2026-11-18）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`
> （叶写面禁写 `.trae/specs/**`，读取记录落本文件与变更档）。

## 1. 结论（三值）

| 项 | 结论 | 一句话 |
|---|---|---|
| 本叶交付物（A–G） | **PASS（本叶自检；待中层独立复跑）** | 四态枚举/原因、preparing ghost 不可点、unknown≠stopped、新 run 复活、ghost 原子替换、既有测试回归（含 3 个 pre-existing 红登记）均有证据。 |
| R15 W2 整体 | **未闭合** | W2-E3（并发复用拒绝/fork）与中层验收未完成；本叶不越权。 |

## 2. 假设 → 证据（file:line）→ 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | `domain/state.ts` 把 `unknown` 当终态（primitive 层），可被误用为「停了」 | `domain/state.ts:52`（`TERMINAL_STATES` 含 unknown）、`:61`、`:98-99`；`clusterTree.ts:179-189`（bucket 仍把 unknown 归 unknown） | **成立（primitive）**；新增 view 四态投影，`unknown → unknown`，不改冻结 9 态（避免 domain parity 红）。 |
| H2 | ghost 已有不可点击结构，但缺 preparing 四态绑定与原子替换证据 | `ClusterIntentGhost.tsx:150-166`（`pointer-events:none`）、`ghostHover.r9.test.tsx:284-311`、`intentGhosts.ts:275-297`（`ingestStart` 同帧删除） | **部分成立**；补 `GHOST_LIFECYCLE`/`ghostLifecycleOf`/`ghostIsInteractive`/`ghostNavigationTargetOf`/`ghostForChildKernel` + 断言。 |
| H3 | `NodeActionPanel` 无四态；unknown 无刷新/重试提示；preparing 未显式拒绝 | `NodeActionPanel.tsx:100-107`、`:168-174`；`f39NodeActionPanel.test.tsx:93-119` | **成立（缺口）**；新增隐藏四态锚点/提示 + preparing confirm 守卫；保留 f39 activity-scoped（父 stopped + 后代 running 可停）。 |
| H4 | 既有测试钉死 9 态属性/文案；改展示需保留 raw 属性 | `ClusterTreeNode.tsx:45-55/153-154`（改前行号）、`isNodeEdgeIncremental.test.tsx:118/160`、`LabelLayer.tsx:50` | **成立**；`data-cluster-state`/`data-cluster-bucket` 保留；四态属性 add-only。 |

## 3. 改动清单 + 状态机/原因映射

| 文件 | 区段（改后行号） | 语义 |
|---|---|---|
| `src/view/ClusterTreeCardModel.ts` | `167` `NodeLifecycle` / `205` `stoppedReasonOf` / `222` `lifecycleOfRunState` / `258` `nodeLifecycleOf` / `283` `isLifecycleTransitionAllowed` / `310` `nodeLifecycleHintOf` / `321-332` clickable/terminate/revive | 四态投影；stopped 原因细分；新 run 复活；同 run 禁止 terminal→running。 |
| `src/view/ClusterTreeNode.tsx` | `60` 四态文案；`115` lifecycle 计算；`167` `handleActivate`；`180/186/187/189` 四态 DOM 锚点；`202` guarded onClick | 主状态四态；raw 9 态保留；preparing 不可点。 |
| `src/view/intentGhosts.ts` | `24` `GHOST_LIFECYCLE`；`400-425` ghost 四态/不可交互/无导航/按 childKernel 查 ghost | ghost = preparing；原子替换断言面。 |
| `src/view/NodeActionPanel.tsx` | `111` lifecycle；`185` preparing confirm 守卫；`271-273` 隐藏四态状态锚点 | unknown 提示「刷新/重试」；preparing 不发起停止。 |
| `src/view/ClusterTreePanel.tsx` | `326-328` `data-cluster-node-count` / `data-cluster-pending-ghosts` / `data-cluster-ghost-overlay` | ghost 只作 overlay，不进 VM；观测锚点。 |
| `src/__tests__/r15NodeStates.test.ts`（新增） | 10 用例 | A–E 判据 + 器械自检 + RED/GREEN 两跑。 |
| `.trae/documents/20261118_模块12_节点四态与ghost.md` | 变更档 | rules-6 先文档后改码。 |

### 四态/原因映射摘要

```text
requested/spawning/running/blocked/settling → running（真实 child 在动/启动中）
succeeded                                   → stopped(reason=completed)
cancelled                                   → stopped(reason=terminated；cause=human_terminated/mechanical_stop 可覆盖)
failed                                      → stopped(reason=failed；cause=human_terminated/mechanical_stop 可覆盖)
unknown                                     → unknown（绝不 stopped；无 stoppedReason）
ghost（intent overlay，无 childSessionId）    → preparing（不可点/不可停/不导航）
```

迁移：`stopped → running` 仅 `sameRun=false`（新 run）合法；同 run 内禁止 terminal→running。
`runStateFromOwnActivityGuarded` 保留 T10/N13 语义（新 runId 覆盖旧终态；同 run stale 快照不压回）。

## 4. 红先证（RED/GREEN 同存 + 消融还原）

命令统一经 F40（`test_entry_adapter.py`）→ `run_vitest_r15.py` → vitest（node）。

| 证据 | 结果 | 说明 |
|---|---|---|
| `green/final3/vitest.stdout.log`（`f40/green_final3`） | **10 passed / 10**（PASS，3.153s） | GREEN：正确期望全绿（最终代码）。 |
| `red/env_red_final/vitest.stdout.log`（`f40/red_final`） | **4 failed / 6 passed**（FAIL，3.17s） | RED：4 条反事实期望（unknown→stopped / preparing 可点 / ghost 可导航 / 复活被阻断）均失败。 |
| `red/ablate_unknown_final/` | **3 failed / 7 passed** | 消融 `lifecycleOfRunState('unknown') → stopped`，未知相关断言红；随后还原。 |
| `red/ablate_ghost_final/` | **2 failed / 8 passed** | 消融 `ghostIsInteractive → true`，ghost 不可点断言红；随后还原。 |
| 还原校验 | `ClusterTreeCardModel.ts` SHA256 `F2B1D164…13DE3A3`；`intentGhosts.ts` SHA256 `7B1275B1…D12E82` | 与消融前逐字一致（无残留）。 |

RED 失败用例（`env_red_final` 原文标题）：
1. A > 9 态全部映射到四态；unknown ⇒ unknown（绝不 stopped）
2. B > ghost 四态 = preparing；不可点 / 不可停
3. B > ghost 无导航目标（无 childSessionId；身份只在 start 帧出现）
4. D > 同 child 新 run ⇒ running（复活）；同 run 内无 terminal → running 边

## 5. 回归数字（F40 唯一入口；`--pool=threads`，见 §7 偏差登记）

| 套件组 | 文件 | Tests | 结果 |
|---|---|---|---|
| A（身份/树/ghost） | `clusterTree` + `r15NodeIdentity` + `intentGhosts.r9` + `ghostHover.r9` | **79 passed / 79** | PASS |
| B1（动作/活动门） | `f39NodeActionPanel` + `f39EntryActivityGate` | **8 passed / 8** | PASS |
| B2（等待/incarnation） | `f39WaitingChildren` + `f39RunStateIncarnation` | **7 passed / 7** | PASS |
| C1（终端/稳定/结构） | `isTerminalFirst` + `isTerminalPriority` + `stableNodes.r10` + `r13StructureState` | **49 passed / 49** | PASS |
| C2（域 parity/ISO） | `r13DomainParity` + `clusterIso` | **13 passed / 13** | PASS |
| 单文件补充 | `clusterTree`（forks 默认） | **35 passed / 35** | PASS |
| Node edge 单测 | `isNodeEdge` + `isDiff` + `isObjectModel` | 33 passed / 3 files | PASS（`extraD1` 中 3/4 文件） |
| Label/增量回归 | `isLabelCamera` + `isLabelCameraIncremental` + `r13LabelIncremental` + `isRegression` | **22 passed / 22** | PASS（四态文案变更未破标签/增量契约） |
| 状态/记忆杂项 | `f39CrossTurn` + `f39NodeActivity` + `r13CanvasMemo` + `r13PanelMemo` | **44 passed / 44** | PASS |

**pre-existing 红（非本叶引入；不计本叶绿）**：

| 套件 | 数字 | 证据 | 归因 |
|---|---|---|---|
| `domainParity.r9` | 1 failed / 40 passed | `regress/domainParity/**`；`expected [ 'decideV2FactRunGate' ] to deeply equal []` | `domain/runGate.ts` 导出未随 dist 重建（W2-E1 已登记 pre-existing）。本叶未改 domain barrel。 |
| `terminalViewFact` | 1 failed / 10 passed | `regress/terminalViewFact/**`；E1 断言（`src/index` / `import.meta.url`） | W2-E1 已登记 pre-existing。 |
| `isNodeEdgeIncremental` RF-R8 | 1 failed / 6 passed（13 > 12 mutation 上界） | `regress/isNodeEdgeIncremental_alone/**`；`debug/mutation_ablate_labels/**` | **消融证明非本叶**：把 `CLUSTER_STATE_LABELS` 回退旧文案后仍 13 条；记录集合含 `data-node-activity` 等 f39 属性，无本叶新增属性（Canvas 不消费本叶四态属性）。 |

## 6. 器械自检

- 每个用例先断言观测动作发生：ghost 显形/命中、节点构建、真实节点 DOM 锚点、替换前 ghost 命中。
- DOM 类：`data-cluster-node="session_unknown"` / `data-r9-ghost="1"` 命中 > 0（否则断言先失败）。
- 注入类：ghost 状态机 `ingestIntent → tick → ingestStart` 在内存可复算；替换前 `ghostForChildKernel` 非 null。
- 进程类：adapter 每案 `orphans.json` 均 `orphans: []`；runner 只 `taskkill /PID <自身 pid> /T /F`，未按名杀。
- 资源：所有正式 PASS/FAIL 案 `avail_mb_min ≥ 10207.7MB`（floor 6144），child RSS 峰值 ≤1486.789MB（limit 1536），无 BLOCKED 计入绿。
- 未启动 dev 实例；共享核 4096 / 桥 8770 / 23333 未触碰、未重启。

## 7. 未闭合 / 裁决 / 风险

| # | 事项 | 处置 |
|---|---|---|
| 1 | **四态投影放 view（`ClusterTreeCardModel`），未放 `domain/state.ts` 导出** | 理由：`domainParity.r9` 以冻结 dist 仲裁，新增 domain 导出会制造非本叶 parity 红；四态是渲染层主状态。已在变更档登记。若中层裁定必须迁入 domain，须先解 dist 重建/契约流程。 |
| 2 | `unknown` + **活跃子树**仍可 activity-scoped 停止（停的是后代 run，不是「已停语义」） | 保留 f39 语义（父 stopped + 后代 running 可停）；节点级 `canTerminateLifecycle('unknown')=false`，unknown 无复活/无 stopped 文案。若中层要求 unknown 节点入口一律禁用，需改 `ClusterTreeNode` 终止门并同步 f39 回归。 |
| 3 | `NodeDetailCard` / `TerminationModal` / `LabelLayer` 不在本叶写面 | 未改。`LabelLayer` 通过 `CLUSTER_STATE_LABELS` 值变更自动显示四态文案；`NodeDetailCard` 的终止提示仍走旧 `terminateBlockedReasonOf`（不影响四态主状态）。如需面板内四态徽标，另立叶。 |
| 4 | 回归使用 `--pool=threads`（forks 多文件 RSS >1536 触发 BLOCKED） | D-T4 器械/资源偏差：`regress/core1`、`coreA`、`coreB_threads` 为 `BLOCKED(resource_rss_high)`，**不计 PASS/FAIL**；改用 threads 后 PASS。产品代码/断言零改。 |
| 5 | 全量套件未跑 | 本叶只跑 node/state 相关；全量回归归 W4。 |
| 6 | `isNodeEdgeIncremental` mutation 上界 13>12 | pre-existing（消融证明）；未改该测试断言（避免放宽）。 |

## 8. time_wall 与越墙

| 项 | 值 |
|---|---|
| adapter `case_timeout_s` / `whole_timeout_s` | 120s / 120s |
| 实测最大 case wall | 6.832s（`regress_coreB2`）；trial/green/red/ablate 均 ≤3.7s |
| runner 内墙 | `--timeout-s 110`；stall 由 adapter 30s |
| 越墙 | **无**（无 TIMEOUT / STALL / wall_violation） |
| 资源例外 | runner + adapter 均 `--rss-limit-mb 1536`（重载例外口径）；未再提高 |
| 清理 | 只按 adapter 记录 PID 树清理；`cleanup.json` verdict=PASS |

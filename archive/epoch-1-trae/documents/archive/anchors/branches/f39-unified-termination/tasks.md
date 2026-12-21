# f39 · 统一终止语义 · 执行面（tasks.md）

> **锚位**：四锚之「执行面」（定形=spec.md / 结构=topology.md / 执行=本文件 / 证据=checklist.md）。
> **定位**：批次 / [P] 组 / 三值 / 逐次委派台账 / 双通道测试计划 / 风险与停手。**组织决策住 topology.md，本文件不重复。**
> **生命周期**：滚动；新工作 append-only。
> **状态**：**未实现、未闭合**；本文件为规划，`actual agent id` 全部待回填。**v14（T1 第十三轮 P2 回修）已落纸**：nodeActivity 载体定案（renderer `deriveNodeActivity`）；coerceLegacyState 不变 + coerceNodeActivity；`data-node-activity`；tree-leg kernel-only；API shape 统一；写面/authorization 补齐。**v15（2026-11-06）**：W0 产物已交付（actual id `ses_e5047a37cffeAEhVxIOunklRFw`）；GN-004 W0 警示放行；P1-1..P1-6/P2-1..P2-12 回修；**W1 未开始**。

---

## 〇、批次总览（W0–W7）

| 批次 | 内容 | 前置 | 进度态 |
|---|---|---|---|
| **W0 契约/核设计** | WP2 契约条件式草案（cluster_actions + root_terminal_record + subagent_state/tree run/turn）+ root 2.0.0 契约复验 38/38 + WP1 核设计 + **W0-C3 投影设计** + V2 授权申请 + s0601 包准备 | 四锚 GN-004 T1 复审（v9） | **已完成（产物已落盘；未闭合；待 T1 复审/V1/V2；W1 未开始）** |
| **W1 核+bridge** | WP1 核实现（V2 后）：`K_target` + **`cancelBackgroundJobs` 沿 session parent 树递归（中间 job completed 仍能找到孙）**；WP6 桥透传 | W0 + V2 授权 + s0601 冻结 | **未开始** |
| **W2 cherry 聚合** | WP3：聚合 record + 同帧帧 + K 结算 + **activity-scoped 终止（runningRuns(subtree)）** + **`subtreeActivity` 聚合 / `waiting_children`** + `/children` 树腿兜底 + root human/global stop + F20 定案 | W1（K）+ WP2 冻结 | **未开始** |
| **W3 UI** | WP4 module12 单按钮 / cascade 文案 / 回执 / ReceiptDrawer 按 affected 含 target 语义计数 | WP2 冻结（stub 可更早）；live 依赖 W2 | **未开始** |
| **W4 f34/测试** | WP5 guard 归并（G1 已定；f34 ack/JOINT-F34/T3-5 重算后）+ WP7 通道 A | W2 + f34 ack；WP7 装置可并行 | **未开始** |
| **W5 run 生命周期** | **WP8-C → WP8-R**：runId/turnId 不变式、state incarnation + **nodeActivity 投影**、record store/历史、terminal→running（新记录）、`targetRunId` 可选 | W2 + WP2 冻结 + f27/f34 ERRATA | **未开始** |
| **W6 回合存在性** | **WP9-F27 ∥ WP9-M12**：terminalFacts 7 点、module12 usageInstances/turnArchive、跨回合存在（reuse instance）、**nodeActivity/T13 投影** | W4/W5 + f27 令牌/ERRATA | **未开始** |
| **W7 收口** | WP7 通道 B（MDLT，S1–S10，含 T13 nodeActivity waiting_children / S10 activity-scoped terminate / 3 层核递归）+ GN-004 + 人类 [V] | W3/W4/W5/W6 全绿 | **未开始** |

> **三值口径（rules-5 §二）= `已闭合` / `未闭合` / `当前不可判定`；上表列的是进度态（`未开始` / `进行中` / `阻塞` / `已完成`），进度态不替代三值。** 闭合判定以 checklist §二 为准。

---

## 一、[P] 组与批次依赖

| 批次 | [P] 组 | 说明 |
|---|---|---|
| W0 | **[P]×3**：WP2 契约草案 ∥ WP1 核设计 ∥ W0-C3 投影设计 | 不同写面（public 草案 / opencode 设计 / 投影设计）；均只设计；W0-C3 与 WP2/WP1 共享 record/API 形状，但写面独立 |
| W1 | **[P]×2**：WP1 核实现（含 `cancelBackgroundJobs` 3 层递归修复）∥ WP6 桥透传 | 核 lane 宽 1（WP1 独占核）；**WP1→WP6 = 接口依赖（W0 形状冻结）→ 同 [P]**；形状未冻则串行 |
| W2 | WP3 组内串行：A3a root human / A3b global stop / A3c F20 / A3d JOINT-F34 / **A3e activity-scoped + subtreeActivity/waiting_children** | 同 `EurekaAgentService.ts`；与 WP5 串行；**A3e 先于终止结算** |
| W3 | **[P]×2**：WP4 UI ∥ WP5 设计/预审（不落地） | UI 用契约 stub；WP5 实现等 W2 |
| W4 | **[P]×2**：WP5 guard 实现（G1）∥ WP7 通道 A 装置 | 不同写面/装置；WP7 自管 offset；f34 ack/T3-5 重算为前置 |
| W5 | 串行：**WP8-C → WP8-R**（同文件，先契约/状态后 record/store） | 与 WP3/契约交界；f27/f34 ERRATA 前置 |
| W6 | 串行于 W5；内部 **[P]×2：WP9-F27 ∥ WP9-M12**（口径未冻则串行） | f27 令牌/ERRATA；WP9-M12 需 `src/domain/**` REC 独占 |
| W7 | 串行：WP7 通道 B（S1–S10 单窗单目标）→ GN-004 → 人类 [V] | 单次 ≤5min/案 |

---

## 二、逐次委派台账（字段不可删减；actual id 由拉起方从 task 结果回填）

> `actual agent id` = `task` 工具返回的 `task_id`；本规划不预填。`第二落点` = 结论/产物落盘锚点。`组级包` = 组级语义层产物；无则填 `—`。

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | 组级包 / owner | 失败回退 | actual agent id | 状态/进度 |
|---|---|---|---|---|---|---|---|---|---|
| **G-KERNEL** | — | `general` | 组级 lead：核/桥 affected 形状 + id 空间契约 + **`cancelBackgroundJobs` 3 层递归** + 组内调度/收口 | `ledger/G-KERNEL.md` | `.trae/specs/f39-unified-termination/ledger/G-KERNEL.md` + `test_reports/f39/w1/**` | G-KERNEL（owner=本行） | 解散组，WP1/WP6 回退父 | 待回填 | 未开始 |
| **G-CHERRY** | — | `general` | 组级 lead：聚合 record 事务边界（G1）+ 同帧协议 + **activity-scoped / subtreeActivity / nodeActivity / treeLegConfirmed / `/children` 兜底** + WP3/WP5 串行收口 | `ledger/G-CHERRY.md` | `.trae/specs/f39-unified-termination/ledger/G-CHERRY.md` + `test_reports/f39/w2/**` | G-CHERRY（owner=本行） | 解散组，WP3/WP5 回退父 | 待回填 | 未开始 |
| **G-TEST** | — | `general` | 组级 lead：双通道计划 + 红先证/自检模板 + live 窗口 + **T13 waiting_children / S9-S10 / 3 层核递归** | `ledger/G-TEST.md` | `.trae/specs/f39-unified-termination/ledger/G-TEST.md` + `test_reports/f39/w4/**`（A）+ `test_reports/f39/w7/**`（B/live） | G-TEST（owner=本行） | 解散组，通道叶回退父 | 待回填 | 未开始 |
| **G-RUN** | — | `general` | 组级 lead：runId/turnId 不变式 + state incarnation **+ nodeActivity 投影** + record store/历史 + **targetRunId 可选** | `ledger/G-RUN.md` | `.trae/specs/f39-unified-termination/ledger/G-RUN.md` + `test_reports/f39/w5/**` | G-RUN（owner=本行） | 解散组，WP8-C/R 叶回退父 | 待回填 | 未开始 |
| **G-TURN** | — | `general` | 组级 lead：usageInstances 复用实例 + 归档保留 + terminalFacts 有效 fact 门 + **nodeActivity/T13 投影** | `ledger/G-TURN.md` | `.trae/specs/f39-unified-termination/ledger/G-TURN.md` + `test_reports/f39/w6/**` | G-TURN（owner=本行） | 解散组，WP9-F27/M12 叶回退父 | 待回填 | 未开始 |
| W0-C1 | [P] | `general` | 契约条件式草案（cluster_actions + root_terminal_record + **subagent_state 1.2.0 / subagent_tree 保持 1.0.0**）（`cause=cascade` / `cascade[]` / `affectedRuns` / `kernelOnlySessionIds` / `affected` / **`targetRunId`/`targetTurnId`/`targetTurnSource`** / node 退役 / abort / **root guard\|human** / **run 级 record store 查询面**）+ runId 不变式（W0 冻结）+ 非法载荷矩阵 + 消费者审计 + s0601 包 | 契约草案 + 变更档 | `.trae/specs/f39-unified-termination/w0/**` + `.trae/documents/20261106_模块0_f39W0契约核设计草案.md` | —（WP2/Geass；无组级包） | 删除草案 | `ses_e5047a37cffeAEhVxIOunklRFw` | **已完成（草案落盘；未闭合）** |
| W0-C2 | [P] | `general` | **root 2.0.0 契约复验 38/38**（actor/state/cause allOf + cascade/kernelOnly + 正反载荷）；Geass/契约测试 | 复验日志 + 契约包 | `test_reports/f39/w0/root2/` + `ledger/authorization.md` | —（WP2/Geass） | 删除复验产物 | `ses_e5047a37cffeAEhVxIOunklRFw` | **已完成（38/38 draft 自检；非官方落位）** |
| W0-K1 | [P] | `general` | 核 `K_target` 设计（**目标 abort 响应** `affectedSessionIds`；target running 收录；terminate 仅探针；SDK 再生成影响；核/cherry id 映射；`cancelBackgroundJobs` parent-tree resolver；interruptById truthiness 迁移） | 核设计档 + V2 授权申请 | `.trae/specs/f39-unified-termination/w0/W0-K1_kernel_design.md` + f39 ledger | G-KERNEL（owner=G-KERNEL lead） | 删除设计档 | `ses_e5047a37cffeAEhVxIOunklRFw` | **已完成（设计冻结；未实现）** |
| W0-C3 | [P] | `general` | 投影设计（`subtreeActivity` cherry/核 id 空间 + blocked merge + BFS deadline；`deriveNodeActivity` requested/blocked 映射；`coerceNodeActivity`；usageInstances；terminalFacts 中央服务/消费者） | 投影设计档 + 消费者矩阵 | `.trae/specs/f39-unified-termination/w0/W0-C3_projection_design.md` + `CONSUMER_PROJECTION_MATRIX.md` | —（WP9；无组级包） | 删除设计档 | `ses_e5047a37cffeAEhVxIOunklRFw` | **已完成（设计冻结；未实现）** |
| W1-K2 | — | `general` | WP1 核实现（V2 后）：目标 abort `K_target` 采集 + 响应字段 + **`cancelBackgroundJobs` 沿 session parent 树递归（注入 `listChildSessionIds` resolver；收集 cancelledJobIds/cancelledSessionIds/unresolved；返回结果；中间 job completed 仍找到孙）** + 单测（3 层样本）+ `bun run generate`（terminate 探针可选） | 核代码 + SDK 生成物 + 测试 | `opencode/**` + `test_reports/f39/w1/**` | G-KERNEL（owner=组 lead） | 回退核基线 + 撤销生成物 | 待回填 | 未开始 |
| W1-B2 | [P] | `general` | WP6 桥透传 `affectedSessionIds`（U0 adapter/bridge **不得吞响应体**；`_handle_child_interrupt` 合并 K；`{"data":...}` 交 cherry unwrap；与 WP1 同 [P]，形状 W0 冻结） | 桥适配 + 集成测试 | `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge,u0_session_capability_bridge,u0_governance_consumer}.py` + `test_reports/f39/w1/**` | G-KERNEL | 回退桥现状 | 待回填 | 未开始 |
| W2-A3 | — | `general` | WP3 组级协调：核 `K` → 一条聚合 record + 同帧帧 + affected 结算 + **activity-scoped 终止（runningRuns(subtree)）** + **subtreeActivity 聚合 / waiting_children** + **scope=node 运行期闸门** + `/children` 树腿兜底（串行收口；子叶见 A3a–e） | 聚合层改动 + 测试 | `EurekaAgentService.ts`（f39-only）+ `test_reports/f39/w2/**` | G-CHERRY（owner=组 lead） | 回退 cherry 现状 | 待回填 | 未开始 |
| W2-A3a | — | `general` | 子叶：root human record 变体（actor/state/cause/allOf/cascade/kernelOnly） | root record 改造 + 测试 | `EurekaAgentService.ts`（RootTerminalRecord 区段）+ `test_reports/f39/w2/root_human/**` | G-CHERRY | 回退 guard-only root | 待回填 | 未开始 |
| W2-A3b | — | `general` | 子叶：全局停止路径（`:1299-1324` root human record 发射；frameId/idempotencyKey；不延迟取消） | 全局停止 record + 测试 | `EurekaAgentService.ts`（全局停止区段）+ `test_reports/f39/w2/global_stop/**` | G-CHERRY | 回退无 record 现状 | 待回填 | 未开始 |
| W2-A3c | — | `general` | 子叶：F20 定案（纳入 cascade、无 record、`R-F20-1`；迁移前 human_aborted 残余） | F20 投影/残余登记 + 测试 | `EurekaAgentService.ts`（F20 区段）+ `test_reports/f39/w2/f20/**` | G-CHERRY | 回退 failed(human_aborted) 现状 | 待回填 | 未开始 |
| W2-A3d | — | `general` | 子叶：JOINT-F34 cause 分支 + `stopGovernanceChild` 返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧 `.state/.reason` 保留；buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707 / stopGovernanceChild:5296-5303 + 5360-5368） | 联合令牌区段改动 + 测试 | `EurekaAgentService.ts`（JOINT 区段）+ `test_reports/f39/w2/joint_f34/**` | G-CHERRY + f34 owner | 回退 f34 cause 分支 | 待回填 | 未开始 |
| **W2-A3e** | — | `general` | 子叶：**activity-scoped 终止 + subtreeActivity 聚合 + nodeActivity(waiting_children) + `/children` 树腿兜底 + treeLegConfirmed（kernel-only 记 `R-TREELEG-KERNEL-ONLY`）**（`runningRuns(subtree)`、targetRunId 可选、全静默才 no-op；cherry `/status`+`/children` BFS；spawn 宽限；**`agent-session-stream:cluster-subtree-activity` IPC/preload**；renderer 只投影） | 聚合/门改动 + 测试 | `EurekaAgentService.ts`（f39-only）/`sessionStreamIpc.ts`/`preload/index.ts` + `test_reports/f39/w2/activity/**` | G-CHERRY | 回退 target-state-only 门 | 待回填 | 未开始 |
| W3-U4 | [P] | `general` | WP4 module12：单终止按钮 / 去 node-subtree / cascade 文案 / 回执 / **ReceiptDrawer 按 affected 含 target 语义计数**；单弹层 `[data-terminate-entry]` 锚点 | UI + browser 测试 | `modules/模块12_集群树可视化/**`（AUTH-UI/AUTH-TEST + V5）+ `test_reports/f39/w3/**` | —（直派叶；f27 令牌为外部门） | 回退当前弹层 | 待回填 | 未开始 |
| W3-G5d | [P] | `general` | WP5 设计/预审（G1 落地材料 + f34 ack/JOINT-F34 包 + T3-5 四覆盖重算 + root guard/human 统一 + C-f34-3 未达成），不落地 | 设计档 + 呈裁包 | `.trae/documents/` + f39 ledger | G-CHERRY | 删除设计档 | 待回填 | 未开始 |
| W4-G5 | — | `general` | WP5 guard 归并实现（G1 已定；f34 ack/JOINT-F34/T3-5 重算后；N6/N13 待裁） | guard 改动 + 聚合测试 + live 前置 | `f34_eureka_guard.py` 等 + `EurekaAgentService.ts` JOINT 段 + `test_reports/f39/w4/**` | G-CHERRY（owner=组 lead） | 回退 guard 逐层 N 条现状；C-f34-3 仍未达成 | 待回填 | 未开始 |
| W4-T7a | [P] | `general` | WP7 通道 A：契约/单测/集成/对抗 + 红先证 + 器械自检；含 K 分区/root 统一/global stop/F20 定案 + **activity-scoped/waiting_children（T13）/3 层核递归** | 证据包 | `test_reports/f39/w4/**` | G-TEST（owner=组 lead） | 证据作废重跑 | 待回填 | 未开始 |
| W5-C8 | — | `general` | **WP8-C**：runId/turnId 不变式冻结 + `subagent_state` 1.2.0 incarnation **+ nodeActivity 投影** + `subagent_tree` 1.0.0 注释 + f34/M13 契约投影 + **cherry renderer `subagentState.ts`（coerceLegacyState/deriveProjections）** + 消费者审计 | 契约/状态实现 + 测试 | `.trae/documents/` + `public/schema/subagent/{subagent_state,subagent_tree}.schema.json` + `EurekaAgentService.ts` 类型区段 + `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` + `test_reports/f39/w5/contract/**` | G-RUN（owner=组 lead） | 回退 session 终态口径 | 待回填 | 未开始 |
| W5-R8 | — | `general` | **WP8-R**：run 级 record store + `get/list/getByFrameId` + record 历史 + 新 run incarnation（不覆盖旧记录）+ **`targetRunId` 可选/activity-scoped record** | record store 实现 + 测试 | `EurekaAgentService.ts`（record 区段）+ `test_reports/f39/w5/record/**` | G-RUN（owner=组 lead） | 回退 record store；保留幂等 map | 待回填 | 未开始 |
| W6-N9F | — | `general` | **WP9-F27**：terminalFacts 7 点 run-aware 审计、有效 fact 门、旧 turn usage 实例、**nodeActivity/T13 渲染** | f27 投影实现 + 测试 | `useClusterTreeActions.ts`/`ClusterTreeTrigger.tsx`/`useClusterTerminalFacts.ts` + `test_reports/f39/w6/f27/**` | G-TURN（owner=组 lead） | 回退 terminalFacts 7 点 | 待回填 | 未开始 |
| W6-N9M | — | `general` | **WP9-M12**：module12 `usageInstances` reuse instance + `turnArchive` 0 交集 + 无 occurrence 节点 + **nodeActivity/rootPhase 消费 + `src/domain/state.ts` coerce/derive** | module12 投影实现 + 测试 | module12 `src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts` + `test_reports/f39/w6/m12/**` | G-TURN（owner=组 lead）；`src/domain/**` REC 独占 | 回退单回合视图 | 待回填 | 未开始 |
| W7-T7b | — | `general` | WP7 通道 B：MDLT 真实 UI 终止（含 root human/global stop；F20 定案无 record；S1–S10 run/turn/activity；**S9 waiting_children / S10 activity-scoped / 3 层核递归 / T13**）→ 逐环机判 | live 证据 + 四值 | `test_reports/f39/w7/**` | G-TEST | 窗口重开 | 待回填 | 未开始 |
| W7-CL1 | — | `general` | 收口证据：三值汇总 + 双通道证据索引 + 未闭合项 + `R-F20-1` 残余 | 收口包 | `.trae/specs/f39-unified-termination/ledger/closure.md` | G-TEST | 证据重开 | 待回填 | 未开始 |
| W7-CL2 | — | `GN-004` | GN-004 T3 + 人类 [V]（终验）；主线程编排 question | 审查回执 + 人类裁决 | `.trae/specs/f39-unified-termination/**` | — | — | 待回填 | 未开始 |
| **W7-G2** | — | **主线程（非 subagent）** | **G2 全局锚点同步**：`current-note.md` 七字段更新（f39 现状/残余/接续入口）；子代理只读 | `current-note.md` 更新 | 根 `current-note.md` | — | — | —（主线程） | 未开始 |

> **台账纪律**：`actual agent id` 只能由**拉起方**从 `task` 工具返回结果捕获并逐字回填；子代理不得自报（rules-7-a）。未启动保持「待回填」。

---

## 三、双通道测试计划（全绿才进人类活测）

### 3.1 通道 A（过饱和机械化：契约/单测/集成/对抗）

| 面 | 用例 | 判据 |
|---|---|---|
| 契约 | `cause=cascade` 合法；顶层 `cause=cascade` 非法；`cascade[]` 与 `affected` 一致；`affected` 含目标（A1 条件化：target 有 run 才含）；**runId/turnId/affectedRuns / targetRunId 可选**；**`subagent_state` 1.2.0 `nodeActivity` 投影（waiting_children 非 run 态）**；**K 分区互斥完备**；root guard\|human 两变体；root 例外；node 退役标注；abort 响应 | 合法双通过 + 非法双拒绝（ajv + TS 投影）；无 `node` 产品路径；消费者审计表逐项 PASS；**不写跨 id 空间恒真断言** |
| 核（WP1） | leaf / middle / deep / idle / 已完成后代；**task-class 与 governance-child 目标 abort 均返回 `K_target` == status/DB；只保留 session id，过滤非 session job id**；terminate 仅探针；**U0 adapter 返回对象→bridge JSON（data unwrap）→cherry 返回对象→terminateClusterNode 用 K_target；governance-child `_handle_child_interrupt` 合并 K→tryGovernanceChildInterruptOnce→interruptGovernanceChildConfirmed 返回 abortK**；不存在会话 404；重入幂等 | T3；红先证（改前无字段/`-> None` → AssertionError） |
| cherry（WP3） | 一次调用一条聚合 record；同 key 重放同一 record；`affected`/`kernelOnlySessionIds` 按 §2.1 对账（K_target 分区 + cherryLegConfirmed + cherry 侧闭集 id/计数）；**outcomes 的 kernelSessionId 先经 M 映射到 cherry 面；仅 cancelled/failed 矛盾红；succeeded 未 preBusy-busy/unknown/refused/error 记残余；kernel-only 对 kernelOnlySessionIds，no-row 不误红**；root guard/human；record 缺失 ⇒ unknown；global stop/F20 定案；**preBusy abort 前采集、abort 后过滤；仍 running ⇒ RED(MISSING_CANCEL)** | T4/T5/T6/T7/T9 |
| **activity-scoped / idle target（v13）** | `runningRuns(subtree)` 含后代；target idle + 后代 running ⇒ **可终止**（`targetRunId` 可缺省），仅全静默 `already_terminal`；UI 按子树活动启用；**spawn→runner-busy 出生宽限**不得判 inactive | T4/S10；红先证（target idle 且后代 running 被 no-op / 刚 spawn 判不活跃即 FAIL） |
| **nodeActivity waiting_children（v14）** | 父 run 已 `succeeded`（run 状态不改写）+ 后代 running ⇒ **`data-node-activity=waiting_children`**（`data-state` 仍 run state）；后代全完 ⇒ `completed`；unknown/spawn 宽限 ⇒ 不判 completed/inactive | T13/S9；红先证（子孙运行中父 completed / waiting 进 isRunning / 改 data-state 即 FAIL） |
| **核 3 层递归（v12）** | A→B（job completed）→C（running）；abort A 停 C；K_target 含 C；`/children` 树腿兜底时记 `R-KERNEL-RECURSE-GAP` | T3/T4；红先证 |
| **RunAffect（P1-2）** | `affectedRuns[].state ∈ {cancelled,failed}`、`cause ∈ {human_terminated,arbitrated,hung,timeout,cascade}`；target 原始终态/cause；后代固定 `cancelled/cascade`；共享 `TerminalCause` 不增 cascade | 契约正反载荷 + T4/T5 |
| scope 闸门 | 迁移窗口默认 `scope=node ⇒ coerce→subtree + scope_coerced`；稳定后 `reject(FORBIDDEN)`；`affected` 始终按 K 计算，与 scope 解耦 | T1/T4；不得重现 T3-5 |
| 全局停止 / F20 | **全局停止**：root human 统一记录/非 root subtree record + affected/cascade 对账；**F20**：纳入 cascade 语义但**始终无 record**，登记 `R-F20-1`，不作为 affected 对账对象；**迁移前允许 `failed(human_aborted)` 残余，迁移后=cascade**；不得写「一律」 | T4/T5/T9；静态断言禁止新增 `human_aborted` cascade（F20 迁移前例外） |
| UI（WP4） | 单弹层 `[data-terminate-entry]`=1、`[data-terminate-scope]`=0（或每节点入口无 scope 控件）；文案含「及其下级」；cascade 文案；ReceiptDrawer 按 affected 含 target 语义计数；kernel-only 审计行 | T2/T5/T9 |
| guard（WP5） | 一次仲裁一条聚合 record（G1）；T3-5 四覆盖重算；C-f34-3 双态；N6/N13 维持待裁；不改判旧证据 | T6 |
| run/turn（WP8-C/R、WP9-F27/M12） | runId/turnId 不变式；新 run incarnation；旧 record store 可查；terminalFacts 7 点 run-aware；usageInstances origin/reuse 实例；turnArchive 0 交集；**无 occurrence 节点 / subagent_tree id 唯一**；**T11 断言两实例 `visibleInTurns` 并集覆盖两回合** | T10/T11/T12/T13；S1–S10；选择器 `[data-cluster-node]`/`[data-state]`/`[data-run-id]`（新增）/`[data-r9-instance-id]`/`[data-r9-usage-instance]`；API `terminalRecordStore.get/list`、`planUsageInstances`/`buildTurnArchive` |
| **消费方投影（P2-8）** | TS/ajv/zod 三面投影：`TerminalRecord`/`RootTerminalRecord`/`ClusterTerminateResult`/`KernelAbortResponse`；`subagent_state`/`tree`；terminalFacts run 门 | W0 `CONSUMER_PROJECTION_MATRIX.md`；落位后 AUTH-TEST 同窗口执行；合法双通过 / 非法双拒绝 |
| 对抗 | 核不可达 / job 不在注册表 / 自然完成竞态 / human×guard 并发 / 重试双击 | T7；不伪造；幂等；归因可辨 |
| 静态 | 终止链无 `Session.remove`/`deleteSession`/tombstone/undo/abandon；无新 `failed(human_aborted)` cascade | T8/T5 |

### 3.2 通道 B（MDLT：提示词注入 → 端到端逐环机判）

> **前置配置门（preflight，P2；不过门不注入）**：实例归属/端口三源对账/agent API 200/`madokaEnabled=true`/路由 `#/agents`/provider-model-apiKey/输入口可用/资源 free≥6144MB & RSS<1GB；任一不满足 → `BLOCKED`，不得注入。
> **触发路径**：真实 dev（offset）+ 真实核/桥；注入提示词 spawn 至少 2 层后代（中间 target + 叶）→ 打开集群树 → 点唯一「终止」→ 逐环机判；**另跑全局停止 / F20 空闲级联样本**。
> **逐环判据（全部机判）**：
> 1. `K_target := 目标 abort 响应 affectedSessionIds`；只取目标 abort，不汇总逐子 abort；terminate 仅探针，不纳入产品 PASS。
> 2. `ClusterTerminateResult.record` 恰 1 条；`affectedRuns[]`/`affected[]`/`kernelOnlySessionIds[]`/`cascade[]` 按 §2.1 对账（含目标；root 例外；K 分区 + cherry 侧闭集逐 id/计数；runId 必填）。
> 3. 每个 affected run 后代（有 cherry id）：`cascade[]` = `cancelled+cascade`；非 root 目标 = `human_terminated`；**root guard = failed/arbitrated、root human = cancelled/human_terminated**；kernel-only 在审计行可见且无 cascade。
> 4. record/frame/`data-state` 同帧 = `frameId` 相等 + 时间差 ≤200ms；terminated 后无 running 残影。
> 5. 父/根 user delta = 0；无裸 prompt/fallback。
> 6. 幂等：重试不产生第 2 条 record。
> 7. 全局停止：有 record 才按 affected/cascade 对账；F20 始终无 record，登记 `R-F20-1`；**迁移前 `failed(human_aborted)` 为已登记残余，迁移后=cascade**。
> 8. run 级：record 含 `targetRunId`（**可选**）/`targetTurnId`/`targetTurnSource`；`affectedRuns` 按 `(sessionId,runId)` 对账；`R-RUN-UNMAPPED=0`；旧 run record 保留（record store + terminalFacts history）。
> 9. 续接（S1）：终止 child → 父新信息 → 同 task_id → 同 session 新 run（新 runId）→ node running；选择器 `[data-cluster-node]`/`[data-state]`/`[data-run-id]`；API `terminalRecordStore.get/list`；旧 record 仍在。
> 10. 回合存在（S2）：turn1 生成、turn2 召回 → **origin 实例 + `reuse:<origin>:<child>` 复用实例**均在；**两实例 `visibleInTurns` 的并集覆盖两回合**（不是单实例含两回合）；选择器 `[data-r9-instance-id]`/`[data-r9-usage-instance]`；`turnArchive` 0 交集；**不重复 node id / 不引 occurrence**；turn1 旧 run 终态保留。
> 11. activity-scoped / idle target（v12）：target idle + 后代 running → 终止入口启用；终止后代运行 run；`targetRunId` 可缺省；仅全静默返回 `already_terminal`（record=null、无 K/frame）。
> 12. nodeActivity waiting_children（v14/T13）：父 run 已 succeeded（run 状态保持）+ 后代 running → **`[data-node-activity="waiting_children"]`**（`data-state` 仍 succeeded）；后代全部结束 → `completed`；子孙运行中父 completed / waiting 进 isRunning / 改 data-state 即 FAIL。
> 13. 核 3 层递归（v12/T3/T4）：A→B（B job completed）→C（running）；abort A → C 被停且 K_target 含 C；`/children` 树腿仅兜底（`R-KERNEL-RECURSE-GAP`）。
> **红先证**：RED = 故意断言错的期望（期望 `AssertionError`）；GREEN = 正向断言通过；两跑成立才判判据非恒真。
> **器械自检**：reload=`timeOrigin` 变 + `nav_type=reload`；DOM 锚点 `querySelector` 命中 >0；注入内容核侧可检索；进程/端口 owner 与预期一致。
> **四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；前置不满足 → BLOCKED；观测动作未发生 → UNDECIDABLE。

### 3.3 测试证据落点

`test_reports/f39/w0/…w7/**`（契约/核/主进程/UI/guard/run/turn/live 分目录）；红先证与自检另存 `red_first_*.log` / `selfcheck_*.json`；独立集复算 = `test_reports/f39/graph/{edges.json,check_independent_set.py,P0..P7.log,ALL.log,ORDER.log,RED_conflict_expected.log,RED_order_expected.log}`。

### 3.4 run/turn 场景（S1–S10）

| # | 场景 | 判据 |
|---|---|---|
| S1 | 终止 child → 父新信息 → 同 task_id | T10 |
| S2 | turn1 生成、turn2 召回 | T11 |
| S3 | 输入栏停止主会话 | T4/T10 |
| S4 | 子会话视图内停止 | T4/T10 |
| S5 | 全局停止 | T4/T10 |
| S6 | 空闲/已完成下级（全静默才 no-op；父等待后代 = waiting_children） | T10/T13 |
| S7 | 旧 terminal record | T6/T10/T11 |
| S8 | close/delete/undo | T8（另轴） |
| **S9** | 父等待后代（waiting_children） | T13 |
| **S10** | target idle + 后代 running（activity-scoped） | T4/T13 |

---

## 四、风险与停手条件

| 风险 | 触发 | 停手/处置 |
|---|---|---|
| V2 核授权未获 | WP1 开工前 | **停手**；不得改 opencode；**不退回 A2/快照口径**（已删除），统一语义不可达须呈人类 |
| s0601/Geass 未批 | WP2 落盘前 | **停手**；不得直写 `public/` |
| §4.2.1 未补列 f39（含 R2 测试 / ReceiptDrawer） | WP3/WP4 开工前 | **停手**；AUTH-CH/UI/TEST 不替代补列；不得直写 |
| f34 ack / JOINT-F34 / T3-5 重算未确认 | WP5 开工前 | **停手**；C-f34-3 记「未达成」；N6/N13 维持待裁 |
| f27 owner 令牌 / V5 未过 | WP4/WP9 开工前 | **停手**；module12 归 f27，不得以「f39 自建」直写 |
| f27/f34 终态不可逆 ERRATA 未取 | WP5/WP8/WP9 开工前 | **停手**；不得静默改判旧终态；返回闸门包 |
| runId/turnId 不稳定或键漂移 | WP8/WP9 开工前 | **停手**；先冻结运行标识 |
| root 版本未过 V1 | WP3/WP5 开工前 | **停手**；不得落 root human 变体；旧 guard-only 语义保持 |
| K 分区/映射漂移 | WP2 冻结前 | **停手**；§2.1 `K` 单一地址 + `M` 冻结 + T4 分区逐 id/计数 |
| F20 无 record 被当作有 record | WP3/WP7 | **停手**；改记 `R-F20-1`；不得写「一律已统一」 |
| `scope=node` 未 reject/coerce 或 affected 按 scope 截断 | WP3 | **停手**；T3-5 重现；affected 必须与 scope 解耦 |
| 核 lane 冲突 / 共享面重启 | WP1/WP6 | 协同 §4.15；未 ack 不重启共享核/桥 |
| 资源门失败（avail<6144）/ 单案>5min | WP7 | **停手上报**；不得无界循环 |
| 观测动作未发生 / 锚点命中 0 | WP7 | 判 `UNDECIDABLE`，不得报产品红/绿 |
| 发现 node 语义残留 | T1 | 回退 WP4，不得带入产品 |

---

## 五、写面与授权（执行前必核）

- `modules/模块12_集群树可视化/**`：**f27 实现归属**（不是 f39 自建）；WP4 需 **AUTH-UI（f27 owner + 人类）+ AUTH-TEST + V5**；文件级：`src/view/{TerminationModal.tsx,NodeActionPanel.tsx,ReceiptDrawer.tsx,types.ts,index.ts}`、`src/__tests__/**`。
- `EurekaAgentService.ts`：**AUTH-CH f39-only 区段**：`terminateClusterNode` / `stopSessionCascade` / `affected` 结算 / `record` 构造 / 全局停止 / F20 / **`interruptKernelSession:1567` / `interruptKernelSessionById:4732`** / **类型投影 `TerminalCause:5003` / `TerminalRecord:5043+` / `TerminalAttribution/resolveTerminalAttribution:5007-5028`**；**JOINT-F34**：`buildHumanTerminalRecord:5614-5657` / `buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支（**f34 owner + 人类**，不是只读）；**§4.2.1 补列待主线程**。
- `sessionStreamIpc.ts` / `preload/index.ts`：AUTH-CH + G-CHERRY 区段令牌（affected/cascade/record 透传区段）；§4.2.1 补列待主线程。
- `useClusterTreeActions.ts` / `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts`：f27 B 组 → 令牌协同；**WP9-F27 terminalFacts 7 点 run-aware；节点 id 仍 = session（不按 `(session,turn)` 做节点 key）**。
- **`cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts`（WP9-F27 中央服务）**：runId/runStartedAt 门、factHistory max 8、supersededAt、localStorage 当前 fact；**f27 owner + AUTH-UI/V5**；直接/间接消费者审计 = `useClusterTerminalFacts` / `useRunningDelegatedSessions` / `useSubagentRunning` / `SubagentBlock` / `subagentCallbacks`。
- **WP8-C run 契约/状态**：`EurekaAgentService.ts` runId/turnId/类型投影区段 + `public/schema/subagent/{subagent_state,subagent_tree}.schema.json`（AUTH-C/s0601；tree 保持 1.0.0；**state 1.2.0 增 `nodeActivity` 投影**；`waiting_children` 非 run 态）+ **`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（coerceLegacyState/deriveProjections/nodeActivity）**；f27/f34 ERRATA 先行。
- **WP8-R run record**：`EurekaAgentService.ts` `terminalRecordStore`/record 历史/state transition 区段（AUTH-CH + G-RUN）；**`targetRunId` 可选/activity-scoped record**；f34 guard run record（JOINT-F34）。
- **WP9-F27**：`useClusterTreeActions.ts`/`ClusterTreeTrigger.tsx`/`useClusterTerminalFacts.ts` terminalFacts 7 点 + **`terminalFacts.ts` 中央服务** + **nodeActivity/T13 渲染**（f27 owner + AUTH-UI + V5）；消费者补全见 W0-C3 §5。
- **WP9-M12**：module12 `src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`rootPhase.ts`（AUTH-UI + f27 令牌 + V5；**`src/domain/**` = f27 REC 独占**；**nodeActivity/rootPhase 消费 + coerce/derive**）；旧 turn 用 usage 实例/归档保留。
- **WP3 activity 聚合（v12）**：`EurekaAgentService.ts` 的 `subtreeActivity`（核 `/status`+`/children` BFS、unknown/fail-closed）、activity-scoped 终止门、`/children` 树腿兜底（AUTH-CH + G-CHERRY）。
- **WP1 核递归（v12）**：`opencode/packages/opencode/src/session/session.ts` `cancelBackgroundJobs` 沿 session parent 树递归；V2 授权 + 3 层回归。
- `R2TerminationAtomic.r2.test.tsx`：**AUTH-TEST**（仅终止断言区段；f27 owner + 人类）或迁 module12 `src/__tests__/`（迁移需主线程授权 cherry 删除）。
- `modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge,u0_session_capability_bridge,u0_governance_consumer}.py` + 测试：WP6；**U0 adapter/bridge 不得吞 `affectedSessionIds`**；`_handle_child_interrupt:3949-3969` 合并 K，`settle_submission_human_aborted` 由 handler 追加 K。
- `opencode/**`：V2 核授权 + rules-6 + ledger（WP1）。
- `public/**`：**Geass** + s0601（WP2；条件式版本 MAJOR/MINOR）。
- `f34_eureka_guard.py` 等：f34 owner + 人类 + V3（WP5）；JOINT-F34 交错段联合令牌。
- **M 反向查询（P2-9）**：用 DB 反查（agents.db 会话登记）或 `sessionRelay`；WP3 不得另造映射源。
- **授权边界**：AUTH-CH 只覆盖 cherry 三文件；`ReceiptDrawer.tsx` 走 AUTH-UI，`R2TerminationAtomic.r2.test.tsx` 走 AUTH-TEST；`buildHumanTerminalRecord`/`stopGovernanceChild` 交错段走 JOINT-F34（f34 owner + 人类）。
- **f39 ledger 路径**：`.trae/specs/f39-unified-termination/ledger/{G-KERNEL,G-CHERRY,G-TEST,G-RUN,G-TURN,closure,authorization}.md`；授权记录须附路径/行号/签发人。
- **仍需主线程**：§4.2.1 补列 f39（逐条见 §七 M1）；f27 四锚 append（F3/V10.3）；f34 四锚 append（N7 可退役、N6/N13 待裁、C-f34-3 未达成、JOINT-F34）。

---

## 六、三段交接（本文件）

- **(1) 工程过程**：读 spec 四锚 + run 设计全文 → 拆 W0–W7 → 定 [P] 组 → 落台账字段 → 定双通道/风险/停手；v9 run/turn；v10 第九轮；v11 第十轮；v12 第十一轮；v13 第十二轮；v14 第十三轮；**v15：W0 交付 + GN-004 W0 警示放行 + P1/P2 回修**。
- **(2) 交接状态**：**W0-C1/C2/K1/C3 已完成（产物落盘，未闭合）**；actual id = `ses_e5047a37cffeAEhVxIOunklRFw`；W1–W7 未开始；**v15 已落纸、未实现、未闭合、T1 警示放行；V1/V2 可提交但不可冻结/开工；W1 不开始**。
- **(3) 最终结果**：W0 设计/证据 + 四锚台账；无产品代码、无 public/cherry/opencode/current-note/S5 写入、无闭合声明。

---

## 七、仍需主线程 / 跨支线处理（本叶不越权）

| # | 事项 | 负责 | 判据 |
|---|---|---|---|
| M1 | `AGENTS.md §4.2.1` 补列 f39，**逐条列名（module12 不进 §4.2.1）**：① `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（AUTH-CH f39-only + JOINT-F34 交错段）；② `.../channels/sessionStreamIpc.ts`；③ `.../preload/index.ts`；④ `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx`（AUTH-TEST）；⑤ `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.rootTerminal.test.ts`；⑥ `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts`；⑦ 同目录 `__tests__/{EurekaAgentService.c13ShortCircuit,EurekaAgentService.b6_6StopRetry,EurekaAgentService.e1e2,EurekaAgentService.actorGate,SessionMessageService.e1e2abort}.test.ts`（stopGovernanceChild 形状）；⑧ `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（nodeActivity/coerceNodeActivity/deriveNodeActivity 消费）；⑨ **module12 `src/domain/state.ts` 交叉登记（授权归 §4.1 / f27 owner + AUTH-UI，不在 §4.2.1 cherry）**。**module12 归 §4.1 / f27 owner 令牌** | 主线程 | 补列后 WP3/WP4 方可开工 |
| M2 | f27 四锚 append：F3 改单按钮/subtree、V10.3 冻结 UI ERRATA；**run/turn ERRATA：terminalFacts = sessionId 键 + runId 有效性门（7 点）、`usageInstances` reuse instance（无 occurrence 节点）、归档保留旧 turn**；**v13：`nodeActivity` 投影（waiting_children）/ rootPhase 消费 / T13** | f27 owner / 主线程 | V5/WP9 前完成 |
| M3 | f34 四锚 append/ERRATA：N7 可退役、N6/N13 维持待裁、**C-f34-3 双态**、T3-5 四覆盖重算、JOINT-F34、`eng_terminate.md` superseded；**guard 只终止 run；root record run 级；M13 `TerminalRecord` run 级**；**v13：f34 不消费 waiting_children（边界：树级活动/等待由 cherry `subtreeActivity` 门负责）；f34 `_candidate` 仍只判自身 busy，idle 父不仲裁**；**重开点（逐字）**：`f34 tasks.md:585`（T3-5 已闭合行）、`f34 tasks.md:670`（C-f34-3 已闭合授权口径行）、`f34 spec.md:203`（C-f34-3 未达成/证据行）；**root 契约 38/38（2.0.0）** | f34 owner / 主线程 | V3/WP8 前完成 |
| M4 | `current-note.md` G2 同步 | 主线程 closeout | 子代理只读；本叶不写 |
| M5 | f39 授权记录 `ledger/authorization.md` 落盘 | 主线程/G-CHERRY | 与 spec §十三 一致 |
| M6 | f27 run/turn ERRATA 与 module12 树/归档改造授权 | f27 owner / 主线程 | WP9 前完成 |
| M7 | f34 guard run 级 record ERRATA + C-f34-3 重算 | f34 owner / 主线程 | WP8 前完成 |
| M8 | **f14/F19 状态机 owner ack**（`deriveProjections` 签名不变；`deriveNodeActivity`/`coerceNodeActivity` 独立） | f14/F19 owner / 主线程 | W0 冻结前 |
| M9 | **W0 冻结前确认 P2-1/P2-2/P2-9 已清**（nodeActivity 载体 / coerceLegacyState / data-node-activity） | 主线程 | W0 冻结前 |


## 2026-11-07 05:xx 现状对齐（W7 部分）

- T10 run-state / T11 / T13 B级 / T13 root级 / LIVE-1/2/3 经 F40 适配器 PASS；证据 = 	est_reports/f39/w7/fix_20261106/runstate_20261107/**。
- T10 主进程 runId 逐字一致 = **未完成/当前不可判定**；runId parity 任务因 live 探针直跑卡死被取消，无适配器证据；见 note 2026-11-07 段与 .trae/documents/20261107_模块0_f39runId探针卡死事故.md。
- cherry renderer-browser / web typecheck 默认 1024MB BLOCKED；人类已批准 1536MB 复跑，尚未执行。
- f39 未闭合；W7 不能据旧证据判全绿。

## 2026-11-07 06:xx T10 parity 重跑与 heavy

- **T10 main runId 逐字一致 = PASS**：F40 `adapter_t10_parity_r1`，29.379s，4 samples exact，`mismatches=[]`；值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2`；red-first `T10_runid_parity_dom_vs_main` non-tautological。
- **T11**：本次 `T11_turn1_origin_nodes=false` 为 D-T3 fixture（current scene 仅 root；archive history=11）；前次 T11 PASS 仍有效；须专用 turn1→turn2 重跑，不得判产品红。
- **D-T1**：探针 value=FAIL / exit 0 → 适配器 PASS 不一致；须修 oracle→exit code 映射后才能作为整体 PASS 证据。
- **T13/LIVE2/LIVE3 = PASS**（本次样本）。
- **Heavy 1536**：renderer-browser 3/4 PASS；`R4Integration` BLOCKED(resource)（≈1529MB）；`typecheck web` BLOCKED(resource)（≈1631MB，4 次）；不升 1536、不写 PASS。
- 证据：`test_reports/f39/w7/fix_20261106/runid_parity_20261107/adapter_t10_parity_r1/**`、`.../rb_1536_split/**`、`.../typecheck_web_1536*/**`。

## 2026-11-07 09:2x L-4 T11 专用重跑 / D-T1 / heavy

- **四锚已读**：spec / topology / tasks / checklist + note（2026-11-07 09:2x，dev-45）。
- **preflight 45 = PASS**：F40 适配器 4.396s；dev-45 pid 13256；avail 15852MB；证据 `test_reports/f24gb/live_window/preflight_45.json`、`.../preflight45_20261107/**`。
- **D-T1 = 已修复（红先证）**：新增 `oracle_exit_mapping.py`（PASS 0 / FAIL 1 / UNDECIDABLE 3 / BLOCKED 3）；两探针改为 `exit_code_for`；未过红先证/自检降 UNDECIDABLE。`dt1_redgreen_20261107` PASS 0.583s（RED=AssertionError / GREEN=PASS / WIRING=PASS / non_tautological=true）。反向：`parity_rerun_20261107` value=UNDECIDABLE → exit 3 → 适配器 FAIL（非伪绿）。
- **T11 专用 = PASS**（`t11_dedicated_20261107_r2`，18.772s，12/12 checks）：turn1 origin `msg_1b16da149001YfWmZ1qWo4t1fi` points=[root,B,C]；turn2 reuse `reuse:msg_1b3a085e4001eDeKmCEb5K3CyD:B`，usageOrigin == archive.currentOrigin；无重复 id；history=13；red-first non-tautological；selfcheck PASS。r1=UNDECIDABLE 为新 oracle 读错层级（测试缺陷，非产品红），已修。
- **T10 parity 旁证 = UNDECIDABLE（D-T4 采样）**：parity rerun 仅 1 sample、main_run_id=null；T11 子检查 11/11 true；历史 T10 parity PASS 保留，不判产品红。
- **Heavy**：renderer-browser 3 项 1536 复跑 PASS（18.575 / 15.412 / 4.824s）；R4Integration BLOCKED(resource)（child 1517.672 + adapter 27.492 > 1536，orphans=[]）；typecheck web 未复跑、保持历史 BLOCKED（≈1631MB，无 2G 审批）。
- **证据**：`.../dt1_redgreen_20261107/**`、`.../t11_dedicated_20261107_r2/**`、`.../parity_rerun_20261107/**`、`.../rb_1536_rerun_20261107/**`、`.../rb_R4_1536_rerun_20261107/**`。
- **状态**：T11 行可更新为「专用重跑 PASS」；f39 未闭合；G2 归主线程。

## 2026-11-08 PL-REC D-PL-2：V1/V2 人类确认终态（append-only）

> 性质：**只追加**；不改 v1–v15 正文与三值。落账 = `note.md` 2026-11-08 段 + `checklist.md` 2026-11-08 段 + `decision_reconciliation/pl_record.md`。**不写 current-note / public / 产品码 / rules；不宣称 f39 闭合。**

| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| PL-REC | — | `general` | 落账 D-PL-2（f39 V1/V2 人类确认终态）+ D-PL-3（f25 C4-8） | 6 锚 append + DECISION_ALIGNMENT + pl_record | `.trae/specs/{f39,f25}/**` + `decision_reconciliation/**` | 由拉起方从 task 结果回填（本叶不可见） | 已完成（文本落账）；不宣称闭合 |

- **D-PL-2**：人类 2026-11-08 确认 **f39 V1/V2 终态**。
  - V1 = `f39-v1-cluster-actions-2.0.0-20261105`（契约冻结 [V]）；V2 = `f39-v2-kernel-affected-ids-20261105`（核授权 [V]）。
  - 治理账本 `awaiting_human` → **人类确认终态**（确认动作归人类；本叶只落账）。
- **不变**：W1-12/13/16/17/18/19/20/23/24/25 残余、GN-004、f39 整体 [V]、G2 均不变；**V1/V2 确认 ≠ f39/W1 闭合**。
- **证据引用**：`ledger/authorization.md`（V2-1/V2-2）、`ledger/w1_closure_ledger.md`（W1-01b / W1-22 原文保留为测量时点）、`ledger/w7_4_live_brief.md`（T10 整条 PASS，仅该案）。
- **回退点**：删除本节 + note 2026-11-08 段 + checklist 2026-11-08 段 + `DECISION_ALIGNMENT §十一` + `pl_record.md`；v1–v15 与产品/契约不动。

# f27 集群树：修复与测试融合路线（merged_plan）

> **V10.3 冻结覆盖（2026-10-23）**：本文件原以 V4 融合稿为视觉冻结门；该口径已 superseded。当前视觉/交互基线与生产工作分解以 `test_reports/f27/redesign/v10.3-frozen/` + `20261023_模块0_V10.3冻结与W1β波次重排.md` 为准。P0 根因与 R1→R4 修复顺序仍有效。

> 合成输入：`state_projection.md` / `semantics.md` / `test_coverage.md` + `20261022_模块0_f27集群树视觉交互重构.md`。
> 性质：只读合成，未改生产代码。证据统一用 `文件:行号`；同一根因只保留一处主证据。
> 口径：**P0 = 语义/正确性错误，必须先修**；**P1 = 可信度/可读性缺陷**；**样张缺口单列**，不混入生产缺陷。
>
> **补记（2026-10-22 同日）**：本文件写成时 V4 尚未落盘；后完成 `v4-merged/index.html`，但 **V10.3 已冻结并取代 V4**（2026-10-23）。§0/§7.0 的“V4 未建”为当时事实；现行视觉门只看 `v10.3-frozen/`。

---

## 0. 结论与总量

- **P0 = 13 项：12 生产缺陷 + 1 测试体系缺陷**（P0-1~12 生产，P0-13 测试）。
- 修复顺序固定：**状态真相 → 终止语义 → 回合/治理 → 视觉/交互**；测试体系不是最后一步，而是每步的准入条件（先红后绿）。
- 样张现状：`v1-eukaryon` / `v2-garden` / `v3-orbit` / V4 融合稿均为历史；**V10.3 已冻结为唯一视觉/交互参考**（`v10.3-frozen/`）。**缺的是契约字段冻结与机判矩阵，不是视觉方向缺失** —— 因此本轮 P0 主要是生产缺陷，不是“样张没做”。
- 生产改动边界：**非视觉 P0（状态/终止/回合/治理）不依赖视觉方向**；**视觉实现以 V10.3 冻结为准，不再等 V4**。人类第 14 条“先样张后改生产”按 V10.3 冻结 + R0→R5 执行（见 §8.3）。

---

## 1. P0 根因（去重后）

### 1.1 状态真相（P0-1 ~ P0-6）

| ID | 根因（一句话） | 主证据 | 性质 |
|---|---|---|---|
| **P0-1** | 桥侧把“出生后的第一帧 idle”当回合完成：birth 时 `:241` 伪造喂入 busy，但**不写 `_seen_busy`**；首帧 idle 分支于是 `settle_session('succeeded')` 并合成 `subagent-finish completed` | `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:222-251`（`:241`）、`:253-294`（`:258-259`、`:263`、`:280-282`、`:286-294`）；代码注释 `:110-112` 与实现相反 | 生产缺陷 |
| **P0-2** | 渲染侧 finish 状态 **fail-open 到成功**：`undefined`/`running`/词表外 token 一律 `DONE` | `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts:417-426`、`:450`；孤儿归位 `:475-505`、`:918-927` | 生产缺陷 |
| **P0-3** | 主进程 task 核态对账“不在 busy = succeeded”：父侧守卫返回 `null` 即默认成功；DB-only 新行真实走此口 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4139-4152`（守卫 null 分支 `:4043-4081`）；调用方 `src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts:55-90` | 生产缺陷 |
| **P0-4** | restored 帧携带的权威状态被“同 topic 已有块”早退整体丢弃，旧 `done` 继续生效 | `subagentCallbacks.ts:731-740`（早退，同时挡住 `:894-902` 的 reconcile）；权威戳 `EurekaAgentService.ts:6250-6274`、`:6328` | 生产缺陷 |
| **P0-5** | “缺席/未知 = 成功”：topic `loading=false → succeeded`、`session.idle → succeeded`、未登记默认 `requested`（冷启动目标应为 `unknown`） | `src/renderer/src/services/subagent/subagentState.ts:224`、`:299-301`、`:462-466` | 生产缺陷（潜伏写面，当前无生产调用点，但被测试固定） |
| **P0-6** | 终态不可逆且**静默吞证据**；`asOf` 不比较，陈旧 `done` 可把新 `running` 洗成 `succeeded`；真终态后连权威反查也跳过 | `subagentState.ts:536-548`；`modules/模块0_核适配层/u0_subagent_state.py:385-395`；`useRunningDelegatedSessions.ts:66-69` | 生产缺陷 |

> 主链最小序列：`session.created → start → 出生 idle → finish completed → DONE → succeeded → completed`，此后真实 `busy` 到达也只能静默 `return cur`（`subagentState.ts:536-548`）。**不是闪一下，是整轮锁死。**

### 1.2 终止语义（P0-7 ~ P0-8）

| ID | 根因 | 主证据 | 性质 |
|---|---|---|---|
| **P0-7** | “人类终止”是猜的：核 `source='interrupted'` 同时覆盖人类点停/父运行被打断/引擎中断，合成器把非 `engine` 一律当 `human_aborted`；数据模型无 actor/cause/confirmedAt | `u0_task_subagent_synthesizer.py:179-186`；`opencode/packages/schema/src/cancel-reason.ts:7-26`；`opencode/packages/opencode/src/session/run-state.ts:151-159`；无理由路径 `EurekaAgentService.ts:4850-4868` + `u0_kernel_adapter.py:907-921` | 生产缺陷 |
| **P0-8** | 终止/理由/续跑/起搏以**父会话 user message** 注入：F34 自动兜底、树内“留言”、根会话起搏；且默认 `delivery=steer`，会改写正在跑的父回合 | `f34_eureka_guard.py:709-730`、`:732-827`、`:967-984`、`:898-912`；`f34_hang_guard.py:1910-1926`；`ClusterTreeIso.tsx:158-200`（`:175`）；`EurekaAgentService.ts:5035-5087`（`:5062`）；`opencode/packages/protocol/src/groups/session.ts:205-215`；`opencode/AGENTS.md:159` | 生产缺陷 |

### 1.3 数据/交互（P0-9 ~ P0-12）

| ID | 根因 | 主证据 | 性质 |
|---|---|---|---|
| **P0-9** | 无回合边界：树 = 会话全生命周期子代理；现成回合键 `block.messageId = round_<msg>` 未消费；`listChildSessions` 不返回 `created_at`；BFS 64 节点**静默截断** | `useChildSessions.ts:27,32-47`；`SessionService.ts:531-562`；`sessions.schema.ts:8-56`；`useDelegatedSubagentBlocks.ts:12-35`；`clusterTree.ts:63-83`；`ClusterTreeTrigger.tsx:219-236`（`:227` 静默挂根）；`newMessage.ts:59-69,170-199`；`packages/shared/projection/index.ts:86-94` | 生产缺陷 |
| **P0-10** | 治理聚合未实现，且 VM 层丢弃 `governance_type`；治理节点按 depth 平铺 | `clusterTree.ts:63-75`；`ClusterTreeTrigger.tsx:225-232`；`subagentSpec.ts:127-131,321-334`；`ClusterTreeIso.tsx:473-489` | 生产缺陷 |
| **P0-11** | 视觉编码把**状态名与桶名混用**：`Cube` 写入原始 state，但 CSS 只写 `running/terminated/blocked/unknown`；`terminated` 是桶名不是状态 ⇒ 永不命中，**failed/cancelled 也渲染成实心暖白**；requested/spawning/settling/succeeded 同落默认实心 | `ClusterTreeIso.tsx:71`（写原始 state）、`:641-698`（默认填充 `:647-655`，running `:657`，`terminated` `:665`，blocked `:674`，unknown `:683`）；`:34-41`；`:566-588` | 生产缺陷（视觉语义） |
| **P0-12** | 无全屏/无自适应/无 zoom·pan·fit：面板 380px 写死、布局常量写死、舞台高度上限写死；大 N 退化为行列表；标签恒显 | `ClusterTreeTrigger.tsx:329-338`；`ClusterTreeIso.tsx:466-467,590-604`、`:247-289`、`:712-729`；`clusterIso.ts:13-19`；`:32,372,424-455` | 生产缺陷 |

### 1.4 测试体系（P0-13）

| ID | 根因 | 主证据 | 性质 |
|---|---|---|---|
| **P0-13** | 测试**反向锁定缺陷 + 选择性假绿**：① 出生 idle⇒completed 被写成期望；② 无 status/词表外 finish⇒DONE 被写成期望；③ 组件测试只注入静态 state，从不经过桥→主→registry；④ 性能用中位数/50ms/最好一次隔离跑冒充 C1；⑤ F4 把“父会话 user 消息命中”当通过；⑥ MDLT 只打印不断言；⑦ 已知红未纳入闸门 + 占位测试 | `test_u0_task_subagent_synthesizer.py:282-289`；`R18J2OrphanFinishBuffer.test.ts:145,163-195,307-311`；`SubagentBlockPersistIdempotency.test.ts:191,197,205`；`ClusterTreePanel.f27b1.test.tsx:39-58`；`ClusterTreePanelF6.f27f6.test.tsx:74-75`；`F6_DECISION.md:27` vs `final_all_browser4.log:11` vs `f6_c1_final_c.log:8`；`checklist.md:171` + `tasks.md:194`；`cdp_open_tree.py:26-31`；`vitest.config.ts:305` + `Fva2B3UnknownRunningEdge.test.ts:26-57`；`subagentStateWiring.test.ts:239-242` | 测试体系缺陷 |

---

## 2. P1 根因（去重后）

| ID | 根因 | 证据 |
|---|---|---|
| P1-1 | 呼吸态计数取**全局 registry**（跨会话/跨回合），不是当前树 | `ClusterTreeTrigger.tsx:177-183` |
| P1-2 | 无父节点静默挂根；空 `childSessionId` 的 block-only 委派被静默丢弃 | `ClusterTreeTrigger.tsx:224,227` vs `clusterTree.ts:158-160` |
| P1-3 | 上下栏零信息文案 + 统计只显示 4/7 桶（隐藏 blocked/requested/unknown） | `ClusterTreeIso.tsx:459-463,493-498`、`:43-50,346-362` |
| P1-4 | 标签恒显，无 off/hover/on；hover 无运行时长/工具量/最后命令增量 | `ClusterTreeIso.tsx:247-289,712-729,263-275` |
| P1-5 | 大 N 退化行列表；标签碰撞兜底为“向下找 24 行” | `ClusterTreeIso.tsx:32,372,424-455`；`clusterIso.ts:142-157` |
| P1-6 | 状态色仅 5 图例/9 态，running 与 completed 同色 | `ClusterTreeIso.tsx:34-41,566-588` |
| P1-7 | 根会话“起搏”也是 user prompt 注入 | `f34_eureka_guard.py:898-912` |
| P1-8 | 样张与实现终态词表不一致：样张 `cancelled + human_aborted`，实现落 `failed(human_aborted)` | `v3-orbit/NOTES.md:141` vs `EurekaAgentService.ts:4901-4909` |
| P1-9 | F6 性能口径不一致：中位数、50ms 预算、隔离跑替代合并跑 | `final_all_browser4.log:11`；`f6_c1_final_c.log:8`；`F6_DECISION.md:27`；`ClusterTreePanelF6.f27f6.test.tsx:74-75` |
| P1-10 | MDLT 探针 print-only、toggle 反向、硬编码 baseline 端口、无 deadline | `cdp_open_tree.py:12-13,26-31`；`cdp_send_prompt.py:46-51`；`cdp_terminate.py:13-14,27-38` |
| P1-11 | 占位测试 `expect(true).toBe(true)`；已知红未纳入闸门 | `subagentStateWiring.test.ts:239-242`；`Fva2B3UnknownRunningEdge.test.ts:26-57` + `vitest.config.ts:305` |
| P1-12 | Trigger 测试直接 `apply registry`，不证明真实事件源 | `ClusterTreeTrigger.test.tsx:237-291` |
| P1-13 | 冷启动默认 `requested` 而非 `unknown`，与“未水合”不可区分 | `subagentState.ts:462-466` |

---

## 3. 样张缺口（不是生产缺陷）

| ID | 缺口 | 证据 | 处理 |
|---|---|---|---|
| G-1 | 治理折叠摘要未定义“最新活动”与相对/绝对深度口径 | `v3-orbit/NOTES.md:130` | V4 冻结 `latestActivityAt` + `maxDepthRel/Abs` |
| G-2 | 终止回执只是叙事对象，字段与不变量未冻结 | `v3-orbit/NOTES.md:199-206` | V4 按 §8 F3 冻结 `TerminationReceipt` |
| G-3 | 样张终态词表与实现不一致（`cancelled` vs `failed`） | `v3-orbit/NOTES.md:141` vs `EurekaAgentService.ts:4901-4909` | 随 P1-8 一起冻结 |
| G-4 | 大 N 标签碰撞兜底承认未解 | `v3-orbit/NOTES.md:304` | V4 必须给出 LOD/抽稀口径 |
| G-5 | 样张没有机判 JSON 矩阵，三稿对比会退化成观感记忆 | `test_coverage.md §5.2` | 试玩前先跑机器矩阵（§7.0） |

> 样张**已覆盖**：回合收纳、治理聚合、全屏、标签策略、终止回执形态。故不得以“样张没做”解释 P0-9/10/12。

---

## 4. 修复顺序、依赖与批次

> **V10.3 覆盖（2026-10-23）**：本节批次/R4 视觉门为旧 V4 计划；现行执行顺序、W1-β 拓扑与 R2∥R3 并行以 `20261023_模块0_V10.3冻结与W1β波次重排.md` + `w1b_topology_reoptimization.md` 为准。R4 不得再以“V4 批准”为门，已由 V10.3 冻结替代。

| 批次 | 内容 | 为什么必须在此位置 | 退出门槛 |
|---|---|---|---|
| **R0 冻结点** | 冻结 §8.1 契约与判据；把 §6 测试改为**当前代码必红**的基线 | 没有红基线，后续任何“绿”都可能是 P0-13 的假绿 | 每条新/改用例有 RED 证据（期望 `AssertionError`） |
| **R1 状态真相** | P0-1 桥出生 latch；P0-2 finish 证据门；P0-3 主进程 idle→unknown；P0-4 restored 消费权威状态；P0-5 缺席不推导成功；P0-6 terminal/reopen/asOf | 所有下游（树、统计、委派区、终止）都读 registry；先改 UI 等于给错误状态换皮 | A1~A7、B1/B4（MDLT）绿；出生窗口永不出现 completed |
| **R2 终止语义** | P0-7 actor/cause/confirmedAt 回执；P0-8 拆除两条 user message 注入 + `delivery=steer` 风险；**H1=A / H2=E：人类终止 = 原子终止帧（cancelled + 父级 terminal 投影同帧）** | 依赖 R1 的“终态必须带证据”模型；否则回执仍会被假 `succeeded` 抢先 | A9、B2/B3（MDLT）绿；父会话 `role=user` 差集 = 0；prompt calls=0 |
| **R3 回合/治理** | **H3=D：`originInputId` 因果原点（不存 `turnKey`）** + 归档 VM + 截断可见；P0-10 governance group VM（`gov:${originInputId}`）+ 主树锚点 | 回合是视图投影，不是存储实体；治理分组跟因果原点；两者都依赖 R1 的稳定节点状态 | A10/A11、B5/B6（MDLT）绿 |
| **R4 视觉/交互** | P0-11 状态/桶词表分离；P0-12 全屏/自适应；P1-3~6 信息与标签 | 视觉依赖 R3 产出的 origin/gov/bucket 字段；V10.3 已冻结，不再等 V4 裁决 | V10.3 冻结：A8/A12/A13、B7（MDLT）绿；人类只做观感裁决 |
| **贯穿** | P0-13 重写测试、MDLT 判据化、性能口径、闸门纳入已知红 | 不是阶段，是准入条件；R0 立红，R1~R4 逐步转绿 | 双通道全绿 + 无选择性跑 |

**依赖理由（一句话版）**：状态真相是唯一状态源；终止语义建立在“终态可证”之上；回合先于治理（分组键）；视觉最后（消费全部 VM 且需人类方向）。**任何“先修视觉让画面看起来对”的路径都被否决。**

---

## 5. 最小但充分的测试矩阵

> **V10.3 覆盖（2026-10-23）**：本节门禁顺序与“V4 冻结/短验”表述作废；现行视觉门 = `v10.3-frozen` 冻结件，R4 不再等待 V4。测试方法仍按通道 A/B 双通道执行。

### 5.1 通道 A（单测/契约/对抗；Vitest Browser/Node + Python）

> 统一要求：每条先有 RED（反事实断言，期望 `AssertionError`），再有 GREEN；不得追加“记录型”用例充数。

| ID | 落点 / 类型 | 触发路径 | 机判（GREEN 目标） | 红先证（当前代码） | 器械自检 |
|---|---|---|---|---|---|
| **A1** | `test_u0_task_subagent_synthesizer_f27.py`（Py 单测） | `consume(session.created)` → `consume(session.status idle)`，中间无 busy | 第二帧无 `subagent-finish(completed/failed)`；桥状态 ∉ `{succeeded,failed,cancelled}` | RED：断言 `status=='completed'` 当前通过；GREEN：`not completed` 当前失败 | `out1` 恰 1 条 start；`_started` 含 child；`_seen_busy` 不含 child |
| **A2** | `subagentState` 单测（TS） | `busy → block done → busy`；`running ← stale done (asOf-10min)` | 第二次 busy 必须 fail-loud 或凭证据 reopen 并留痕；旧 done 不得覆盖新 running；**不得静默保持 succeeded** | RED：`state==='succeeded'` 当前通过；GREEN：`toThrow`/`running` 当前失败 | 第一步后 `running`、第二步后 `succeeded`；两次 asOf 可读出 |
| **A3** | `subagentState` 单测（TS） | `stateFromTopicLoading(false)`；空 registry + `session.idle`；未登记 `project()` | 均不得 `succeeded`；冷启动不得把 `requested` 当真实态（目标 `unknown`） | RED：`stateFromTopicLoading(false)==='succeeded'` 当前通过；GREEN：`not succeeded` 当前失败 | `mapKernelEvent` 非 null；registry size 0；初始态可读 |
| **A4** | `F27FinishStatusDefault.test.ts`（callback 单测） | start 建块后依次 finish：`undefined` / `running` / `已闭合` / `completed` / `failed`；另一组先 busy 再 completed | `undefined/running/已闭合` ⇒ `UNKNOWN`；`completed` 仅在先有 running 证据时 DONE；`failed` ⇒ FAILED | RED：`'已闭合' → DONE` 当前通过；GREEN：`not DONE` 当前失败 | start 后块存在；`smartBlockUpdate` 调用 ≥1；finish 路由确实发生 |
| **A5** | `F27RestoredAuthority.test.ts`（callback 单测） | 已有同 child 历史 `done` 块 + `subagent-start {restored:true,status:'running'}` | 即使不新建块也必须消费 `status` 并驱动 `running`（或显式 `unknown`/拒绝），不得保持 `succeeded` | RED：`state==='succeeded'` 当前通过；GREEN：`not succeeded` 当前失败 | `hasRestoredBlockInTopic` 命中 >0；块数 1；早退日志可见 |
| **A6** | `F27FinishBeforeStart.test.ts`（callback 单测） | finish 先到 → start 后到；另测 `correction:true` 但无 `cause` | 建块后不得 DONE（应为 `UNKNOWN`）；无 cause 的 correction 不得伪造 `cancel_reason` source | RED：`block.status===DONE` 当前通过；GREEN：`UNKNOWN` 当前失败 | finish 前块数 0、start 后 1；`orphan finish consumed` 日志命中 |
| **A7** | `ClusterTreeStateIntegration.f27.test.tsx`（集成，缺口核心） | 真 registry + `useDelegatedSessions` + `buildClusterTree` + Panel，注入 `start → idle → busy → finish` 序列 | 0.5s 内 `bucket !== completed`；只有 `busy` 之后才允许 `running`；`completed` 只由 `succeeded` 派生 | RED：当前首帧 idle 后即 `completed` | 订阅触发次数 >0；`stateOf` 真调用（非夹具常量）；节点与 registry id 映射成功 |
| **A8** | `ClusterTreeBirthF27.test.tsx`（browser） | VM = root + requested + spawning + succeeded + failed + cancelled | 存在 `data-iso-bucket`；requested/spawning/failed/cancelled 的 fill **不等于** completed；completed 只由 succeeded 渲染 | RED：`requestedFill === succeededFill` 当前通过；GREEN：`not equal` 当前失败 | 6 节点 `querySelectorAll` 命中；`getComputedStyle` fill 非空；禁 jsdom |
| **A9** | `ClusterTreeTerminationReceipt.f27.test.tsx`（契约/边界） | 真 hook + IPC mock：无理由终止；有理由终止；subtree | 请求含 `reasonText:null`；回执 `actor/cause/confirmedAt/evidence` 齐备；主进程路径对 `/api/session/*/prompt` 调用数 = 0 | RED：当前只有 `failed(human_aborted)`、无 actor、且树内留言走 prompt；GREEN 断言失败 | IPC 恰好 1 次；ledger/receipt 计数 1；prompt spy 计数可读 |
| **A10** | `clusterTree.turns.test.ts`（纯函数） | 两原点 fixture；live-id 与 `round_` 混用；DB-only 行；65+ 行 | H3=D：以 `originInputId` 分组；归属 = spawn 原点；`unassigned` 显式计数；`olderCount` 可见；不存 `turnKey` | RED：当前 VM 无 origin 字段；GREEN 断言失败 | fixture 节点数对账；每个已归属节点 `originInputId` 非空 |
| **A11** | `clusterTree.governance.test.ts`（纯函数） | governance_type = homura/gn004/geass，深度 1/2/3，含业务父 | group 成员 = `origin==='governance'`；主树无治理节点但有锚点；`maxDepthRel ≤ maxDepthAbs`；业务/治理解耦计数；unknown 不归 Homura | RED：当前无 group、`governance_type` 丢失 | 三家族均出现；`memberCount===memberIds.length`；业务树前后快照一致 |
| **A12** | `ClusterTreeViewState.f27.test.tsx`（browser） | normal 380 / hover / fullscreen（API + 回退）/ Esc 退出 | 非全屏默认可见标签 = 0，hover = 1，移出 = 0；全屏默认显示；退出后 view 深等；380 无横向溢出 | RED：当前非全屏可见标签 >0；GREEN：`===0` 当前失败 | `fullscreenchange` 或回退标志；computed opacity/visibility；rect 非 0；offset 端口 |
| **A13** | `ClusterTreePanelF6.f27f6.test.tsx`（**重写**性能） | N=1001，Panel 全路径与 Viewport 分开；3 次独立跑 | p95 ≤ 16.7ms（C1-strict）；mount 有上限；合并跑与隔离跑同时记录，不得替代 | RED：合并跑 38ms 下断言 p95≤16.7 当前失败 | 运行 id、include 清单、act 警告计数、样本数全部落盘 |

### 5.2 通道 B（MDLT：真实 dev + 提示词注入 + 时间序列）

> 公共约束：单轮 ≤5min；`EUREKA_SPECTRUM_OFFSET` 本实例口；禁连 baseline 9333；探针带 deadline、无窗旗标；每条断言前先证观测动作发生；0 命中 = 当前不可判定，不得报产品红/绿。

| ID | 探针 / 场景 | 触发路径 | 机判 | 红先证 | 器械自检 |
|---|---|---|---|---|---|
| **B1** | `mdlt_cluster_state_matrix.py` / S01 | 根会话提示词拉起 A(sleep 3)、B(print)、C(sleep 90)；t=0.25/0.5/1/2/5/15s 采样，或 250ms×30s | 每个 child **首次 completed 之前必须出现过 running 或核 busy**；完成前 `completed` 计数 = 0；`stats` 守恒 | RED：断言“t=2s 全部 completed”必须失败；若通过 = 探针恒真 | 注入文本核侧可检索；节点 id ↔ 核 session 映射；offset 端口 + PID owner；时间戳可复算 |
| **B2** | `mdlt_parent_receipt.py` / S05+S07 | A/B 完成、C 运行中，无理由终止 C；终止前后拉父会话 message 列表 | 父 `role=user` 差集 = 0；父 turn 继续（无 abort）；C = terminated；A/B = completed；回执只走工具结果/隐藏通道 | RED：断言“父 user +1”必须失败；断言“父 turn aborted”必须失败 | 父 message 前后计数；`task part.metadata.cancelReason`；DOM 回执与聊天区分离 |
| **B3** | `mdlt_fast_terminate.py` / S04+S06 | 无理由终止；500ms 内双击/重复确认；subtree；已终止节点再点 | 每个目标回执恰好 1；第二次幂等 no-op/disabled；`interrupt` 恰 1 次；terminated 只加 1；`reasonText=null` 且文案“人类终止（无理由）” | RED：断言“回执=2”或“reason=timeout”必须失败 | 按钮 disabled/busy；ledger 计数；子会话终态时间戳；回执 JSON 字段 |
| **B4** | `mdlt_reload_state.py` / S03+S13 | 运行中 Ctrl+R；重启 dev 后立刻开树；0/100/500ms/1s/3s 采样 | `timeOrigin` 变 + `nav_type=reload`；水合 ≤3s 内 running 恢复；冷启动不得 `completed`，未水合为 `unknown` | RED：断言“reload 后全 completed”必须失败；断言“冷启动 0 节点”必须失败 | `timeOrigin` 前后值；`registry.size`；节点锚点 >0；核 session 集 |
| **B5** | `mdlt_turn_archive.py` / S08+S14 | 回合 1 产 X；回合 2 不产子代理；开树→归档→切回→reload→回合 3 | 当前视图不含 X；归档含 X 且只读；两回合节点 id 集交集为空；overlay 不挂未知 id | RED：断言“回合 2 含 X”必须失败；断言“归档可终止”必须失败 | 回合 id/`data-round`；归档节点命中；终止按钮 disabled；reload 后分组一致 |
| **B6** | `mdlt_governance_depth.py` / S09 | 造/复用 Geass/Homura/GN-004，深度 1/2/3 | 治理节点不在主树；聚合入口恰 1；折叠显示数量/状态/最大深度；展开计数 = 核治理会话数；业务 stats 不含治理 | RED：断言“治理节点在主树”必须失败；断言“计数 ≠ 核数”必须失败 | identity/source；核 session 列表；组内 depth；`data-*` 计数 |
| **B7** | `mdlt_visual_matrix.py` / S10+S11+S12 | large 80+/深 6，全屏进入/退出，hover，380 视口 | `document.fullscreenElement` 翻转；非全屏可见标签 0→hover 1→0；全屏标签策略生效；380 `scrollWidth≤clientWidth`；rendered+omitted=total；标签框两两不重叠 | RED：断言“非全屏标签>0”必须失败；断言“380 横向溢出”必须失败 | computed style；`getBoundingClientRect`；进入前后快照深等；截图尺寸=CSS×DPR；console error=0 |

### 5.3 门禁顺序

1. **R0**：全部新/改用例在当前代码跑 RED，记录命令与输出（无 RED 不进 R1）。
2. **R1 后**：A1~A7、B1/B4（MDLT）绿；**A13 仍红**不算失败（视觉/性能后置）。
3. **R2 后**：A9、B2/B3（MDLT）绿。
4. **R3 后**：A10/A11、B5/B6（MDLT）绿。
5. **样张轨（与 R1~R3 并行）**：V10.3 已冻结，不再走 V1/V2/V3→V4；R4 直接消费 V10.3 契约。
6. **R4（V10.3 冻结）**：A8/A12/A13、B7（MDLT）绿。
7. **双通道全绿**才可进入人类终验；任一通道红/不可判定 = 不得宣称闭合。

---

## 6. 必须重写（不是追加）的现有测试

| 测试/判据 | 为什么必须重写 | 动作 |
|---|---|---|
| `test_u0_task_subagent_synthesizer.py:282-289` | 把“出生 idle ⇒ completed”写成 HARD-1 liveness 期望，直接固化 P0-1 | 反转为“出生 idle 不得 finish”；真实短任务改由父 task part/显式 busy→idle 收口 |
| `subagentState.test.ts:165,201,379` | 把 absence=success（loading=false / session.idle / topic 非 loading）写成契约，堵死 fail-closed | 改为“无证据不得成功”；`unknown→running` 决策显式化 |
| `R18J2OrphanFinishBuffer.test.ts:145,163-195,307-311` | finish 先到 + 词表外 `'已闭合'` ⇒ 新块 DONE 被写成期望 | 反转：无 busy/证据的 finish ⇒ `UNKNOWN` 或隔离；ref-only 不得跨 child 误配 |
| `SubagentBlockPersistIdempotency.test.ts:191,197,205` | 无 `status` 的 finish ⇒ DONE 且 update 字段为 DONE | 同上，缺省 ≠ 成功 |
| `SubagentCallbacks.f20b4framestamp.test.ts:162-163` | 把 restored 历史 `succeeded` 与本回合完成混为一谈 | 加 origin 区分：历史戳不得覆盖现场 |
| `ClusterTreePanel.f27b1.test.tsx` | 静态 `STATES` 输入 + `data-*` 断言，只证明“组件对夹具忠实”，证明不了状态来源 | 拆两层：纯模型保留；新增真 registry + `useDelegatedSessions` + VM 集成（A7） |
| `ClusterTreePanelF6.f27f6.test.tsx` | 中位数 + 50ms 预算 + 单次测量，与 C1 16.7 不一致 | 3 次独立跑 + p95 + Panel/Viewport 分口径 + mount 上限 |
| `ClusterTreeViewport.f27e.test.tsx:216-237` | 性能用例只 `console.info`，断言仅 `domCount>0`，恒真 | 改阈值断言；无阈值标“当前不可判定”，不得计入绿 |
| `ClusterTreeTrigger.test.tsx` | `data-attr` 代替“呼吸”；Entry 直接 `apply registry`，不证明事件源 | 断言 computed `animation-name/play-state/opacity`；真实事件源驱动；补 `prefers-reduced-motion` |
| `ClusterTreeActions.f27f.test.tsx` | `actions` 全 mock，只测按钮编排 | 真 `useClusterTreeActions` + IPC 边界；断言核侧终态、父消息差集、父 turn 连续、收据唯一 |
| `clusterIso.test.ts` | 只测 12 节点数学；无 80+/380/hover/全屏/缩放 | 扩到 80+、深 6、380、标签框与 computed style 对照 |
| **F4 验收判据** `checklist.md:171` / `tasks.md:194` | 把“父会话 kernel user 消息命中”当通过，与人类第 7 条相反 | 作废并留引文；新判据 = 结构化 tool-result、UI 隐藏、`userMessagesAdded=0`、`parentInterrupted=false` |
| `vitest.config.ts:305` + `Fva2B3UnknownRunningEdge.test.ts` | 已知红未纳入闸门，红被正常化；另有 `expect(true)` 占位 | 纳入闸门：修复前 RED、修复后 GREEN；占位删除或标 todo，不计 passed |
| `F6_DECISION.md:27` | 用隔离跑 16.10/16.40 代表合并闸门 38.00 | 更正记录；同一 include 清单、同一提交、合并跑为准 |

**保留并追加**：`clusterTree.test.ts`（纯模型）、`arbitrationState.test.ts`、`clusterActionsContract.test.ts`、`navPath.test.ts`、`ClusterTreeArbitration.f27b6.test.tsx`（追加回合/治理相关断言）。

---

## 7. 三样张 + V4 融合稿的试玩验收（最短路径）

> **V10.3 覆盖（2026-10-23）**：V4 融合稿路线已作废；现行唯一视觉/交互依据 = `v10.3-frozen/`（32/32 哈希冻结，ERRATA 在目录外）。本节仅保留为历史验收方法，不得再作为 R4 门或“三选一”依据。

> 现状：V1/V2/V3 已存在，V4 未建。人类只做机器不可替代的判断；计数、标签可见性、溢出、全屏元素、回执 JSON、节点映射全部机器验。

### 7.0 机器预闸（人类之前，必须全绿）

- 每稿跑 `5 场景（live/archived/idle/large/fullscreen）× 4 视口（1600×980 / 1280×800 / 720×900 / 380×720）`；每组合 1 PNG + 1 JSON。
- JSON 至少含：`nodeCount / labelCount / visibleLabelCount / governance{count,maxDepth,running,completed,terminated} / statusCounts(6桶) / receipt{count,userMessagesAdded,parentInterrupted} / overflow{scrollWidth,clientWidth} / labelBoxes+overlaps / consoleErrors / dpr / scene`。
- 交互机判：非全屏标签 0→hover 1→0；全屏标签显示；退出状态深等；治理折叠计数/深度一致；归档只读；380 无溢出；large `rendered+omitted=total`。
- RED 先证三条：断言“非全屏 visibleLabelCount>0”必须失败；“全屏 visibleLabelCount=0”必须失败；“380 有横向溢出”必须失败。任一通过 ⇒ 探针未命中，判“当前不可判定”，**不得送人类**。
- 器械自检：`data-scene/data-label/data-node-id` 命中 >0；`fullscreenElement` 事件发生；截图尺寸 = CSS×DPR（±1）；无 console/pageerror；`file://` 无外部请求。

### 7.1 人类盲测（约 24 分钟）

- 同一浏览器、同一 1600×980、同一缩放；三稿随机顺序；先不读 NOTES；每稿先“重置”。
- 每稿 8 分钟，固定 8 步，每步只打 1–5 分 + 一个词：

| 步 | 操作 | 只回答 |
|---|---|---|
| T0 | live 静止看 10s | 10s 内能否说出：还活着吗、谁在跑、谁异常、治理是否介入 |
| T1 | 非全屏 hover 两个节点 | 标签是否只在 hover 出现、是否遮挡、够不够读 |
| T2 | 进全屏再 Esc | 是否更沉浸、标签是否默认出现、退出是否回原样 |
| T3 | 切 large（89 节点/深 6） | 规模/深度/宽度是否一眼可读、密度是否可接受、是否卡 |
| T4 | archived 展开历史→只读回放→返回 | 能否快速找到上一回合、历史是否横向堆叠 |
| T5 | 终止 C（先无理由、再有理由） | 是否相信“A/B 继续、C 被人类终止、父线程没被打断”；回执像工具结果还是聊天消息 |
| T6 | 展开治理聚合、按家族筛选、收起 | 折叠信息是否够、展开是否过载 |
| T7 | 缩到 380px | 是否还能操作、标签/按钮/回执是否出界 |

- 规则：每步只记分数+一个词，不写长评；三稿后才看 NOTES；最后 30 秒强制选择“只能留一稿，留哪稿、为什么”。

### 7.2 V4 融合（人类只做 3 个选择）

- 机器先出三稿差异矩阵（默认标签/全屏/回合/治理/回执/380/风险已有列）。
- 人类只决定：① 基底稿；② 治理形态（舱/锚点/平台）；③ 回执形态（抽屉/事件流/单点）。
- 其余按 §8.1 冻结契约合并；**不做第四轮发散**。

### 7.3 V4 短验（约 10 分钟）

- 机器重跑 7.0 矩阵（V4 必须全绿）。
- 人类只回答 5 题：第一眼是否清楚、标签密度是否可接受、全屏是否值得、终止回执是否可信、是否批准作为生产视觉基线。
- 批准后冻结视觉方向 → 进 R4 生产实现；此前不改视觉生产代码。

---

## 8. 样张确认前的冻结项与“不提前改生产”清单

### 8.1 现在冻结（契约/不变量，人类签认；不写生产）

| # | 冻结内容 | 依据 |
|---|---|---|
| F1 | **状态来源阶梯** L0 动作收据 > L1 父 task part > L2 finish 显式终态 > L3 块状态 > L4 核 busy > L5 默认；**任何缺席/不 busy/不 loading 不得产生 terminal**；terminal 必须绑定证据 id；terminal→running 只能凭证据/reopen 并留痕；asOf 单调 | P0-1~6 |
| F2 | **视觉语义契约**：`state → (bucket, semantic class)` 一一映射；`data-iso-bucket` 为机判锚；completed 只由 succeeded 渲染；CSS 不得混用状态名/桶名；failed/cancelled 必须有独立终止形态 | P0-11 |
| F3 | **VM 不变量（H3=D）**：`originInputId`（根人类输入）为因果原点、归属=spawn 原点、unassigned 显式；不存 `turnKey`；`GovernanceGroupVM` G1~G7（origin 唯一、聚合不改树、rel≤abs、锚点）；`TerminationReceipt` R1~R7（confirmedAt 才可终态、无理由=null、只走 terminal 投影）；`ClusterViewState` V1~V6（mode/labels 联动、退出恢复、view 不写数据） | P0-7~10、P1-8 |
| F4 | **F4 旧判据作废（H2=E）**：新判据 = `userMessagesAdded=0` + `parentInterrupted=false` + 原子终止帧（子终态 + 父级 terminal 投影同帧）+ 回执只经 tool-result/terminal frame | P0-8 |
| F5 | **测试闸门纪律**：Fva2B3 必须纳入；删占位；禁止 f27 子集绿冒充全量；性能以合并跑 p95 为准 | P0-13 |
| F6 | **H1~H4 已裁**：H1=A / H2=E / H3=D / H4=A；剩余非 H 项 = 治理节点主树是否留锚点（按 V10.3 G1~G7 执行） | `20261023…md §五` |

### 8.2 样张确认前**不得**改生产

- 任何视觉美学：配色、形状、背景、镜头、动画、面板尺寸 380、`leafGap/depthGap`、标签字体/位置、上下栏文案措辞、全屏 UI 形态、治理舱视觉位置。
- `ClusterTreeIso` 的视觉实现（除 F2 的语义类名/`data-iso-bucket` 最小对齐外，不调样式）。
- 数据库 `turn_key` 迁移、核 `CancelReason.Source` 变更、`public/schema/` 变更（均需 s0601 + 人类批准）。**H3=D 已裁：不做 `turn_key` 落库；H2=E 要求处置父留言 public 契约，R0-3 登记 s0601 前置。**
- **H2=E 已裁：父留言独立入口/`sendParentMessage` 不再作为生产通道；R2-1 以原子终止帧替代，不等待“保留/删除”再决定。**
- 不得以样张的 mock 状态/演示回执证明生产状态链已修。

### 8.3 可在样张确认前开工的部分（建议，需人类确认口径）

- **非视觉 P0**：R1 状态真相、R2 原子终止帧、R3 originInputId/治理纯 VM 派生。
- 理由：样张是 mock，无法验证这些；若等视觉迭代完成再修，P0 缺陷会在真实使用中持续产生假完成/假终止。**建议与样张试玩并行**；V10.3 已冻结，视觉门不再是 V4，非视觉批次按 R0→R1→R2∥R3 执行。

---

## 9. 闭合判据（DoD）

1. P0-1~P0-12 全部有代码修复 + 通道 A/B 绿证据；P0-13 的重写清单全部完成且无选择性跑。
2. 真实 dev 中：spawn 窗口 **completed 之前必有 running/busy 证据**；刷新/重连不把 running 洗成 completed。
3. 终止后：父会话 `role=user` 差集 = 0、父 turn 继续、回执 actor/cause/confirmedAt 可复算。
4. 回合：当前视图只含当前回合节点；历史只读且有界；截断/未归属可见。
5. 治理：主树无治理节点、聚合计数 = 核治理会话数、最大深度正确。
6. 视觉：非全屏标签默认 0、hover 1；全屏显示；380 无溢出；failed/cancelled 不再与 completed 同形。
7. 人类仅在 V4 试玩与最终签收出现；机器可验项不得转交人类。
8. 证据归档：`test_reports/f27/redesign/audit/` 下新增 RED/GREEN 日志、MDLT JSONL、样张矩阵 JSON/PNG、人类裁决记录。

---

## 10. 证据索引（复算入口）

- 状态链：`u0_task_subagent_synthesizer.py:222-294`；`subagentCallbacks.ts:409-467,731-740,894-927`；`subagentState.ts:196-224,536-548,618-625`；`EurekaAgentService.ts:4037-4163,6250-6274`
- 终止链：`f34_eureka_guard.py:709-827,898-912,967-984`；`f34_hang_guard.py:1910-1926`；`ClusterTreeIso.tsx:158-200`；`EurekaAgentService.ts:4850-4868,5035-5087`
- 回合/治理：`useChildSessions.ts:27,32-47`；`clusterTree.ts:63-83,120-130,219-244`；`ClusterTreeTrigger.tsx:219-236,329-338`；`ClusterTreeIso.tsx:34-41,247-289,459-463,493-498,641-729`
- 测试反向锁定：`R18J2OrphanFinishBuffer.test.ts:145,163-195,307-311`；`SubagentBlockPersistIdempotency.test.ts:191-205`；`ClusterTreePanel.f27b1.test.tsx:39-58`；`ClusterTreePanelF6.f27f6.test.tsx:74-75`
- 样张：`v1-eukaryon/`、`v2-garden/`、`v3-orbit/`（V4 待建）；`v3-orbit/NOTES.md:128-159,196-206,304`

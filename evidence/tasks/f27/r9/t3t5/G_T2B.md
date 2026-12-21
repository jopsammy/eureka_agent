# G-T2b · R9 live 前独立审查记录（f27 / W1-β）

> 审查者：GN-004（独立子代理，`task_id = ses_e8350b1b0ffeN233wTTf5OmSwE`，三轮同一会话续接）。
> 审查对象：R9 T3/T4 任何 live 之前的 H（宿主）/ V（module12 view）/ P（探针）交付。
> 本文件为 lead 的**转录与登记**，不替代 GN-004 原文结论；不改任何产品代码。

## 一、轮次总览

| 轮 | 触发 | 结论 | 关键 |
|---|---|---|---|
| **r1** | H/V/P 首次交付后 | **BLOCK**（仅 V2b live 门；产品侧无 P0） | P0-1 诊断环 start 侧不可达（真实 start 帧无 `intentKey`/`parentKernelSessionId`）；P0-2 环证据跨用例泄漏；P1-1~P1-13 |
| **r2** | H 修 P0-1/P1-7/P1-8；P 修 P0-2/P1-1~6/10/13；V 修 P1-11/12/P2-3/4 | **BLOCK**（仍仅 V2b；产品侧无 P0） | P0-1/P0-2 已消除；**新 P0-3**：探针 baseline/环快照取在 `wait_for_idle` 与注入**之前**（上一回合帧落入本用例 scope）；P1-14/15/16/19 |
| **r3** | P 修 P0-3 + P1-14/15/19/16；H 补 r2 留痕 + CP-V §九候选 | **CAUTION-PASS（live 门通过；无 P0/P1，仅 P2 观察项）** | P0-3 已消除；四探针 selftest 全绿；9333 硬拒实测；H 49/49、module12 200/200、tsc 0 |
| **r4** | live 中主进程 carve-out 修复后复审 | **CAUTION-PASS（无 P0；P1 = 第二渲染管线副作用）** | 要求 live 前受控 reload、live 期间零代码改动；**但 r4 后 20:46:55–20:58:14 又改 bridge/main ⇒ 对最终代码失效（无 r5）** |
| **r5** | G-GATE：20:46–20:58 改动逐项定性 + r4 P1 修复 + GUI 契约测试；代码冻结后复审 | **CAUTION-PASS** | 无 P0；**P1-1** = start 在 SSE-bound 会话仍进第二管线（r4 P1 只修一半）；P1-2 = 既有 live 证据早于冻结代码；P2 若干 |
| **r6** | r5 P1-1 最小修（SSE-bound 早退 start；channel-bound 放行）+ P1-D 红先证后复审 | **CAUTION-PASS（代码门无 P0/P1）** | P1-1 已消除；残余 P1 仅“证据版本错位”（冻结前 live 证据不能闭合）；P2 见 `G_GATE.md` §六.2；冻结哈希一致，可进入 live（附条件） |
| **r7** | L-LIVE 后解冻：V3 usage 缺口修复 + f34_t3 诊断/孙辈刷新修复 + 归档 instanceId 分组；最终冻结代码复审（**全新独立 GN-004 会话**） | **CAUTION-PASS**（无 P0；P1-1/P1-2/P1-3 + P2） | 详见 §七（r8/r9 续审） |

## 二、r3 裁决（原文语义）

- **V2a：可跑**。前置：① dev-14 **受控 reload 后**跑 `prelive_gate.py` 并留存指纹（GN 实测 reload 前 `observed / hmr=false / added_n=0`，指纹 `fab5c675…`，reload 后须重取）；② 单次 ≤5min、只跑一个 conductor；③ payload 必须 `composer_ready.idle=true` 且（面板开时）`pre_injection_clean.ok=true`，否则记 `undecidable`；④ V2a 结论**不得外推**为 V2b/V3 证据。
- **V2b：可跑**。条件同 ①–③，另加：⑤ 每例复核 `pre_injection_clean` 与 `ring_scope(scoped_count/excluded_stale)`；⑥ `observed_partial` ≠ 通过，`observed` 也 ≠ 闭合（`product_verdict` 恒 `not_evaluated`）；⑦ 建议先跑 `--case timeout` 确认 ghost 可采样（验证回读后置的时序），再跑全 6 例。
- **V3/V4：受同一 G-T2b 门约束**；V3 另需 usage/archive live（复用工时区间按设计可能为 null，需显式断言 null 分支）；V4 依赖终止链 + f34 T2/T3。

## 三、r3 仍存 P2（不阻断 live，登记待后续批）

1. 用例预算挤压：`idle(≤15s)+window(30s)` 可能吃满 45s，回读仅剩 ~0.5–1s；建议 `observe_budget = min(case_window, remaining-6)`。
2. P0-3 残留 ~40ms 空隙（`pre_tick` → `inject_probe`）；已被 idle + `pre_injection_clean` 双重确认，概率近零。
3. `prelive_gate` 的 `r9_anchor_hits` 仍记录全量 hits（仅信息项）；`hmr_history_not_self_proving:true` 已声明，须先受控 reload。
4. `ghostHover` 旧恒真断言 `withB` 仍在（已被真实 Iso 用例覆盖）；`buildTurnArchive` 不抛仍无测试；`data-r9-node-kind` / `data-r9-turn-visibility` 未落 DOM；`reduced` 不订阅运行时变化。
5. `LEDGER.md` / 变更档的 r2/r3 留痕（本文件 + LEDGER 已补；变更档由主线程在收口时补 rules-6 结果段）。

## 四、本轮 lead 处置登记

| 项 | 处置 | 落点 |
|---|---|---|
| P0-1 | 修 start 侧关联 + start-only（不伪造差值）+ guard 后入环；真实帧形状单测 | `useClusterIntentBridge.ts`、`ClusterTreeTrigger.r9intent.test.tsx` |
| P1-7 | 相位活跃 = 本回合 **running** 子节点（非“存在”） | `ClusterTreeTrigger.tsx`；测试 2 例 |
| P1-8 | 真 hook（不 mock）测试 | `ClusterRootTurnActive.r9.test.tsx` |
| P1-9 | 环只在 guard 通过后记录 | 同上 bridge |
| 契约澄清 | CP-V §九 SUP-R9-08（候选未生效，随 CP-V 总闸呈人类 [V]） | `cp_v/CP_V_ERRATA.md` |
| P0-2/P0-3/P1-1~6/10/13/14/15/16/19 | P 叶三轮修正（probes only） | `P_REPORT.md` §十二/§十三 |
| P1-11/P1-12/P2-3/P2-4 | V 叶修正（view only） | `V_REPORT.md` §七 |

## 五、明确不宣称

- 不宣称 R9-1/R9-2/R9-3/R9-4/R9-5 闭合；不宣称 W1-β 闭合。
- 不宣称任何 live 已执行（V1 是上一轮 baseline 偏差记录；本轮 live 未跑）。
- 不宣称 cherry 全仓 typecheck 绿（HD10：剩 2 条 2026-10-25 基线错误）。
- 不代 R8 / f34 / f36 闭合。

## 六、r4 之后的最终代码（G-GATE 定性，2026-10-27）

r4 于 20:46:13 CAUTION-PASS 后，20:46:55–20:58:14 仍有 bridge/main 改动，r4 对最终代码**不成立**。G-GATE 已逐项定性并补测试（全文/证据 → `G_GATE.md`）：

| 改动 | 定性 | 处置 | 证据 |
|---|---|---|---|
| `readStartHoldMs` + start 延迟消费 | **测试 seam**（无全局 ⇒ 零行为） | 保留 + 边界/同帧消费测试 | `ClusterTreeTrigger.r9intent.test.tsx` seam 两例 |
| `shouldPublishChunkToBus` / `emitChunk` helper | **产品修复**（intent/start carve-out） | 保留 + 主进程 emitChunk 契约测试（SSE 全量 / bus 非文本 / 文本不双发 / U6 不回归） | `EurekaAgentService.R9BusContract.test.ts` |
| `lastProgressAt` | **产品修复**（回合裁剪） | 保留 + 历史 progress 测试 + GUI E2E | `ClusterTreeTrigger.r9phase.test.tsx`、`ClusterTreeTrigger.r9e2e.test.tsx` |
| 诊断环 start-only 合并 | 诊断-only | 保留 | `ClusterTreeTrigger.r9intent.test.tsx` 诊断环两例 |

**r4 P1**（`AgentSessionMessages` 对 ghost-only raw 无早退）已修：U6/terminal 之后、mayConsumeChunk 之前早退 `subagent-intent` / `subagent-intent-cancelled`；`subagent-start` 仅 **SSE-bound** 早退（`getBindingKind==='sse'`；SSE 路径已建块），channel-bound/null 放行（委派块内容帧）。红先证 = 修前 3 failed → 修后 10 passed；r5 P1-1 补丁另有 P1-D 红→绿（SSE-bound start 修前开流 → 修后 11/11）。

> **V2b start-hold 证据口径**：`__R9_GHOST_START_HOLD_MS__` 为测试 seam（缺省零行为）；使用该 seam 的用例必须在证据里标 `start_hold_injected=true`，其 `start_to_dom`（s2d）**不得**当作产品时延 P50/P95（r5 P2-1）。

> **基线偏差登记（不重写历史证据）**：V1/V2a 曾用 baseline 9333/5173 跑 live（HD8 偏差），属 R9 lead 历史；本轮未启动任何实例，r5 不据此判定 live 证据。历史证据复核以 `audit/R9_LEAD_AUDIT.md` 与 [evidence/B8/d1_rejudge/evidence_annotations.md] 口径为准。

## 七、G-T2b r7 / r8 / r9（G2-FIX 批，全新独立会话）

- 审查会话：**GN-004 ses_e7e2092cbffeu5KLjuUkTynsV8**（r7 全新创建，r8/r9 同会话续接；**未复用** r5/r6 的 ses_e8350b1b0ffeN233wTTf5OmSwE）。
- **r7 = CAUTION-PASS**：无 P0；P1-1 投递层（root 收不到孙辈帧）/ P1-2 origin 不可解析吞掉复用实例 / P1-3 unassigned 不可观测；P2-1..P2-7。
- **r8 = CAUTION-PASS**：P1-2/P1-3/P2-1/P2-2/P2-3/P2-6 已消除；**P1-1 部分消除**（consumer 正确、producer 未覆盖实时登记）；新 P2-a/b/c/d。
- **r9 = CAUTION-PASS**：**P1-1 已消除**（闭环 = tap 覆盖嵌套孙辈 + birth/补偿边沿 + consumer 60ms 去抖 reload；dev-14 日志 43/43 出生插入因**既有**唯一冲突识别缺陷失败，实际由首次 session.updated 补偿触发，延迟 1–2s）；P2-a/P2-d 已消除；P2-b/P2-c 残余可接受；新增 P2-n1（既有 isUniqueConstraintError 不看 cause 链，登记残余）/ n2（K3 注释，已修，注释-only）/ n3（K3-c 未覆盖补偿分支，登记）/ n4（文档乱码，已修）/ n5（触发时刻口径，已写入 G2_FIX §六）/ n6（relay 补锚广播，可选残余）。
- **代码门**：通过（module12 208/208 + tsc 0；cherry browser 58/31/63；main 32；typecheck:web 仅 2 条 2026-10-25 基线）。**证据门未过**：本批仍只有通道 A，product_verdict=not_evaluated。
- **重取前置**：V3 origin_kept 判据须按 CP-V S6 校正；f34_t3 窗口/前置 + 新器械判据（不得以 SUBAGENT_MANIFESTED(parent≠root) 计数或子频道 drop 计数判红；改以 birth/补偿边沿、session.updated、renderer onSessionsListChanged 计数 + 重开面板对照为准）。
- r9 之后 EurekaAgentService.ts 仅新增注释（P2-n2），无可执行语义变化；最终冻结哈希见 G2_FIX.md §五。


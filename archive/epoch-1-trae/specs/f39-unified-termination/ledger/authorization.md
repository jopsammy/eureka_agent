# f39 授权登记（authorization.md）

> 与 `spec.md §十三` 对齐；授权只解除「允许进入实现/契约」，不绕过 GN-004 / s0601 / V1 / V2 / V3 / V5。
> 日期：2026-11-05（人类授权）；v6 登记：2026-11-06；v13 更新：2026-11-06（nodeActivity 写面 / treeLegConfirmed / f34 边界 / subtreeActivity IPC）。

| 令牌 | 覆盖 | 签发人 | 约束 |
|---|---|---|---|
| **AUTH-K** | `opencode/**`（WP1：目标 abort `K_target` + **`cancelBackgroundJobs` 沿 session parent 树递归（3 层）** + SDK generate；terminate 仅探针） | 人类 V2 + rules-6 + ledger | 不得手改 generated |
| **AUTH-C** | `public/schema/subagent/**`（cluster_actions + root；**subagent_state 1.2.0（run incarnation + 可选 nodeActivity；waiting_children 是 nodeActivity 值，不是 run 态）**；**subagent_tree 保持 1.0.0**；targetRunId 可选；条件式 MAJOR 2.0.0 / MINOR 备选） | Geass + s0601 + 人类 V1 | CHANGELOG + 消费者审计 |
| **AUTH-CH** | `EurekaAgentService.ts` f39-only 区段 + `sessionStreamIpc.ts` + `preload/index.ts`；**`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`**；**WP8-C 类型投影 / WP8-R record store 区段**；**WP3 subtreeActivity / nodeActivity / activity-scoped 门 / `/children` 兜底** | 人类 AUTH-CH + G-CHERRY 区段令牌 + **G-RUN** | f39-only；f34 交错段另走 JOINT-F34 |
| **AUTH-UI** | `modules/模块12_集群树可视化/src/view/{TerminationModal.tsx,NodeActionPanel.tsx,ReceiptDrawer.tsx,types.ts,index.ts}`、`src/__tests__/**`；**WP9-M12：`src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`modules/模块12_集群树可视化/src/view/rootPhase.ts`（`src/domain/**` = f27 REC 独占）**；`useClusterTreeActions.ts`/`ClusterTreeTrigger.tsx`/`useClusterTerminalFacts.ts`（WP9-F27）；**`cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts`（中央服务；f27 owner + AUTH-UI/V5）**；**nodeActivity/rootPhase/T13** | f27 owner + 人类；**f14/F19 状态机 owner ack** | V5（F3/V10.3 + run/turn 同步）；module12 归 f27；**`src/domain/**` 仅 f27 REC/授权写者** |
| **AUTH-TEST** | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx`（仅终止断言区段）；`.../EurekaAgentService.rootTerminal.test.ts`；`.../clusterActionsContract.test.ts`；`.../{EurekaAgentService.c13ShortCircuit,EurekaAgentService.b6_6StopRetry,EurekaAgentService.e1e2,EurekaAgentService.actorGate,SessionMessageService.e1e2abort}.test.ts` + **b8Coalesce/m13AbortTerminal/terminalFrame/timing/w1PreflightDedup/w2BusyPush + 3 层递归/T13** | f27/f34 owner + 人类 | 迁移需主线程授权 cherry 删除；与 root 38/38 同窗口 |
| **JOINT-F34** | `EurekaAgentService.ts` `buildHumanTerminalRecord:5614-5657 / buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支 + 返回 `ChildLifecycleStatus & { abortK?: KTarget }`（旧 `.state/.reason` 保留；唯一 K 载体）；`f34_eureka_guard.py` 等 | f34 owner + 人类；G-CHERRY 共同签字 | 不是只读；C-f34-3 双态；N6/N13 待裁 |

## f39 生产者区段（f39-only/AUTH-CH 或 JOINT-F34）

| 路径 | 区段 | 令牌 / 签发人 |
|---|---|---|
| `EurekaAgentService.ts` | `TerminalCause:5003` / `TerminalRecord:5043+` / `TerminalAttribution/resolveTerminalAttribution:5007-5028` / `interruptKernelSession:1567` / `interruptKernelSessionById:4732` | AUTH-CH / G-CHERRY lead + 人类 |
| `EurekaAgentService.ts` | `buildHumanTerminalRecord:5614-5657` / `buildRootTerminalRecord:5665-5707` / `stopGovernanceChild:5296-5303 + 5360-5368` cause 分支；返回 `ChildLifecycleStatus & { abortK?: KTarget }` | JOINT-F34 / f34 owner + 人类（G-CHERRY 共签） |
| `channels/sessionStreamIpc.ts` | `:229-234` stopGovernanceChild 消费（读 `.state`，不读 `abortK`；向后兼容）；**`agent-session-stream:cluster-subtree-activity` invoke（请求 `{sessionId}`，响应 `subtreeActivity`）** | AUTH-CH / G-CHERRY 区段令牌 + 人类；§4.2.1 ② |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | nodeActivity/deriveProjections/coerceLegacyState（WP8-C） | AUTH-CH + G-RUN + 人类；f27 ERRATA |
| `modules/模块12_集群树可视化/src/domain/state.ts` | nodeActivity/coerce/derive（WP9-M12） | AUTH-UI + f27 owner + V5 |
| `u0_kernel_adapter.py` | `interrupt_session:988-1008`（返回 JSON，非 None） | WP6 自建（无 AUTH 令牌；U0 写面） |
| `u0_http_bridge.py` | `_handle_interrupt_session:3707-3726`（透传 JSON）；`_handle_child_interrupt:3949-3969`（合并 K，保留 settlement） | WP6 自建 |
| `u0_governance_consumer.py` | `settle_submission_human_aborted:2033-2053`（handler 追加 K） | WP6 自建 |
| `EurekaAgentService.ts`（**WP8-C**） | runId/turnId/类型投影/state 契约投影区段；**waiting_children** | AUTH-CH + G-RUN + 人类；f27/f34 ERRATA 先行 |
| `EurekaAgentService.ts`（**WP8-R**） | `terminalRecordStore`/record 历史/state transition 区段；**targetRunId 可选** | AUTH-CH + G-RUN + JOINT-F34 + 人类 |
| `useClusterTreeActions.ts` / `ClusterTreeTrigger.tsx` / `useClusterTerminalFacts.ts`（**WP9-F27**） | terminalFacts 7 点 / 有效 fact 门 / 旧 turn 实例；**nodeActivity/T13** | f27 owner + 人类（AUTH-UI/V5） |
| **`cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts`**（WP9-F27 中央服务） | runId/runStartedAt 门、factHistory max 8、supersededAt、localStorage 当前 fact；run-aware 适配 | f27 owner + 人类（AUTH-UI/V5） |
| **terminalFacts 直接/间接消费者**：`useClusterTerminalFacts.ts` / `useRunningDelegatedSessions.ts` / `useSubagentRunning.ts` / `SubagentBlock.tsx` / `subagentCallbacks.ts` | 有效 fact 门；旧 fact 不压新 run；7 点语义审计 | f27 owner + 人类（AUTH-UI/V5） |
| `modules/模块12_集群树可视化/src/domain/{turnArchive,clusterTree,state}.ts`、`src/view/{usageInstances,usageView,archiveGrouping}.ts`、`modules/模块12_集群树可视化/src/view/rootPhase.ts`（**WP9-M12**） | usageInstances reuse instance / turnArchive 0 交集 / 无 occurrence；**nodeActivity/rootPhase** | AUTH-UI + f27 owner + V5；**`src/domain/**` REC 独占** |
| `public/schema/subagent/{subagent_state,subagent_tree}.schema.json`（WP8/WP9） | **state 1.2.0 run incarnation + 可选 nodeActivity（waiting_children 是 nodeActivity 值，不是 run 态）/ tree 1.0.0（session 唯一 id）** | Geass + s0601 + 人类 V1 |
| `EurekaAgentService.ts`（**WP3 v12**） | `subtreeActivity`（核 `/status`+`/children` BFS）/ activity-scoped 门 / `/children` 树腿兜底 | AUTH-CH + G-CHERRY + 人类 |

## 组级 ledger（v10）

| 组 | 文件 | 覆盖 |
|---|---|---|
| G-RUN（WP8） | `ledger/G-RUN.md` | WP8-C / WP8-R；runId/turnId、state incarnation + **waiting_children**、record store、**targetRunId 可选** |
| G-TURN（WP9） | `ledger/G-TURN.md` | WP9-F27 / WP9-M12；terminalFacts 7 点、usageInstances、turnArchive、**waiting_children/T13** |

## §4.2.1 待补列（主线程）

1. `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（AUTH-CH + JOINT-F34）
2. `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts`
3. `cherry-studio-v1.9/src/preload/index.ts`
4. `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx`（AUTH-TEST）
5. `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.rootTerminal.test.ts`（AUTH-TEST）
6. `cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts`（AUTH-TEST）
7. `cherry-studio-v1.9/src/main/services/agents/services/__tests__/{EurekaAgentService.c13ShortCircuit,EurekaAgentService.b6_6StopRetry,EurekaAgentService.e1e2,EurekaAgentService.actorGate,SessionMessageService.e1e2abort}.test.ts`（AUTH-TEST；stopGovernanceChild 形状）
8. `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（AUTH-CH + G-RUN；nodeActivity/coerceLegacyState/deriveProjections）
9. **module12 `src/domain/state.ts` 交叉登记**（实际授权归 §4.1 / f27 owner + AUTH-UI，不在 §4.2.1 cherry 授权内）

> module12 **不进 §4.2.1 cherry 授权**，归 §4.1 / f27 owner 令牌；第 9 条仅为清单对齐。
>
> **f14/F19 状态机 owner ack（P2-7）**：module12 `src/domain/state.ts` / `src/domain/clusterTree.ts` 的 `deriveNodeActivity`/`coerceNodeActivity` 不改变 f14/F19 既有 `deriveProjections` 状态机语义；AUTH-UI 落地前须取得 f14/F19 owner ack（登记于 `ledger/authorization.md`）。

---

## V2-1 / V2-2 状态记录（2026-11-07 S-D3b append-only）

> **治理账本未修改**：`f39-v2-kernel-affected-ids-20261105` 经 `governance_query` 复核仍为 **`status=awaiting_human`**（2026-11-07）。本节只登记当前授权 / 实现状态，**不伪造签发、不宣告 V2 治理终态、不据此宣称 W1/f39 闭合**。

| 项 | 当前授权状态 | 当前实现状态 | 实现证据 | 行为证据 |
|---|---|---|---|---|
| **V2-1** `abort` affected 承载形状 | 人类 2026-11-05 chat 显式批准（Q3=B / Q4=B）；V2 advisory 已登记，账本 `awaiting_human` | **已实现**：`AbortResult {success, affectedSessionIds[], accepted?, targetSessionId?, confirmedAt?}` 响应变体；空 body legacy 也返回对象 | `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts:100-106`（`AbortResult`）、`:276-289`（abort response）；`.../handlers/session.ts:272-305`（abort 返回对象） | 本次 T3 适配器复跑返回 `{"success":true,"affectedSessionIds":["ses_..."],"accepted":true,"targetSessionId":"ses_...","confirmedAt":"..."}`（`test_reports/f39/w1/adapter_20261107/case_t3_kernel_k.json`） |
| **V2-2** `cancelBackgroundJobs` resolver profile | 同上 | **已实现**：resolver = `sessions.children(parentID) → child.id`；沿 session parent 树 BFS 闭包（动态扩张），返回 `cancelledJobIds/cancelledSessionIds/unresolvedSessionIds`；`recurse=false` 保留 legacy | `opencode/packages/opencode/src/session/run-state.ts:113-114`；`.../session/session.ts:945-953`（结果类型 + deps）、`:990-1068`（闭包 BFS / 失败入 unresolved / 只收 session id） | 本次 T3 三层样本（A→B job completed→C running）`K_target=[ses_...C]`、C 停止（`leaf_stopped=true`，17ms）；`case_t3_kernel_k.json` |

**边界**：

1. 账本仍 `awaiting_human`；V2 **未**取得治理终态签收。人类 chat 批准是本实现的依据，不等于治理账本已闭合。
2. V2-1/V2-2 的实现证据是代码 + T3 适配器运行证据；**不覆盖** GN-004 / 人类 [V] / V1 契约终态。
3. V1 `f39-v1-cluster-actions-2.0.0-20261105` 同样仍 `awaiting_human`；public 已落位与治理签收是两件事，不得混写。
4. 后续若核响应形状或 resolver profile 变更，须先更新本节 + rules-6 变更档；契约形状变更仍走 s0601。


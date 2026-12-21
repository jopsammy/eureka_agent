# f35 V4 接线 · root_pacing 通道勘察（2026-11-09）

> **结论**：`root_pacing`（P-12）**目录/设置已就绪，触发器 BLOCKED**。
> 未伪造接线、未改共享桥/U0/主进程、未新增渲染层不可观测的假通道。

## 一、任务要求

在 `services/soundscape/adapters.ts` 中以一次性去重（如 `root-pacing:<sessionId>:<n>`）
接入「主线程起搏（卡死恢复/续跑）」音效，**前提是存在渲染层可观测的 root 自动起搏事件/状态**。

## 二、已排查候选与实测结论

| # | 候选源 | 位置 | 是否渲染层可观测 | 结论 |
|---|---|---|---|---|
| 1 | F34-E `root_repacing_*` 事件 | `modules/模块0_核适配层/f34_eureka_guard.py` L1112-1251 | **否**。`super().emit()`（`f34_hang_guard.py` L1076-1084）只追加到 `test_reports/f34/f34e/events.jsonl`；只有 `kind == "arbitration"` 才走 `_publish_arbitration_event`（L709-755）到主进程 action sidecar。`root_repacing_*` 不发布到渲染层。 | 不可用 |
| 2 | `syntheticContinuation` / `rootSyntheticContinuation` | `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts`；生产装配 `pages/agents/components/ClusterTreeTrigger.tsx` L649-674 | clusterTree **支持**该输入，但生产 `buildHostClusterTree` **从不传** `rootSyntheticContinuation`；全仓非测试引用为 0。 | 不可用（字段存在、生产未填） |
| 3 | `EurekaAgentService` / `SessionStreamBus` / blackbox 字段 | cherry main + 模块0 | 检索 `synthetic|repacing|root_pacing` 无 root 起搏状态；blackbox 无该字段。 | 不可用 |
| 4 | 消息 metadata | 渲染层 messages/messageBlocks | 无 root 起搏标记。 | 不可用 |

## 三、最小可行方案与协同成本（若后续要接通）

1. **渲染层可观测事件通道**：由 F34-E / U0 将 `root_repacing_attempt` / `root_repacing_result`
   以既有 SSE / `AgentSessionStream_Chunk` 形态投递到渲染层（新增事件类型或复用
   `eureka-u6-signal` 之外的新 part 类型）。
   - 需要改：主进程桥接 / U0 事件转发 / 可能新增主进程文件；
   - **超出 f35 允许写面**（f35 只可写 `services/soundscape/**` + M 组文件），且涉及共享桥/核，
     须跨支线协同（`cross-branch-coordination`）。
2. **复用 clusterTree 字段**：让生产 `buildHostClusterTree` 接收并传递
   `rootSyntheticContinuation`（由主进程/状态机提供）。
   - 需要改 `ClusterTreeTrigger.tsx`（非 f35 写面）与上游数据源；
   - 同样需要主进程→渲染层通道，且需确认 `rootSyntheticContinuation` 的真实生产来源。
3. **一次性去重键**：接通后建议 `root-pacing:<rootSessionId>:<attempt>`，与 bridge
   既有 dedupe/cooldown 叠加，避免重试风暴重复响。

**协同成本**：至少涉及 F34-E（事件发布）、主进程桥（转发）、模块12/cherry 集群树（字段消费）
三处；任一均不在本叶写面内，且共享桥不可由本叶单方改动。

## 四、本叶处置

- `types.ts` / `catalog.ts` / `settings.ts`：`root_pacing`（P-12）已入目录与默认设置（100%）；
- `adapters.ts`：**不发射** `root_pacing`，文件头注明 BLOCKED 原因；
- 测试：`catalog.test.ts` 显式断言「目录存在但无触发器」；`adapters.test.ts` 断言当前 store
  迁移不会产生 `root_pacing` 日志（防止假接通）；
- 不影响其余接线与交付（V4 + question_asked + settings 212 均已完成）。

# f27 · W1-INFRA · r5 · BEFORE / AFTER

> 日期：2026-11-03 · 变更档：`.trae/documents/20261103_模块12_CPV同帧替换与相位修正.md`
> 改前 SHA256 见变更档 §三；改后 SHA256 见 §五。

## 一、任务 A：ghost→real 同帧替换（视图层 swap hold）

### BEFORE（live 实测缺陷）

`test_reports/f27/w1/live/s2c15_frames_frames.json`：
ghost 末帧 `i=718 / t≈273916ms`，真实节点首帧 `i=816 / t≈275159ms`；
`i=719..815` 共 97 帧既无 ghost 也无非根节点（≈1242ms 空窗）。

机制：ghost 撤下由 `subagent-start` 帧同步调用 `ingestStart` 完成；
真实节点上屏由 `useDelegatedSessions` 异步刷新重建 VM 完成 ⇒ 两个状态源、两个 commit。

### AFTER（模块12 视图层）

新增 `src/view/swapHold.ts`（纯函数）：

```ts
SWAP_HOLD_MAX_MS = 3000
SWAP_FRAME_BUDGET_MS = 1000 / 60
planSwaps({ prevGhosts, nextGhosts, prevHolds, resolveChild, realNodeIds, frame, nowMs, ... })
→ { holds, resolved }
mergeResolvedMarks(previous, resolved, realNodeIds)
```

`src/view/ClusterTreeIso.tsx`：

- `:131 / :195` 新增 `swapHoldOverride?` / `swapHoldMaxMs?`（反事实 / 标定用；
  生产缺省 = 启用）。
- `:269` `planSwaps(...)`：**render 期**（无 setState / 无额外 commit）把
  「上一 commit 有、这一 commit 消失」的 ghost 转成 `SwapHold`；真实节点出现时
  同一次 render 解析为 `SwapMark`。
- `:330` `swapGhostPlacements`：hold 以 `IntentGhostPlacement.swap` 传给 Canvas。
- `:341` `renderedGhosts = [...ghostPlacements, ...swapGhostPlacements]`。
- `:345` `swapsByNodeId`：childSessionId → `SwapMark`（保留至节点消失）。
- `:569 / :571` 透传 `renderedGhosts` / `swapsByNodeId` → Canvas。
- hold 过期兜底：`useEffect` 单次 timeout（上限 `SWAP_HOLD_MAX_MS`）触发一次
  render；不是相位/状态机计时器。

`src/view/ClusterIntentGhost.tsx`：

- `:36-44` 新增 `swapMode?: 'hold'` / `swapFrame?` / `swapChild?`；
  `IntentGhostPlacement.swap?`。
- `:114` hold 时 **不输出** `data-r9-ghost`（保持 `pendingIntents == [data-r9-ghost]`）。
- `:119-122` 新增 `data-r9-swap-ghost="1"` / `data-r9-swap-mode="hold"` /
  `data-r9-swap-frame` / `data-r9-swap-child`。

`src/view/ClusterTreeCanvas.tsx`：

- `:262-267` 真实节点新增 `data-r9-swap-mode="same-frame"` /
  `data-r9-swap-frame` / `data-r9-swap-ghost-frame` /
  `data-r9-swap-gap-frames` / `data-r9-swap-gap-ms` / `data-r9-swap-child`。
- `:358 / :398 / :1174` `swapsByNodeId` prop → IsoNode。
- `:936` 空白点击守卫增加 `[data-r9-swap-ghost]`（overlay 不可点击）。
- `:1193` ghost 渲染透传 swap 三参。

### 语义差异

| 项 | BEFORE | AFTER |
|---|---|---|
| ghost 撤下 → real 上屏 | 97 帧空窗（≈1242ms） | hold 兜底；同帧接管；`gapFrames=1` / `16.67ms` |
| ghost 状态机 | `ingestStart` 立即删除 | **零改动** |
| `pendingIntents` | = `[data-r9-ghost]` | 不变（hold 不占该锚） |
| 新增 DOM 锚 | — | `data-r9-swap-*`（add-only） |
| hold 无真实节点 | — | 3s 上限后丢弃（不无限悬挂） |

## 二、任务 B：根相位 preparing → working（消费点）

### BEFORE

`src/view/rootPhase.ts` 仅有 `deriveRootPhase` / `deriveEntryBreathing`；
`ClusterTreePanel` 只透传宿主 `rootPhase`（`:289 data-r9-root-phase={rootPhase ?? 'idle'}`）。
live `plain_run_frames.json` 1494 帧 `panelPhase ∈ {idle, preparing}`，无 `working`。

### AFTER

`src/view/rootPhase.ts`：

- `:19-46` 新增 `ProgressEvidence`（`assistantText` / `realNode` / `pendingIntent` /
  `toolBlock`）+ `PROGRESS_EVIDENCE_ORDER` + `progressEvidenceKinds` +
  `hasProgressEvidence`。
- `:82-100` `deriveRootPhaseFromEvidence(input, evidence)`（既有 `deriveRootPhase`
  行为不变，纯 add-only 包装）。
- `:102-103` `refineRootPhase(phase, evidence)`：仅 `preparing + 任一证据 → working`；
  `idle` / `working` 原样返回（不把 idle 提升）。

`src/view/ClusterTreePanel.tsx`：

- `:92` 新增可选 `progressEvidence?: ProgressEvidence`（宿主可注入 `assistantText`）。
- `:292` `mergeEvidence`：模块12 可见证据 = 当前回合**进行中**真实节点
  （`bucketOfState === 'running' | 'requested'`；历史终态子节点不计）/
  pending intent / `turn.tools > 0`；并 OR 宿主注入证据。
- `:311` `effectiveRootPhase = refineRootPhase(rootPhase ?? 'idle', mergeEvidence)`。
- 根节点 `data-r9-root-phase` 改用它；新增 `data-r9-root-phase-evidence`
  （稳定顺序、逗号分隔）。
- `:313` 透传 `rootPhase={effectiveRootPhase}` 给 `ClusterTreeIso`（根呼吸随相位）。

### 语义差异

| 项 | BEFORE | AFTER |
|---|---|---|
| `data-r9-root-phase` | 仅宿主透传 | `preparing + 证据 → working` |
| 证据来源 | 仅宿主 `hasProgress` / `hasPendingIntent` | + 模块12 可见（节点/ghost/工具块）+ 宿主可选 `assistantText` |
| 历史终态子节点 | — | **不得**钉住 working（`bucket` 过滤） |
| idle | 透传 | 透传（证据不得提升） |

## 三、未达成 / 诚实边界

1. **纯 assistant 文本证据**：模块12 看不到消息流；本叶新增了 `assistantText`
   输入但**未改 cherry 供源**（红线）。live 的「纯文本回合」仍可能停在 preparing；
   需宿主在 `ClusterTreeTrigger` 将 typed/raw progress 帧接入
   `progressEvidence.assistantText`（或修 `lastProgressAt` 的 raw 帧计数）。
2. **live 未执行**：资源门 6902MB < 8500MB。
3. 设计正本未改；未宣称 CP-V-Design 闭合。

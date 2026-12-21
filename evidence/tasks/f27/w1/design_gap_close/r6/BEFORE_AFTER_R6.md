# f27 · W1-INFRA · r6 · BEFORE / AFTER

> 人类裁决 B：撤回 r5「hold 冒充」，改为真正同帧。

## 一、BEFORE（r5）

| 面 | 行为 |
|---|---|
| ghost 删除 | `ingestStart` 在 start 到达时**立即删除** ghost |
| 视图层 | `swapHold` 生成第三态 `data-r9-swap-ghost`（hold）延续可见性；`data-r9-ghost` 在 hold 期 = 0 |
| 同帧证据 | `data-r9-swap-mode=same-frame` 由 hold→real 的 commit 距离自指（gap 恒 1/0） |
| 既有探针 | 仍按 `[data-r9-ghost]` 判 hole ⇒ 97 帧空窗（上一轮 live） |
| 根相位 | `assistantText` 可选 prop 无生产消费者；宿主 `rootTurn.endedAt` 未接线 |

## 二、AFTER（r6）

| 面 | 行为 | 文件 |
|---|---|---|
| start 同 commit | 入口从 ghost intentKey 记录 childKernel；start 更新 `kernelToCherryId` 的同一 render 注入 optimistic 真实节点 | `ClusterTreeTrigger.tsx` |
| ghost 可见性 | ghost 在被替换前**始终** `data-r9-ghost="1"`；真实节点未上屏时继续驻留（hold 仅隐藏实现，3s 上限） | `ClusterTreeIso.tsx` / `swapHold.ts` |
| 替换 commit | ghost 仍渲染（overlap 一帧）+ 真实节点上屏；输出 `data-r9-swap-mode=same-frame` / `gap-frames=0` / `gap-ms=0` | `ClusterTreeIso.tsx` / `ClusterTreeCanvas.tsx` |
| 下一 commit | ghost 撤下；同帧标记消失 | `ClusterTreeIso.tsx` |
| 第三态 | **移除** `data-r9-swap-ghost` | `ClusterIntentGhost.tsx` / `ClusterTreeCanvas.tsx` |
| cancel / timeout | 沿用 `removing` 语义；不延长、不产生标记 | `swapHold.ts` |
| restored | 同 start 注入路径 ⇒ 同帧 overlap + 标记后撤下，不留幻影 | `ClusterTreeTrigger.tsx` / `ClusterTreeIso.tsx` |
| 根相位 | `rootTurn.endedAt` → `progressEvidence.assistantText` → `refineRootPhase`（preparing→working） | `ClusterTreeTrigger.tsx` / `ClusterTreePanel.tsx`（既有消费） |

## 三、数字对照

| 指标 | BEFORE | AFTER |
|---|---|---|
| 旧 live 帧 hole | 97 帧 / 1242.2ms | **0 帧**（新规则回放） |
| 替换帧 ghost | 0（hold 期） | **1** |
| 替换帧 real | 0（hold 期） | **1** |
| gap-frames | 自指 1/0 | **0（同 DOM 快照）** |
| 第三态锚 | `data-r9-swap-ghost=1` | **0** |
| module12 | 18/233 | **18/236** |
| tsc | 0 | **0** |
| cherry r9intent | 15/15 | **14/15**（旧契约 1 条，闸门） |

## 四、闸门

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx:505`
  「无 seam ⇒ 同帧归零」= r5 旧契约，与人类裁决 B 冲突；未改该未列名文件。
